"""外贸客户电话清洗: daviddrysdale/python-phonenumbers 练习。

规则(实测):
- parse() 成功 != 号码有效: 短号/错号也能 parse,必须再查 is_valid_number。
- is_possible_number 只查长度,长度对但号段不存在时 possible=True/valid=False,
  入库/发 WhatsApp 前以 valid 为准。
- 没有 + 国际前缀就必须给 default_region,否则抛 NumberParseException。
- E164 格式不带分机号,extension 要单独保存,否则客户分机丢了。
"""
import phonenumbers
from phonenumbers import PhoneNumberFormat, PhoneNumberType

_TYPE_NAMES = {
    PhoneNumberType.MOBILE: "mobile",
    PhoneNumberType.FIXED_LINE: "fixed_line",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "fixed_or_mobile",
    PhoneNumberType.TOLL_FREE: "toll_free",
    PhoneNumberType.VOIP: "voip",
}


def normalize_lead_phone(raw: str, default_region: str | None = None) -> dict:
    """清洗一条客户电话;无效直接抛 ValueError,不静默入库。"""
    try:
        number = phonenumbers.parse(raw, default_region)
    except phonenumbers.NumberParseException as exc:
        raise ValueError(f"unparseable phone: {raw!r} ({exc})") from exc
    if not phonenumbers.is_valid_number(number):
        possible = phonenumbers.is_possible_number(number)
        raise ValueError(
            f"invalid phone: {raw!r} (possible_length={possible}, valid=False)"
        )
    e164 = phonenumbers.format_number(number, PhoneNumberFormat.E164)
    return {
        "e164": e164,
        "whatsapp_digits": e164.lstrip("+"),  # wa.me 链接用纯数字
        "region": phonenumbers.region_code_for_number(number),
        "type": _TYPE_NAMES.get(phonenumbers.number_type(number), "other"),
        "extension": number.extension or None,  # E164 不含分机,单独存
    }


def test_international_and_local_formats() -> None:
    us = normalize_lead_phone("+1 415-555-2671")
    assert us["e164"] == "+14155552671" and us["region"] == "US"
    assert us["whatsapp_digits"] == "14155552671"
    # 本地格式必须带国家:澳洲 0412... + AU -> +61...
    au = normalize_lead_phone("0412 345 678", default_region="AU")
    assert au["e164"] == "+61412345678" and au["type"] == "mobile"
    gb = normalize_lead_phone("+44 20 7946 0958")
    assert gb["region"] == "GB" and gb["type"] == "fixed_line"


def test_parse_ok_but_invalid_rejected() -> None:
    # 长度可能但号段不存在: possible=True, valid=False,必须拦
    n = phonenumbers.parse("+86 123 4567 8901", None)
    assert phonenumbers.is_possible_number(n) is True
    assert phonenumbers.is_valid_number(n) is False
    for bad, region in [("+86 123 4567 8901", None), ("123", "US"),
                        ("+1 415-555-267", None)]:
        try:
            normalize_lead_phone(bad, region)
        except ValueError:
            pass
        else:
            raise AssertionError(f"should reject {bad!r}")


def test_missing_region_and_bad_country_code() -> None:
    for bad in ["4155552671", "+999 12345"]:  # 无+无国家 / 不存在国码
        try:
            normalize_lead_phone(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"should reject {bad!r}")


def test_extension_preserved_separately() -> None:
    lead = normalize_lead_phone("+1 415-555-2671 ext. 123")
    assert lead["e164"] == "+14155552671"  # E164 不带分机
    assert lead["extension"] == "123"


if __name__ == "__main__":
    test_international_and_local_formats()
    test_parse_ok_but_invalid_rejected()
    test_missing_region_and_bad_country_code()
    test_extension_preserved_separately()
    print("4/4 passed")
