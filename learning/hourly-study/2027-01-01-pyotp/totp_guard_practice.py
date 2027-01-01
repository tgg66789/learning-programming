"""Guarded TOTP verification practice (pyotp 2.12.5).

Lessons encoded:
- TOTP.verify() is stateless: same code verifies repeatedly inside its
  window -> persist last accepted timecode, reject <= last (anti-replay).
- valid_window=1 tolerates clock skew but widens replay surface; the
  timecode check is what makes it safe.
- Codes are strings: int conversion drops leading zeros and fails.
  Spaces/grouping from authenticator apps must be stripped by us.
- Short secrets only warn (InsecureSecretWarning at 80 bits); require
  >=32 base32 chars (160 bits, what random_base32() returns).
- Throttle: lock credential after 5 consecutive failures.
Production note: last_timecode + failure count must live in a shared DB
with atomic check-and-update; this in-memory store is practice only.
"""
import re
import time

import pyotp

_CODE_RE = re.compile(r"^\d{6}$")
_SECRET_RE = re.compile(r"^[A-Z2-7]{32,}$")


class TotpGuard:
    def __init__(self, secret: str, max_failures: int = 5):
        if not _SECRET_RE.match(secret or ""):
            raise ValueError("secret must be >=32 base32 chars (use pyotp.random_base32())")
        self._totp = pyotp.TOTP(secret)
        self._last_timecode = -1
        self._failures = 0
        self._max_failures = max_failures

    def verify_once(self, code, for_time=None) -> bool:
        if self._failures >= self._max_failures:
            return False  # locked; reset out-of-band in production
        if not isinstance(code, str):
            self._failures += 1
            return False
        code = code.replace(" ", "").replace("-", "")
        if not _CODE_RE.match(code):
            self._failures += 1
            return False
        try:
            timecode = self._totp.verify_and_get_timecode(
                code, for_time=for_time, valid_window=1
            )
        except pyotp.OTPVerificationError:
            self._failures += 1
            return False
        if timecode <= self._last_timecode:  # replay of same/older interval
            self._failures += 1
            return False
        self._last_timecode = timecode
        self._failures = 0
        return True


def _tests():
    secret = pyotp.random_base32()
    raw = pyotp.TOTP(secret)
    ts = 1234567890

    # 1: correct code passes once, replay inside window rejected
    g = TotpGuard(secret)
    code = raw.at(ts)
    assert g.verify_once(code, for_time=ts) is True
    assert g.verify_once(code, for_time=ts) is False
    assert g.verify_once(code, for_time=ts + 10) is False

    # 2: previous-interval code accepted via valid_window=1, then the
    #    current code still works (newer timecode), old one now replay
    g = TotpGuard(secret)
    prev = raw.at(ts - 30)
    assert g.verify_once(prev, for_time=ts) is True
    assert g.verify_once(raw.at(ts), for_time=ts) is True
    assert g.verify_once(prev, for_time=ts) is False

    # 3: format guard — int, grouped-with-spaces ok after strip, junk no
    g = TotpGuard(secret)
    assert g.verify_once(int(raw.at(ts)), for_time=ts) is False
    c = raw.at(ts)
    assert g.verify_once(c[:3] + " " + c[3:], for_time=ts) is True
    assert TotpGuard(secret).verify_once("12ab56", for_time=ts) is False

    # 4: short secret rejected up front; lockout after 5 failures even
    #    for the correct code afterwards
    try:
        TotpGuard("JBSWY3DPEHPK3PXP")  # 80-bit, pyotp only warns
        raise AssertionError("short secret accepted")
    except ValueError:
        pass
    g = TotpGuard(secret)
    wrong = "000000" if raw.at(ts) != "000000" else "111111"
    for _ in range(5):
        assert g.verify_once(wrong, for_time=ts) is False
    assert g.verify_once(raw.at(ts), for_time=ts) is False

    print("4/4 passed")


if __name__ == "__main__":
    _tests()
