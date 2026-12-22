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

Each route starts with a line beginning with ``REITTI``. Its header (the
lines before the first stop row) lists the postal codes it serves and the
visit dates; a date can wrap onto the next line (``Ma`` / ``24.08.``). Then
come the stop rows (``HH:MM stop name``). Every stop of a route is visited on
every date of that route. ``HH:MM Lähtöaika`` is the departure, not a stop.

The first line of the PDF names the schedule and its season, e.g.
``ESJ141_2026``; when a year is found, dates belong to that year.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, tzinfo
import io
import re

ROUTE_RE = re.compile(r"^\s*REITTI\b", re.IGNORECASE)
DATE_RE = re.compile(r"\b(?:Ma|Ti|Ke|To|Pe|La|Su)\s+(\d{1,2})\.(\d{1,2})\b\.?", re.IGNORECASE)
POSTAL_RE = re.compile(r"(?<!\d)(\d{5})(?!\d)")
SEASON_RE = re.compile(r"_((?:20)\d{2})\b")
NOT_STOPS = {"lähtöaika"}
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
    postal_codes: set[str] = field(default_factory=set)
    year: int | None = None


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
    header: list[str] = []
    year: int | None = None

    def finish_header() -> None:
        if current is None or not header:
            return
        joined = " ".join(header)
        for day, month in DATE_RE.findall(joined):
            day_i, month_i = int(day), int(month)
            if 1 <= day_i <= 31 and 1 <= month_i <= 12:
                current.dates.append((day_i, month_i))
        current.postal_codes.update(POSTAL_RE.findall(joined))
        header.clear()

    for index, raw_line in enumerate(text.splitlines()):
        line = raw_line.strip()
        if not line:
            continue
        if year is None and index < 5 and (season := SEASON_RE.search(line)):
            year = int(season.group(1))
        if ROUTE_RE.match(line):
            finish_header()
            current = Route(name=" ".join(line.split()), year=year)
            routes.append(current)
            continue
        if current is None:
            continue
        stop_match = STOP_RE.match(line)
        if stop_match:
            finish_header()
            hour, minute, name = stop_match.groups()
            name = " ".join(name.split())
            if int(hour) < 24 and int(minute) < 60 and name.casefold() not in NOT_STOPS:
                current.stops.append((time(int(hour), int(minute)), name))
            continue
        if not current.stops:
            header.append(line)

    finish_header()
    return [route for route in routes if route.dates and route.stops]


def routes_for_postal_code(routes: list[Route], postal_code: str | None) -> list[Route]:
    """Routes that serve the postal code; all routes if none list it."""
    if not postal_code:
        return routes
    matching = [route for route in routes if postal_code in route.postal_codes]
    return matching or routes


def list_stops(routes: list[Route], postal_code: str | None = None) -> list[str]:
    """Return the unique stop names in the order they appear."""
    seen: dict[str, str] = {}
    for route in routes_for_postal_code(routes, postal_code):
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


def route_date(route: Route, day: int, month: int, today: date) -> date | None:
    """The calendar date of a route day: the season year, or inferred."""
    if route.year is not None:
        try:
            return date(route.year, month, day)
        except ValueError:
            return None
    return infer_date(day, month, today)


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


def get_visits(
    routes: list[Route], stop_name: str, today: date, tz: tzinfo | None
) -> list[Visit]:
    """Return every visit at the stop, past ones included, soonest first."""
    matches = match_stops(routes, stop_name)
    if not matches:
        return []

    visits: set[Visit] = set()
    for route in routes:
        for stop_time, name in route.stops:
            if _normalize(name) not in matches:
                continue
            for day, month in route.dates:
                visit_date = route_date(route, day, month, today)
                if visit_date is None:
                    continue
                when = datetime.combine(visit_date, stop_time, tzinfo=tz)
                visits.add(Visit(when=when, stop=name, route=route.name))

    return sorted(visits, key=lambda visit: visit.when)


def get_next_stops(
    routes: list[Route],
    stop_name: str,
    now: datetime,
    count: int = 2,
    tz: tzinfo | None = None,
) -> list[Visit]:
    """Return the next ``count`` visits at the stop, soonest first."""
    visits = get_visits(routes, stop_name, now.date(), tz or now.tzinfo)
    return [visit for visit in visits if visit.when >= now][:count]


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
            visit_date = route_date(route, day, month, today)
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
