"""Data update coordinator for Jätskiauto."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import JatskiautoError, async_fetch_routes
from .const import (
    CONF_POSTAL_CODE,
    CONF_SCAN_INTERVAL,
    CONF_STOP_NAME,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    NEXT_STOP_COUNT,
)
from .parser import Visit, get_next_stops, operates_in_month

_LOGGER = logging.getLogger(__name__)

type JatskiautoConfigEntry = ConfigEntry[JatskiautoCoordinator]


@dataclass(frozen=True)
class StopSchedule:
    """Computed schedule for one stop."""

    visits: list[Visit]
    operating_this_month: bool


class JatskiautoCoordinator(DataUpdateCoordinator[StopSchedule]):
    """Fetch the route PDF and compute the next visits for one stop."""

    config_entry: JatskiautoConfigEntry

    def __init__(self, hass: HomeAssistant, entry: JatskiautoConfigEntry) -> None:
        """Initialize."""
        hours = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_HOURS)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.data[CONF_POSTAL_CODE]}_{entry.data[CONF_STOP_NAME]}",
            update_interval=timedelta(hours=hours),
        )
        self.postal_code: str = entry.data[CONF_POSTAL_CODE]
        self.stop_name: str = entry.data[CONF_STOP_NAME]

    async def _async_update_data(self) -> StopSchedule:
        try:
            routes = await async_fetch_routes(self.hass, self.postal_code)
        except JatskiautoError as err:
            raise UpdateFailed(str(err)) from err

        now = dt_util.now()
        return StopSchedule(
            visits=get_next_stops(
                routes,
                self.stop_name,
                now,
                count=NEXT_STOP_COUNT,
                tz=dt_util.get_default_time_zone(),
            ),
            operating_this_month=operates_in_month(routes, self.stop_name, now.date()),
        )
