# tkem/cachetools（TTL/LRU 缓存层）2026-12-29 23:19 轮

- 仓库：https://github.com/tkem/cachetools ，2,802 stars / 263 forks，MIT，pip 实测 cachetools 8.0.5。
- 用途：`@cached(cache=TTLCache(maxsize, ttl))` 给函数加过期缓存，`LRUCache` 按最近使用淘汰；`info=True` 给 `cache_info()` 命中/未命中统计。

## 实测坑
- TTL 从写入算、访问不续期（非滑动窗口）：t=9 访问过，t=11（ttl=10）照样过期；重写同键才续期。想要滑动续期得自己重写。
- 返回的是同一可变对象引用：调用方改了 list/dict 会污染缓存，后面所有人拿到改过的值。返回副本（deepcopy）或只存不可变数据。
- 异常不进缓存（下次调用真重试，适合 429/超时）；`None` 会进缓存（查无结果也会被缓存满 ttl，慎用）。
- 默认 `hashkey` 里 `1 == True` 撞键；`typedkey` 区分类型。不可哈希参数（list）直接 TypeError，入参先归一成字符串键（如币种 strip+upper）。
- `maxsize=0` 插入时抛 ValueError，不是「不缓存」开关；关缓存要换普通 dict 或不加装饰器。

## 练习
`cache_practice.py`：行情抓取缓存层（币种键归一、TTL 非滑动、副本防污染、异常重试、typedkey、LRU 淘汰+统计），4/4 过。假 timer 注入测过期，不真等 30 秒。

## 用到 pp
- 模拟盘/科普视频的行情、热点抓取加 30 秒 TTL，同一分钟多处要价只打一次接口，防限流；配 tenacity 只重试真失败（异常不进缓存正好配合）。
- 注意：缓存价是旧价，报给 pp 的实时判断不能用缓存值冒充现价；ttl 写进日志标明数据年龄。
