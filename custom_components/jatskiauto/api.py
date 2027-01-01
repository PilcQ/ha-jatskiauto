"""Fetching Jätskiauto route PDFs."""

from __future__ import annotations

import asyncio
import logging

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN, ROUTE_URL
from .parser import Route, extract_pdf_text, parse_schedule_text

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)
MAX_PDF_BYTES = 10 * 1024 * 1024
PARSE_TIMEOUT = 60  # seconds
STUCK_PARSER: HassKey[asyncio.Future[list[Route]]] = HassKey(f"{DOMAIN}_stuck_parser")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 HomeAssistant-Jatskiauto"
    ),
    "Accept": "application/pdf,*/*;q=0.8",
}


class JatskiautoError(Exception):
    """Fetching the route failed."""


class JatskiautoConnectionError(JatskiautoError):
    """The route could not be downloaded."""


class JatskiautoInvalidResponse(JatskiautoError):
    """The server answered, but not with a readable route PDF."""


async def async_fetch_pdf(hass: HomeAssistant, postal_code: str) -> bytes:
    """Download the route PDF for a postal code."""
    session = async_get_clientsession(hass)
    url = ROUTE_URL.format(postal_code=postal_code)
    try:
        async with session.get(url, timeout=REQUEST_TIMEOUT, headers=HEADERS) as resp:
            if resp.status != 200:
                raise JatskiautoInvalidResponse(
                    f"The route address answered HTTP {resp.status} ({resp.content_type})"
                )
            content_type = resp.content_type
            body = bytearray()
            async for chunk in resp.content.iter_chunked(64 * 1024):
                body += chunk
                if len(body) > MAX_PDF_BYTES:
                    raise JatskiautoInvalidResponse("The route PDF is too large")
            data = bytes(body)
    except JatskiautoError:
        raise
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise JatskiautoConnectionError(
            f"Could not fetch the route: {type(err).__name__}"
        ) from None

    start = data.find(b"%PDF", 0, 1024)
    if start < 0:
        raise JatskiautoInvalidResponse(
            f"The route address did not return a PDF (content type {content_type}, "
            f"{len(data)} bytes)"
        )
    return data[start:]


def _read_routes(data: bytes) -> list[Route]:
    """Read the routes from PDF bytes (blocking, run in executor)."""
    text = extract_pdf_text(data)
    routes = parse_schedule_text(text)
    if not routes:
        _LOGGER.warning(
            "No routes found in the route PDF (%d characters of text)", len(text)
        )
    else:
        _LOGGER.debug("Parsed %d routes", len(routes))
    return routes


async def async_fetch_routes(hass: HomeAssistant, postal_code: str) -> list[Route]:
    """Download and parse the route PDF for a postal code."""
    # A thread cannot be stopped from outside. If a PDF got one stuck, do not
    # start more of them next to it.
    if (stuck := hass.data.get(STUCK_PARSER)) and not stuck.done():
        raise JatskiautoInvalidResponse("An earlier route PDF is still being read")

    data = await async_fetch_pdf(hass, postal_code)
    job = hass.async_add_executor_job(_read_routes, data)
    done, _ = await asyncio.wait({job}, timeout=PARSE_TIMEOUT)
    if not done:
        hass.data[STUCK_PARSER] = job
        # Nobody waits for the result any more; mark a late error as seen.
        job.add_done_callback(lambda late: late.cancelled() or late.exception())
        raise JatskiautoInvalidResponse("Reading the route PDF took too long")
    try:
        return job.result()
    except Exception as err:  # noqa: BLE001 - pypdf raises many error types
        raise JatskiautoInvalidResponse(
            f"Could not read the route PDF: {type(err).__name__}"
        ) from None
