"""Parser for Jätskiauto route PDFs.

This module is pure Python (no Home Assistant imports) so it can be tested
on its own.

Expected text structure (after pypdf text extraction):

    REITTI 12
    Ti 17.03, Ti 14.04, Ti 12.05, ...
    15:50 Turvetie 7
    16:05 Eprantie 2
    REITTI 13
    ...

Each route starts with a line beginning with ``REITTI``. The route has a list
of visit dates and a list of stop rows (``HH:MM stop name``). Every stop of a
route is visited on every date of that route.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, tzinfo
import io
import re

ROUTE_RE = re.compile(r"^\s*REITTI\b", re.IGNORECASE)
DATE_RE = re.compile(r"\b(?:Ma|Ti|Ke|To|Pe|La|Su)\s+(\d{1,2})\.(\d{1,2})\.?", re.IGNORECASE)
STOP_RE = re.compile(r"^\s*(\d{1,2})[:.](\d{2})\s+(\S.*?)\s*$")

# A date is placed in the year that puts it closest to "today",
# at most about six months away.
YEAR_WINDOW = timedelta(days=183)


@dataclass
class Route:
    """One route block from the PDF."""

    name: str
    dates: list[tuple[int, int]] = field(default_factory=list)  # (day, month)
    stops: list[tuple[time, str]] = field(default_factory=list)


@dataclass(frozen=True)
class Visit:
    """One upcoming visit at a stop."""

    when: datetime
    stop: str
    route: str


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract plain text from PDF bytes (blocking, run in executor)."""
    from pypdf import PdfReader  # noqa: PLC0415 - heavy import, only when needed

    reader = PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _normalize(name: str) -> str:
    return " ".join(name.split()).casefold()


def parse_schedule_text(text: str) -> list[Route]:
    """Parse route PDF text into routes."""
    routes: list[Route] = []
    current: Route | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ROUTE_RE.match(line):
            current = Route(name=" ".join(line.split()))
            routes.append(current)
            continue
        if current is None:
            continue
        stop_match = STOP_RE.match(line)
        if stop_match:
            hour, minute, name = stop_match.groups()
            if int(hour) < 24 and int(minute) < 60:
                current.stops.append((time(int(hour), int(minute)), " ".join(name.split())))
            continue
        for day, month in DATE_RE.findall(line):
            day_i, month_i = int(day), int(month)
            if 1 <= day_i <= 31 and 1 <= month_i <= 12:
                current.dates.append((day_i, month_i))

    return [route for route in routes if route.dates and route.stops]


def list_stops(routes: list[Route]) -> list[str]:
    """Return the unique stop names in the order they appear."""
    seen: dict[str, str] = {}
    for route in routes:
        for _, name in route.stops:
            seen.setdefault(_normalize(name), name)
    return list(seen.values())


def match_stops(routes: list[Route], stop_name: str) -> set[str]:
    """Return the normalized stop names matching ``stop_name``.

    An exact (case-insensitive) match wins; otherwise partial matches are used.
    """
    wanted = _normalize(stop_name)
    names = {_normalize(name) for route in routes for _, name in route.stops}
    if wanted in names:
        return {wanted}
    return {name for name in names if wanted and wanted in name}


def infer_date(day: int, month: int, today: date) -> date | None:
    """Pick the year for day.month so the date is within ±6 months of today."""
    best: date | None = None
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            candidate = date(year, month, day)
        except ValueError:
            continue
        if abs(candidate - today) <= YEAR_WINDOW and (
            best is None or abs(candidate - today) < abs(best - today)
        ):
            best = candidate
    return best


def get_next_stops(
    routes: list[Route],
    stop_name: str,
    now: datetime,
    count: int = 2,
    tz: tzinfo | None = None,
) -> list[Visit]:
    """Return the next ``count`` visits at the stop, soonest first."""
    tz = tz or now.tzinfo
    matches = match_stops(routes, stop_name)
    if not matches:
        return []

    visits: set[Visit] = set()
    for route in routes:
        for stop_time, name in route.stops:
            if _normalize(name) not in matches:
                continue
            for day, month in route.dates:
                visit_date = infer_date(day, month, now.date())
                if visit_date is None:
                    continue
                when = datetime.combine(visit_date, stop_time, tzinfo=tz)
                if when >= now:
                    visits.add(Visit(when=when, stop=name, route=route.name))

    return sorted(visits, key=lambda visit: visit.when)[:count]


def operates_in_month(routes: list[Route], stop_name: str, today: date) -> bool:
    """Return True if the truck visits the stop on any day of today's month.

    The operating days are the route dates in the PDF. Days earlier in the
    month count too, so "operating this month" stays true after the month's
    last visit has passed.
    """
    matches = match_stops(routes, stop_name)
    for route in routes:
        if not any(_normalize(name) in matches for _, name in route.stops):
            continue
        for day, month in route.dates:
            visit_date = infer_date(day, month, today)
            if visit_date and (visit_date.year, visit_date.month) == (today.year, today.month):
                return True
    return False


def format_visit(visit: Visit | None, operating_this_month: bool = True) -> str:
    """Human readable summary, e.g. ``14.04. klo 15:50``."""
    if not operating_this_month:
        return NOT_OPERATING_TEXT
    if visit is None:
        return "Ei tulevia aikoja"
    return f"{visit.when.day:02d}.{visit.when.month:02d}. klo {visit.when:%H:%M}"


NOT_OPERATING_TEXT = "Ei liikennöi tässä kuussa"
