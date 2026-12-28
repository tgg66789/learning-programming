# kurtmckee/feedparser 学习笔记（2026-12-28 每小时学习）

- 仓库：https://github.com/kurtmckee/feedparser ，2,470 stars / 406 forks，BSD-2，pip 实测 6.0.14。Python 解析 RSS/Atom 的老牌库，一个 `feedparser.parse(url_or_string)` 入口。
- 机制：RSS/Atom 不同字段归一成同一结构 `parsed.entries[]`（title/link/id/published_parsed 或 updated_parsed，struct_time）；`parsed.feed` 是频道信息。坏 XML 不抛异常：`bozo=1` + `bozo_exception`，能抢救多少条目给多少——监控场景不会因一个源坏掉整轮崩。
- 实测坑：仓库主分支横幅宣传支持 JSON Feed，但 pip 已发布版 6.0.14 实测解析 JSON Feed 是 bozo=1、0 条目，JSON 支持还没发版；现在只能靠 RSS/Atom，别按 README 宣传写代码。
- 练习 `feed_hotspot_practice.py`：离线 RSS+Atom 归一、坏源 bozo、关键词过滤+增量去重，3/3 测试通过。
- 用到 pp：给 TrendRadar 热点流补 RSS 源（币圈媒体/外贸关税新闻的 RSS），关键词过滤（bitcoin/tariff/shipping）+ seen-id 增量去重，只报新增选题；etags/modified 条件请求可省流量（parse 支持 etag/modified 参数，304 时 entries 为空）。
