# pycountry（国家/货币 ISO 代码）— 2026-12-29 18:19 轮

仓库：https://github.com/pycountry/pycountry （983 stars / 152 forks，数据来自 Debian pkg-isocodes，纯 ISO 标准封装，政治/名称争议不接受改数据）

## 学到什么
- 一套 API 查 ISO 标准：3166-1 国家（249 个，alpha_2/alpha_3/numeric/name/official_name/flag）、3166-2 州省（subdivisions，如 DE-BY=Bayern）、3166-3 历史国家、4217 货币（178 个）、639-3 语言、15924 文字。pip 实测 26.2.16。
- `countries.get(alpha_2='DE')` 按码精确查；`search_fuzzy('England')` 按名字模糊找（England→GB），含重音归一和细分地区优先。
- 数据随包走、离线可用，不用自己维护国家表，也不会查到一半断网。

## 实测坑
- `get(alpha_2='UK')` 返回 None——ISO 码是 GB，UK 只是保留码。get() 从不抛错，静默 None 必须自己转成大声报错，常见别名（UK/USA/UAE）自己映射。
- `currencies.get(alpha_3='XXX')` 查得到：XXX 是「无货币交易」码，XAU/XAG 是金银。ISO 有效 ≠ 能报价，报价前要黑名单拦特殊码（接上一轮 Babel 假币种的教训，这次是真码但不能用）。
- `search_fuzzy` 没匹配抛 LookupError（和 get 的静默 None 相反）；模糊命中是猜测，入库要标记待人工确认，不能直接当真。

## 练习
`country_lead_practice.py`：客户国家归一（码/别名/模糊标记）+ 货币校验（特殊码黑名单）+ 州省与国家一致性检查，4/4 过。

## 用到 pp 哪件事
外贸客户名单清洗的国家/货币这一环：接 phonenumbers（电话）和 email-validator（邮箱），客户填的 UK/England/EUR 统一成 GB/EUR 入库，假国家、特殊货币码在报价前拦下。Babel 按国家排货币格式时，国家码也从这里出。
