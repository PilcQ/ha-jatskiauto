"""Test helpers.

The parser is also loaded straight from its file, to test it on its own.
"""

from __future__ import annotations

import asyncio
import functools
import importlib

import importlib.util
from pathlib import Path
import sys

import pytest

PARSER_PATH = (
    Path(__file__).resolve().parent.parent / "custom_components" / "jatskiauto" / "parser.py"
)

SAMPLE_TEXT = """\
TEST001_2026
Aikataulun ajat ovat tavoiteaikoja.
REITTI 11_206_23 TIISTAI
11710, 11910
Ti 17.03, Ti 14.04, Ti 12.05, Ti
09.06.
Jäätelöauto: 0400000000

ESIMERKKI (11710)
15:50 Turvetie 7
16:05 Eprantie 2
16:20 Eprankuja 1
16:30 Lähtöaika
REITTI 11_207_11 KESKIVIIKKO
11100, 11710
Ke 18.03, Ke
15.04.
Jäätelöauto: 0400000001

KESKUSTA (11100)
17:10 Koivukuja 3
17:30 Eprantie 2
REITTI 11_208_16 LAUANTAI
11130
La 21.03
MUU (11130)
12:00 Muukatu 1
"""


def _load_parser():
    spec = importlib.util.spec_from_file_location("jatskiauto_parser", PARSER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["jatskiauto_parser"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def parser():
    """The parser module."""
    return _load_parser()


@pytest.fixture
def sample_text() -> str:
    """Synthetic route text in the jatskiauto.com PDF layout."""
    return SAMPLE_TEXT


@pytest.fixture
def sample_pdf(sample_text: str) -> bytes:
    """A synthetic PDF built from the sample text."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in sample_text.splitlines():
        pdf.cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def _only_outside_event_loop(func, name):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return func(*args, **kwargs)
        raise AssertionError(f"{name} ran in the event loop; use an executor job")

    return wrapper


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load the integration from custom_components."""


@pytest.fixture
def route_url() -> str:
    """Address of the route PDF for postal code 11710."""
    return "https://www.jatskiauto.com/reitti/11710"


@pytest.fixture
def mock_route(aioclient_mock, route_url: str, sample_pdf: bytes):
    """Serve the synthetic PDF as the route of 11710 and 11100."""
    headers = {"Content-Type": "application/pdf"}
    for url in (route_url, "https://www.jatskiauto.com/reitti/11100"):
        aioclient_mock.get(url, content=sample_pdf, headers=headers)
    return aioclient_mock


@pytest.fixture(autouse=True)
def no_parsing_in_event_loop(monkeypatch):
    """Fail every test in which a parser blocks the event loop."""
    api = importlib.import_module("custom_components.jatskiauto.api")
    for name in ("extract_pdf_text", "parse_schedule_text"):
        monkeypatch.setattr(api, name, _only_outside_event_loop(getattr(api, name), name))
