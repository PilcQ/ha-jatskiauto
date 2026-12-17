"""Config flow for Jätskiauto."""

from __future__ import annotations

import logging
import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .api import JatskiautoConnectionError, JatskiautoError, async_fetch_routes
from .const import (
    CONF_POSTAL_CODE,
    CONF_SCAN_INTERVAL,
    CONF_STOP_NAME,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    MAX_SCAN_INTERVAL_HOURS,
    MIN_SCAN_INTERVAL_HOURS,
)
from .coordinator import JatskiautoConfigEntry
from .parser import list_stops

_LOGGER = logging.getLogger(__name__)

POSTAL_CODE_RE = re.compile(r"^\d{5}$")


class JatskiautoConfigFlow(ConfigFlow, domain=DOMAIN):
    """Two-step setup: postal code, then stop."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._postal_code: str = ""
        self._stops: list[str] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Step 1: ask for the postal code and fetch its route."""
        return await self._async_step_postal_code("user", user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the postal code and stop of an existing entry."""
        return await self._async_step_postal_code("reconfigure", user_input)

    async def _async_step_postal_code(
        self, step_id: str, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """Ask for the postal code, fetch its route and continue to the stop."""
        errors: dict[str, str] = {}
        if user_input is not None:
            postal_code = user_input[CONF_POSTAL_CODE].strip()
            if not POSTAL_CODE_RE.match(postal_code):
                errors[CONF_POSTAL_CODE] = "invalid_postal_code"
            else:
                try:
                    routes = await async_fetch_routes(self.hass, postal_code)
                except JatskiautoConnectionError as err:
                    _LOGGER.warning("Jätskiauto setup: %s", err)
                    errors["base"] = "cannot_connect"
                except JatskiautoError as err:
                    _LOGGER.warning("Jätskiauto setup: %s", err)
                    errors["base"] = "invalid_response"
                else:
                    stops = list_stops(routes, postal_code)
                    if not stops:
                        errors["base"] = "no_stops"
                    else:
                        self._postal_code = postal_code
                        self._stops = stops
                        return await self.async_step_stop()

        default: Any = vol.UNDEFINED
        if user_input is not None:
            default = user_input[CONF_POSTAL_CODE]
        elif self.source == SOURCE_RECONFIGURE:
            default = self._get_reconfigure_entry().data[CONF_POSTAL_CODE]
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema(
                {vol.Required(CONF_POSTAL_CODE, default=default): TextSelector()}
            ),
            errors=errors,
        )

    async def async_step_stop(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Step 2: choose the stop from the route."""
        if user_input is not None:
            stop = user_input[CONF_STOP_NAME]
            if self.source == SOURCE_RECONFIGURE:
                return await self._async_finish_reconfigure(stop)
            await self.async_set_unique_id(f"{self._postal_code}_{stop}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"{stop} ({self._postal_code})",
                data={CONF_POSTAL_CODE: self._postal_code, CONF_STOP_NAME: stop},
            )

        default: Any = vol.UNDEFINED
        if self.source == SOURCE_RECONFIGURE:
            current = self._get_reconfigure_entry().data[CONF_STOP_NAME]
            if current in self._stops:
                default = current
        return self.async_show_form(
            step_id="stop",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_STOP_NAME, default=default): SelectSelector(
                        SelectSelectorConfig(
                            options=self._stops,
                            mode=SelectSelectorMode.DROPDOWN,
                            sort=True,
                        )
                    )
                }
            ),
            description_placeholders={"postal_code": self._postal_code},
        )

    async def _async_finish_reconfigure(self, stop: str) -> ConfigFlowResult:
        """Point the existing entry at another stop.

        The stop is part of the unique IDs, so the device and the entities are
        moved to the new IDs. They keep their entity IDs, and automations and
        dashboards go on working.
        """
        entry = self._get_reconfigure_entry()
        old_id = entry.unique_id
        new_id = f"{self._postal_code}_{stop}"
        if new_id != old_id:
            await self.async_set_unique_id(new_id)
            self._abort_if_unique_id_configured()

            entities = er.async_get(self.hass)
            for entity in er.async_entries_for_config_entry(entities, entry.entry_id):
                key = entity.unique_id.removeprefix(f"{old_id}_")
                entities.async_update_entity(
                    entity.entity_id, new_unique_id=f"{new_id}_{key}"
                )
            devices = dr.async_get(self.hass)
            for device in dr.async_entries_for_config_entry(devices, entry.entry_id):
                devices.async_update_device(
                    device.id, new_identifiers={(DOMAIN, new_id)}
                )

        return self.async_update_reload_and_abort(
            entry,
            unique_id=new_id,
            title=f"{stop} ({self._postal_code})",
            data_updates={
                CONF_POSTAL_CODE: self._postal_code,
                CONF_STOP_NAME: stop,
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: JatskiautoConfigEntry) -> JatskiautoOptionsFlow:
        """Return the options flow."""
        return JatskiautoOptionsFlow()


class JatskiautoOptionsFlow(OptionsFlowWithReload):
    """Options: update interval."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])}
            )

        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SCAN_INTERVAL, default=current): NumberSelector(
                        NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL_HOURS,
                            max=MAX_SCAN_INTERVAL_HOURS,
                            step=1,
                            unit_of_measurement="h",
                            mode=NumberSelectorMode.BOX,
                        )
                    )
                }
            ),
        )
