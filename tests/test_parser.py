"""Tests for the route parser."""

from __future__ import annotations

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Helsinki")


def next_stops(parser, routes, stop_name, now, count=2):
    """The next visits at the stop."""
    visits = parser.get_visits(routes, stop_name, now.date(), TZ)
    return [visit for visit in visits if visit.when >= now][:count]


def test_parse_routes(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    assert [r.name for r in routes] == [
        "REITTI 11_206_23 TIISTAI",
        "REITTI 11_207_11 KESKIVIIKKO",
        "REITTI 11_208_16 LAUANTAI",
    ]
    # the last date wraps onto the next line
    assert routes[0].dates == [(17, 3), (14, 4), (12, 5), (9, 6)]
    assert routes[1].dates == [(18, 3), (15, 4)]
    assert routes[0].stops[0] == (time(15, 50), "Turvetie 7")
    assert routes[0].postal_codes == {"11710", "11910"}
    assert routes[0].year == 2026
    # "Lähtöaika" is the departure time, not a stop
    assert all(name != "Lähtöaika" for _, name in routes[0].stops)


def test_list_stops_unique_in_order(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    assert parser.list_stops(routes, "11710") == [
        "Turvetie 7",
        "Eprantie 2",
        "Eprankuja 1",
        "Koivukuja 3",
    ]
    assert parser.list_stops(routes, "11130") == ["Muukatu 1"]
    # unknown postal code: all stops
    assert len(parser.list_stops(routes, "99999")) == 5


def test_exact_match_wins_over_partial(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    assert parser.match_stops(routes, "eprantie 2") == {"eprantie 2"}


def test_partial_match(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    assert parser.match_stops(routes, "Epran") == {"eprantie 2", "eprankuja 1"}
    assert parser.match_stops(routes, "Turvetie") == {"turvetie 7"}


def test_no_match(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    now = datetime(2026, 3, 1, 12, 0, tzinfo=TZ)
    assert next_stops(parser, routes, "Olematon", now) == []


def test_next_stops_across_routes(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    now = datetime(2026, 3, 17, 16, 30, tzinfo=TZ)  # after 16:05 on 17.03
    visits = next_stops(parser, routes, "Eprantie 2", now)
    assert [v.when for v in visits] == [
        datetime(2026, 3, 18, 17, 30, tzinfo=TZ),
        datetime(2026, 4, 14, 16, 5, tzinfo=TZ),
    ]
    assert visits[0].route == "REITTI 11_207_11 KESKIVIIKKO"


def test_same_day_before_visit_counts(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    now = datetime(2026, 3, 17, 15, 0, tzinfo=TZ)
    visits = next_stops(parser, routes, "Turvetie 7", now, count=1)
    assert visits[0].when == datetime(2026, 3, 17, 15, 50, tzinfo=TZ)


def test_no_future_visits(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    now = datetime(2026, 7, 1, 12, 0, tzinfo=TZ)
    assert next_stops(parser, routes, "Turvetie 7", now) == []
    assert parser.format_visit(None) == "Ei tulevia aikoja"


def test_season_year_from_pdf(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    # December 2026: the 2026 season is over; do not roll dates into 2027
    now = datetime(2026, 12, 13, 10, 0, tzinfo=TZ)
    assert next_stops(parser, routes, "Turvetie 7", now) == []
    assert not parser.operates_in_month(routes, "Turvetie 7", now.date())


def test_year_inference_across_new_year(parser):
    today = date(2026, 12, 13)
    assert parser.infer_date(17, 3, today) == date(2027, 3, 17)
    assert parser.infer_date(1, 12, today) == date(2026, 12, 1)
    assert parser.infer_date(1, 8, date(2026, 1, 15)) == date(2025, 8, 1)
    assert parser.infer_date(29, 2, date(2026, 1, 15)) is None  # no 29.2. nearby


def test_format_visit(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    now = datetime(2026, 4, 1, 12, 0, tzinfo=TZ)
    visit = next_stops(parser, routes, "Turvetie 7", now, count=1)[0]
    assert parser.format_visit(visit) == "14.04. klo 15:50"


def test_extract_text_from_pdf(parser, sample_pdf):
    text = parser.extract_pdf_text(sample_pdf)
    routes = parser.parse_schedule_text(text)
    assert parser.list_stops(routes, "11710") == [
        "Turvetie 7",
        "Eprantie 2",
        "Eprankuja 1",
        "Koivukuja 3",
    ]
    assert routes[0].year == 2026


def test_operates_in_month(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    assert parser.operates_in_month(routes, "Turvetie 7", date(2026, 4, 20))
    # 14.04 has passed but the truck still ran this month
    assert parser.operates_in_month(routes, "Turvetie 7", date(2026, 4, 30))
    assert not parser.operates_in_month(routes, "Turvetie 7", date(2026, 7, 10))
    # Koivukuja is only on REITTI 13 (March and April)
    assert not parser.operates_in_month(routes, "Koivukuja 3", date(2026, 5, 5))
    assert parser.operates_in_month(routes, "Koivukuja 3", date(2026, 3, 1))


def test_not_operating_text_replaces_time(parser, sample_text):
    routes = parser.parse_schedule_text(sample_text)
    now = datetime(2026, 5, 2, 12, 0, tzinfo=TZ)
    visit = next_stops(parser, routes, "Koivukuja 3", now, count=1)
    assert visit == []
    operating = parser.operates_in_month(routes, "Koivukuja 3", now.date())
    assert parser.format_visit(None, operating) == "Ei liikennöi tässä kuussa"
    # A stop with a visit later this month shows the time
    visit = next_stops(parser, routes, "Turvetie 7", now, count=1)[0]
    assert parser.format_visit(visit, True) == "12.05. klo 15:50"
