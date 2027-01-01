"""Tests for the calendar, the binary sensors and the clock of the sensors.

The stop "Eprantie 2" is visited on 17.3., 14.4., 12.5. and 9.6. at 16:05, and
on 18.3. and 15.4. at 17:30, in Finnish time.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.jatskiauto.const import DOMAIN

UNIQUE_ID = "11710_Eprantie 2"
OFF_SEASON = "2026-12-17T11:00:00+02:00"


@pytest.fixture(autouse=True)
async def helsinki_time(hass: HomeAssistant) -> None:
    """The timetable is in Finnish time."""
    await hass.config.async_set_time_zone("Europe/Helsinki")


async def setup_at(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, when: str
) -> MockConfigEntry:
    """Set up the stop at a given moment."""
    freezer.move_to(when)
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=UNIQUE_ID,
        data={"postal_code": "11710", "stop_name": "Eprantie 2"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    return entry


async def move(hass: HomeAssistant, freezer: FrozenDateTimeFactory, when: str) -> None:
    """Move the clock and run the timers."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def entity_id(hass: HomeAssistant, platform: str, key: str) -> str:
    """Entity ID by the key at the end of the unique ID."""
    found = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{UNIQUE_ID}_{key}")
    assert found
    return found


def state(hass: HomeAssistant, platform: str, key: str) -> str:
    """State of an entity."""
    return hass.states.get(entity_id(hass, platform, key)).state


def calendar(hass: HomeAssistant) -> CalendarEntity:
    """The calendar entity."""
    return hass.data["calendar"].get_entity(entity_id(hass, "calendar", "schedule"))


async def get_events(hass: HomeAssistant, start: str, end: str) -> list[CalendarEvent]:
    """Events of the calendar in a range."""
    return await calendar(hass).async_get_events(
        hass, datetime.fromisoformat(start), datetime.fromisoformat(end)
    )


