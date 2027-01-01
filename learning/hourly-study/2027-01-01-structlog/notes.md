# structlog 学习笔记（2027-01-01 13:19 轮）

仓库：https://github.com/hynek/structlog （5,024 stars / 320 forks，MIT/Apache-2.0）
实测版本：26.1.0

## 它解决什么
结构化日志：日志是 dict，经处理器链（processor chain）加工后渲染。
`log.info("publish_done", views=123)` 事件名稳定、字段可机读，
比 f-string 拼日志更适合 cron 流水线事后 grep / 对账 / 告警。
`bind()` 给 logger 绑上下文（如 step=upload），`contextvars` 绑整轮
run_id，处理器顺序决定输出长什么样。

## 实测坑（探针验证）
1. **不自动脱敏**：`bind_contextvars(api_key="SECRET123")` 后每条日志
   明文带密钥。必须自己写脱敏处理器，且排在 `merge_contextvars`
   之后——排前面脱不到 contextvars 合并进来的字段。
2. **NaN 出非法 JSON**：`JSONRenderer` 默认把 NaN 写成裸 `NaN`，
   Python json 能读、严格解析器（JS/Go）拒收。护栏把 NaN/Inf 改记
   `INVALID_FLOAT:...` 字符串。
3. **Decimal 静默 repr**：金额 `Decimal("1.23")` 输出字符串
   `"Decimal('1.23')"`，既不是数字也不是干净字符串。护栏转 `str(v)`
   保精确值和尾零。
4. **exception 默认丢 traceback**：没有 `format_exc_info` 处理器时
   `log.exception()` 只输出 `"exc_info": true`，堆栈全丢，排障无据。
5. **缓存后重配不生效**：`cache_logger_on_first_use=True` 时，
   已取到的 logger 在再次 `configure()` 后仍走旧处理器/旧输出。
   配置必须在第一次取 logger 前定死，改配置要重启进程。
6. 位置参数 `%` 格式化可用（`log.info("hello %s", x)`），但事件名
   应保持稳定字符串、变量进字段，否则机读对账失效。

## 练习
`cron_log_guard_practice.py` 护栏版：merge_contextvars → level →
UTC 时间戳 → format_exc_info → 脱敏/清洗 → JSONRenderer，4/4 过：
contextvars+bind 双路脱敏、NaN/Inf 不破 JSON、Decimal 精确字符串、
exception 保留 traceback。

## 用到 pp
- 每小时模拟盘/内容发布 cron 日志改结构化：run_id 串一轮、event 稳定、
  字段可机读，事后能按事件对账而不是翻文本。
- 返佣/金额字段进日志走 Decimal 精确字符串；api_key/token 类字段
  靠脱敏处理器兜底，不靠人记性。
- 与 loguru 分工：loguru 偏人读控制台，structlog 偏机器对账的
  JSONL；台账本身仍用 orjson 护栏落盘，日志不冒充台账。
