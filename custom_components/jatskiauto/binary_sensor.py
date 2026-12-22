"""Binary sensors that tell when Jätskiauto is about to visit."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.binary_sensor import (
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.util import dt as dt_util

from .const import ARRIVING_SOON_WINDOW, VISIT_DURATION
from .coordinator import JatskiautoConfigEntry, JatskiautoCoordinator
from .entity import JatskiautoEntity
from .parser import Visit

# The coordinator fetches the data for all entities.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class JatskiautoBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describes a binary sensor that is on from a given moment until the visit ends."""

    on_from: Callable[[Visit], datetime]


BINARY_SENSORS: tuple[JatskiautoBinarySensorEntityDescription, ...] = (
    JatskiautoBinarySensorEntityDescription(
        key="coming_today",
        icon="mdi:calendar-today",
        on_from=lambda visit: dt_util.start_of_local_day(visit.when),
    ),
    JatskiautoBinarySensorEntityDescription(
        key="arriving_soon",
        icon="mdi:ice-cream",
        on_from=lambda visit: visit.when - ARRIVING_SOON_WINDOW,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JatskiautoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities(
        JatskiautoBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )


class JatskiautoBinarySensor(JatskiautoEntity, BinarySensorEntity):
    """On before and during a visit.

    The route is fetched only every few hours, so the entity sets a timer for
    the moment its state changes next.
    """

    entity_description: JatskiautoBinarySensorEntityDescription

    def __init__(
        self,
        coordinator: JatskiautoCoordinator,
        description: JatskiautoBinarySensorEntityDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._cancel_timer: CALLBACK_TYPE | None = None

    async def async_added_to_hass(self) -> None:
        """Compute the first state and start the timer."""
        await super().async_added_to_hass()
        self.async_on_remove(self._stop_timer)
        self._update()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Follow the new schedule."""
        self._update()
        super()._handle_coordinator_update()

    @callback
    def _handle_timer(self, _now: datetime) -> None:
        """Write the state that starts now."""
        self._cancel_timer = None
        self._update()
        self.async_write_ha_state()

    @callback
    def _stop_timer(self) -> None:
        """Cancel the timer."""
        if self._cancel_timer:
            self._cancel_timer()
            self._cancel_timer = None

    @callback
    def _update(self) -> None:
        """Compute the state and set the timer for its next change."""
        self._stop_timer()
        now = dt_util.now()
        schedule = self.schedule
        visit = schedule.current_or_next(now) if schedule else None
        if visit is None:
            self._attr_is_on = False
            return
        on_from = self.entity_description.on_from(visit)
        self._attr_is_on = now >= on_from
        self._cancel_timer = async_track_point_in_time(
            self.hass,
            self._handle_timer,
            visit.when + VISIT_DURATION if self._attr_is_on else on_from,
        )
