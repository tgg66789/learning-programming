# rapidfuzz/RapidFuzz 学习笔记 (2026-12-28 22:49 轮)

- 仓库: https://github.com/rapidfuzz/RapidFuzz ，4,270 stars / 218 forks，MIT，pip 实测 4.0.1，Python 3.11+，C++ 核心+SIMD。
- 作用: 模糊字符串匹配。fuzz.ratio/partial_ratio/token_sort_ratio/WRatio；distance 模块 Levenshtein/Jaro 等编辑距离；process.extractOne/Matcher 批量匹配。
- 关键坑: 默认不做预处理，大小写/标点差异直接降分（WRatio 全大写 vs 全小写只有 21.4）；必须传 processor=utils.default_process（转小写、去非字母数字）才得 100。含 Unicode 组合符号的文字用 default_process_with_marks。
- token_sort_ratio 处理词序颠倒（英文 100 分）；中文无空格分词，靠 WRatio 部分匹配（实测词序颠倒中文标题 91.2）。
- score_cutoff: 低于阈值返回 None，避免弱匹配当命中；Matcher.best/topk/within 批量，Matcher.all 建全矩阵慎用。
- 练习 title_dedup_practice.py 4/4 过: ratio+processor、token_sort 词序、5 条热点标题去重到 3 条（标点/空格变体被合并）、Levenshtein 距离+cutoff 返回 None。
- 用到 pp: TrendRadar/feedparser 多平台热点同题去重（精确去重漏标点变体）；小红书/TikTok 已发标题防重复选题；外贸客户名/产品名模糊匹配。阈值 88 左右，太低误合并不同新闻。
