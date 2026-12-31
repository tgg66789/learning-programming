"""croniter 练习：护栏版 cron 下一次运行计算。

实测坑（croniter 8.0.1）：
1. get_next 不含 base 本身：base 正好在触发点，返回的是下一轮。
   任务刚跑完查"下一次"没问题；查"现在该不该跑"要用 get_prev 对比。
2. 日/星期默认 OR（标准 cron）：'24 19 1 * wed' = 每月1号 OR 每周三，
   不是"1号且周三"。要 AND 必须显式 day_or=False。
3. is_valid 默认只查单字段范围：'0 0 31 2 *'（2月31号）默认 True，
   strict=True 才跨字段拦截。坏表达式构造时抛 CroniterBadCronError。
4. 6 字段表达式不加 second_at_beginning=True 时实测每秒触发一次
   （'*/20 * * * * *' 从 00:00:05 给出 06、07、08…），
   不是报错也不是秒级 cron。护栏：只收 5 字段，秒级需求显式传参。
5. DST：春跳不存在的 02:30 被顺延到 03:00（不跳过整天）；
   秋回 01:30 触发两次（墙钟相同、UTC 偏移不同），
   按墙钟去重的台账会把第二次误判成重复。
6. naive datetime 不报错、按本地墙钟算；跨时区排期必须传 aware。
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from croniter import croniter, CroniterBadCronError


def next_runs(expr: str, base: datetime, n: int = 3, *, day_or: bool = True):
    """返回 base 之后 n 次触发（aware datetime 列表）。

    护栏：base 必须 aware；只收 5 字段；strict 跨字段校验，
    不可能日期（如 2 月 31 号）在配置期就报错，不等到永不触发。
    """
    if base.tzinfo is None:
        raise ValueError("base 必须是 aware datetime，naive 会静默按墙钟算")
    if len(expr.split()) != 5:
        raise ValueError(f"只收 5 字段 cron，收到 {expr!r}；"
                         "6 字段不加 second_at_beginning 会每秒触发")
    if not croniter.is_valid(expr, strict=True):
        raise ValueError(f"cron 表达式不合法或日期不可能: {expr!r}")
    it = croniter(expr, base, day_or=day_or)
    return [it.get_next(datetime) for _ in range(n)]


def test_daily_and_exclusive_base():
    tz = ZoneInfo("Asia/Shanghai")
    base = datetime(2026, 12, 31, 5, 19, tzinfo=tz)
    # 每小时 :19 学习轮
    assert next_runs("19 * * * *", base, 2) == [
        datetime(2026, 12, 31, 6, 19, tzinfo=tz),
        datetime(2026, 12, 31, 7, 19, tzinfo=tz),
    ]
    # base 正好在触发点 -> 返回下一轮，不含自身
    on = datetime(2026, 12, 31, 19, 24, tzinfo=tz)
    assert next_runs("24 19 * * *", on, 1) == [
        datetime(2027, 1, 1, 19, 24, tzinfo=tz)]


def test_day_or_semantics():
    tz = ZoneInfo("Asia/Shanghai")
    base = datetime(2026, 12, 30, 0, 0, tzinfo=tz)  # 周三
    # 默认 OR：每月1号 OR 每周三 -> 12-30(周三)、01-01(1号)、01-06(周三)
    got = next_runs("24 19 1 * wed", base, 3)
    assert [d.day for d in got] == [30, 1, 6], got
    # day_or=False：1号且周三 -> 2027-04-01 是周四…找第一个周三的1号
    got_and = next_runs("24 19 1 * wed", base, 1, day_or=False)
    assert got_and[0].day == 1 and got_and[0].weekday() == 2, got_and


def test_validation_guards():
    tz = ZoneInfo("Asia/Shanghai")
    base = datetime(2026, 12, 31, 5, 19, tzinfo=tz)
    # 默认 is_valid 放行 2 月 31 号，护栏 strict 拦截
    assert croniter.is_valid("0 0 31 2 *") is True
    for bad in ["0 0 31 2 *", "99 * * * *", "*/20 * * * * *"]:
        try:
            next_runs(bad, base)
            raise AssertionError(f"应拦截 {bad}")
        except ValueError:
            pass
    # naive base 拦截
    try:
        next_runs("19 * * * *", datetime(2026, 12, 31, 5, 19))
        raise AssertionError("应拦截 naive")
    except ValueError:
        pass
    # 原生坏表达式异常类型
    try:
        croniter("99 * * * *", base)
        raise AssertionError("应抛 CroniterBadCronError")
    except CroniterBadCronError:
        pass


def test_dst_edges():
    ny = ZoneInfo("America/New_York")
    # 春跳 2026-03-08 02:30 不存在 -> 顺延 03:00 EDT，不跳过
    got = next_runs("30 2 * * *", datetime(2026, 3, 7, 12, 0, tzinfo=ny), 2)
    assert (got[0].day, got[0].hour, got[0].minute) == (8, 3, 0), got
    assert got[0].utcoffset() == timedelta(hours=-4)
    assert (got[1].day, got[1].hour, got[1].minute) == (9, 2, 30), got
    # 秋回 2026-11-01 01:30 触发两次：墙钟相同、偏移 -4/-5
    got = next_runs("30 1 * * *", datetime(2026, 10, 31, 12, 0, tzinfo=ny), 2)
    assert got[0].replace(tzinfo=None) == got[1].replace(tzinfo=None)
    assert got[0].utcoffset() == timedelta(hours=-4)
    assert got[1].utcoffset() == timedelta(hours=-5)
    # 同 tzinfo 相减按墙钟算得 0，实际间隔要用 timestamp 差
    assert got[1] - got[0] == timedelta(0)
    assert got[1].timestamp() - got[0].timestamp() == 3600


if __name__ == "__main__":
    test_daily_and_exclusive_base()
    test_day_or_semantics()
    test_validation_guards()
    test_dst_edges()
    print("4/4 过：每日排期+base不含自身、日/星期OR语义、"
          "strict校验+6字段/naive拦截、DST春跳顺延+秋回双触发")
