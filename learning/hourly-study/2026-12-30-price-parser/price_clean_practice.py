"""price-parser 练习：竞品/供应商价格文本清洗，带护栏不静默猜。

实测坑（price-parser 0.5.1）：
- "$140.600" 默认猜成 Decimal('140600')，和 140.600 差 1000 倍；
  知道 locale 时必须显式传 decimal_separator。
- "was $99 now $79" 取第一个（旧价），区间 "1,000 - 2,000 USD" 取低端。
- "- $5.00" 负号被吞，变正数。
- "$"/"¥" 符号本身分不清 USD/AUD、CNY/JPY，currency 是原文符号不是 ISO 码。
- "Free" -> 0 且 currency=None；"50% OFF"/"" -> amount=None（不编造，这点好）。

护栏：多价格/区间/负数/歧义千分位/歧义符号无提示，一律大声报错，
不让错误价格进报价对比表。金额全程 Decimal，不用 amount_float。
"""
import re
from decimal import Decimal

from price_parser import Price

SYMBOL_TO_ISO = {"€": "EUR", "£": "GBP", "CN¥": "CNY", "US$": "USD", "Rp": "IDR"}
AMBIGUOUS = {"$", "¥", "￥"}  # 必须靠 currency_hint_code 定 ISO
ISO_CODES = {"USD", "EUR", "GBP", "CNY", "JPY", "IDR", "AUD", "HKD"}


class PriceReject(ValueError):
    pass


def clean_price(text, currency_hint_code=None, decimal_separator=None):
    if not text or not text.strip():
        raise PriceReject("empty price text")
    t = text.strip()
    if re.search(r"-\s*[$€£¥￥]?\s*\d", t) and not re.search(r"\d\s*-\s*\d", t):
        raise PriceReject(f"negative price not accepted: {text!r}")
    if re.search(r"\d[\d.,]*\s*[-~–]\s*[$€£¥￥]?\s*\d", t):
        raise PriceReject(f"price range, pick a bound explicitly: {text!r}")
    if len(re.findall(r"[$€£¥￥]", t)) > 1:
        raise PriceReject(f"multiple prices in one string: {text!r}")
    # 单个分隔符 + 恰好 3 位尾数：千分位还是小数位猜不得（如 140.600）
    if decimal_separator is None and re.search(r"(?<!\d)\d{1,3}[.,]\d{3}(?!\d)", t) \
            and not re.search(r"\d[.,]\d{3}[.,]\d", t):
        raise PriceReject(f"ambiguous separator, pass decimal_separator: {text!r}")

    p = Price.fromstring(t, decimal_separator=decimal_separator)
    if p.amount is None:
        raise PriceReject(f"no amount extracted: {text!r}")
    if p.amount == 0:
        raise PriceReject(f"zero/free price needs manual confirm: {text!r}")

    cur = p.currency
    if cur in ISO_CODES:
        iso = cur
    elif cur in SYMBOL_TO_ISO:
        iso = SYMBOL_TO_ISO[cur]
    elif cur in AMBIGUOUS:
        if currency_hint_code not in ISO_CODES:
            raise PriceReject(f"ambiguous symbol {cur!r}, pass currency_hint_code")
        iso = currency_hint_code
    elif cur is None and currency_hint_code in ISO_CODES:
        iso = currency_hint_code
    else:
        raise PriceReject(f"unmapped currency {cur!r}")
    return {"amount": p.amount, "currency": iso, "raw": t}


def expect_reject(fn, label):
    try:
        fn()
    except PriceReject:
        return
    raise AssertionError(f"should reject: {label}")


def test_us_eu_formats():
    assert clean_price("Price: $1,234.56", currency_hint_code="USD") == {
        "amount": Decimal("1234.56"), "currency": "USD", "raw": "Price: $1,234.56"}
    assert clean_price("1.234,56 €")["amount"] == Decimal("1234.56")
    assert clean_price("22,90 €")["currency"] == "EUR"
    assert clean_price("CN¥ 88.00")["currency"] == "CNY"
    print("ok1 US/EU formats -> Decimal + ISO")


def test_ambiguous_separator():
    expect_reject(lambda: clean_price("$140.600", currency_hint_code="USD"), "140.600 guess")
    got = clean_price("$140.600", currency_hint_code="USD", decimal_separator=".")
    assert got["amount"] == Decimal("140.600")
    got = clean_price("140.600 €", decimal_separator=",")
    assert got["amount"] == Decimal("140600")
    print("ok2 ambiguous 140.600 rejected unless locale given (1000x trap)")


def test_multi_range_negative():
    expect_reject(lambda: clean_price("was $99 now $79", currency_hint_code="USD"), "was/now")
    expect_reject(lambda: clean_price("1,000 - 2,000 USD"), "range")
    expect_reject(lambda: clean_price("- $5.00", currency_hint_code="USD"), "negative")
    print("ok3 multi-price/range/negative rejected, not silently first/low/positive")


def test_ambiguous_symbol_and_none():
    expect_reject(lambda: clean_price("¥1,234.00"), "yen no hint")
    assert clean_price("¥1,234.00", currency_hint_code="JPY")["currency"] == "JPY"
    expect_reject(lambda: clean_price("50% OFF"), "percent")
    expect_reject(lambda: clean_price("Free"), "free")
    expect_reject(lambda: clean_price(""), "empty")
    print("ok4 ambiguous ¥ needs hint; percent/free/empty rejected")


if __name__ == "__main__":
    test_us_eu_formats()
    test_ambiguous_separator()
    test_multi_range_negative()
    test_ambiguous_symbol_and_none()
    print("ALL 4/4 PASS")
