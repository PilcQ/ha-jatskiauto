"""Sensors for the next Jätskiauto visit."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import JatskiautoConfigEntry, JatskiautoCoordinator
from .entity import JatskiautoEntity
from .parser import format_visit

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
    """Common base for the sensors."""

    @property
    def summary(self) -> str:
        """Text such as ``14.04. klo 15:50`` or ``Ei liikennöi tässä kuussa``."""
        schedule = self.schedule
        if schedule is None:
            return format_visit(None)
        return format_visit(
            schedule.visits[0] if schedule.visits else None,
            schedule.operating_this_month,
        )


class JatskiautoNextVisitSensor(JatskiautoSensor):
    """Timestamp of the next visit; empty when the truck does not run this month."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: JatskiautoCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "next_visit")

    @property
    def native_value(self) -> datetime | None:
        """Return the next visit time."""
        schedule = self.schedule
        if schedule is None or not schedule.operating_this_month or not schedule.visits:
            return None
        return schedule.visits[0].when

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return summary and the next visits."""
        schedule = self.schedule
        attrs: dict[str, Any] = {
            "summary": self.summary,
            "operating_this_month": bool(schedule and schedule.operating_this_month),
            "postal_code": self.coordinator.postal_code,
            "stop_name": self.coordinator.stop_name,
        }
        for index, visit in enumerate(schedule.visits if schedule else [], start=1):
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
