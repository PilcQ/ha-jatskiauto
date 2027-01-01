"""The Jätskiauto integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .const import CARD_FILENAME, CARD_URL, DOMAIN, IMAGES_URL
from .coordinator import JatskiautoConfigEntry, JatskiautoCoordinator, route_store

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.CALENDAR, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and its pictures, and load the card in the frontend."""
    frontend = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(CARD_URL, str(frontend / CARD_FILENAME), cache_headers=True),
            StaticPathConfig(IMAGES_URL, str(frontend / "images"), cache_headers=True),
        ]
    )
    # The version in the URL makes browsers fetch the new card after an update.
    integration = await async_get_integration(hass, DOMAIN)
    add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: JatskiautoConfigEntry) -> bool:
    """Set up Jätskiauto from a config entry."""
    coordinator = JatskiautoCoordinator(hass, entry)
    await coordinator.async_load_stored()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # The fetch can take long or fail, so nothing waits for it.
    entry.async_create_background_task(
        hass, coordinator.async_refresh(), f"{DOMAIN} first refresh"
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: JatskiautoConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: JatskiautoConfigEntry) -> None:
    """Delete the saved route of a removed entry."""
    await route_store(hass, entry).async_remove()
