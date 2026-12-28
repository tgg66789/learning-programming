"""feedparser practice: RSS/Atom normalization + hotspot keyword/dedupe.

Learned from kurtmckee/feedparser: one parse() entry normalizes RSS and Atom into feed.entries with title/link/id/published_parsed, and
sets bozo=1 (with bozo_exception) instead of raising on malformed feeds.
"""
import feedparser

RSS = """<?xml version="1.0"?><rss version="2.0"><channel>
<title>Crypto News</title><link>https://example.com</link>
<item><title>Bitcoin funding rate explained</title>
<link>https://example.com/a</link><guid>id-a</guid>
<pubDate>Mon, 28 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Tariff update for exporters</title>
<link>https://example.com/b</link><guid>id-b</guid>
<pubDate>Mon, 28 Dec 2026 11:00:00 GMT</pubDate></item>
</channel></rss>"""

ATOM = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Trade Blog</title>
<entry><title>Cross-border shipping costs fall</title>
<link href="https://example.com/c"/><id>id-c</id>
<updated>2026-12-28T12:00:00Z</updated></entry></feed>"""

# NOTE (verified 2026-12-28): pip feedparser 6.0.14 does NOT parse JSON Feed
# (bozo=1, 0 entries) although the repo main-branch banner advertises it.
# JSON Feed support is unreleased; use RSS/Atom with the released version.

MALFORMED = "<rss><channel><item><title>Broken & unescaped</title>"


def normalize(parsed):
    return [
        {"id": e.get("id") or e.get("link"), "title": e.title,
         "link": e.get("link", ""),
         "published": e.get("published_parsed") or e.get("updated_parsed")}
        for e in parsed.entries
    ]


def filter_new(entries, keywords, seen_ids):
    """Keyword filter (any-match, case-insensitive) + incremental dedupe."""
    out = []
    for e in entries:
        if e["id"] in seen_ids:
            continue
        if keywords and not any(k.lower() in e["title"].lower() for k in keywords):
            continue
        out.append(e)
        seen_ids.add(e["id"])
    return out


def main():
    # 1) RSS + Atom + JSON all normalize to the same entry shape
    rss, atom = (normalize(feedparser.parse(x)) for x in (RSS, ATOM))
    assert rss[0]["id"] == "id-a" and rss[0]["published"].tm_hour == 10
    assert atom[0]["link"] == "https://example.com/c" and atom[0]["published"].tm_hour == 12
    print("test1 RSS/Atom normalization: PASS")

    # 2) Malformed feed: bozo flag set, no exception raised
    bad = feedparser.parse(MALFORMED)
    assert bad.bozo == 1 and bad.bozo_exception is not None
    print(f"test2 malformed bozo handling: PASS ({type(bad.bozo_exception).__name__})")

    # 3) Hotspot filter + incremental dedupe across runs
    seen = set()
    first = filter_new(rss + atom, ["bitcoin", "tariff", "shipping"], seen)
    assert [e["id"] for e in first] == ["id-a", "id-b", "id-c"]
    second = filter_new(rss + atom, ["bitcoin", "tariff", "shipping"], seen)
    assert second == []
    print("test3 keyword filter + incremental dedupe: PASS")
    print("ALL 3 TESTS PASS")


if __name__ == "__main__":
    main()
