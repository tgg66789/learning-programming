"""外贸客户邮箱清洗：基于 JoshData/python-email-validator 2.4.0。

要点（实测）：
- validate_email 不帮你 strip 首尾空格，带空格直接报 SPACE 错误，入库前自己 strip。
- normalized 是入库/去重用的形式；ascii_email 是 IDNA 编码版（国际域名发信系统不认 Unicode 时用）。
- 默认拒绝引号 local、localhost/无点域名；check_deliverability 查 MX，慢且依赖 DNS，
  批量清洗先关掉语法校验，真正发信前再对新客户开。
- 语法有效 != 邮箱存在、有人看，valid 只证明格式对。
"""
from email_validator import validate_email, EmailNotValidError

# 角色邮箱（info@/sales@ 等）通常是公共邮箱，标记出来方便人工判断是不是决策人
ROLE_LOCALS = {"info", "sales", "support", "admin", "contact", "office", "hello"}


def clean_lead_email(raw: str) -> dict:
    """清洗一条客户邮箱，返回 normalized/ascii/域名/是否角色邮箱；坏邮箱抛 ValueError。"""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("邮箱为空")
    try:
        v = validate_email(raw.strip(), check_deliverability=False)
    except EmailNotValidError as e:
        raise ValueError(str(e)) from e
    return {
        "normalized": v.normalized,
        "ascii_email": v.ascii_email,
        "domain": v.domain,
        "is_role": v.local_part.lower() in ROLE_LOCALS,
        # 去重键：域名大小写不敏感；local 理论上大小写敏感，实务去重统一 casefold
        "dedup_key": v.normalized.casefold(),
    }


def dedup_leads(raw_list):
    """批量清洗+去重，坏邮箱单独收集不中断整批。"""
    seen, good, bad = set(), [], []
    for raw in raw_list:
        try:
            item = clean_lead_email(raw)
        except ValueError as e:
            bad.append((raw, str(e)))
            continue
        if item["dedup_key"] in seen:
            continue
        seen.add(item["dedup_key"])
        good.append(item)
    return good, bad


def _tests():
    # 1. 首尾空格+域名大写：自己 strip 后 normalized 域名小写
    r = clean_lead_email("  Buyer@Example.COM ")
    assert r["normalized"] == "Buyer@example.com", r
    assert r["is_role"] is False

    # 2. 国际域名：normalized 保留 Unicode，ascii_email 是 IDNA 编码
    r = clean_lead_email("test@münchen.de")
    assert r["normalized"] == "test@münchen.de"
    assert r["ascii_email"] == "test@xn--mnchen-3ya.de", r

    # 3. 坏邮箱拦截：双 @、localhost 无点、引号 local 默认拒绝、空
    for bad in ["bad@@x.com", "a@localhost", '"quoted string"@example.com', "  ", None]:
        try:
            clean_lead_email(bad)
            raise AssertionError(f"should reject {bad!r}")
        except ValueError:
            pass

    # 4. 批量去重+角色邮箱标记，坏邮箱不中断
    good, bad = dedup_leads([
        "Sales@acme.com", "sales@ACME.com", "buyer@acme.com", "not-an-email",
    ])
    assert len(good) == 2 and len(bad) == 1, (good, bad)
    assert good[0]["is_role"] is True and good[1]["is_role"] is False

    print("4/4 tests passed")


if __name__ == "__main__":
    _tests()
