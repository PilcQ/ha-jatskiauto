"""Common base entity for Jätskiauto."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import JatskiautoCoordinator, StopSchedule


class JatskiautoEntity(CoordinatorEntity[JatskiautoCoordinator]):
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
    def available(self) -> bool:
        """The last known schedule is shown even when a fetch fails."""
        return self.coordinator.data is not None

    @property
    def schedule(self) -> StopSchedule | None:
        """The latest computed schedule."""
        return self.coordinator.data
