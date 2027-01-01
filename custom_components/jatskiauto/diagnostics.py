"""Diagnostics for Jätskiauto."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .coordinator import JatskiautoConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: JatskiautoConfigEntry
) -> dict[str, Any]:
    """Return diagnostics without the postal code, stop or route.

    Those tell roughly where the user lives. The text of an error is left out
    too, because it contains the route address and so the postal code.
    """
    coordinator = entry.runtime_data
    schedule = coordinator.data
    error = coordinator.last_exception
    now = dt_util.now()
    return {
        "options": dict(entry.options),
        "last_update_success": coordinator.last_update_success,
        "last_error_type": type(error).__name__ if error else None,
        "update_interval": str(coordinator.update_interval),
        "route_fetched_at": schedule.fetched_at.isoformat() if schedule else None,
        "operating_this_month": schedule.operating_this_month(now) if schedule else None,
        "next_visits": [
            visit.when.isoformat() for visit in (schedule.upcoming(now) if schedule else [])
        ],
    }
