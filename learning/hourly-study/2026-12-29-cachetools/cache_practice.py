#!/usr/bin/env python3
"""cachetools 练习: 行情/热点抓取的 TTL 缓存层。

学到的坑(全部实测):
- TTL 从写入算, 访问不续期(非滑动); 重写同键才续期。
- @cached 返回同一可变对象引用, 调用方改了会污染缓存 -> 返回副本。
- 异常不进缓存(下次重试会真调), None 会进缓存。
- 默认 hashkey 里 1 == True 撞键, typedkey 区分类型。
- 不可哈希参数直接 TypeError, 入参先归一成字符串键。
"""
import copy
from cachetools import LRUCache, TTLCache, cached
from cachetools.keys import typedkey


def make_price_fetcher(fetch, ttl=30, maxsize=128, timer=None):
    """fetch(symbol)->dict; 30 秒内同币种只真抓一次, 返回副本防污染。"""
    kwargs = {"timer": timer} if timer else {}
    cache = TTLCache(maxsize=maxsize, ttl=ttl, **kwargs)

    @cached(cache=cache, key=lambda symbol: typedkey(symbol.strip().upper()), info=True)
    def _get(symbol):
        return fetch(symbol.strip().upper())

    def get(symbol):
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError(f"bad symbol: {symbol!r}")
        return copy.deepcopy(_get(symbol))

    get.cache_info = _get.cache_info
    get.cache_clear = _get.cache_clear
    return get


def test_ttl_no_sliding():
    now = [0.0]
    calls = []
    get = make_price_fetcher(lambda s: calls.append(s) or {"px": len(calls)},
                             ttl=10, timer=lambda: now[0])
    assert get("btc")["px"] == 1
    now[0] = 9
    assert get(" BTC ")["px"] == 1 and len(calls) == 1  # 归一键+命中
    now[0] = 11  # 访问不续期: t=9 访问过, t=11 照样过期
    assert get("btc")["px"] == 2 and len(calls) == 2


def test_mutable_and_exception():
    calls = [0]
    def flaky(s):
        calls[0] += 1
        if calls[0] == 1:
            raise ConnectionError("429")
        return {"tags": ["hot"]}
    get = make_price_fetcher(flaky)
    try:
        get("ETH")
        raise AssertionError("should raise")
    except ConnectionError:
        pass
    a = get("ETH")          # 异常没进缓存, 这次真重试
    a["tags"].append("polluted")
    assert get("ETH")["tags"] == ["hot"]  # 副本防污染
    assert calls[0] == 2


def test_typedkey_and_bad_input():
    @cached(cache={}, key=typedkey)
    def by_flag(x):
        return type(x).__name__
    assert by_flag(1) == "int" and by_flag(True) == "bool"  # 默认 hashkey 会撞
    get = make_price_fetcher(lambda s: {})
    for bad in ("", "  ", None, ["BTC"]):
        try:
            get(bad)
            raise AssertionError(f"should reject {bad!r}")
        except ValueError:
            pass


def test_lru_eviction_and_info():
    cache = LRUCache(maxsize=2)
    @cached(cache=cache, info=True)
    def headline(topic):
        return topic.upper()
    headline("btc"); headline("eth"); headline("btc")  # btc 变最近使用
    headline("gold")                                    # 挤掉 eth
    assert set(cache.keys()) == {("btc",), ("gold",)}
    info = headline.cache_info()
    assert (info.hits, info.misses, info.currsize) == (1, 3, 2)


if __name__ == "__main__":
    for fn in (test_ttl_no_sliding, test_mutable_and_exception,
               test_typedkey_and_bad_input, test_lru_eviction_and_info):
        fn()
        print("PASS", fn.__name__)
    print("4/4 passed")
