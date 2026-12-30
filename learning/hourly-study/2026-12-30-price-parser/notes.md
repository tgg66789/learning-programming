# 2026-12-30 14:19 scrapinghub/price-parser（价格文本清洗）

- 仓库：https://github.com/scrapinghub/price-parser ，355 stars / 70 forks，BSD-3，pip 实测 0.5.1。900+ 真实价格字符串测试；Price.fromstring(text, currency_hint, decimal_separator, digit_group_separator) -> Price(amount=Decimal, currency=原文符号, amount_text)。
- 实测坑：`$140.600` 默认猜成 140600（差 1000 倍），知道 locale 必须显式 decimal_separator；`was $99 now $79` 取第一个旧价；区间 `1,000 - 2,000 USD` 取低端；`- $5.00` 负号被吞；`$`/`¥` 分不清 USD/AUD、CNY/JPY，currency 是原文符号不是 ISO 码，要自己映射；`Free`->0/None，`50% OFF`/空->amount=None 不编造（好）。
- 练习 price_clean_practice.py：clean_price() 护栏——多价格/区间/负数/歧义千分位（单分隔符+3位尾数）/歧义符号无提示/零价，一律大声报错；符号映射 ISO（€->EUR、CN¥->CNY、US$->USD），金额全程 Decimal 不用 amount_float。4/4 过。
- 用到 pp：外贸抓竞品/供应商页面价格进对比表前清洗，防 1000 倍误判和划线旧价冒充现价；接 Babel 格式化、XlsxWriter 报价单。抓取遵守目标站规则，不绕付费墙/验证码。
