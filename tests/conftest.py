"""Test helpers.

The parser is loaded straight from its file so the tests do not need
Home Assistant installed.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pytest

PARSER_PATH = (
    Path(__file__).resolve().parent.parent / "custom_components" / "jatskiauto" / "parser.py"
)

SAMPLE_TEXT = """\
Jätskiauto reittiaikataulu
REITTI 12
Ti 17.03, Ti 14.04, Ti 12.05,
Ti 09.06
15:50 Turvetie 7
16:05 Eprantie 2
16:20 Eprankuja 1
REITTI 13
Ke 18.03, Ke 15.04
17:10 Koivukuja 3
17:30 Eprantie 2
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
