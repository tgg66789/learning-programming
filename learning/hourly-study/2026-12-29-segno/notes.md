# heuer/segno（纯 Python 二维码生成）

- 仓库：https://github.com/heuer/segno ，832 stars / 69 forks，pip 实测 segno 1.6.6。纯 Python 零依赖，ISO/IEC 18004，输出 PNG/SVG/PDF/EPS 等都不需要外部库；带 vCard/MeCard/WiFi/EPC 等 helper。
- 关键坑 1：`segno.make()` 内容短时静默返回 Micro QR（实测 "RAIN" -> M2-M，is_micro=True），部分扫码场景不认；对外一律用 `segno.make_qr()`。
- 关键坑 2：`boost_error=True` 是默认值，会在不升版本的前提下把纠错等级提到最高（实测 "hello" error='l' -> 1-H，关掉才是 1-L）——免费的抗污损，别关。
- 尺寸公式：版本 v 模块数 = 17+4v；PNG 边长 = (模块数 + 2*border) * scale。Telegram 链接 error='m' 是 2-M（25 模块），scale=10 border=4 -> 330px。border 是静区，设 0 省地方但难扫，封面/名片保留默认 4。
- 内容太长抛 `segno.encoder.DataOverflowError`，不截断——长链接先缩短再生成，生成前校验 https 前缀防手滑把错链接印出去。
- 练习：qr_practice.py，3/3 过（频道码 PNG 尺寸/静区、boost_error+Micro 陷阱、vCard SVG+超长拦截+非 https 拦截）。
- 用到 pp：Telegram 频道二维码贴小红书封面/视频结尾帧引流；外贸名片 vCard 码（扫码存联系人）；产品包装/报价单放官网或 WhatsApp 链接码。注意小红书站内引流红线，二维码别直接放笔记里导流，先确认平台规则再用。
