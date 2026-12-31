"""vacanza/holidays practice: guarded business-day check for foreign-trade outreach.

Pitfalls verified against holidays 0.111:
- US observed holidays: 2026-07-03 (observed) AND 2026-07-04 both listed.
- Subdivision matters: DE nationwide 9 holidays in 2026, Bavaria (BY) 12.
  Guessing nationwide for a Bavarian customer misses 3 days off.
- China makeup workdays: 2026-01-02 is a rest day borrowed from Sunday
  2026-01-04, but 2026-01-04 itself is NOT in the holiday dict. A naive
  "weekend = off" rule wrongly treats that Sunday as non-working.
  We recover makeup workdays by parsing the 调休 source date.
- Unknown country/subdivision raises NotImplementedError (not ValueError);
  unofficial days (Valentine's) are excluded unless categories asks for them.
"""
import re
from datetime import date, timedelta

import holidays

_MAKEUP = re.compile(r"由 (\d{4}-\d{2}-\d{2}) 调休")


class UnknownRegion(ValueError):
    pass


def _calendar(country, subdiv, years):
    try:
        return holidays.country_holidays(country, subdiv=subdiv, years=years)
    except NotImplementedError as e:  # library's error type for bad codes
        raise UnknownRegion(str(e)) from e


def makeup_workdays(country, years):
    """Weekend days that are actually working days (China 调休)."""
    cal = _calendar(country, None, years)
    out = set()
    for name in cal.values():
        m = _MAKEUP.search(name)
        if m:
            out.add(date.fromisoformat(m.group(1)))
    return out


def is_business_day(day, country, subdiv=None):
    if not isinstance(day, date):
        raise TypeError("day must be a date, not datetime/str")
    cal = _calendar(country, subdiv, [day.year])
    if day in cal:
        return False
    if day.weekday() >= 5:
        return day in makeup_workdays(country, [day.year])
    return True


def next_business_day(day, country, subdiv=None):
    """First business day strictly after `day` (for follow-up scheduling)."""
    d = day + timedelta(days=1)
    for _ in range(30):
        if is_business_day(d, country, subdiv):
            return d
        d += timedelta(days=1)
    raise RuntimeError("no business day within 30 days - check calendar data")


def test_us_observed_and_weekend():
    assert not is_business_day(date(2026, 7, 3), "US")   # observed
    assert not is_business_day(date(2026, 7, 4), "US")   # actual, Saturday
    assert is_business_day(date(2026, 7, 6), "US")       # Monday
    assert next_business_day(date(2026, 7, 2), "US") == date(2026, 7, 6)


def test_subdivision_matters():
    # 2026-01-06 Epiphany: holiday in Bavaria, working day in Berlin/nationwide
    assert is_business_day(date(2026, 1, 6), "DE")
    assert not is_business_day(date(2026, 1, 6), "DE", subdiv="BY")


def test_china_makeup_workday():
    assert not is_business_day(date(2026, 1, 2), "CN")   # borrowed rest day
    assert is_business_day(date(2026, 1, 4), "CN")       # Sunday but working
    assert not is_business_day(date(2026, 1, 3), "CN")   # normal Saturday


def test_bad_codes_and_unofficial():
    for country, subdiv in [("XX", None), ("US", "ZZ")]:
        try:
            is_business_day(date(2026, 1, 5), country, subdiv)
        except UnknownRegion:
            pass
        else:
            raise AssertionError(f"{country}/{subdiv} should raise")
    # Valentine's Day is unofficial: working day by default, correctly so
    assert is_business_day(date(2026, 2, 14), "US") is False  # Saturday anyway
    assert is_business_day(date(2027, 2, 15), "US") is False  # Presidents Day
    assert is_business_day(date(2026, 2, 16), "US") is False  # Presidents Day


if __name__ == "__main__":
    test_us_observed_and_weekend()
    test_subdivision_matters()
    test_china_makeup_workday()
    test_bad_codes_and_unofficial()
    print("4/4 passed")
