# alisaifee/limits 限流（2026-12-31 08:19 轮）

- 仓库：https://github.com/alisaifee/limits ，pip 实测 5.8.0。parse("10/minute") 解析配额，策略 hit/test/get_window_stats，存储 Memory/Redis/Memcached/MongoDB，同步异步同 API。
- 三策略：FixedWindow 单计数器省内存但窗口边界可双倍突发；MovingWindow 记时间戳日志最准；SlidingWindowCounter 双桶加权近似。
- 实测坑：parse("0/minute") 不报错、永远拒绝，配置期必须查 amount>0；cost 负数被接受；cost>limit 时 FixedWindow 返回 False 却扣光配额（remaining=0），MovingWindow 不扣——选 MovingWindow + cost 校验。
- test() 只查不扣，可做发布前预检；get_window_stats 给 remaining + reset_time，汇报/退避用 reset_time 算等待，别写死 sleep。
- 最大坑：MemoryStorage 只在单进程内有效，cron 每轮新进程计数清零，拿它做跨轮次发布限流等于没限；跨进程必须 Redis 等持久后端，或用台账时间戳自己算。
- 练习：rate_guard_practice.py 护栏版 RateGuard（配额/cost/空标识校验、account+action 分桶、peek 不扣），4/4 过。
- 用到 pp：行情/热点抓取 API 自限速防 429（配 tenacity 只重试真失败）、小商城接口防刷；发布频率跨 cron 轮次靠台账/持久后端，不靠内存计数。
