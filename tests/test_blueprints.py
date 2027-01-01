"""The blueprints load and notify at the right time."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml_dict, substitute
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from custom_components.jatskiauto.const import DOMAIN

ROOT = Path(__file__).parents[1]
FOLDER = ROOT / "blueprints/automation/jatskiauto"
FILES = sorted(FOLDER.glob("*.yaml"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_blueprint_is_valid_and_documented(path: Path) -> None:
    """Home Assistant accepts it, and the README has its import link."""
    blueprint = Blueprint(
        load_yaml_dict(path), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA
    )
    url = blueprint.metadata["source_url"]
    assert url.endswith(str(path.relative_to(ROOT)))
    assert f"blueprint_url={quote(url, safe='')}" in (ROOT / "README.md").read_text()


async def start(hass: HomeAssistant, name: str, **inputs: Any) -> list:
    """Run the blueprint. An event with the same content replaces the phone."""
    raw = load_yaml_dict(FOLDER / name)
    defaults = {
        key: value["default"]
        for key, value in raw.pop("blueprint")["input"].items()
        if "default" in value
    }
    config = substitute(raw, {**defaults, "notify_device": "phone", **inputs})
    notify = config["actions"][-1]
    assert notify["device_id"] == "phone"
    config["actions"][-1] = {
        "event": "notified",
        "event_data": {"title": notify["title"], "message": notify["message"], **notify["data"]},
    }
    assert await async_setup_component(hass, "automation", {"automation": config})
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(hass.states.async_entity_ids("automation")) == 1
    return async_capture_events(hass, "notified")


SENSOR = "sensor.jatskiauto_eprantie_2_seuraava_kaynti"


async def move(hass: HomeAssistant, freezer: FrozenDateTimeFactory, when: str) -> None:
    """Move the clock."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_notifies_before_the_visit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    """Once per visit, and not while the next visit is unknown."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    await move(hass, freezer, "2026-04-14T15:00:00+03:00")
    hass.states.async_set(SENSOR, "unavailable")
    events = await start(hass, "jatskiauto_tulossa.yaml", visit_sensor=SENSOR)
    attrs = {"next_1_stop": "Eprantie 2", "device_class": "timestamp"}
    hass.states.async_set(SENSOR, "2026-04-14T13:05:00+00:00", attrs)
    await hass.async_block_till_done(wait_background_tasks=True)
    await move(hass, freezer, "2026-04-14T15:49:59+03:00")
    assert events == []
    await move(hass, freezer, "2026-04-14T15:50:01+03:00")
    assert [e.data["message"] for e in events] == ["Eprantie 2 klo 16:05"]

    hass.states.async_set(SENSOR, "unknown")  # kausi päättyi
    await hass.async_block_till_done(wait_background_tasks=True)
    await move(hass, freezer, "2026-04-15T15:50:01+03:00")
    assert len(events) == 1


async def test_day_before(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """The date is shown when the visit is not today."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    await move(hass, freezer, "2026-04-13T15:00:00+03:00")
    attrs = {"stop_name": "Eprantie 2", "device_class": "timestamp"}
    hass.states.async_set(SENSOR, "2026-04-14T13:05:00+00:00", attrs)
    events = await start(
        hass, "jatskiauto_tulossa.yaml", visit_sensor=SENSOR, before="-24:00:00"
    )
    await move(hass, freezer, "2026-04-13T16:05:01+03:00")
    assert [e.data["message"] for e in events] == ["Eprantie 2 14.4. klo 16:05"]


async def stop(hass: HomeAssistant) -> None:
    """Turn the automation off, so that its daily timer ends."""
    await hass.services.async_call("automation", "turn_off", {"entity_id": "all"}, blocking=True)


async def test_morning_of_the_visit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route, route_url: str
) -> None:
    """With the real calendar: only on visit days, also when a fetch has failed."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    await move(hass, freezer, "2026-04-13T07:00:00+03:00")
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="11710_Eprantie 2",
        data={"postal_code": "11710", "stop_name": "Eprantie 2"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    (calendar,) = hass.states.async_entity_ids("calendar")
    events = await start(hass, "jatskiauto_tanaan.yaml", visit_calendar=calendar)

    await move(hass, freezer, "2026-04-13T08:00:01+03:00")  # no visit today
    assert events == []
    await move(hass, freezer, "2026-04-14T07:59:59+03:00")
    assert events == []
    await move(hass, freezer, "2026-04-14T08:00:01+03:00")
    assert [e.data["message"] for e in events] == ["Eprantie 2 klo 16:05"]
    # The visits are on two days in a row. The calendar has moved on by itself.
    await move(hass, freezer, "2026-04-14T16:20:01+03:00")
    await move(hass, freezer, "2026-04-15T08:00:01+03:00")
    assert [e.data["message"] for e in events[1:]] == ["Eprantie 2 klo 17:30"]
    await move(hass, freezer, "2026-04-16T08:00:01+03:00")
    assert len(events) == 2

    # Stop on the day before: a timer missed in the jump goes off right after it.
    await move(hass, freezer, "2026-05-11T09:00:00+03:00")
    assert len(events) == 2
    await move(hass, freezer, "2026-05-12T07:00:00+03:00")
    assert len(events) == 2
    mock_route.clear_requests()
    mock_route.get(route_url, status=500)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    await move(hass, freezer, "2026-05-12T08:00:01+03:00")  # the last known route is used
    assert len(events) == 3
    await move(hass, freezer, "2026-06-08T09:00:00+03:00")
    await move(hass, freezer, "2026-06-09T07:00:00+03:00")
    hass.states.async_set(calendar, "unavailable")
    await move(hass, freezer, "2026-06-09T08:00:01+03:00")  # a visit day, but no data
    assert len(events) == 3
    await stop(hass)


@pytest.mark.parametrize(
    ("notify_time", "count"), [("16:04:00", 1), ("16:10:00", 0), ("18:00:00", 0)]
)
async def test_no_notice_after_the_truck_has_come(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, notify_time: str, count: int
) -> None:
    """A late time does not announce a visit that has started."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    await move(hass, freezer, "2026-04-14T12:00:00+03:00")
    attrs = {"start_time": "2026-04-14 16:05:00", "location": "Eprantie 2"}
    hass.states.async_set("calendar.test", "off", attrs)
    events = await start(
        hass, "jatskiauto_tanaan.yaml", visit_calendar="calendar.test", notify_time=notify_time
    )
    await move(hass, freezer, f"2026-04-14T{notify_time[:-2]}01+03:00")
    assert len(events) == count
    await stop(hass)
