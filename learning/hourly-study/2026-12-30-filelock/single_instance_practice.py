"""filelock 练习：定时发布任务防重叠（单实例锁）。

场景：中午/晚间发布 cron 若上一轮没跑完又触发一轮，会重复发同一条视频。
用 FileLock(timeout=0) 抢不到就跳过本轮，而不是排队等。
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from filelock import FileLock, Timeout

HOLDER = """
import sys, time
from filelock import FileLock
with FileLock(sys.argv[1]):
    print("held", flush=True)
    time.sleep(3)
"""


def run_publish(lock_path: str) -> str:
    """抢到锁才'发布'；抢不到返回 skipped，不排队。"""
    try:
        with FileLock(lock_path, timeout=0):
            return "published"
    except Timeout:
        return "skipped-already-running"


def main() -> None:
    tmp = Path(tempfile.mkdtemp())
    lock_path = str(tmp / "publish.lock")
    passed = 0

    # 1) 无人占用时正常发布；释放后锁文件仍在（filelock 不删文件，靠 flock 状态）
    assert run_publish(lock_path) == "published"
    assert Path(lock_path).exists(), "锁文件释放后应保留"
    passed += 1
    print("1 ok: 空闲可发布，释放后锁文件保留（勿靠文件存在判断占用）")

    # 2) 另一进程占用时 timeout=0 立即跳过，不等待、不重复发布
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLDER, lock_path],
        stdout=subprocess.PIPE, text=True,
    )
    assert holder.stdout.readline().strip() == "held"
    t0 = time.monotonic()
    assert run_publish(lock_path) == "skipped-already-running"
    assert time.monotonic() - t0 < 1.0, "timeout=0 应立即返回"
    passed += 1
    print("2 ok: 他进程占用时立即跳过（防 cron 重叠重复发布）")

    # 3) 持锁进程退出（模拟崩溃/跑完）后锁自动释放，无需手动清 stale 锁
    holder.wait(timeout=10)
    assert run_publish(lock_path) == "published"
    passed += 1
    print("3 ok: 持锁进程退出后自动释放，无 stale 锁清理问题")

    # 4) 同一 FileLock 对象可重入计数；但新建对象抢同一路径仍被挡（同进程也算）
    lock = FileLock(lock_path, timeout=0)
    with lock:
        with lock:  # 重入，不死锁
            assert lock.is_locked
        assert lock.is_locked, "内层退出后外层仍持锁（计数）"
        assert run_publish(lock_path) == "skipped-already-running"
    assert not lock.is_locked
    passed += 1
    print("4 ok: 同对象重入计数；新对象同路径被挡")

    print(f"ALL {passed}/4 PASSED")


if __name__ == "__main__":
    main()
