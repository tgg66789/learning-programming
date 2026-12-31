# charset_normalizer 学习笔记（2026-12-31 19:19 轮）

仓库：https://github.com/Ousret/charset_normalizer ，pip 实测 3.5.3，MIT。
用途：未知编码的原始字节 -> 可读文本，chardet 的替代；requests 内部也用它。
核心 API：`from_bytes(raw).best()` 返回 CharsetMatch（encoding/chaos/coherence/language/bom），`str(match)` 即解码文本。

## 实测坑
- 短文本乱判：`café`.encode('cp1252')（4 字节）判成 utf_16_be 乱码；短 GBK「张三郴州」判成 big5hkscs 乱码。官方也承认 tiny content 未充分测试。护栏：<32 字节且含非 ASCII、无声明编码时拒绝猜，要求声明（BOM 开头除外，BOM 本身是明确信号）。
- 空输入返回 utf_8 不是 None；真二进制（urandom/PNG 头）返回 None——None 是「不是文本」的可靠信号，空输入要自己先拦。
- BOM：`str(match)` 已剥 BOM，`raw.decode(match.encoding)` 会留下 `\ufeff` 污染第一列列名。用 str(match) 或 utf-8-sig。
- coherence 对中文恒为 0.0（判对了也是 0），不能拿它给 CJK 做置信门槛；chaos（乱码率）才是主指标，法语 cp1252 长文 coherence 0.64。
- 检测结果可能是超集：GBK 字节判成 gb18030，解码没问题，但别断言与声明编码字符串相等。
- 有声明编码（HTTP/XML/文件头）时优先信声明、严格解码；声明错了严格解码会大声失败，再回退检测并标记来源，别静默换。

## 练习
decode_guard_practice.py 护栏版 decode_customer_file（声明优先/短文本拒绝/二进制与空拒绝/chaos 门槛/BOM 剥离），4/4 过。

## 用到 pp
外贸客户发来的 CSV/报价单/名单常是 GBK、cp1252、带 BOM 的 UTF-8 混杂：入库前先护栏解码，短文件要声明、防第一列列名带 BOM 导致匹配失败；抓竞品页时声明编码与检测互相校验。接 ftfy（修已解码乱码）分工：charset_normalizer 管字节->文本，ftfy 管文本修复。
