"""watchdog 护栏版投递目录监听练习。

探针实测坑（watchdog 6.0.0, Linux inotify）：
1. created 在文件写完之前就触发，直接处理会读到半截文件。
2. 一次写入产生 created/opened/modified/closed + 父目录 modified
   一串事件，不去抖会重复处理。
3. handler 回调抛异常会杀死 observer 分发线程（is_alive 变 False），
   之后所有文件静默漏掉，不报错到主线程。
4. recursive 默认 False，子目录文件看不见；监听不存在的目录
   schedule/start 才抛 FileNotFoundError。
护栏：后缀白名单 + 临时后缀黑名单、静默期+大小稳定双确认才回调、
回调异常隔离记账、启动前校验目录存在。
"""
import os
import threading
import time

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

ALLOWED = {".mp4", ".mov"}
TEMP_SUFFIXES = (".part", ".tmp", ".crdownload", ".download")


class DropWatcher:
    def __init__(self, directory, on_ready, quiet_seconds=0.4):
        if not os.path.isdir(directory):
            raise ValueError(f"监听目录不存在: {directory}")
        self.directory = directory
        self.on_ready = on_ready
        self.quiet = quiet_seconds
        self.errors = []
        self._pending = {}          # path -> [last_event_ts, last_size]
        self._lock = threading.Lock()
        self._stop = threading.Event()
        outer = self

        class Handler(FileSystemEventHandler):
            def _note(self, path):
                if path and outer._acceptable(path):
                    with outer._lock:
                        outer._pending[path] = [time.monotonic(), -1]

            def on_created(self, e):
                if not e.is_directory:
                    self._note(e.src_path)

            def on_modified(self, e):
                if not e.is_directory:
                    self._note(e.src_path)

            def on_moved(self, e):
                if not e.is_directory:
                    self._note(e.dest_path)

        self._observer = Observer()
        self._observer.schedule(Handler(), directory, recursive=False)
        self._poller = threading.Thread(target=self._poll, daemon=True)

    @staticmethod
    def _acceptable(path):
        name = os.path.basename(path).lower()
        if name.endswith(TEMP_SUFFIXES):
            return False
        return os.path.splitext(name)[1] in ALLOWED

    def _poll(self):
        while not self._stop.wait(0.1):
            now = time.monotonic()
            ready = []
            with self._lock:
                for path, (ts, last_size) in list(self._pending.items()):
                    try:
                        size = os.path.getsize(path)
                    except OSError:
                        del self._pending[path]
                        continue
                    if now - ts < self.quiet:
                        self._pending[path][1] = size
                    elif size == last_size:
                        ready.append(path)
                        del self._pending[path]
                    else:  # 还在长，重置静默计时
                        self._pending[path] = [now, size]
            for path in ready:
                try:
                    self.on_ready(path)
                except Exception as exc:  # 隔离：不杀监听
                    self.errors.append((path, repr(exc)))

    def start(self):
        self._observer.start()
        self._poller.start()
        return self

    def stop(self):
        self._stop.set()
        self._observer.stop()
        self._observer.join(timeout=5)

    @property
    def alive(self):
        return self._observer.is_alive()


def wait_until(pred, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(0.05)
    return pred()


def test_partial_write_fires_once_when_stable(tmp):
    got = []
    w = DropWatcher(tmp, lambda p: got.append(open(p).read())).start()
    try:
        path = os.path.join(tmp, "video.mp4")
        with open(path, "w") as f:
            f.write("part1-")
            f.flush()
            time.sleep(0.25)          # 还没写完，不应触发
            assert got == [], f"半截文件被处理: {got}"
            f.write("part2")
        assert wait_until(lambda: len(got) == 1), got
        time.sleep(0.6)
        assert got == ["part1-part2"], got   # 只触发一次且内容完整
    finally:
        w.stop()


def test_suffix_filter(tmp):
    got = []
    w = DropWatcher(tmp, lambda p: got.append(os.path.basename(p))).start()
    try:
        for name in ("a.txt", "b.mp4.part", "c.MP4"):
            open(os.path.join(tmp, name), "w").write("x")
        assert wait_until(lambda: got == ["c.MP4"]), got
        time.sleep(0.6)
        assert got == ["c.MP4"], got
    finally:
        w.stop()


def test_callback_error_does_not_kill_watcher(tmp):
    got = []

    def cb(p):
        if "bad" in p:
            raise RuntimeError("boom")
        got.append(os.path.basename(p))

    w = DropWatcher(tmp, cb).start()
    try:
        open(os.path.join(tmp, "bad.mp4"), "w").write("x")
        assert wait_until(lambda: len(w.errors) == 1), w.errors
        assert w.alive
        open(os.path.join(tmp, "good.mp4"), "w").write("x")
        assert wait_until(lambda: got == ["good.mp4"]), got
    finally:
        w.stop()


def test_missing_dir_and_moved_in(tmp):
    try:
        DropWatcher(os.path.join(tmp, "nope"), lambda p: None)
        raise AssertionError("不存在目录应报错")
    except ValueError:
        pass
    got = []
    w = DropWatcher(tmp, lambda p: got.append(os.path.basename(p))).start()
    try:
        staging = os.path.join(tmp, "staging.bin")
        open(staging, "w").write("x")
        os.rename(staging, os.path.join(tmp, "moved.mp4"))
        assert wait_until(lambda: got == ["moved.mp4"]), got
    finally:
        w.stop()


if __name__ == "__main__":
    import tempfile
    tests = [test_partial_write_fires_once_when_stable, test_suffix_filter,
             test_callback_error_does_not_kill_watcher,
             test_missing_dir_and_moved_in]
    for t in tests:
        with tempfile.TemporaryDirectory() as tmp:
            t(tmp)
        print(f"PASS {t.__name__}")
    print(f"{len(tests)}/{len(tests)} 过")
