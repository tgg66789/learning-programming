# TrendRadar 学习笔记（2026-12-28 每小时自学第三轮）

仓库：https://github.com/sansan0/TrendRadar （64,865 stars / 25,006 forks，GPL-3.0，v6.13.0，默认分支 master）
定位：AI 舆情/热点监控——多平台热榜聚合 + RSS + 联网搜索 + 关键词/AI 筛选 + 多渠道推送（微信/飞书/钉钉/Telegram/邮件等），Docker / GitHub Actions / 本地 uv 三种部署，另有 MCP server 供 AI 对话分析。

## 机制（深挖 README + trendradar/core/frequency.py）
- 数据源不是自己爬各平台：用 ourongxing/newsnow 的 API 取多平台热榜（默认 11 个：知乎/抖音/bilibili/华尔街见闻/贴吧/百度/财联社/澎湃/凤凰/头条/微博，可增删）。README 明说别高频薅人家 API——这是它最大的外部依赖风险，newsnow 挂了热榜就断。
- 筛选核心是 `config/frequency_words.txt` 词组语法：空行分词组；普通词=任意命中(OR)，`+词`=必须词(AND)，`!词`=过滤，`@N`=该组最多显示 N 条，`[GLOBAL_FILTER]` 区=全局过滤最高优先，`/正则/`（自动 IGNORECASE，无效正则降级为普通词），`=> 别名` 显示名，`[组别名]` 组名。
- **源码发现（README 没说清）**：`frequency.py` 把所有 `!过滤词` 收集进一个 flat list，`matches_word_groups` 在词组匹配前统一检查——所以 `!词` 实际全局生效，会误伤其他词组，写配置时不能以为它只管本组。
- 热点排序权重 `advanced.weight`：rank 0.6 / frequency 0.3 / hotness 0.1，三数必须和为 1.0；追实时调高 rank（如 0.8），追持续话题调高 frequency（如 0.5）。
- 三种推送模式：daily 当日汇总（会重复）、current 当前榜单（在榜就重复出现，适合创作者）、incremental 增量（只推新增、零重复，适合投资者）。另有按星期/时段的调度系统、AI 筛选/分析/翻译、HTML 报告。
- 架构：`trendradar/__main__.py` 入口，core/ 下 analyzer/frequency/loader/scheduler 分工，ai/、commands/ 独立；editor/ 是 TypeScript 可视化配置编辑器（所以语言标 TypeScript）。

## 练习验证
`mini_trend_radar.py` 复刻：词组语法解析（普通/+必须/!过滤/@上限/全局过滤/正则/别名）、优先级（全局 > !过滤 > 词组）、!过滤全局泄漏行为、权重打分（和≠1 报错）、@上限截断、incremental 去重 vs current 重复。
`test_mini_trend_radar.py` 13 项全过。测试中修了两个真问题：显示名是多词拼接；被 @上限截掉的条目也要记入 seen，否则增量模式下一轮又冒出来。

## 用到 pp 哪件事
- 社交运营选题：晨间热点调研可借它的词组语法做选题过滤——币圈组（比特币/BTC +合约，!带单/!喊单）、外贸组（关税/跨境），全局过滤震惊/广告；incremental 模式正好对应「只看新增热点，不重复刷屏」。
- 若真部署：GitHub Actions 方案零服务器成本，推 Telegram；但 GPL-3.0（改代码再分发要开源）、依赖 newsnow API、AI 分析要自备 LLM key。先用练习版语法跑选题，验证有用再装。
