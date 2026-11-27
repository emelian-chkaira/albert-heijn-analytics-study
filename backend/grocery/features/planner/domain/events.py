"""The Dutch retail year: which events fall when, and what people tend to buy for them.

Dates follow calendar rules (Easter is computed), so any year works. School
holidays are the government.nl advisory dates for 2026-2027. The demand lifts are
PLANNING ASSUMPTIONS, not measurements: the simulated receipts know only a
December peak and summer and winter seasons. Every lift can be changed or set to
zero by the planner.
"""

import re
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Event:
    key: str
    name: str
    kind: str  # celebration | season | school holiday | commercial
    start: date  # first day shopping is affected
    end: date  # the day itself, or the last day of a season
    lift: float  # assumed extra demand for the matching products
    products: str = ""  # pattern on product names
    categories: tuple[str, ...] = ()
    tip: str = ""

    def covers(self, name: str, category: str) -> bool:
        by_name = bool(self.products) and re.search(self.products, name, re.IGNORECASE)
        return bool(by_name) or category in self.categories


def easter(year: int) -> date:
    """Easter Sunday (the anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    lw = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * lw) // 433
    month = (h + lw - 7 * m + 90) // 25
    day = (h + lw - 7 * m + 33 * month + 19) % 32
    return date(year, month, day)


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """The n-th Monday(0) ... Sunday(6) of a month."""
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _yearly(year: int) -> list[Event]:
    sunday = easter(year)
    kings = date(year, 4, 27)
    if kings.weekday() == 6:  # not celebrated on a Sunday
        kings -= timedelta(days=1)
    mothers = nth_weekday(year, 5, 6, 2)
    fathers = nth_weekday(year, 6, 6, 3)
    black_friday = nth_weekday(year, 11, 3, 4) + timedelta(days=1)

    def day(key, name, on, days_before, lift, products="", categories=(), tip="",
            kind="celebration"):
        return Event(key, name, kind, on - timedelta(days=days_before), on, lift, products,
                     categories, tip)

    def season(key, name, start, end, lift, products="", categories=(), tip=""):
        return Event(key, name, "season", start, end, lift, products, categories, tip)

    return [
        season("healthy_january", "Healthy January", date(year, 1, 2), date(year, 1, 31), 0.12,
               r"havervlokken|yog|muesli|water", ("Produce", "Plant-based"),
               "Lead with fresh and plant-based; go easy on beer and sweets."),
        day("valentine", "Valentine's Day", date(year, 2, 14), 3, 0.15,
            r"aardbei|chocola|lachs", tip="Small treats for two."),
        day("carnaval", "Carnaval", sunday - timedelta(days=47), 4, 0.15,
            r"brouwers|chips|worst|water", tip="Strongest in the southern provinces."),
        day("easter", "Easter", sunday + timedelta(days=1), 7, 0.25,
            r"eieren|croissant|puntjes|roomboter|lachs|beenham", tip="Brunch table."),
        day("kings_day", "King's Day", kings, 3, 0.20,
            r"brouwers|chips|worst|water|sap|ijs", tip="Outdoor snacks and drinks."),
        day("mothers_day", "Mother's Day", mothers, 3, 0.15,
            r"aardbei|croissant|chocola|sinaasappelsap", tip="Breakfast in bed."),
        day("fathers_day", "Father's Day", fathers, 3, 0.15, r"brouwers|worst|noten"),
        season("barbecue", "Barbecue season", date(year, 6, 1), date(year, 8, 31), 0.15,
               r"worst|burger|ijs|water|tomaat|romaine|brouwers",
               tip="Weather decides: keep orders flexible."),
        season("back_to_school", "Back to school", date(year, 8, 23), date(year, 9, 6), 0.10,
               r"volkorenbrood|puntjes|hagelslag|pindakaas|bananen|melk",
               tip="Lunch-box products."),
        day("sint_maarten", "Sint-Maarten", date(year, 11, 11), 3, 0.10,
            r"koek|chocola|hagelslag", tip="Sweets for children at the door."),
        season("winter_food", "Winter comfort food", date(year, 11, 2), date(year, 12, 31), 0.08,
               r"soep|boerenkool|pastasaus|penne"),
        day("black_friday", "Black Friday week", black_friday, 4, 0.0, kind="commercial",
            tip="Mostly non-food; avoid competing for attention with deep food discounts."),
        day("sinterklaas", "Sinterklaas", date(year, 12, 5), 13, 0.30,
            r"chocola|koek|noten|hagelslag|roomboter", tip="Peaks in the days before 5 December."),
        day("christmas", "Christmas", date(year, 12, 26), 12, 0.30,
            r"lachs|beenham|roomboter|kaas|paddenstoel|noten|ijs|olijfolie|croissant|puntjes",
            tip="The biggest week: order early and protect availability."),
        day("new_year", "New Year's Eve", date(year, 12, 31), 4, 0.30,
            r"brouwers|chips|noten|sinaasappelsap|pizza", tip="Snacks and drinks."),
    ]


def _school_holidays() -> list[Event]:
    """government.nl advisory dates, school year 2026-2027 (all regions combined)."""
    spans = [
        ("autumn", "Autumn school holiday", date(2026, 10, 10), date(2026, 10, 25)),
        ("christmas_break", "Christmas school holiday", date(2026, 12, 19), date(2027, 1, 3)),
        ("spring", "Spring school holiday", date(2027, 2, 13), date(2027, 2, 28)),
        ("may", "May school holiday", date(2027, 4, 24), date(2027, 5, 2)),
        ("summer", "Summer school holiday", date(2027, 7, 10), date(2027, 9, 5)),
    ]
    return [Event(f"school_{k}", n, "school holiday", s, e, 0.0,
                  tip="Regions differ by a week.") for k, n, s, e in spans]


def events_between(first: date, last: date) -> list[Event]:
    found = [e for year in range(first.year, last.year + 1) for e in _yearly(year)]
    found += _school_holidays()
    return sorted((e for e in found if e.start <= last and e.end >= first),
                  key=lambda e: (e.start, e.end))


def event_keys() -> dict[str, float]:
    """Every adjustable event and its default lift."""
    return {e.key: e.lift for e in _yearly(2027) if e.lift > 0}
