# jd/tenacity 学习笔记（2026-12-28 每小时学习）

仓库：https://github.com/jd/tenacity ，8,853 stars / 441 forks，Apache-2.0，pip 实测 9.2.1。Python 通用重试库（retrying 的 fork）。

## 核心机制
- 三个正交策略组合：`stop`（stop_after_attempt / stop_after_delay / stop_before_delay，可用 `|` 组合）、`wait`（wait_fixed / wait_random / wait_exponential / wait_random_exponential 抖动 / wait_chain / wait_exception 按异常决定等待，可用 `+` 叠加）、`retry`（retry_if_exception_type / retry_if_result / retry_if_exception_message，可组合）。
- 源码 `tenacity/wait.py`：wait 策略都是 `__call__(retry_state) -> float`，wait_combine 求和、wait_chain 按 attempt_number 取段（耗尽后用最后一段）；wait_exception 把异常传给谓词——典型用法是 429 时读 `Retry-After` 头决定等多久。
- 还有协程重试、上下文管理器重试代码块、主动 `raise TryAgain`。

## 坑
- **裸 `@retry` 默认无限重试且不等待**——生产代码必须同时给 stop + wait + retry 条件，否则接口挂了就死循环打爆对方。
- 默认最终抛 `RetryError` 包住真异常，`reraise=True` 才把原异常抛出来，排查友好。
- 重试发布类 POST 有重复发布风险：第一次其实发成功、只是响应丢了，重试就发两遍。要带去重键或先查后发（练习里用 dedup_key 模拟服务端去重）。
- 4xx 客户端错误（参数错/鉴权/违规）重试多少次都一样，应快速失败，只重试 429/5xx/超时/连接错误。

## 练习
`retry_post_practice.py`：发布接口安全重试策略，4/4 测试过——503 两次后成功、400 不重试直接抛、429(Retry-After)+超时丢响应靠去重键只发一条、持续 500 停在 4 次且 reraise 原异常。

## 用到 pp 哪件事
小红书/Telegram/TikTok 发布、GitHub 上传、行情/RSS 拉取这些会抖的调用统一套这套策略：只重试瞬时错误、指数退避+抖动、429 听 Retry-After、发布带去重防重复发。之前 push-files 通道中断靠手动换通道，以后脚本里先自动重试再上报。
