"""Data update coordinator for Jätskiauto."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import JatskiautoError, JatskiautoInvalidResponse, async_fetch_routes
from .const import (
    CONF_POSTAL_CODE,
    CONF_SCAN_INTERVAL,
    CONF_STOP_NAME,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    FIRST_RETRY,
    NEXT_STOP_COUNT,
    STORAGE_VERSION,
    VISIT_DURATION,
)
from .parser import Route, Visit, get_visits, routes_from_storage, routes_to_storage

_LOGGER = logging.getLogger(__name__)

type JatskiautoConfigEntry = ConfigEntry[JatskiautoCoordinator]


def route_store(hass: HomeAssistant, entry: ConfigEntry) -> Store[dict[str, Any]]:
    """The file that keeps the last fetched route of an entry."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")


@dataclass(frozen=True)
class StopSchedule:
    """Computed schedule for one stop."""

    all_visits: list[Visit]
    fetched_at: datetime

    def operating_this_month(self, now: datetime) -> bool:
        """Return True if the stop has a visit, past or coming, in this month."""
        local = dt_util.as_local(now)
        return any(
            (visit.when.year, visit.when.month) == (local.year, local.month)
            for visit in self.all_visits
        )

    def current_or_next(self, now: datetime) -> Visit | None:
        """Return the visit going on at ``now``, or the next one."""
        return next(iter(self.upcoming(now)), None)

    def upcoming(self, now: datetime) -> list[Visit]:
        """Return the visit going on at ``now`` and the next ones, soonest first.

        The route can be days old, so this follows the clock.
        """
        return [
            visit for visit in self.all_visits if now < visit.when + VISIT_DURATION
        ][:NEXT_STOP_COUNT]


class JatskiautoCoordinator(DataUpdateCoordinator[StopSchedule | None]):
    """Fetch the route PDF and compute the next visits for one stop.

    The last route stays in use when a fetch fails, and it is saved on disk for
    the next start. ``data`` is None only until the very first fetch succeeds.
    """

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

        self._store = route_store(hass, entry)
        self._failures = 0

    async def async_load_stored(self) -> None:
        """Start from the last route that was fetched, if there is one."""
        try:
            stored = await self._store.async_load()
            if not stored or stored["postal_code"] != self.postal_code:
                return
            self.data = await self.hass.async_add_executor_job(
                self._restore_schedule, stored
            )
        except Exception as err:  # noqa: BLE001 - a broken file must not stop the setup
            _LOGGER.warning("Could not use the saved route: %s", type(err).__name__)

    def _restore_schedule(self, stored: dict[str, Any]) -> StopSchedule:
        """Compute the schedule from a saved route (run in executor)."""
        return self._build_schedule(
            routes_from_storage(stored["routes"]),
            datetime.fromisoformat(stored["fetched_at"]),
        )

    def _build_schedule(self, routes: list[Route], fetched_at: datetime) -> StopSchedule:
        """Compute the visits at the stop (run in executor)."""
        tz = dt_util.get_default_time_zone()
        today = fetched_at.astimezone(tz).date()
        return StopSchedule(
            all_visits=get_visits(routes, self.stop_name, today, tz),
            fetched_at=fetched_at,
        )

    async def _async_update_data(self) -> StopSchedule:
        try:
            routes = await async_fetch_routes(self.hass, self.postal_code)
            if not routes and self.data and self.data.all_visits:
                raise JatskiautoInvalidResponse("The route PDF had no routes")
        except JatskiautoError as err:
            wait = min(FIRST_RETRY * 2 ** min(self._failures, 10), self.update_interval)
            self._failures += 1
            raise UpdateFailed(str(err), retry_after=wait.total_seconds()) from err

        self._failures = 0
        fetched_at = dt_util.utcnow()
        schedule = await self.hass.async_add_executor_job(
            self._build_schedule, routes, fetched_at
        )
        await self._store.async_save(
            {
                "postal_code": self.postal_code,
                "fetched_at": fetched_at.isoformat(),
                "routes": routes_to_storage(routes),
            }
        )
        return schedule
