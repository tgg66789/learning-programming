# 2027-01-01 rich 学习笔记

仓库: https://github.com/Textualize/rich , pip 实测 15.0.0。终端富文本: 颜色/表格/进度条/markdown/语法高亮/traceback。

## 实测坑
- `console.print(外部文本)` 默认解析 markup: `[red]x[/red]` 变样式、`[link=https://evil]点我[/link]` 生成可点链接、`a [/] b` 直接抛 MarkupError。客户名/标题/热点文本一律 `Text()` 包裹或 `rich.markup.escape()`, markup 只留给自己的模板。
- highlight 默认开: 数字自动上色 (BTC 50000 里的 50000 带 ANSI), 输出进日志/cron 文件就是污染。日志场景 `Console(highlight=False)`。
- 非终端 (cron/重定向) 默认宽 80、无颜色, 表格长列被 `…` 截断丢信息。宽度显式传; 长链接列 `overflow="fold"` 折行完整保留。
- `Console(record=True)` + `export_text()` 可把同一渲染导出纯文本存档, 不维护两套格式。

## 练习
report_render_practice.py 护栏版 render_report/render_line, 4/4 过 (markup 注入原样显示、模板+字段转义、长链接折行、 无 ANSI)。

## 用到 pp
外贸客户跟进表/模拟盘持仓表/热点榜终端报表: 外部文本不执行 markup、长链接不截断、cron 日志无 ANSI 污染。
