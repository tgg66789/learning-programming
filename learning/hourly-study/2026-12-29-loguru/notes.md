# Delgan/loguru（结构化日志）— 2026-12-29 10:49 轮

- 仓库：https://github.com/Delgan/loguru ，24,201 stars / 876 forks，pip 实测 loguru 0.8.0。
- 一个 `logger` 对象搞定：`logger.add(sink, level=, serialize=, rotation=, retention=, enqueue=)`；sink 可以是文件/函数/stderr；默认自带 stderr handler，要先 `logger.remove()` 再加自己的，否则双份输出。
- `serialize=True`：每行一个 JSON（record.level/message/time/extra/exception），机器直接 json.loads，不用正则刮文本日志。
- `logger.bind(run_id=..., platform=...)`：上下文绑一次，每条记录自动带 extra，排查哪一轮发布/哪一笔模拟单不用靠时间猜。
- 安全坑（实测）：`diagnose=True` 会把 traceback 里局部变量的值标注进日志，密钥/token 会原样泄露；生产必须显式 `diagnose=False`（默认 handler 是 True）。同理密钥字面量别写在会进 traceback 的调用行上。
- `opt(lazy=True)`：参数是函数时只在级别通过过滤后才求值，DEBUG 细节不拖慢生产；`opt(exception=True)`/`logger.exception` 带堆栈；`@logger.catch` 装饰器兜异常。
- 文件 sink 自带 rotation（"10 MB"/"1 week"）/retention/compression，`enqueue=True` 多进程安全（队列+子线程写）。

## 练习
`log_practice.py` 4/4 过：JSON 序列化+bind 上下文、INFO 级别过滤掉 DEBUG、diagnose=False 不泄露/diagnose=True 实测泄露、lazy 惰性求值。

## 用到 pp 哪件事
发布流水线（小红书/TikTok/Telegram）和模拟盘每小时汇报统一结构化日志：bind 轮次+平台，失败记录可按 run_id 精确回查，不再翻文本猜哪步挂的；与 httpx（抓取）+tenacity（重试）+pydantic（校验）+APScheduler（调度）拼完整流水线，loguru 是可观测层。注意 diagnose=False 防密钥进日志。
