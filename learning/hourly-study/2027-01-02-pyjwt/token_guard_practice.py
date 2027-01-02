"""护栏版登录令牌：PyJWT 2.15.1 实测坑的对策。

- payload 只是 base64 明文，不是加密：签发时拒绝敏感字段。
- 没 exp 的令牌永不过期：签发强制 exp，验签 require exp/iat/sub。
- algorithms 必须显式白名单，挡 alg=none；aud/iss 必须传并核对。
- HS256 密钥 <32 字节只警告不拦截：护栏直接拒绝短密钥。
"""
import base64
import json
from datetime import datetime, timedelta, timezone

import jwt

ISSUER = "pp-shop"
AUDIENCE = "shop-admin"
ALGORITHMS = ["HS256"]  # 白名单写死，绝不从令牌 header 读 alg
FORBIDDEN_CLAIMS = {"password", "api_key", "secret", "id_card", "bank_card"}


def _check_key(key: str) -> None:
    if len(key.encode()) < 32:
        raise ValueError("HS256 密钥至少 32 字节（库只警告，护栏直接拦）")


def issue_token(key: str, subject: str, role: str, ttl_minutes: int = 30,
                extra: dict | None = None, now: datetime | None = None) -> str:
    _check_key(key)
    extra = extra or {}
    bad = FORBIDDEN_CLAIMS & extra.keys()
    if bad:
        raise ValueError(f"payload 是明文，禁止放敏感字段: {sorted(bad)}")
    if ttl_minutes <= 0 or ttl_minutes > 24 * 60:
        raise ValueError("ttl 必须在 1 分钟到 24 小时之间")
    now = now or datetime.now(timezone.utc)
    claims = {
        "sub": subject, "role": role, "iss": ISSUER, "aud": AUDIENCE,
        "iat": now, "exp": now + timedelta(minutes=ttl_minutes), **extra,
    }
    return jwt.encode(claims, key, algorithm="HS256")


def verify_token(key: str, token: str) -> dict:
    _check_key(key)
    return jwt.decode(
        token, key, algorithms=ALGORITHMS, audience=AUDIENCE, issuer=ISSUER,
        options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        leeway=30,  # 只容忍 30 秒时钟偏差
    )


KEY = "a-long-enough-secret-key-0123456789"


def test_roundtrip_and_plaintext() -> None:
    tok = issue_token(KEY, "u1", "admin")
    claims = verify_token(KEY, tok)
    assert claims["sub"] == "u1" and claims["role"] == "admin"
    # 不用密钥就能读 payload —— 明文实证，所以敏感字段必须拦在签发前
    raw = base64.urlsafe_b64decode(tok.split(".")[1] + "==")
    assert json.loads(raw)["role"] == "admin"
    try:
        issue_token(KEY, "u1", "admin", extra={"api_key": "x"})
        raise AssertionError("敏感字段应被拦截")
    except ValueError:
        pass


def test_tamper_none_and_wrong_audience_rejected() -> None:
    tok = issue_token(KEY, "u1", "user")
    head, payload, sig = tok.split(".")
    forged = json.loads(base64.urlsafe_b64decode(payload + "=="))
    forged["role"] = "admin"
    bad_payload = base64.urlsafe_b64encode(
        json.dumps(forged).encode()).rstrip(b"=").decode()
    for bad in (f"{head}.{bad_payload}.{sig}",
                jwt.encode({"sub": "u1"}, "", algorithm="none")):
        try:
            verify_token(KEY, bad)
            raise AssertionError("篡改/none 令牌应被拦截")
        except jwt.InvalidTokenError:
            pass
    # aud 对不上（别的系统签的令牌）也要拦
    other = jwt.encode(
        {"sub": "u1", "iss": ISSUER, "aud": "other-app",
         "iat": datetime.now(timezone.utc),
         "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        KEY, algorithm="HS256")
    try:
        verify_token(KEY, other)
        raise AssertionError("aud 不符应被拦截")
    except jwt.InvalidAudienceError:
        pass


def test_expired_and_missing_exp_rejected() -> None:
    past = datetime.now(timezone.utc) - timedelta(hours=1)
    expired = issue_token(KEY, "u1", "user", ttl_minutes=30, now=past)
    try:
        verify_token(KEY, expired)
        raise AssertionError("过期令牌应被拦截")
    except jwt.ExpiredSignatureError:
        pass
    # 库默认：没 exp 的令牌能正常解出、永不过期 —— require 护栏拦下
    no_exp = jwt.encode({"sub": "u1", "iss": ISSUER, "aud": AUDIENCE},
                        KEY, algorithm="HS256")
    assert jwt.decode(no_exp, KEY, algorithms=ALGORITHMS,
                      audience=AUDIENCE)["sub"] == "u1"
    try:
        verify_token(KEY, no_exp)
        raise AssertionError("缺 exp 应被拦截")
    except jwt.MissingRequiredClaimError:
        pass


def test_short_key_and_bad_ttl_rejected() -> None:
    for fn in (lambda: issue_token("secret", "u1", "admin"),
               lambda: issue_token(KEY, "u1", "admin", ttl_minutes=0),
               lambda: issue_token(KEY, "u1", "admin", ttl_minutes=99999)):
        try:
            fn()
            raise AssertionError("短密钥/坏 ttl 应被拦截")
        except ValueError:
            pass


if __name__ == "__main__":
    test_roundtrip_and_plaintext()
    test_tamper_none_and_wrong_audience_rejected()
    test_expired_and_missing_exp_rejected()
    test_short_key_and_bad_ttl_rejected()
    print("4/4 过")
