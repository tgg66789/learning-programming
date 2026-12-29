"""dateutil practice: posting schedule + invoice due dates, with guards."""
from datetime import datetime, timezone
from dateutil import parser, tz
from dateutil.relativedelta import relativedelta
from dateutil.rrule import rrule, WEEKLY, MO, WE, FR

SH = tz.gettz("Asia/Shanghai")

def parse_customer_date(s: str, *, dayfirst: bool | None = None) -> datetime:
    """Ambiguous numeric dates must declare dayfirst; never guess silently."""
    if dayfirst is None and _looks_ambiguous(s):
        raise ValueError(f"ambiguous date {s!r}: pass dayfirst=True/False")
    dt = parser.parse(s, dayfirst=bool(dayfirst))
    if dt.tzinfo is None:
        raise ValueError(f"naive datetime {s!r}: timezone required")
    return dt

def _looks_ambiguous(s: str) -> bool:
    parts = [p for p in s.replace("-", "/").split("/") if p.isdigit()]
    return len(parts) >= 2 and all(1 <= int(p) <= 12 for p in parts[:2]) and len(parts[0]) <= 2

def invoice_due(issued: datetime, months: int = 1) -> datetime:
    # relativedelta clamps month-end: Jan 31 + 1mo -> Feb 28 (not Mar 3)
    return issued + relativedelta(months=months)

def posting_slots(start: datetime, count: int) -> list[datetime]:
    if start.tzinfo is None:
        raise ValueError("start must be timezone-aware")
    return list(rrule(WEEKLY, dtstart=start, byweekday=(MO, WE, FR), count=count))

def to_shanghai(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        raise ValueError("naive datetime cannot be converted")
    return dt.astimezone(SH)

if __name__ == "__main__":
    # 1 ambiguous guard + explicit dayfirst
    try:
        parse_customer_date("01/02/2026 10:00+08:00"); assert False
    except ValueError: pass
    assert parse_customer_date("01/02/2026 10:00+08:00", dayfirst=True).month == 2
    assert parse_customer_date("01/02/2026 10:00+08:00", dayfirst=False).month == 1
    # naive rejected
    try:
        parse_customer_date("2026-12-29 19:24"); assert False
    except ValueError: pass
    print("test1 ambiguous+naive guard ok")

    # 2 month-end clamp
    due = invoice_due(datetime(2026,1,31, tzinfo=timezone.utc))
    assert (due.year, due.month, due.day) == (2026,2,28), due
    print("test2 relativedelta month-end clamp ok", due.date())

    # 3 rrule Mon/Wed/Fri 19:24 Shanghai
    start = datetime(2026,12,28,19,24, tzinfo=SH)  # Monday
    slots = posting_slots(start, 4)
    assert [s.weekday() for s in slots] == [0,2,4,0]
    assert all(s.hour==19 and s.minute==24 for s in slots)
    print("test3 rrule posting slots ok", [s.strftime("%a %m-%d") for s in slots])

    # 4 DST: US spring forward 2026-03-08, 02:30 doesn't exist; conversion from UTC is safe
    ny = tz.gettz("America/New_York")
    before = datetime(2026,3,8,6,30,tzinfo=timezone.utc).astimezone(ny)  # 01:30 EST
    after  = datetime(2026,3,8,7,30,tzinfo=timezone.utc).astimezone(ny)  # 03:30 EDT
    assert before.utcoffset().total_seconds() == -5*3600
    assert after.utcoffset().total_seconds() == -4*3600
    assert to_shanghai(after).hour == 15  # 07:30Z = 15:30 CST
    print("test4 DST offset shift ok", before, "->", after)
    print("ALL 4 TESTS PASS")
