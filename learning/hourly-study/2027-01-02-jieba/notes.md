# fxsjy/jieba（2027-01-02 06:19 小时学习）

- 仓库：https://github.com/fxsjy/jieba ，35,280 stars / 6,659 forks，MIT，pip 实测 0.42.1。中文分词：精确/全/搜索引擎三模式，前缀词典 DAG+动态规划，未登录词 HMM/Viterbi，支持自定义词典、词性标注、TF-IDF/TextRank 关键词。
- 领域词默认被拆（实测）：比特币→比特/币、以太坊→以太/坊，TF-IDF 关键词跟着出「比特」「先学」这种污染词。币圈/外贸领域词必须 add_word 或自定义词典先注入，再谈关键词统计。
- 全局污染坑：jieba.add_word 改全局分词器，同进程所有调用都受影响；独立 jieba.Tokenizer() 加词只影响自己（实测全局仍切比特/币），流水线里一律用独立实例。
- analyse 坑：jieba.analyse.extract_tags 走全局分词器，独立 Tokenizer 的自定义词不生效；要实例化 TFIDF() 后把 extractor.tokenizer 换成自己的，关键词才出完整的比特币。
- token 噪音：空格/标点也是 token（lcut("   ") 返回三个空格，BTC/USDT 切出 "/"），计数/关键词前过滤停用词、标点、单字，英文 ticker（BTC/USDT）单独保留大写归一。
- 模式分工：cut_all 全模式出重叠词（中国/中国科学院/科学院）只适合搜索召回，词频统计用精确模式；cut_for_search 对长词再切分，适合建索引不适合出关键词榜。
- 首次加载要建前缀词典并写 /tmp 缓存（约 1.5 秒+），cron 短任务预热或复用进程，别每条标题新建 Tokenizer 重建词典。
- 练习：hotspot_keywords_practice.py 护栏版 make_tokenizer/clean_tokens/hotspot_keywords，4/4 过（领域词不拆+不污染全局、关键词干净、ticker/标点过滤、空标题拒绝）。
- 用到 pp：热点标题批量提关键词做选题聚类（爆仓/资金费率/止损哪类热）、小红书/TikTok 评论词频看用户真问题、外贸产品中文名分词做搜索键；与 pypinyin（拼音 slug）、RapidFuzz（去重）拼标题处理流水线。
