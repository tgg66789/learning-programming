"""pytest 护栏练习：把发布/报价流水线的检查变成机器闸口。

学到的坑（实测见 notes.md）：
- 函数/文件命名不对 = 静默不收集；没收集到任何测试时退出码 5，
  CI 里必须把非 0 都当失败，不能只看有没有 FAILED 字样。
- parametrize 空参数集默认 skip（源码 structures.py 的
  empty_parameter_set_mark 默认路径），数据文件读空会假绿；
  护栏：参数表先 assert 非空，或配置 empty_parameter_set_mark=fail_at_collect。
- pytest.approx 默认 rel=1e-6，大价格 87000 时容差约 0.087，
  金额对账不能用 approx，用 Decimal 精确比。
- raises(match=) 是 re.search 不是全匹配，特殊字符要 re.escape。
- monkeypatch 改 env/属性自动还原，tmp_path 每测独立目录，
  不污染真实台账和环境。
"""
import os
import re
from decimal import Decimal

import pytest


def quote_total(lines):
    """外贸报价总价：Decimal 精确算，拒绝 float 和空单。"""
    if not lines:
        raise ValueError("quote lines must not be empty")
    total = Decimal("0")
    for qty, price in lines:
        if isinstance(price, float):
            raise TypeError("price must be Decimal/str, not float")
        total += qty * Decimal(str(price))
    return total


def publish_mode():
    """发布开关只认显式 live，缺省 dry-run（防误发）。"""
    return "live" if os.environ.get("PUBLISH_MODE") == "live" else "dry-run"


# 参数表先自检非空，防 parametrize 空集假绿
QUOTE_CASES = [
    ([(2, "10.50")], Decimal("21.00")),
    ([(1, "0.10"), (3, "0.20")], Decimal("0.70")),
    ([(100, "12.55")], Decimal("1255.00")),
]
assert QUOTE_CASES, "parametrize cases must not be empty"


@pytest.mark.parametrize("lines,expected", QUOTE_CASES)
def test_quote_total_exact(lines, expected):
    assert quote_total(lines) == expected


def test_quote_rejects_float_and_empty():
    with pytest.raises(TypeError, match=re.escape("not float")):
        quote_total([(1, 9.99)])
    with pytest.raises(ValueError, match="must not be empty"):
        quote_total([])


def test_publish_mode_defaults_dry_run(monkeypatch):
    monkeypatch.delenv("PUBLISH_MODE", raising=False)
    assert publish_mode() == "dry-run"
    monkeypatch.setenv("PUBLISH_MODE", "live")
    assert publish_mode() == "live"
    # monkeypatch 退出后自动还原，不污染后续测试/真实环境


def test_ledger_write_isolated(tmp_path):
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text('{"id": 1}\n', encoding="utf-8")
    assert ledger.read_text(encoding="utf-8").strip() == '{"id": 1}'
    # tmp_path 是独立临时目录，真实台账不会被测试写脏


def test_approx_tolerance_scales_with_price():
    # approx 默认 rel=1e-6：87000 附近差 0.05 也算过——金额对账禁用
    assert 87000.05 == pytest.approx(87000.00)
    # Decimal 精确比能抓出这 5 分钱
    assert Decimal("87000.05") != Decimal("87000.00")
