# 2026-12-30 humanize：数字/时间人话化

仓库：https://github.com/python-humanize/humanize （780 stars / 348 forks，pip 实测 4.17.0）
原 jmoiron/humanize 的维护 fork。intcomma/intword/naturalsize/naturaltime/precisedelta + i18n。

## 实测坑
- intword 约数丢精度：1,249,999 与 1,250,000 都显示 "1.2 million"。只给播放量等概览数，金额/台账用 intcomma 精确显示，概览数也要带 exact 对账。
- naturalsize 默认十进制 kB/GB（硬盘厂商口径），binary=True 才 KiB/MiB；10^9 字节 = 1.0 GB vs 953.7 MiB，必须显式选口径。
- naturaltime 传 int 是"多少秒前"不是时间戳；aware/naive datetime 混传不报错、结果悄悄错，自己先校验时区口径一致。
- i18n.activate("zh_CN") 是全局开关（"3分之前"），多语言汇报成对 deactivate 恢复，否则污染后续输出。

## 练习
report_labels_practice.py：money_label（Decimal+intcomma，拒 float）、views_label（short+exact）、size_label（binary 必填）、ago_label（时区混传拒绝）+ locale 上下文管理器，4/4 过。

## 用到 pp
每小时汇报/数据复盘的播放量、文件大小、"几分钟前更新"统一人话化；债务/返佣金额永远精确数，不被约数掩盖差距。
