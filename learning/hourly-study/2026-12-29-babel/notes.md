# python-babel/babel 学习笔记（2026-12-29 15:49 轮）

- 仓库：https://github.com/python-babel/babel ，1,475 stars / 656 forks，pip 实测 2.19.0。基于 Unicode CLDR 的国际化库：数字/货币/日期本地化 + gettext 工具链。
- format_currency(Decimal, 币种, locale)：符号位置、千分位/小数分隔符、小数位都按 CLDR——USD en_US `$1,234.50`、EUR de_DE `1.234,50 €`（千分位是点、小数是逗号）、CNY zh_CN `¥1,234.50`。
- 小数位是币种属性不是写死2位：JPY 0位（1234.5 显示 ¥1,234）、KWD 3位（KWD1,234.500），get_currency_precision() 可查。报价单写死 .2f 给日元/科威特客户就是错的。
- 坑1：假币种不报错。format_currency(100,'XXX') 静默渲染通用符号 `¤100.00`，发给客户才发现——币种必须自己白名单校验。
- 坑2：Locale.parse 默认下划线分隔，浏览器给的 BCP-47 `en-US` 直接抛 ValueError，要 Locale.parse('en-US', sep='-')；未知 locale 抛 UnknownLocaleError（大声报错是好事）。
- 金额用 Decimal 不用 float（1.005 这类半分钱 float/Decimal 都按半偶舍入到 $1.00，账要先在 Decimal 层算清再格式化，格式化只管显示）。
- 练习 locale_quote_practice.py：4/4 过（币种小数位+分隔符、假币种白名单拦截、BCP-47 解析+未知 locale、德语报价行端到端+float 金额拒绝）。
- 用到 pp：外贸报价单/发票按客户国家自动排货币和日期（德国客户 1.255,00 € | 29. Dezember 2026），与 XlsxWriter/fpdf2/itsdangerous 拼发客户流水线；币圈科普讲不同法币金额同理。
