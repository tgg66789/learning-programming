"""itsdangerous practice: signed, expiring quote-download link tokens.

Use case: send a customer a link token for a quote/invoice download.
Server verifies signature + age; no DB row needed for the token itself.
Key lesson: signing != encryption -- payload is readable by anyone.
"""
import base64
import time

from itsdangerous import (
    BadSignature,
    SignatureExpired,
    URLSafeTimedSerializer,
)

SECRET = "demo-secret-not-for-production"
quote_links = URLSafeTimedSerializer(SECRET, salt="quote-download")
admin_links = URLSafeTimedSerializer(SECRET, salt="admin-action")


def make_quote_token(quote_id: str, customer: str) -> str:
    return quote_links.dumps({"quote_id": quote_id, "customer": customer})


def read_quote_token(token: str, max_age_seconds: int = 7 * 24 * 3600) -> dict:
    return quote_links.loads(token, max_age=max_age_seconds)


def test_roundtrip_and_payload_is_readable():
    token = make_quote_token("Q-2026-001", "acme")
    assert read_quote_token(token) == {"quote_id": "Q-2026-001", "customer": "acme"}
    # Signing is NOT encryption: anyone can base64-decode the payload part.
    payload = token.split(".")[0]
    decoded = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
    assert b"Q-2026-001" in decoded  # never put secrets/prices you must hide


def test_tamper_and_wrong_salt_rejected():
    token = make_quote_token("Q-2026-001", "acme")
    tampered = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
    for bad in (tampered,):
        try:
            read_quote_token(bad)
            raise AssertionError("tampered token accepted")
        except BadSignature:
            pass
    # Same secret, different salt = different purpose, must not cross-verify.
    try:
        admin_links.loads(token, max_age=3600)
        raise AssertionError("cross-salt token accepted")
    except BadSignature:
        pass


def test_expiry_and_secret_rotation():
    token = make_quote_token("Q-2026-002", "beta")
    time.sleep(2.2)  # timestamps are whole seconds; age must exceed max_age
    try:
        read_quote_token(token, max_age_seconds=1)
        raise AssertionError("expired token accepted")
    except SignatureExpired:
        pass
    # Rotation pitfall (verified): the LAST key in the list signs new
    # tokens; earlier keys are fallbacks for verifying old ones.
    rotated = URLSafeTimedSerializer(
        [SECRET, "new-secret"], salt="quote-download"
    )
    assert rotated.loads(token, max_age=3600)["quote_id"] == "Q-2026-002"
    fresh = rotated.dumps({"quote_id": "Q-2026-003", "customer": "gamma"})
    try:
        read_quote_token(fresh)  # old-secret-only verifier rejects new tokens
        raise AssertionError("new-secret token verified with old secret only")
    except BadSignature:
        pass


if __name__ == "__main__":
    test_roundtrip_and_payload_is_readable()
    test_tamper_and_wrong_salt_rejected()
    test_expiry_and_secret_rotation()
    print("3/3 tests passed")
