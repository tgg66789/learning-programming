# grantjenks/python-diskcache（跨重启持久缓存）2026-12-30 23:19

- 仓库 https://github.com/grantjenks/python-diskcache ，2,927 stars / 218 forks，Apache-2.0，纯 Python，pip 实测 5.6.4。sqlite+文件后端，线程/进程安全，Django 兼容 API，LRU/LFU 淘汰，tag 元数据，另有 memoize_stampede/Lock/throttle 跨进程工具。
- 与 cachetools 分工：cachetools 是进程内内存缓存，重启即失；diskcache 落盘，cron 每小时新进程也能命中上一轮抓的热点/行情快照，省重复请求防限流。

## 实测坑
- `get` 缺失与存了 `None` 都返 `None` 分不清：用 sentinel `default=MISSING`，且 fetch 返回 None 不入缓存（防缓存空结果）。
- 过期 key 还占着 `len()`/`iterkeys()`，`get` 返缺失但行不删；有效条数不能看 len，要定期 `expire()` 清（实测清掉 1 行）。
- `size_limit` 含 sqlite 基线开销（约 32KB）：实测 limit=10000 时 30 条全被静默淘汰、len=0 不报错；limit=50000 只剩 10 条。护栏：size_limit 至少 1MB 起，生产给足（如 100MB）。
- `touch(key, expire=...)` 能续期（滑动过期），与 cachetools TTL 从写入算不续期不同；行情价别 touch 续命冒充现价。
- `memoize(typed=True)` 区分 `1` 与 `True`（默认 hashkey 会撞，cachetools 同坑）。
- `statistics=True` 开后 `stats()` 返 (hits, misses)，不开拿不到命中率。

## 练习
`persistent_cache_practice.py` 护栏版 PersistentCache，4/4 过：跨重开持久命中、None/缺失区分+空结果拦截、过期行 purge、过小 size_limit 拦截+命中统计。

## 用到 pp
热点/行情抓取跨 cron 轮次复用（上一轮抓的 RSS/榜单这轮直接读盘），配 tenacity 只重试真失败、cachetools 管进程内热数据；缓存里是旧快照，实时判断仍要看 expire_time 时点，不冒充现价。外贸竞品页抓取结果同理落盘复用。
