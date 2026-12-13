"""Fetching Jätskiauto route PDFs."""

from __future__ import annotations

import asyncio
import logging

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import ROUTE_URL
from .parser import Route, extract_pdf_text, parse_schedule_text

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)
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
                    f"{url} answered HTTP {resp.status} ({resp.content_type})"
                )
            data = await resp.read()
            content_type = resp.content_type
    except JatskiautoError:
        raise
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise JatskiautoConnectionError(
            f"Could not fetch {url}: {type(err).__name__}: {err}"
        ) from err

    start = data.find(b"%PDF", 0, 1024)
    if start < 0:
        raise JatskiautoInvalidResponse(
            f"{url} did not return a PDF (content type {content_type}, "
            f"{len(data)} bytes, starts with {data[:80]!r})"
        )
    return data[start:]


async def async_fetch_routes(hass: HomeAssistant, postal_code: str) -> list[Route]:
    """Download and parse the route PDF for a postal code."""
    data = await async_fetch_pdf(hass, postal_code)
    try:
        text = await hass.async_add_executor_job(extract_pdf_text, data)
    except Exception as err:  # noqa: BLE001 - pypdf raises many error types
        raise JatskiautoInvalidResponse(
            f"Could not read the route PDF for {postal_code}: {type(err).__name__}: {err}"
        ) from err

    routes = parse_schedule_text(text)
    if not routes:
        _LOGGER.warning(
            "No routes found in the PDF for %s. Start of extracted text: %r",
            postal_code,
            text[:1500],
        )
    else:
        _LOGGER.debug("Parsed %d routes for %s", len(routes), postal_code)
    return routes
