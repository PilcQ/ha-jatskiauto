"""Fetching Jätskiauto route PDFs."""

from __future__ import annotations

import asyncio

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import ROUTE_URL
from .parser import Route, extract_pdf_text, parse_schedule_text

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)


class JatskiautoError(Exception):
    """Fetching or parsing the route failed."""


async def async_fetch_routes(hass: HomeAssistant, postal_code: str) -> list[Route]:
    """Download and parse the route PDF for a postal code."""
    session = async_get_clientsession(hass)
    url = ROUTE_URL.format(postal_code=postal_code)
    try:
        async with session.get(url, timeout=REQUEST_TIMEOUT) as resp:
            resp.raise_for_status()
            data = await resp.read()
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise JatskiautoError(f"Error fetching {url}: {err}") from err

    if not data.startswith(b"%PDF"):
        raise JatskiautoError(f"Response from {url} is not a PDF")

    try:
        text = await hass.async_add_executor_job(extract_pdf_text, data)
    except Exception as err:  # noqa: BLE001 - pypdf raises many error types
        raise JatskiautoError(f"Could not read PDF from {url}: {err}") from err

    return parse_schedule_text(text)
