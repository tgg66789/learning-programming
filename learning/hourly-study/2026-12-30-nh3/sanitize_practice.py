"""nh3 practice: sanitize untrusted HTML (comments / product descriptions).

Guardrails learned by testing nh3 0.3.8:
- Default allowlist is broad (img/table/... and many URL schemes incl.
  bitcoin/magnet/ssh). For user comments, narrow tags + schemes explicitly.
- script/style/iframe content is dropped; unknown tags keep their text.
- javascript: hrefs and onerror/onclick are stripped; links get
  rel="noopener noreferrer" by default (keep it).
- allowed_classes must NOT be combined with attributes={'p': {'class'}}:
  that panics in the Rust layer (PanicException). Use allowed_classes alone.
- Sanitizing is not escaping: plain-text fields should use nh3.escape().
"""
import nh3

COMMENT_TAGS = {"b", "i", "em", "strong", "a", "br", "p", "ul", "ol", "li", "code", "blockquote"}
COMMENT_ATTRS = {"a": {"href", "title"}}


def clean_comment(html: str) -> str:
    if not isinstance(html, str):
        raise TypeError("html must be str")
    return nh3.clean(
        html,
        tags=COMMENT_TAGS,
        attributes=COMMENT_ATTRS,
        url_schemes={"https", "mailto"},
        link_rel="noopener noreferrer",
        strip_comments=True,
    )


def test_xss_stripped():
    out = clean_comment(
        '<b>ok</b><script>alert(1)</script>'
        '<img src=x onerror=alert(1)>'
        '<a href="javascript:alert(1)" onclick="x()">click</a>'
    )
    assert "<script" not in out and "alert(1)</script>" not in out
    assert "onerror" not in out and "<img" not in out  # img not in comment tags
    assert "javascript:" not in out and "onclick" not in out
    assert "<b>ok</b>" in out and ">click</a>" in out


def test_links_narrowed():
    out = clean_comment(
        '<a href="https://example.com/q">https</a> '
        '<a href="http://example.com">http</a> '
        '<a href="bitcoin:abc">btc</a>'
    )
    assert 'href="https://example.com/q"' in out
    assert 'rel="noopener noreferrer"' in out
    assert "http://example.com" not in out  # scheme allowlist drops href
    assert "bitcoin:" not in out  # default nh3 allows it; we narrowed


def test_unknown_tags_keep_text_and_comments_dropped():
    out = clean_comment("<marquee>hello</marquee><!-- secret --> <style>p{}</style>world")
    assert out == "hello world", out


def test_allowed_classes_without_attributes_conflict():
    # Correct usage: allowed_classes alone filters class values.
    out = nh3.clean('<p class="note evil">t</p>', allowed_classes={"p": {"note"}})
    assert out == '<p class="note">t</p>', out
    # Plain text must be escaped, not sanitized.
    # escape() also encodes '/' as &#47; -- safe, just not pretty.
    assert nh3.escape("<b>&</b>") == "&lt;b&gt;&amp;&lt;&#47;b&gt;"


if __name__ == "__main__":
    for fn in [test_xss_stripped, test_links_narrowed,
               test_unknown_tags_keep_text_and_comments_dropped,
               test_allowed_classes_without_attributes_conflict]:
        fn()
        print("PASS", fn.__name__)
    print("4/4 passed")
