"""diskcache 练习:跨重启持久缓存的护栏版封装。

实测坑(5.6.4):
- get 缺失与存了 None 都返 None,分不清 -> sentinel 默认值。
- 过期 key 还在 len/iterkeys 里,get 返 None 但行不删,要 expire() 清。
- size_limit 含 sqlite 开销(基线约 32KB),设太小会静默把全部条目淘汰,不报错。
- touch() 能续期(滑动过期),与 cachetools TTL 不续期不同,别混。
"""
import tempfile
import time

from diskcache import Cache

MISSING = object()
MIN_SIZE_LIMIT = 1_000_000  # 低于此值基线开销占比过大,拒绝


class PersistentCache:
    def __init__(self, directory, size_limit=100_000_000):
        if size_limit < MIN_SIZE_LIMIT:
            raise ValueError(f"size_limit={size_limit} 太小,会被 sqlite 基线开销吃光并静默淘汰全部")
        self.cache = Cache(directory, size_limit=size_limit, statistics=True)

    def get_or_fetch(self, key, fetch, ttl):
        value = self.cache.get(key, default=MISSING)
        if value is not MISSING:
            return value, True
        value = fetch()
        if value is None:
            raise ValueError("fetch 返回 None 不入缓存,避免与缺失混淆/缓存空结果")
        self.cache.set(key, value, expire=ttl)
        return value, False

    def purge_expired(self):
        return self.cache.expire()

    def close(self):
        self.cache.close()


def test_persistence_across_reopen():
    d = tempfile.mkdtemp()
    c = PersistentCache(d)
    v, hit = c.get_or_fetch("BTC", lambda: {"last": 87000}, ttl=60)
    assert (v, hit) == ({"last": 87000}, False)
    c.close()
    c2 = PersistentCache(d)  # 模拟进程重启
    v, hit = c2.get_or_fetch("BTC", lambda: {"last": 1}, ttl=60)
    assert hit and v["last"] == 87000
    c2.close()


def test_none_and_missing_distinguished():
    c = PersistentCache(tempfile.mkdtemp())
    assert c.cache.get("nope") is None  # 默认分不清
    c.cache.set("stored-none", None)
    assert c.cache.get("stored-none", default=MISSING) is None
    assert c.cache.get("nope", default=MISSING) is MISSING
    try:
        c.get_or_fetch("empty", lambda: None, ttl=60)
        raise AssertionError("None 结果应被拦截")
    except ValueError:
        pass
    c.close()


def test_expired_rows_need_purge():
    c = PersistentCache(tempfile.mkdtemp())
    c.cache.set("old", 1, expire=0.1)
    c.cache.set("keep", 2)
    time.sleep(0.2)
    assert c.cache.get("old", default=MISSING) is MISSING
    assert len(c.cache) == 2  # 过期行还在,不能拿 len 当有效条数
    assert c.purge_expired() == 1
    assert len(c.cache) == 1
    c.close()


def test_small_size_limit_rejected_and_stats():
    try:
        PersistentCache(tempfile.mkdtemp(), size_limit=2000)
        raise AssertionError("过小 size_limit 应被拦截")
    except ValueError:
        pass
    c = PersistentCache(tempfile.mkdtemp())
    c.get_or_fetch("k", lambda: "v", ttl=60)
    c.get_or_fetch("k", lambda: "v2", ttl=60)
    hits, misses = c.cache.stats()
    assert (hits, misses) == (1, 1)
    c.close()


if __name__ == "__main__":
    test_persistence_across_reopen()
    test_none_and_missing_distinguished()
    test_expired_rows_need_purge()
    test_small_size_limit_rejected_and_stats()
    print("4/4 passed")
