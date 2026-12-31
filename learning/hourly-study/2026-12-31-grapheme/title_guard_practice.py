"""Guarded title length/truncation using grapheme clusters.

Learned from alvinlindstam/grapheme 0.6.0 (Unicode 13.0.0):
- len() counts code points: family emoji = 7, flag = 2, skin tone = 2.
  grapheme.length() counts user-perceived characters: all 1.
- grapheme.slice() rejects negative indexing (NotImplementedError);
  slice past the end just returns what exists.
- contains/startswith/endswith match whole clusters only: searching
  "👍" inside "👍🏽" is False. Good for boundary checks, surprising
  for plain substring search.
- No substr/index/safe_slice in 0.6.0 despite older docs mentioning
  substr; check dir() before trusting docs.
- Unicode data is 13.0.0 (2020): newer emoji are single code points
  anyway, but new ZWJ sequences may split. Treat counts as a guard,
  not as the platform's own counter.
"""
import grapheme


def title_report(title: str, limit: int) -> dict:
    """Report perceived vs code-point length; reject control chars."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be non-empty text")
    if limit <= 0:
        raise ValueError("limit must be positive")
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in title):
        raise ValueError("title contains control characters/newlines")
    perceived = grapheme.length(title)
    return {
        "perceived": perceived,
        "codepoints": len(title),
        "limit": limit,
        "fits": perceived <= limit,
    }


def truncate_title(title: str, limit: int, ellipsis: str = "…") -> str:
    """Truncate to `limit` perceived chars, ellipsis included.

    Never splits a cluster; refuses limits too small to be useful
    instead of silently returning just an ellipsis.
    """
    title_report(title, limit)  # validation
    if grapheme.length(title) <= limit:
        return title
    keep = limit - grapheme.length(ellipsis)
    if keep < 1:
        raise ValueError("limit too small for ellipsis truncation")
    return grapheme.slice(title, 0, keep) + ellipsis


def test_perceived_vs_codepoints():
    r = title_report("资金费率👨‍👩‍👧‍👦🇨🇳👍🏽", 20)
    assert r["perceived"] == 7, r          # 4 汉字 + 3 emoji 簇
    assert r["codepoints"] == 4 + 7 + 2 + 2, r
    assert r["fits"] is True
    print("ok perceived vs codepoints", r)


def test_truncate_never_splits_cluster():
    title = "强平价离你多远👨‍👩‍👧‍👦🇨🇳👍🏽别贴线"
    out = truncate_title(title, 10)
    assert grapheme.length(out) == 10, out
    assert out.endswith("…")
    # 家族 emoji 要么完整保留要么整簇去掉，不许留半截 ZWJ 序列
    assert "👨" not in out or "👨‍👩‍👧‍👦" in out, out
    assert truncate_title("短标题", 20) == "短标题"
    print("ok truncate", out)


def test_cluster_boundary_search():
    assert grapheme.contains("资金费率", "费") is True
    assert grapheme.contains("👍🏽", "👍") is False   # 半簇不算命中
    assert grapheme.startswith("👍🏽ok", "👍") is False
    assert grapheme.startswith("👍🏽ok", "👍🏽") is True
    print("ok cluster boundary search")


def test_guards():
    for bad in ["", "  ", "标题\n换行", "标题\x07"]:
        try:
            title_report(bad, 20)
        except ValueError:
            pass
        else:
            raise AssertionError(f"should reject {bad!r}")
    try:
        truncate_title("一二三四五", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("limit=1 truncation should be refused")
    # 负索引是库的硬限制，护栏代码里不许用
    try:
        grapheme.slice("abc", -1)
    except NotImplementedError:
        pass
    else:
        raise AssertionError("negative slice should raise")
    print("ok guards")


if __name__ == "__main__":
    test_perceived_vs_codepoints()
    test_truncate_never_splits_cluster()
    test_cluster_boundary_search()
    test_guards()
    print("4/4 passed")
