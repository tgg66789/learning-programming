"""护栏版终端报表渲染 (rich 15.0.0 实测)。

坑:
- console.print(外部文本) 默认解析 markup: "[red]x[/red]" 变样式、
  "[link=https://evil]点我[/link]" 生成可点链接、"a [/] b" 抛 MarkupError。
  外部文本一律 Text() 包裹 (或 escape), markup 只留给自己的模板。
- highlight 默认开: 数字/邮箱自动上色, 进日志文件就是 ANSI 污染。
- 非终端 (cron/重定向) 默认宽 80 且无颜色, 表格长列被 … 截断丢信息:
  宽度显式传, 长链接列 overflow="fold" 折行不截断。
- record+export_text() 可把同一渲染导出纯文本存档, 不必维护两套格式。
"""
import io
from rich.console import Console
from rich.table import Table
from rich.text import Text


def render_report(rows, width=60):
    """rows: [(客户, 状态, 链接)] 全是外部文本, 一律 Text 包裹。"""
    buf = io.StringIO()
    console = Console(file=buf, width=width, highlight=False)
    table = Table(title="客户跟进")
    table.add_column("客户")
    table.add_column("状态")
    table.add_column("链接", overflow="fold")
    for name, status, url in rows:
        table.add_row(Text(name), Text(status), Text(url))
    console.print(table)
    return buf.getvalue()


def render_line(template, **fields):
    """自己的模板可用 markup, 插值字段先转义。"""
    from rich.markup import escape
    buf = io.StringIO()
    console = Console(file=buf, width=80, highlight=False)
    console.print(template.format(**{k: escape(str(v)) for k, v in fields.items()}))
    return buf.getvalue()


if __name__ == "__main__":
    # 1. markup 注入/崩溃文本原样显示, 不执行不抛错
    out = render_report([("[red]张三[/red]", "a [/] b", "[link=https://evil.example]点我[/link]")])
    assert "[red]张三[/red]" in out and "a [/] b" in out and "evil.example" in out, out
    assert "\x1b" not in out
    print("1 markup 注入原样显示 OK")

    # 2. 模板 markup 生效但字段转义 (字段里的标签不执行)
    out = render_line("[bold]{name}[/bold] 已跟进", name="[red]李四[/red]")
    assert "[red]李四[/red]" in out and "已跟进" in out, out
    print("2 模板+字段转义 OK")

    # 3. 长链接 fold 折行完整保留, 不被 … 截断
    url = "https://example.com/" + "a" * 60
    out = render_report([("深圳客户", "待报价", url)], width=40)
    assert "…" not in out and url.replace("https://", "")[:20] in out.replace("\n", "").replace(" ", "").replace("│", ""), out
    print("3 长链接折行不截断 OK")

    # 4. highlight 关: 数字不带 ANSI, 纯文本可进日志
    out = render_report([("BTC", "50000", "https://example.com")])
    assert "\x1b" not in out and "50000" in out
    print("4 无 ANSI 污染 OK")
    print("ALL 4/4 PASS")
