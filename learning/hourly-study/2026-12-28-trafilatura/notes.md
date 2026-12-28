# adbar/trafilatura（网页正文/元数据抽取）2026-12-28 18:49

- 仓库：https://github.com/adbar/trafilatura ，7,393 stars / 565 forks，Apache-2.0（1.8 前 GPLv3+），pip 实测 2.4.0。
- 做什么：raw HTML -> 干净正文+元数据（标题/作者/日期/站点/语言），输出 txt/md/json/csv/xml；自带规则抽取器，readability 与 jusText 做 fallback；还能发现 sitemap/feed、爬取下载队列。
- 核心 API：`extract(html, url=..., output_format="json", with_metadata=True, include_comments=False)`；`fetch_url` 下载（我们场景自己抓更可控）；`bare_extraction` 拿 Document 对象。
- 关键开关：favor_precision（少噪音可能漏段）vs favor_recall（多收可能带噪音）；include_comments 默认 True（做选题要关）；include_tables 默认 True、include_links/images 默认 False；deduplicate 去重复段落；target_language 过滤语言。
- 实测坑：纯导航页 fallback 会把导航文字当正文返回（非 None），只判空会把垃圾当文章——必须加最小长度护栏（练习里 <50 字拒绝）。空输入返回 None。meta author 在练习页没抽到（author=None），元数据不能全信，标题/日期抽到了。
- 练习：article_extract_practice.py，4/4 过（正文含关键事实且导航/页脚/广告噪音全剥掉、标题+日期元数据、评论排除、空/纯导航输入抛明确错误不编造）。
- 用到 pp：热点流水线补最后一环——TrendRadar/feedparser 发现链接 -> trafilatura 抽正文 -> 挖钩子/事实写科普脚本（事实仍人工核）；外贸竞品/关税新闻同样抽正文做素材库。JS 渲染页/付费墙抽不到，别硬绕。
