"""Sensors for the next Jätskiauto visit."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import JatskiautoConfigEntry, JatskiautoCoordinator, StopSchedule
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


class JatskiautoEntity(CoordinatorEntity[JatskiautoCoordinator], SensorEntity):
    """Common base: one device per stop."""

    _attr_has_entity_name = True
    _attr_attribution = "Data: jatskiauto.com (unofficial integration)"

    def __init__(self, coordinator: JatskiautoCoordinator, key: str) -> None:
        """Initialize."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name=f"Jätskiauto {coordinator.stop_name}",
            manufacturer="Jätskiauto (unofficial)",
            model=f"Postinumero {coordinator.postal_code}",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.jatskiauto.com/",
        )

    @property
    def schedule(self) -> StopSchedule | None:
        """The latest computed schedule."""
        return self.coordinator.data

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


class JatskiautoNextVisitSensor(JatskiautoEntity):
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


class JatskiautoStatusSensor(JatskiautoEntity):
    """Readable status text for dashboards."""

    _attr_icon = "mdi:ice-cream"

    def __init__(self, coordinator: JatskiautoCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "status")

    @property
    def native_value(self) -> str:
        """Return the status text."""
        return self.summary
