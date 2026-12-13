"""Sensor for the next Jätskiauto visit."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import JatskiautoConfigEntry, JatskiautoCoordinator
from .parser import format_visit


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JatskiautoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensor from a config entry."""
    async_add_entities([JatskiautoNextVisitSensor(entry.runtime_data)])


class JatskiautoNextVisitSensor(CoordinatorEntity[JatskiautoCoordinator], SensorEntity):
    """Timestamp of the next visit at one stop."""

    _attr_has_entity_name = True
    _attr_translation_key = "next_visit"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_attribution = "Data: jatskiauto.com (unofficial integration)"

    def __init__(self, coordinator: JatskiautoCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id}_next_visit"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name=f"Jätskiauto {coordinator.stop_name}",
            manufacturer="Jätskiauto (unofficial)",
            model=f"Postinumero {coordinator.postal_code}",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.jatskiauto.com/",
        )

    @property
    def native_value(self) -> datetime | None:
        """Return the next visit time."""
        visits = self.coordinator.data or []
        return visits[0].when if visits else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return summary and the next visits."""
        visits = self.coordinator.data or []
        attrs: dict[str, Any] = {
            "summary": format_visit(visits[0] if visits else None),
            "postal_code": self.coordinator.postal_code,
        }
        for index, visit in enumerate(visits, start=1):
            prefix = f"next_{index}"
            attrs[f"{prefix}_datetime"] = visit.when.isoformat()
            attrs[f"{prefix}_date"] = visit.when.strftime("%d.%m.%Y")
            attrs[f"{prefix}_time"] = visit.when.strftime("%H:%M")
            attrs[f"{prefix}_stop"] = visit.stop
            attrs[f"{prefix}_route"] = visit.route
        return attrs
