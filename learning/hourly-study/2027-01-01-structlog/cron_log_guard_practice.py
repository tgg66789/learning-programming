"""structlog 护栏版 cron JSON 日志练习（2027-01-01 GitHub 每小时学习）。

实测坑（structlog 26.1.0）：
1. contextvars / bind 里的 api_key 明文进日志，structlog 不自动脱敏。
2. JSONRenderer 默认把 NaN 写成裸 NaN（非法 JSON，严格解析器拒收）。
3. Decimal 被静默 repr 成 "Decimal('1.23')" 字符串，不是数字也不是精确字符串。
4. log.exception() 没有 format_exc_info 处理器时只剩 "exc_info": true，
   traceback 全丢。
5. cache_logger_on_first_use=True 后再 configure，已取到的 logger 仍走旧
   处理器/旧输出，重配不生效——配置必须在取 logger 前一次定死。

护栏：merge_contextvars 之后加脱敏+清洗处理器（顺序决定成败），
Decimal 转精确字符串，NaN/Inf 拒绝落盘（改记字符串标记并保留原事件），
format_exc_info 在 JSONRenderer 之前。
"""
import io
import json
import math
from decimal import Decimal

import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars, merge_contextvars

SENSITIVE = ("key", "token", "secret", "password", "authorization", "cookie")


def guard_processor(logger, method, event_dict):
    """脱敏 + 类型清洗。必须排在 merge_contextvars 之后、JSONRenderer 之前。"""
    for k in list(event_dict):
        lk = str(k).lower()
        if any(s in lk for s in SENSITIVE):
            event_dict[k] = "***REDACTED***"
            continue
        v = event_dict[k]
        if isinstance(v, Decimal):
            event_dict[k] = str(v)  # 精确字符串，不经 float、不留 repr 壳
        elif isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            event_dict[k] = f"INVALID_FLOAT:{v}"  # 拒绝裸 NaN/Inf 进 JSON
    return event_dict


def make_logger(out):
    structlog.configure(
        processors=[
            merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            guard_processor,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(file=out),
        cache_logger_on_first_use=False,  # 练习可重配；生产一次定死
    )
    return structlog.get_logger("cron")


def parse_strict(line):
    def reject(x):
        raise ValueError(f"non-strict JSON constant: {x}")

    return json.loads(line, parse_constant=reject)


def test_redaction_covers_contextvars_and_bind():
    out = io.StringIO()
    log = make_logger(out)
    bind_contextvars(run_id="r1", api_key="SECRET123")
    try:
        log.bind(session_token="tok-abc").info("publish_done", views=123)
    finally:
        clear_contextvars()
    raw = out.getvalue()
    assert "SECRET123" not in raw and "tok-abc" not in raw
    rec = parse_strict(raw.strip())
    assert rec["api_key"] == "***REDACTED***"
    assert rec["session_token"] == "***REDACTED***"
    assert rec["run_id"] == "r1" and rec["views"] == 123 and rec["level"] == "info"
    assert rec["timestamp"].endswith("Z")
    print("PASS redaction covers contextvars + bind, run_id kept")


def test_nan_inf_never_break_json():
    out = io.StringIO()
    log = make_logger(out)
    log.info("ratio_check", ratio=float("nan"), peak=float("inf"))
    rec = parse_strict(out.getvalue().strip())  # 裸 NaN 会在这里抛错
    assert rec["ratio"].startswith("INVALID_FLOAT")
    assert rec["peak"].startswith("INVALID_FLOAT")
    print("PASS NaN/Inf marked, line stays strict JSON")


def test_decimal_exact_string():
    out = io.StringIO()
    log = make_logger(out)
    log.info("rebate", amount=Decimal("1234.50"))
    rec = parse_strict(out.getvalue().strip())
    assert rec["amount"] == "1234.50"  # 不是 "Decimal('1234.50')"，尾零保留
    print("PASS Decimal -> exact string, no repr shell")


def test_exception_keeps_traceback():
    out = io.StringIO()
    log = make_logger(out)
    try:
        1 / 0
    except ZeroDivisionError:
        log.exception("upload_failed")
    rec = parse_strict(out.getvalue().strip())
    assert "ZeroDivisionError" in rec["exception"]
    assert "exc_info" not in rec  # 已被 format_exc_info 消费，不是 true 占位
    print("PASS exception traceback preserved as text")


if __name__ == "__main__":
    test_redaction_covers_contextvars_and_bind()
    test_nan_inf_never_break_json()
    test_decimal_exact_string()
    test_exception_keeps_traceback()
    print("4/4 passed")
