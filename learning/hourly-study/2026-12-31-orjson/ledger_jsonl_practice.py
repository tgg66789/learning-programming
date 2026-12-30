"""orjson 护栏版台账 JSONL 写入练习（ijl/orjson 3.13.0 实测）。

坑（全部实测）：
- dumps 返回 bytes 不是 str；中文直接 UTF-8 不转义。
- NaN/Infinity dumps 静默变成 null（数据丢失不报错），loads 反而严格拒绝。
- naive datetime 直接序列化成无时区字符串；OPT_NAIVE_UTC 会把本地时间冒充 UTC。
- Decimal 不原生支持；default 必须对未知类型抛错，否则隐式 None 变 null。
- int 默认 64 位，给 JS 消费要 OPT_STRICT_INTEGER 限 53 位。
- 重复键 loads 后者覆盖前者，不报错。
"""
import datetime
import decimal
import math

import orjson

OPTS = orjson.OPT_SORT_KEYS | orjson.OPT_APPEND_NEWLINE | orjson.OPT_UTC_Z | orjson.OPT_STRICT_INTEGER


def _default(obj):
    if isinstance(obj, decimal.Decimal):
        return str(obj)  # 金额保精确字符串，不转 float
    raise TypeError(f"not serializable: {type(obj).__name__}")


def _guard(obj, path="$"):
    """递归拦截 orjson 会静默吞掉的东西：NaN/Inf、naive datetime。"""
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError(f"{path}: non-finite float {obj!r} would silently become null")
    if isinstance(obj, datetime.datetime) and obj.tzinfo is None:
        raise ValueError(f"{path}: naive datetime, attach tzinfo first")
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise ValueError(f"{path}: non-str key {k!r}")
            _guard(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            _guard(v, f"{path}[{i}]")
    return obj


def ledger_line(record: dict) -> bytes:
    """一条台账记录 -> 一行确定性 JSONL bytes（键排序，可直接 diff/对账）。"""
    return orjson.dumps(_guard(record), default=_default, option=OPTS)


def test_sorted_jsonl_bytes_and_decimal():
    line = ledger_line({
        "symbol": "BTC", "amount": decimal.Decimal("1255.00"),
        "ts": datetime.datetime(2026, 12, 31, 4, 19, tzinfo=datetime.timezone.utc),
        "note": "砥砺前行",
    })
    assert isinstance(line, bytes) and line.endswith(b"\n")
    assert line.index(b'"amount"') < line.index(b'"note"') < line.index(b'"symbol"') < line.index(b'"ts"')
    back = orjson.loads(line)
    assert back["amount"] == "1255.00" and back["ts"] == "2026-12-31T04:19:00Z"
    assert "砥砺前行".encode() in line  # UTF-8 原样，不 \u 转义


def test_nonfinite_and_naive_rejected_not_nulled():
    # 裸 orjson：NaN 静默变 null —— 这正是护栏要拦的
    assert orjson.dumps({"pnl": float("nan")}) == b'{"pnl":null}'
    for bad in ({"pnl": float("nan")}, {"x": [float("inf")]},
                {"ts": datetime.datetime(2026, 12, 31, 4, 19)}):
        try:
            ledger_line(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"should reject {bad!r}")
    # loads 严格：非法 JSON 的 NaN 直接抛错
    try:
        orjson.loads(b'{"x":NaN}')
    except orjson.JSONDecodeError:
        pass
    else:
        raise AssertionError("loads should reject NaN")


def test_strict_integer_and_unknown_type():
    assert orjson.dumps(2**60) == b"1152921504606846976"  # 默认 64 位
    for bad in ({"id": 2**60}, {"tags": {"a", "b"}}, {1: "a"}):
        try:
            ledger_line(bad)
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"should reject {bad!r}")


def test_duplicate_keys_last_wins_documented():
    # 外部 JSON 重复键不报错、后者覆盖：入库前不能指望解析器帮你发现
    assert orjson.loads(b'{"views":100,"views":0}') == {"views": 0}


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)}/{len(tests)} passed")
