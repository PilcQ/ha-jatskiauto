"""Tests that run the integration inside Home Assistant."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import json
from pathlib import Path
import threading

import aiohttp
from fpdf import FPDF
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.jatskiauto import api
from custom_components.jatskiauto.const import CARD_URL, DOMAIN, IMAGES_URL
from custom_components.jatskiauto.diagnostics import async_get_config_entry_diagnostics

IN_SEASON = "2026-04-10 09:00:00+00:00"
OFF_SEASON = "2026-12-17 09:00:00+00:00"


@pytest.fixture(autouse=True)
async def helsinki_time(hass):
    """The timetable is in Finnish time."""
    await hass.config.async_set_time_zone("Europe/Helsinki")


def make_entry(postal_code: str = "11710", stop: str = "Eprantie 2") -> MockConfigEntry:
    """A configured stop."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"{stop} ({postal_code})",
        unique_id=f"{postal_code}_{stop}",
        data={"postal_code": postal_code, "stop_name": stop},
    )


async def setup_entry(hass, entry: MockConfigEntry) -> MockConfigEntry:
    """Add and set up an entry."""
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


def entity_ids(hass, entry) -> dict[str, str]:
    """Entity IDs of an entry by the key at the end of the unique ID."""
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return {
        key: entity.entity_id
        for entity in entities
        for key in ("next_visit", "status", "schedule", "coming_today", "arriving_soon")
        if entity.unique_id == f"{entry.unique_id}_{key}"
    }


async def start_user_flow(hass):
    """Open the setup form."""
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})


async def configure(hass, flow, **user_input):
    """Submit a step."""
    return await hass.config_entries.flow.async_configure(flow["flow_id"], user_input)


async def test_user_flow(hass, mock_route):
    flow = await start_user_flow(hass)
    assert flow["step_id"] == "user"
    flow = await configure(hass, flow, postal_code=" 11710 ")
    assert flow["step_id"] == "stop"
    result = await configure(hass, flow, stop_name="Eprantie 2")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Eprantie 2 (11710)"
    assert result["data"] == {"postal_code": "11710", "stop_name": "Eprantie 2"}
    assert result["result"].unique_id == "11710_Eprantie 2"


async def test_user_flow_already_configured(hass, mock_route):
    await setup_entry(hass, make_entry())
    flow = await configure(hass, await start_user_flow(hass), postal_code="11710")
    result = await configure(hass, flow, stop_name="Eprantie 2")
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({"exc": aiohttp.ClientError()}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
        ({"status": 404}, "invalid_response"),
        ({"text": "<html></html>"}, "invalid_response"),
        ({"content": b"%PDF-broken"}, "invalid_response"),
    ],
)
async def test_user_flow_recovers_from_errors(
    hass, aioclient_mock, route_url, sample_pdf, response, error
):
    aioclient_mock.get(route_url, **response)
    flow = await configure(hass, await start_user_flow(hass), postal_code="11710")
    assert flow["errors"] == {"base": error}

    aioclient_mock.clear_requests()
    aioclient_mock.get(route_url, content=sample_pdf)
    flow = await configure(hass, flow, postal_code="11710")
    assert flow["step_id"] == "stop"


async def test_user_flow_invalid_postal_code(hass, aioclient_mock):
    flow = await configure(hass, await start_user_flow(hass), postal_code="1171")
    assert flow["errors"] == {"postal_code": "invalid_postal_code"}
    assert aioclient_mock.call_count == 0


@pytest.mark.freeze_time(IN_SEASON)
async def test_sensors_in_season(hass, mock_route):
    ids = entity_ids(hass, await setup_entry(hass, make_entry()))
    visit = hass.states.get(ids["next_visit"])
    assert visit.state == "2026-04-14T13:05:00+00:00"  # 16:05 in Finland
    assert visit.attributes["next_2_stop"] == "Eprantie 2"
    assert visit.attributes["next_2_datetime"] == "2026-04-15T17:30:00+03:00"
    assert hass.states.get(ids["status"]).state == "14.04. klo 16:05"


@pytest.mark.freeze_time(OFF_SEASON)
async def test_sensors_off_season(hass, mock_route):
    ids = entity_ids(hass, await setup_entry(hass, make_entry()))
    assert hass.states.get(ids["next_visit"]).state == "unknown"
    assert hass.states.get(ids["status"]).state == "Ei liikennöi tässä kuussa"


def stored_route(hass_storage, entry) -> dict:
    """The saved file of an entry."""
    return hass_storage[f"{DOMAIN}.{entry.entry_id}"]["data"]


@pytest.fixture
def silent_server(aioclient_mock, route_url):
    """A server that takes the request and never answers."""

    async def wait(*_args):
        await asyncio.Event().wait()

    aioclient_mock.get(route_url, side_effect=wait)
    return aioclient_mock


