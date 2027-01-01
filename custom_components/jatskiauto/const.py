"""Constants for the Jätskiauto integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "jatskiauto"

CONF_POSTAL_CODE = "postal_code"
CONF_STOP_NAME = "stop_name"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL_HOURS = 12
MIN_SCAN_INTERVAL_HOURS = 1
MAX_SCAN_INTERVAL_HOURS = 48
# After a failed fetch the next try comes sooner than the normal interval.
# The wait doubles on every failure, up to the normal interval.
FIRST_RETRY = timedelta(minutes=15)

STORAGE_VERSION = 1

ROUTE_URL = "https://www.jatskiauto.com/reitti/{postal_code}"

NEXT_STOP_COUNT = 2

# The timetable has only start times, so a visit is assumed to last this long.
# The card has the same time in AT_STOP_MINUTES.
VISIT_DURATION = timedelta(minutes=15)
ARRIVING_SOON_WINDOW = timedelta(minutes=30)

CARD_FILENAME = "jatskiauto-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILENAME}"
IMAGES_URL = f"/{DOMAIN}/images"
