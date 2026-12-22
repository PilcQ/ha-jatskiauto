"""Calendar of the Jätskiauto visits at a stop."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import VISIT_DURATION
from .coordinator import JatskiautoConfigEntry, JatskiautoCoordinator
from .entity import JatskiautoEntity
from .parser import Visit

# The coordinator fetches the data for all entities.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JatskiautoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the calendar from a config entry."""
    async_add_entities([JatskiautoCalendar(entry.runtime_data)])


def _to_event(visit: Visit) -> CalendarEvent:
    """Convert a visit to a calendar event."""
    return CalendarEvent(
        start=visit.when,
        end=visit.when + VISIT_DURATION,
        summary="Jätskiauto",
        location=visit.stop,
    )


class JatskiautoCalendar(JatskiautoEntity, CalendarEntity):
    """All visits of the season. Home Assistant updates the state at start and end."""

    def __init__(self, coordinator: JatskiautoCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "schedule")

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current or next visit."""
        schedule = self.schedule
        visit = schedule.current_or_next(dt_util.now()) if schedule else None
        return _to_event(visit) if visit else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return the visits that overlap the range; both bounds are exclusive."""
        schedule = self.schedule
        return [
            _to_event(visit)
            for visit in (schedule.all_visits if schedule else [])
            if visit.when < end_date and visit.when + VISIT_DURATION > start_date
        ]
