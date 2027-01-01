"""Sensors for the next Jätskiauto visit."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.util import dt as dt_util

from .const import VISIT_DURATION
from .coordinator import JatskiautoConfigEntry, JatskiautoCoordinator
from .entity import JatskiautoEntity
from .parser import Visit, format_visit

# The coordinator fetches the data for all entities.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JatskiautoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        [JatskiautoNextVisitSensor(coordinator), JatskiautoStatusSensor(coordinator)]
    )


class JatskiautoSensor(JatskiautoEntity, SensorEntity):
    """Common base for the sensors.

    The route is fetched only every few hours, so the entity sets a timer for
    the end of the current or next visit and then moves on to the one after it.
    The month also matters, so the timer never goes past the end of the month.
    """

    def __init__(self, coordinator: JatskiautoCoordinator, key: str) -> None:
        """Initialize."""
        super().__init__(coordinator, key)
        self._cancel_timer: CALLBACK_TYPE | None = None

    async def async_added_to_hass(self) -> None:
        """Start the timer."""
        await super().async_added_to_hass()
        self.async_on_remove(self._stop_timer)
        self._start_timer()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Follow the new schedule."""
        self._start_timer()
        super()._handle_coordinator_update()

    @callback
    def _handle_timer(self, _now: datetime) -> None:
        """Drop the visit that ended now, or follow the new month."""
        self._cancel_timer = None
        self._start_timer()
        self.async_write_ha_state()

    @callback
    def _stop_timer(self) -> None:
        """Cancel the timer."""
        if self._cancel_timer:
            self._cancel_timer()
            self._cancel_timer = None

    @callback
    def _start_timer(self) -> None:
        """Set the timer for the next moment the state can change."""
        self._stop_timer()
        if self.schedule is None:
            return
        month = dt_util.start_of_local_day().replace(day=1)
        moment = (month + timedelta(days=32)).replace(day=1)
        if visits := self.visits:
            moment = min(moment, visits[0].when + VISIT_DURATION)
        self._cancel_timer = async_track_point_in_time(
            self.hass, self._handle_timer, moment
        )

    @property
    def visits(self) -> list[Visit]:
        """The visit going on now and the next ones."""
        schedule = self.schedule
        return schedule.upcoming(dt_util.now()) if schedule else []

    @property
    def summary(self) -> str:
        """Text such as ``14.04. klo 15:50`` or ``Ei liikennöi tässä kuussa``."""
        schedule = self.schedule
        if schedule is None:
            return format_visit(None)
        return format_visit(
            next(iter(self.visits), None),
            schedule.operating_this_month(dt_util.now()),
        )


class JatskiautoNextVisitSensor(JatskiautoSensor):
    """Timestamp of the next visit; empty when the truck does not run this month."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: JatskiautoCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "next_visit")

    @property
    def native_value(self) -> datetime | None:
        """Return the time of the current or next visit."""
        schedule = self.schedule
        if schedule is None or not schedule.operating_this_month(dt_util.now()):
            return None
        return next((visit.when for visit in self.visits), None)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return summary and the next visits."""
        schedule = self.schedule
        attrs: dict[str, Any] = {
            "summary": self.summary,
            "operating_this_month": bool(
                schedule and schedule.operating_this_month(dt_util.now())
            ),
            "postal_code": self.coordinator.postal_code,
            "stop_name": self.coordinator.stop_name,
        }
        for index, visit in enumerate(self.visits, start=1):
            prefix = f"next_{index}"
            attrs[f"{prefix}_datetime"] = visit.when.isoformat()
            attrs[f"{prefix}_date"] = visit.when.strftime("%d.%m.%Y")
            attrs[f"{prefix}_time"] = visit.when.strftime("%H:%M")
            attrs[f"{prefix}_stop"] = visit.stop
            attrs[f"{prefix}_route"] = visit.route
        return attrs


class JatskiautoStatusSensor(JatskiautoSensor):
    """Readable status text for dashboards."""

    _attr_icon = "mdi:ice-cream"

    def __init__(self, coordinator: JatskiautoCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "status")

    @property
    def native_value(self) -> str:
        """Return the status text."""
        return self.summary
