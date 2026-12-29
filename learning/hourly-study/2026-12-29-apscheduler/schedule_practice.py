"""APScheduler 3.11.4 练习：定时任务（每小时汇报/定时发布）。

要点（实测）：
- 生产用 3.x；仓库 master 的 v4.0 是 pre-release，README 明说不要上生产。
- misfire_grace_time 默认只有 1 秒：进程卡/重启错过触发点 >1 秒，这轮直接跳过，
  汇报类任务必须显式放大（如 600 秒）。
- coalesce 默认 True（积压多次只补跑一次）、max_instances 默认 1（同任务不并发）。
- scheduler 未 start 前 job 是 pending，coalesce/misfire 等属性访问会 AttributeError。
- 时区显式传 Asia/Shanghai，别靠机器本地时区。
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.jobstores.base import ConflictingIdError

TZ = ZoneInfo("Asia/Shanghai")


def test_cron_next_fire_hourly_at_05():
    # 模拟盘每小时 :05 汇报
    ct = CronTrigger(minute=5, timezone=TZ)
    nxt = ct.get_next_fire_time(None, datetime(2026, 12, 29, 8, 49, tzinfo=TZ))
    assert nxt == datetime(2026, 12, 29, 9, 5, tzinfo=TZ), nxt


def test_interval_anchored_to_start_not_wall_clock():
    # interval 从 start_date 起算，不对齐整点；要整点用 cron
    it = IntervalTrigger(hours=1, start_date=datetime(2026, 12, 29, 8, 49, tzinfo=TZ))
    nxt = it.get_next_fire_time(None, datetime(2026, 12, 29, 9, 50, tzinfo=TZ))
    assert nxt == datetime(2026, 12, 29, 10, 49, tzinfo=TZ), nxt


def test_defaults_and_misfire_guard():
    s = BackgroundScheduler(timezone=TZ)
    j = s.add_job(lambda: None, "cron", minute=5, id="paper-report")
    assert j.pending is True  # 未 start 前属性还没落位
    s.start(paused=True)
    try:
        j = s.get_job("paper-report")
        assert j.coalesce is True
        assert j.misfire_grace_time == 1  # 默认 1 秒：错过即跳过，必须改
        assert j.max_instances == 1
        # 汇报任务：给 10 分钟宽限，重启/卡顿后仍补跑
        j2 = s.add_job(lambda: None, "cron", minute=5, id="paper-report",
                       replace_existing=True, misfire_grace_time=600)
        assert j2.misfire_grace_time == 600
        assert len(s.get_jobs()) == 1
    finally:
        s.shutdown(wait=False)


def test_duplicate_id_rejected():
    s = BackgroundScheduler(timezone=TZ)
    s.add_job(lambda: None, "cron", minute=5, id="daily-post")
    s.start(paused=True)
    try:
        try:
            s.add_job(lambda: None, "cron", minute=5, id="daily-post")
            raise AssertionError("重复 id 应抛 ConflictingIdError")
        except ConflictingIdError:
            pass
    finally:
        s.shutdown(wait=False)


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
    print("all 4 tests passed")