async def test_start_does_not_wait_for_the_server(hass, silent_server):
    """Without a saved route the entities wait as unavailable, not the start."""
    entry = make_entry()
    entry.add_to_hass(hass)
    async with asyncio.timeout(5):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert silent_server.call_count == 1
    assert entry.state is ConfigEntryState.LOADED
    for entity_id in entity_ids(hass, entry).values():
        assert hass.states.get(entity_id).state == "unavailable"
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["next_visits"] == []
    async with asyncio.timeout(5):
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.freeze_time(IN_SEASON)
async def test_restart_shows_the_saved_route(hass, hass_storage, mock_route, route_url):
    """After a restart the last route is there at once, whatever the server does."""
    entry = await setup_entry(hass, make_entry())
    ids = entity_ids(hass, entry)
    assert stored_route(hass_storage, entry)["fetched_at"] == "2026-04-10T09:00:00+00:00"
    assert await hass.config_entries.async_unload(entry.entry_id)

    async def wait(*_args):
        await asyncio.Event().wait()

    mock_route.clear_requests()
    mock_route.get(route_url, side_effect=wait)
    async with asyncio.timeout(5):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert hass.states.get(ids["status"]).state == "14.04. klo 16:05"
    assert hass.states.get(ids["next_visit"]).state == "2026-04-14T13:05:00+00:00"


@pytest.mark.freeze_time(IN_SEASON)
@pytest.mark.parametrize(
    "broken",
    [
        {"postal_code": "11710"},
        {"postal_code": "11710", "fetched_at": "x", "routes": [{}]},
        ["x"],
    ],
)
async def test_broken_saved_route_is_ignored(hass, hass_storage, mock_route, broken):
    entry = make_entry()
    key = f"{DOMAIN}.{entry.entry_id}"
    hass_storage[key] = {"version": 1, "minor_version": 1, "key": key, "data": broken}
    await setup_entry(hass, entry)
    assert hass.states.get(entity_ids(hass, entry)["status"]).state == "14.04. klo 16:05"


@pytest.mark.freeze_time(IN_SEASON)
async def test_removing_the_entry_removes_the_saved_route(hass, hass_storage, mock_route):
    entry = await setup_entry(hass, make_entry())
    assert stored_route(hass_storage, entry)["routes"]
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert f"{DOMAIN}.{entry.entry_id}" not in hass_storage


@pytest.mark.freeze_time(IN_SEASON)
async def test_route_without_visits_does_not_replace_a_good_one(
    hass, hass_storage, mock_route, route_url
):
    entry = await setup_entry(hass, make_entry())
    before = stored_route(hass_storage, entry)
    pdf = FPDF()
    pdf.add_page()
    mock_route.clear_requests()
    mock_route.get(route_url, content=bytes(pdf.output()))
    await entry.runtime_data.async_refresh()
    assert not entry.runtime_data.last_update_success
    assert stored_route(hass_storage, entry) == before
    assert hass.states.get(entity_ids(hass, entry)["status"]).state == "14.04. klo 16:05"


async def test_failed_fetch_is_retried_with_growing_waits(
    hass, freezer, aioclient_mock, route_url, sample_pdf
):
    """15 min, 30 min, 1 h and so on, never more often than that; then 12 h again."""
    freezer.move_to(IN_SEASON)
    aioclient_mock.get(route_url, exc=aiohttp.ClientError())
    entry = await setup_entry(hass, make_entry())
    assert entry.state is ConfigEntryState.LOADED

    async def calls_after(minutes):
        before = aioclient_mock.call_count
        freezer.tick(timedelta(minutes=minutes))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)
        return aioclient_mock.call_count - before

    for wait in (15, 30, 60, 120, 240, 480, 720, 720):
        assert await calls_after(wait - 1) == 0, wait
        assert await calls_after(1.1) == 1, wait

    aioclient_mock.clear_requests()
    aioclient_mock.get(route_url, content=sample_pdf)
    assert await calls_after(721) == 1
    assert hass.states.get(entity_ids(hass, entry)["status"]).state != "unavailable"
    assert await calls_after(700) == 0
    assert await calls_after(21) == 1


async def test_stuck_pdf_reader_is_left_behind(hass, mock_route, monkeypatch):
    """A PDF that is never read to the end does not stop the fetch or pile up."""
    release = threading.Event()
    started = []

    def stuck(_data):
        started.append(1)
        release.wait(20)
        raise ValueError

    monkeypatch.setattr(api, "extract_pdf_text", stuck)
    monkeypatch.setattr(api, "PARSE_TIMEOUT", 0.05)
    try:
        for _ in range(2):
            async with asyncio.timeout(5):
                with pytest.raises(api.JatskiautoInvalidResponse):
                    await api.async_fetch_routes(hass, "11710")
        assert len(started) == 1
    finally:
        release.set()
    await hass.async_block_till_done(wait_background_tasks=True)
    with pytest.raises(api.JatskiautoInvalidResponse):
        await api.async_fetch_routes(hass, "11710")
    assert len(started) == 2


