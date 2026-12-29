"""Loguru practice: structured JSON logs for a publish/paper-trading pipeline.

Lessons encoded as tests:
1. serialize=True -> one JSON object per line, machine-parseable (no regex).
2. logger.bind(...) attaches context (run_id/platform) to every record.
3. level filter: DEBUG noise dropped when sink level=INFO.
4. diagnose=True leaks local variable VALUES into tracebacks (secrets!);
   production must pass diagnose=False explicitly.
"""
import json
import sys

from loguru import logger


def make_logger(sink, level="DEBUG", diagnose=False):
    logger.remove()  # drop default stderr handler
    logger.add(sink, level=level, serialize=True, diagnose=diagnose,
               backtrace=False, enqueue=False)
    return logger


def test_json_serialize_and_bind():
    lines = []
    log = make_logger(lines.append)
    run = log.bind(run_id="2026-12-29-1049", platform="xiaohongshu")
    run.info("publish ok views={views}", views=136)
    rec = json.loads(lines[0])["record"]
    assert rec["level"]["name"] == "INFO"
    assert rec["message"] == "publish ok views=136"
    assert rec["extra"]["run_id"] == "2026-12-29-1049"
    assert rec["extra"]["platform"] == "xiaohongshu"
    assert rec["time"]["timestamp"] > 0
    print("ok1 json+bind")


def test_level_filter():
    lines = []
    log = make_logger(lines.append, level="INFO")
    log.debug("noisy detail")
    log.warning("rate limited, backing off")
    assert len(lines) == 1
    assert json.loads(lines[0])["record"]["level"]["name"] == "WARNING"
    print("ok2 level filter")


def _boom(secret_token):
    raise ValueError("simulated publish failure")


def test_diagnose_leaks_locals():
    secret = "".join(["SECRET", "_VALUE", "_123"])  # not a literal on the call line
    # diagnose=False: secret value must NOT appear
    lines = []
    log = make_logger(lines.append, diagnose=False)
    try:
        _boom(secret)
    except ValueError:
        log.exception("publish failed")
    assert secret not in lines[0], "secret leaked with diagnose=False"
    # diagnose=True: loguru annotates traceback with variable values -> leaks
    lines2 = []
    log2 = make_logger(lines2.append, diagnose=True)
    try:
        _boom(secret)
    except ValueError:
        log2.exception("publish failed")
    leaked = secret in lines2[0]
    print(f"ok3 diagnose=False clean; diagnose=True leaked={leaked}")
    assert leaked, "expected diagnose=True to annotate locals (documented risk)"


def test_lazy_evaluation():
    lines = []
    log = make_logger(lines.append, level="INFO")
    calls = []
    def expensive():
        calls.append(1)
        return "computed"
    log.opt(lazy=True).debug("detail {}", expensive)
    assert calls == [], "lazy arg evaluated even though DEBUG filtered out"
    log.opt(lazy=True).info("detail {}", expensive)
    assert calls == [1]
    print("ok4 lazy evaluation")


if __name__ == "__main__":
    test_json_serialize_and_bind()
    test_level_filter()
    test_diagnose_leaks_locals()
    test_lazy_evaluation()
    print("ALL 4 TESTS PASSED")
