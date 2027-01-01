"""Guarded validators practice: customer links / domains / IBAN for foreign trade.

Learned from python-validators/validators 0.36.0 (measured, see notes.md).
Key traps this guard closes:
- validators returns True or a ValidationError object, never False.
  bool(err) is False so `if` works, but `err == False` is False and the
  object is not JSON-serialisable. Always compare `is True`.
- url() by default allows ftp/file/ssh/telnet..., embedded credentials
  (https://user:pass@host) and private/loopback IPs (SSRF if fetched).
- domain() rejects a trailing dot, accepts fake TLDs unless consider_tld.
- iban() rejects the spaced human format; strip spaces + upper first.
- length()/between() kwargs are min_val/max_val; a wrong kwarg (min=)
  does not raise TypeError, it silently returns a ValidationError.
- eth_address() raises ImportError without the crypto extra installed;
  optional validators must be feature-checked, not assumed present.
"""
from __future__ import annotations

import math
from urllib.parse import urlsplit, urlunsplit

import validators


def _ok(result) -> bool:
    return result is True


def clean_customer_link(raw: str) -> str:
    """Accept only public https links without embedded credentials."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("link must be a non-empty string")
    value = raw.strip()
    parts = urlsplit(value)
    if parts.username or parts.password:
        raise ValueError("link must not embed credentials")
    if not _ok(
        validators.url(
            value,
            validate_scheme=lambda s: s == "https",
            private=False,       # reject loopback/private hosts (SSRF guard)
            consider_tld=True,   # reject made-up TLDs
        )
    ):
        raise ValueError(f"not a public https link: {raw!r}")
    host = parts.hostname.lower().rstrip(".")
    netloc = host if parts.port is None else f"{host}:{parts.port}"
    return urlunsplit(("https", netloc, parts.path or "/", parts.query, ""))


def clean_domain(raw: str) -> str:
    """Normalise a customer domain: lower-case, strip trailing dot, real TLD."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("domain must be a non-empty string")
    value = raw.strip().lower().rstrip(".")
    if not _ok(validators.domain(value, consider_tld=True)):
        raise ValueError(f"not a valid domain: {raw!r}")
    return value


def clean_iban(raw: str) -> str:
    """Accept spaced/lowercase IBAN as humans write it, return compact form."""
    if not isinstance(raw, str):
        raise ValueError("iban must be a string")
    value = "".join(raw.split()).upper()
    if not _ok(validators.iban(value)):
        raise ValueError(f"not a valid IBAN (checksum/format): {raw!r}")
    return value


def check_ratio(value: float) -> float:
    """between() with correct kwargs; bool/NaN rejected before the library."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("ratio must be a number, not bool/str")
    if not math.isfinite(value):
        raise ValueError("ratio must be finite")
    if not _ok(validators.between(value, min_val=0, max_val=1)):
        raise ValueError(f"ratio out of [0,1]: {value!r}")
    return float(value)


def _raises(fn, *args) -> bool:
    try:
        fn(*args)
    except ValueError:
        return True
    return False


if __name__ == "__main__":
    # 1. links: https public ok + normalised; ftp/credentials/loopback/fake-TLD rejected
    assert clean_customer_link(" HTTPS://Example.COM/quote?id=7#x ") == "https://example.com/quote?id=7"
    for bad in ["ftp://example.com/f", "https://user:pass@example.com/",
                "http://127.0.0.1/admin", "https://example.zzzqqq/",
                "example.com", "javascript:alert(1)"]:
        assert _raises(clean_customer_link, bad), bad
    # raw library would have allowed several of those (measured):
    assert validators.url("ftp://example.com") is True
    assert validators.url("http://127.0.0.1/admin") is True

    # 2. domains: trailing dot + case normalised, fake TLD rejected
    assert clean_domain("EXAMPLE.com.") == "example.com"
    assert validators.domain("example.com.") is not True          # raw rejects dot
    assert validators.domain("example.zzzqqq") is True             # raw accepts fake TLD
    assert _raises(clean_domain, "example.zzzqqq")
    assert _raises(clean_domain, "-bad.com")

    # 3. IBAN: spaced human format accepted after normalising, bad checksum rejected
    assert clean_iban("de89 3704 0044 0532 0130 00") == "DE89370400440532013000"
    assert validators.iban("DE89 3704 0044 0532 0130 00") is not True  # raw rejects spaces
    assert _raises(clean_iban, "DE88 3704 0044 0532 0130 00")          # checksum

    # 4. return-type trap + numeric guard
    err = validators.url("example.com")
    assert err is not True and bool(err) is False and (err == False) is False  # noqa: E712
    assert check_ratio(0.75) == 0.75
    for bad in [True, float("nan"), 1.5, "0.5"]:
        assert _raises(check_ratio, bad), bad
    # wrong kwarg name silently yields ValidationError, not TypeError (measured):
    assert validators.between(5, min=1, max=5) is not True

    print("4/4 passed")