async def test_too_large_answer_is_not_read_to_the_end(
    hass, mock_route, monkeypatch, sample_pdf
):
    monkeypatch.setattr(api, "MAX_PDF_BYTES", len(sample_pdf) - 1)
    with pytest.raises(api.JatskiautoInvalidResponse, match="too large"):
        await api.async_fetch_routes(hass, "11710")
    monkeypatch.setattr(api, "MAX_PDF_BYTES", len(sample_pdf))
    assert await api.async_fetch_routes(hass, "11710")


@pytest.mark.freeze_time(IN_SEASON)
async def test_reconfigure_keeps_entities(hass, mock_route):
    entry = await setup_entry(hass, make_entry())
    ids = entity_ids(hass, entry)
    devices = dr.async_get(hass)
    (device,) = dr.async_entries_for_config_entry(devices, entry.entry_id)

    flow = await entry.start_reconfigure_flow(hass)
    assert flow["step_id"] == "reconfigure"
    flow = await configure(hass, flow, postal_code="11100")
    assert flow["step_id"] == "stop"
    result = await configure(hass, flow, stop_name="Koivukuja 3")
    await hass.async_block_till_done(wait_background_tasks=True)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert hass.config_entries.async_entries(DOMAIN) == [entry]
    assert entry.title == "Koivukuja 3 (11100)"
    assert entry.unique_id == "11100_Koivukuja 3"
    assert dict(entry.data) == {"postal_code": "11100", "stop_name": "Koivukuja 3"}
    # The same entities and the same device, now showing the new stop
    assert entity_ids(hass, entry) == ids
    assert len(er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)) == 5
    (moved,) = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert moved.id == device.id
    assert moved.name == "Jätskiauto Koivukuja 3"
    assert hass.states.get(ids["status"]).state == "15.04. klo 17:10"


async def test_reconfigure_same_stop(hass, mock_route):
    entry = await setup_entry(hass, make_entry())
    flow = await configure(hass, await entry.start_reconfigure_flow(hass), postal_code="11710")
    result = await configure(hass, flow, stop_name="Eprantie 2")
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["reason"] == "reconfigure_successful"
    assert len(entity_ids(hass, entry)) == 5


async def test_reconfigure_to_configured_stop(hass, mock_route):
    entry = await setup_entry(hass, make_entry())
    await setup_entry(hass, make_entry(stop="Turvetie 7"))
    flow = await configure(hass, await entry.start_reconfigure_flow(hass), postal_code="11710")
    result = await configure(hass, flow, stop_name="Turvetie 7")
    assert result["reason"] == "already_configured"
    assert entry.unique_id == "11710_Eprantie 2"
    assert len(entity_ids(hass, entry)) == 5


async def test_options_flow(hass, mock_route):
    entry = await setup_entry(hass, make_entry())
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"scan_interval": 24}
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"scan_interval": 24}
    assert entry.runtime_data.update_interval.total_seconds() == 24 * 3600


@pytest.mark.freeze_time(IN_SEASON)
async def test_diagnostics_hide_location(hass, mock_route, route_url):
    entry = await setup_entry(hass, make_entry())
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["next_visits"][0] == "2026-04-14T16:05:00+03:00"

    mock_route.clear_requests()
    mock_route.get(route_url, status=500)
    await entry.runtime_data.async_refresh()
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["last_error_type"] == "UpdateFailed"
    text = json.dumps(result)
    for secret in ("11710", "Eprantie", "REITTI"):
        assert secret not in text


async def test_card_is_served(hass, hass_client_no_auth):
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client_no_auth()
    response = await client.get(CARD_URL)
    assert response.status == 200
    assert "jatskiauto-card" in await response.text()
    for name in ("tanaan", "tulossa", "talvitauko"):
        response = await client.get(f"{IMAGES_URL}/{name}.webp")
        assert response.status == 200
        assert response.content_type == "image/webp"


def test_translations_have_the_same_keys():
    def keys(value, prefix=""):
        if not isinstance(value, dict):
            return {prefix}
        return {key for name, item in value.items() for key in keys(item, f"{prefix}.{name}")}

    folder = Path(__file__).parent.parent / "custom_components" / DOMAIN / "translations"
    english, finnish = (
        keys(json.loads((folder / f"{language}.json").read_text(encoding="utf-8")))
        for language in ("en", "fi")
    )
    assert english == finnish


@pytest.mark.parametrize("status", [200, 500])
async def test_errors_hide_postal_code(hass, aioclient_mock, route_url, status, caplog):
    aioclient_mock.get(route_url, status=status, content=b"not a pdf 11710")
    flow = await configure(hass, await start_user_flow(hass), postal_code="11710")
    assert flow["errors"] == {"base": "invalid_response"}
    lines = [r.getMessage() for r in caplog.records if r.name.startswith("custom_components")]
    assert lines and not any("11710" in line for line in lines)
