"""Constants for the Jätskiauto integration."""

from __future__ import annotations

DOMAIN = "jatskiauto"

CONF_POSTAL_CODE = "postal_code"
CONF_STOP_NAME = "stop_name"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_SCAN_INTERVAL_HOURS = 12
MIN_SCAN_INTERVAL_HOURS = 1
MAX_SCAN_INTERVAL_HOURS = 48

ROUTE_URL = "https://www.jatskiauto.com/reitti/{postal_code}"

NEXT_STOP_COUNT = 2

CARD_FILENAME = "jatskiauto-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILENAME}"
IMAGES_URL = f"/{DOMAIN}/images"
