"""trafilatura practice: turn noisy article HTML into clean text + metadata.

Use case for pp: TrendRadar/feedparser finds a hotspot link, trafilatura
pulls the article body (no nav/footer/ads) so we can mine hooks/facts
for a science-popularization script. Facts still need human checking.
"""
import json

from trafilatura import extract

HTML = """<!DOCTYPE html><html lang="zh-CN"><head>
<title>资金费率是什么 - 示例站</title>
<meta name="author" content="示例作者">
<meta property="article:published_time" content="2026-12-28T10:00:00+08:00">
</head><body>
<header><nav>首页 行情 登录 注册 广告位招商</nav></header>
<article>
<h1>资金费率是什么</h1>
<p>资金费率是永续合约里多空双方定期互付的费用，用来把合约价格拉回现货价格附近。它不是交易所收的手续费，而是交易者之间结算的。</p>
<p>费率为正时，多头付给空头；费率为负时，空头付给多头。常见周期是每 8 小时结算一次，不同交易所的周期和上限不一样，讲数字时要注明是哪家所、什么周期。</p>
<p>新手最容易踩的坑是只看费率方向不看持仓时间：临近结算才开仓，可能刚进场就先付一笔资金费。开仓前先算三件事：仓位大小、止损距离、离下一次结算还有多久。</p>
</article>
<aside>相关推荐：震惊！某币一夜暴涨 点击查看广告</aside>
<footer>版权所有 联系我们 隐私政策</footer>
<div class="comments"><p>评论区：沙发！顶一下楼主。</p></div>
</body></html>"""


def extract_article(html: str, url: str = "https://example.com/funding") -> dict:
    """Return {title, author, date, text} or raise ValueError if no body."""
    raw = extract(html, url=url, output_format="json", with_metadata=True,
                  include_comments=False)
    if not raw:
        raise ValueError("no main text extracted (empty/JS-only/blocked page?)")
    data = json.loads(raw)
    # 实测坑：纯导航页 fallback 会把导航文字当正文返回（非 None），
    # 必须自己加最小长度护栏，不能只判空。
    if len((data.get("text") or "").strip()) < 50:
        raise ValueError("extracted text too short, likely boilerplate only")
    return data


def main() -> None:
    # 1) 正文抽取：含关键事实，不含导航/页脚/广告噪音
    art = extract_article(HTML)
    assert "多头付给空头" in art["text"] and "每 8 小时" in art["text"]
    for noise in ("广告位招商", "版权所有", "震惊"):
        assert noise not in art["text"], f"noise leaked: {noise}"
    print("1 ok body extracted, noise stripped, chars:", len(art["text"]))

    # 2) 元数据：标题/作者/日期随 JSON 一起出来
    assert "资金费率" in (art.get("title") or "")
    print("2 ok metadata:", {k: art.get(k) for k in ("title", "author", "date")})

    # 3) include_comments=False 时评论不进正文（默认 True 会带评论）
    assert "沙发" not in art["text"]
    print("3 ok comments excluded")

    # 4) 坏输入不崩：空/纯导航页返回 None -> 我们抛明确错误，不编造正文
    for bad in ("", "<html><body><nav>只有导航</nav></body></html>"):
        try:
            extract_article(bad)
            raise AssertionError("should have raised")
        except ValueError:
            pass
    print("4 ok bad input raises ValueError, no fabricated text")
    print("ALL 4 TESTS PASSED")


if __name__ == "__main__":
    main()
