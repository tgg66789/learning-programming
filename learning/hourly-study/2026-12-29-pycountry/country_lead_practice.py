"""Normalize foreign-trade customer country/currency with pycountry.

Pitfalls proven while studying pycountry/pycountry:
- countries.get(alpha_2='UK') is None: ISO code is GB, UK is only reserved.
  get() never raises, so a silent None must be turned into a loud error.
- currencies.get(alpha_3='XXX') succeeds: XXX = "no currency involved".
  ISO-valid is not the same as quotable; special codes need a blocklist.
- search_fuzzy() raises LookupError on no match (unlike get), and fuzzy
  hits like England->GB are guesses: flag them for human confirmation.
"""
import pycountry

# ISO 4217 codes that exist but must never appear on a quote/invoice.
NON_QUOTABLE = {"XXX", "XAU", "XAG", "XPT", "XPD", "XDR", "XTS", "XBA", "XBB", "XBC", "XBD", "XFU"}
ALIASES = {"UK": "GB", "USA": "US", "UAE": "AE"}  # common non-ISO inputs


def normalize_country(raw: str) -> dict:
    s = raw.strip().upper()
    if not s:
        raise ValueError("empty country")
    s = ALIASES.get(s, s)
    c = None
    if len(s) == 2:
        c = pycountry.countries.get(alpha_2=s)
    elif len(s) == 3:
        c = pycountry.countries.get(alpha_3=s)
    if c is not None:
        return {"alpha_2": c.alpha_2, "alpha_3": c.alpha_3, "name": c.name, "fuzzy": False}
    if len(s) <= 3:
        raise ValueError(f"unknown country code: {raw!r}")
    try:
        hits = pycountry.countries.search_fuzzy(raw.strip())
    except LookupError:
        raise ValueError(f"unknown country name: {raw!r}") from None
    c = hits[0]
    return {"alpha_2": c.alpha_2, "alpha_3": c.alpha_3, "name": c.name, "fuzzy": True}


def validate_currency(raw: str) -> dict:
    s = raw.strip().upper()
    cur = pycountry.currencies.get(alpha_3=s)
    if cur is None:
        raise ValueError(f"unknown currency code: {raw!r}")
    if s in NON_QUOTABLE:
        raise ValueError(f"currency {s} is ISO-valid but not quotable: {cur.name}")
    return {"alpha_3": cur.alpha_3, "name": cur.name, "numeric": cur.numeric}


def check_subdivision(code: str, country_alpha2: str) -> str:
    sub = pycountry.subdivisions.get(code=code.strip().upper())
    if sub is None:
        raise ValueError(f"unknown subdivision: {code!r}")
    if sub.country_code != country_alpha2.upper():
        raise ValueError(f"subdivision {code} belongs to {sub.country_code}, not {country_alpha2}")
    return sub.name


def test_code_normalization():
    assert normalize_country(" de ") == {"alpha_2": "DE", "alpha_3": "DEU", "name": "Germany", "fuzzy": False}
    assert normalize_country("UK")["alpha_2"] == "GB"   # alias, raw get('UK') is None
    assert normalize_country("chn")["alpha_2"] == "CN"
    print("ok code normalization + UK alias")


def test_unknown_code_is_loud():
    for bad in ["XX", "ZZZ", "", "Atlantis"]:
        try:
            normalize_country(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad!r} should have raised")
    print("ok unknown country raises instead of silent None")


def test_fuzzy_flagged():
    r = normalize_country("England")
    assert r["alpha_2"] == "GB" and r["fuzzy"] is True
    print("ok fuzzy England->GB flagged for confirmation")


def test_currency_and_subdivision():
    assert validate_currency("eur")["numeric"] == "978"
    for bad in ["XXX", "XAU", "ZZZ"]:
        try:
            validate_currency(bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad} should have raised")
    assert check_subdivision("DE-BY", "DE") == "Bayern"
    try:
        check_subdivision("DE-BY", "FR")
        raise AssertionError("mismatched subdivision should raise")
    except ValueError:
        pass
    print("ok currency blocklist + subdivision country check")


if __name__ == "__main__":
    test_code_normalization()
    test_unknown_code_is_loud()
    test_fuzzy_flagged()
    test_currency_and_subdivision()
    print("ALL 4 TESTS PASSED")
