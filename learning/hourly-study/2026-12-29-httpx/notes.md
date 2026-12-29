# 2026-12-29 httpx 学习笔记

仓库：https://github.com/encode/httpx ，16,218 stars / 1,697 forks，pip 实测 0.29.0。下一代 HTTP 客户端，同步+异步同一 API，HTTP/1.1+HTTP/2。

## 学到什么
- 默认超时 5 秒（requests 默认无超时会无限挂），可细拆 connect/read/write/pool：`Timeout(5.0, connect=2.0)`。
- `follow_redirects` 默认 False（requests 默认 True）：302 不自动跟，抓 RSS/短链要显式开，实测确认。
- 用 `Client` 上下文管理器复用连接池，不要每次 `httpx.get` 新建连接；统一 headers/base_url/limits。
- `raise_for_status()` 让 4xx/5xx 抛 HTTPStatusError，不把错误页当数据解析；超时是 TimeoutException，与状态错误分开，方便 tenacity 只重试 429/5xx/超时。
- MockTransport 离线测请求逻辑，不打真站也能测状态码/超时/请求头。

## 练习
http_fetch_practice.py，4/4 过（正常 JSON+UA 头、429 抛错、302 不跟随陷阱、ConnectTimeout 类型）。

## 用到 pp 哪件事
热点/RSS/行情拉取层统一用 httpx Client+显式超时+raise_for_status，配 tenacity 重试、feedparser 解析、pydantic 校验，拼成不会无限挂、不会把错误页当选题的抓取流水线。
