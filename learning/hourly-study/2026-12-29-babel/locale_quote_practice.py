"""Babel practice: localize a foreign-trade quote total + date per customer locale.

Lessons verified by tests:
- format_currency follows CLDR: symbol position, group/decimal separators,
  and the currency's own fraction digits (JPY 0, USD/EUR/CNY 2, KWD 3).
- An unknown currency code does NOT raise: it renders a generic sign,
  so validate the code against an allow-list before sending a quote.
- Locale.parse defaults to '_' separator; BCP-47 'en-US' needs sep='-'.
- Unknown locale raises UnknownLocaleError (loud, good).
"""
from datetime import date
from decimal import Decimal

from babel import Locale, UnknownLocaleError
from babel.dates import format_date
from babel.numbers import format_currency, get_currency_precision

ALLOWED = {"USD", "EUR", "CNY", "JPY", "GBP", "KWD"}


def quote_line(total: Decimal, currency: str, locale: str, when: date) -> str:
    if currency not in ALLOWED:
        raise ValueError(f"currency not allowed: {currency!r}")
    if not isinstance(total, Decimal):
        raise TypeError("money must be Decimal, not float")
    money = format_currency(total, currency, locale=locale)
    return f"{money} | {format_date(when, format='long', locale=locale)}"


def test_currency_digits_and_separators():
    assert format_currency(Decimal("1234.5"), "USD", locale="en_US") == "$1,234.50"
    assert format_currency(Decimal("1234.5"), "EUR", locale="de_DE") == "1.234,50\xa0€"
    assert get_currency_precision("JPY") == 0
    assert format_currency(Decimal("1234.5"), "JPY", locale="en_US") == "¥1,234"
    assert get_currency_precision("KWD") == 3
    assert format_currency(Decimal("1234.5"), "KWD", locale="en_US") == "KWD1,234.500"
    print("PASS currency digits + separators (JPY 0 / USD 2 / KWD 3)")


def test_unknown_currency_is_silent_so_allowlist():
    # Babel does not raise for a made-up code; it prints a generic sign.
    assert format_currency(Decimal("100"), "XXX", locale="en_US") == "¤100.00"
    try:
        quote_line(Decimal("100"), "XXX", "en_US", date(2026, 12, 29))
    except ValueError:
        print("PASS unknown currency silent in Babel, allow-list blocks it")
    else:
        raise AssertionError("allow-list failed")


def test_locale_parsing_and_unknown_locale():
    assert str(Locale.parse("en-US", sep="-")) == "en_US"
    try:
        Locale.parse("en-US")  # default sep='_' chokes on BCP-47 hyphen form
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError without sep='-'")
    try:
        quote_line(Decimal("1"), "USD", "xx_YY", date(2026, 12, 29))
    except UnknownLocaleError:
        print("PASS BCP-47 needs sep='-', unknown locale raises loudly")
    else:
        raise AssertionError("expected UnknownLocaleError")


def test_quote_line_end_to_end():
    line = quote_line(Decimal("1255.00"), "EUR", "de_DE", date(2026, 12, 29))
    assert line == "1.255,00\xa0€ | 29. Dezember 2026", line
    try:
        quote_line(1255.00, "EUR", "de_DE", date(2026, 12, 29))  # float money
    except TypeError:
        print("PASS quote line localized, float money rejected")
    else:
        raise AssertionError("float money not rejected")


if __name__ == "__main__":
    test_currency_digits_and_separators()
    test_unknown_currency_is_silent_so_allowlist()
    test_locale_parsing_and_unknown_locale()
    test_quote_line_end_to_end()
    print("ALL 4 TESTS PASSED")