async def test_entities_share_the_device(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """All platforms load, on one device, and unload."""
    entry = await setup_at(hass, freezer, "2026-04-10T12:00:00+03:00")
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert {(entity.domain, entity.unique_id) for entity in entities} == {
        ("sensor", f"{UNIQUE_ID}_next_visit"),
        ("sensor", f"{UNIQUE_ID}_status"),
        ("calendar", f"{UNIQUE_ID}_schedule"),
        ("binary_sensor", f"{UNIQUE_ID}_coming_today"),
        ("binary_sensor", f"{UNIQUE_ID}_arriving_soon"),
    }
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.identifiers == {(DOMAIN, UNIQUE_ID)}
    assert {entity.device_id for entity in entities} == {device.id}

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    assert {hass.states.get(entity.entity_id).state for entity in entities} == {"unavailable"}


@pytest.mark.parametrize(
    ("language", "names"),
    [
        ("fi", {"Aikataulu", "Tulossa tänään", "Saapuu pian"}),
        ("en", {"Schedule", "Coming today", "Arriving soon"}),
    ],
)
async def test_names(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route, language, names
) -> None:
    """The names are translated."""
    hass.config.language = language
    entry = await setup_at(hass, freezer, "2026-04-10T12:00:00+03:00")
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert names <= {entity.original_name for entity in entities}


async def test_calendar_event_follows_the_clock(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """Upcoming, current and next visit, without a new fetch."""
    await setup_at(hass, freezer, "2026-04-14T15:00:00+03:00")
    event = calendar(hass).event
    assert event == CalendarEvent(
        start=datetime(2026, 4, 14, 16, 5, tzinfo=dt_util.get_default_time_zone()),
        end=datetime(2026, 4, 14, 16, 20, tzinfo=dt_util.get_default_time_zone()),
        summary="Jätskiauto",
        location="Eprantie 2",
    )
    assert event.start.utcoffset() == timedelta(hours=3)
    assert state(hass, "calendar", "schedule") == "off"

    await move(hass, freezer, "2026-04-14T16:05:00+03:00")
    assert state(hass, "calendar", "schedule") == "on"
    await move(hass, freezer, "2026-04-14T16:20:00+03:00")
    assert state(hass, "calendar", "schedule") == "off"
    assert calendar(hass).event.start.isoformat() == "2026-04-15T17:30:00+03:00"
    assert mock_route.call_count == 1


async def test_refresh_during_a_visit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """A visit that has started stays current when the route is fetched again."""
    entry = await setup_at(hass, freezer, "2026-04-14T16:10:00+03:00")
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert state(hass, "calendar", "schedule") == "on"
    assert state(hass, "binary_sensor", "coming_today") == "on"
    assert state(hass, "binary_sensor", "arriving_soon") == "on"


async def test_calendar_shows_a_visit_after_the_break(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """In February the first visit of the season is known already."""
    await setup_at(hass, freezer, "2026-02-10T12:00:00+02:00")
    assert calendar(hass).event.start.isoformat() == "2026-03-17T16:05:00+02:00"
    assert state(hass, "binary_sensor", "coming_today") == "off"
    assert state(hass, "binary_sensor", "arriving_soon") == "off"


async def test_winter_break(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """The season is over: no event, both binary sensors off."""
    await setup_at(hass, freezer, OFF_SEASON)
    assert calendar(hass).event is None
    assert state(hass, "calendar", "schedule") == "off"
    assert state(hass, "binary_sensor", "coming_today") == "off"
    assert state(hass, "binary_sensor", "arriving_soon") == "off"
    assert await get_events(hass, "2026-12-01T00:00:00+02:00", "2027-02-01T00:00:00+02:00") == []


@pytest.mark.parametrize(
    ("start", "end", "days"),
    [
        # More than the two visits the sensor keeps, and past ones too
        (
            "2026-01-01T00:00:00+02:00",
            "2026-12-31T00:00:00+02:00",
            ["17.03", "18.03", "14.04", "15.04", "12.05", "09.06"],
        ),
        ("2026-04-14T00:00:00+03:00", "2026-04-15T00:00:00+03:00", ["14.04"]),
        # Partly inside the range
        ("2026-04-14T16:19:00+03:00", "2026-04-14T18:00:00+03:00", ["14.04"]),
        ("2026-04-14T15:00:00+03:00", "2026-04-14T16:06:00+03:00", ["14.04"]),
        # Both bounds are exclusive
        ("2026-04-14T16:20:00+03:00", "2026-04-14T18:00:00+03:00", []),
        ("2026-04-14T15:00:00+03:00", "2026-04-14T16:05:00+03:00", []),
        # The range is in another time zone: 16:05 in Finland is 13:05 UTC
        ("2026-04-14T13:00:00+00:00", "2026-04-14T13:10:00+00:00", ["14.04"]),
        ("2026-04-14T16:00:00+00:00", "2026-04-14T16:30:00+00:00", []),
    ],
)
async def test_calendar_range(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route, start, end, days
) -> None:
    """Only visits that overlap the range are returned."""
    await setup_at(hass, freezer, "2026-04-10T12:00:00+03:00")
    events = await get_events(hass, start, end)
    assert [f"{event.start:%d.%m}" for event in events] == days
    assert all(event.start.tzinfo and event.end.tzinfo for event in events)


async def test_calendar_daylight_saving(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """The clock time stays the same in winter and summer time."""
    await setup_at(hass, freezer, "2026-03-01T12:00:00+02:00")
    events = await get_events(hass, "2026-03-17T00:00:00+02:00", "2026-04-15T00:00:00+03:00")
    assert [event.start.isoformat() for event in events] == [
        "2026-03-17T16:05:00+02:00",
        "2026-03-18T17:30:00+02:00",
        "2026-04-14T16:05:00+03:00",
    ]


BOUNDARIES = [
    ("2026-04-13T23:59:59+03:00", "off", "off"),
    ("2026-04-14T00:00:00+03:00", "on", "off"),
    ("2026-04-14T15:34:00+03:00", "on", "off"),  # 31 min before
    ("2026-04-14T15:35:00+03:00", "on", "on"),  # 30 min before
    ("2026-04-14T16:00:00+03:00", "on", "on"),  # 5 min before
    ("2026-04-14T16:05:00+03:00", "on", "on"),
    ("2026-04-14T16:19:59+03:00", "on", "on"),
    ("2026-04-14T16:20:00+03:00", "off", "off"),
    ("2026-04-14T16:21:00+03:00", "off", "off"),  # 16 min after
    ("2026-04-15T00:00:00+03:00", "on", "off"),  # the next visit is on 15.4.
]


@pytest.mark.parametrize(("when", "today", "soon"), BOUNDARIES)
async def test_binary_sensors_at_start(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route, when, today, soon
) -> None:
    """The states are right when Home Assistant starts at that moment."""
    await setup_at(hass, freezer, when)
    assert state(hass, "binary_sensor", "coming_today") == today
    assert state(hass, "binary_sensor", "arriving_soon") == soon


async def test_binary_sensors_change_between_fetches(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """The timers change the states although the route is fetched only once."""
    entry = await setup_at(hass, freezer, "2026-04-13T12:00:00+03:00")
    entry.runtime_data.update_interval = None
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    calls = mock_route.call_count
    for when, today, soon in BOUNDARIES:
        await move(hass, freezer, when)
        assert state(hass, "binary_sensor", "coming_today") == today, when
        assert state(hass, "binary_sensor", "arriving_soon") == soon, when
    assert mock_route.call_count == calls


async def test_last_route_stays_when_the_fetch_fails(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route, route_url
) -> None:
    """The entities go on with the last known route and keep following the clock."""
    entry = await setup_at(hass, freezer, "2026-04-14T15:00:00+03:00")
    mock_route.clear_requests()
    mock_route.get(route_url, status=500)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert not entry.runtime_data.last_update_success
    assert state(hass, "calendar", "schedule") == "off"
    assert state(hass, "binary_sensor", "coming_today") == "on"
    assert state(hass, "binary_sensor", "arriving_soon") == "off"
    assert state(hass, "sensor", "status") == "14.04. klo 16:05"
    await move(hass, freezer, "2026-04-14T15:35:00+03:00")
    assert state(hass, "binary_sensor", "arriving_soon") == "on"
    await move(hass, freezer, "2026-04-14T16:20:00+03:00")
    assert state(hass, "sensor", "status") == "15.04. klo 17:30"


async def test_sensors_follow_the_month_without_a_fetch(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """A break month begins and ends at midnight, also when nothing is fetched."""
    entry = await setup_at(hass, freezer, "2026-02-10T12:00:00+02:00")
    entry.runtime_data.update_interval = None
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    for when, text in (
        ("2026-02-28T23:59:59+02:00", "Ei liikennöi tässä kuussa"),
        ("2026-03-01T00:00:00+02:00", "17.03. klo 16:05"),
        ("2026-06-30T23:59:59+03:00", "Ei tulevia aikoja"),
        ("2026-07-01T00:00:00+03:00", "Ei liikennöi tässä kuussa"),
    ):
        await move(hass, freezer, when)
        assert state(hass, "sensor", "status") == text, when


async def test_sensors_move_on_between_fetches(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """A visit that has ended gives way to the next one without a new fetch."""
    entry = await setup_at(hass, freezer, "2026-04-14T15:00:00+03:00")
    entry.runtime_data.update_interval = None
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    calls = mock_route.call_count
    next_visit = entity_id(hass, "sensor", "next_visit")
    for when, start, text, following in (
        ("2026-04-14T16:04:00+03:00", "2026-04-14T13:05", "14.04. klo 16:05", "2026-04-15"),
        ("2026-04-14T16:19:59+03:00", "2026-04-14T13:05", "14.04. klo 16:05", "2026-04-15"),
        ("2026-04-14T16:20:00+03:00", "2026-04-15T14:30", "15.04. klo 17:30", "2026-05-12"),
        ("2026-04-15T17:45:00+03:00", "2026-05-12T13:05", "12.05. klo 16:05", "2026-06-09"),
    ):
        await move(hass, freezer, when)
        visit = hass.states.get(next_visit)
        assert visit.state == f"{start}:00+00:00", when
        assert visit.attributes["summary"] == text
        assert visit.attributes["next_2_datetime"].startswith(following)
        assert state(hass, "sensor", "status") == text
    assert mock_route.call_count == calls


async def test_sensors_after_the_last_visit(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, mock_route
) -> None:
    """The last visit of the season leaves no old time behind."""
    entry = await setup_at(hass, freezer, "2026-06-09T16:00:00+03:00")
    entry.runtime_data.update_interval = None
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)
    await move(hass, freezer, "2026-06-09T16:20:00+03:00")
    visit = hass.states.get(entity_id(hass, "sensor", "next_visit"))
    assert visit.state == "unknown"
    assert "next_1_datetime" not in visit.attributes
    assert state(hass, "sensor", "status") == "Ei tulevia aikoja"
