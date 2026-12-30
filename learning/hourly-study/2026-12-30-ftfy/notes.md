# ftfy（乱码修复）— 2026-12-30 15:19 轮

仓库：https://github.com/rspeer/python-ftfy ，pip 实测 ftfy 6.3.1。
用途：抓取标题/外贸客户名单里的 mojibake（UTF-8 被当 Windows-1252/Latin-1 解码）修复，HTML 实体解码。

## 学到的
- `fix_text()` 不只修编码：默认还解 HTML 实体（P&EACUTE;REZ -> PÉREZ）、弯引号拉直、全角转半角、拉丁连字拆开（ﬁ->fi）、NFC 归一。适合做去重键，展示文本用它会改掉原格式。
- `fix_encoding()` 只修编码，保留全角/连字/弯引号。客户名、展示文案用这个。
- 防误伤是设计目标：正确解码的文本原样返回（IL Y MARQUÉ…、Café Über、中文均实测不动），可对每行无脑跑；但仍保留 original+changed+explanation 审计，修错可回滚。
- `fix_and_explain()` 返回修复步骤（如 encode sloppy-windows-1252 -> decode utf-8），进日志可查。
- 中文 UTF-8 乱码能修（合约止损 的 latin-1 乱码 -> 原文）。

## 坑（实测）
- GBK 乱码修不了：GBK 字节按 latin-1 解出的乱码原样返回，静默不报错。不变 != 干净，老中文系统导出的数据要另走 GBK 解码。
- 不去首尾/多余空格、不删零宽字符，自己补。
- normalization=None 关不掉全角/连字转换，那是 fix_character_width / fix_latin_ligatures 两个独立开关。

## 练习
text_clean_practice.py：clean_scraped（全修+审计+可疑字符标记）、clean_preserving_format（只修编码）、dedup_key（激进去重键）。4/4 过。

## 用到 pp
TrendRadar/feedparser 抓的热点标题入库前修乱码再去重（接 RapidFuzz）；外贸客户名单姓名/公司名修乱码但保原格式；小红书选题标题防乱码进台账。GBK 来源数据单独标记不假装修好。
