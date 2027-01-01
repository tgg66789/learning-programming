"""Guarded pypinyin slug / search-key practice.

Pitfalls measured on pypinyin 0.56.0:
- lazy_pinyin resolves many polyphones via phrase dict (bank manager ok),
  but a lone polyphone silently picks one reading -> flag ambiguity.
- Non-Chinese text comes back as whole chunks ('hello ', ' 123', emoji),
  and slug() leaves spaces: neither is a safe URL slug on its own.
- u-umlaut becomes 'lv' (not 'lu'); neutral tone is not marked
  (mama -> ma1 ma1 in TONE3), so tone output is not pronunciation truth.
"""
import re

from pypinyin import Style, lazy_pinyin, pinyin

_CJK = re.compile(r"[\u4e00-\u9fff]")


def tokens(text: str) -> list[str]:
    """Chinese char -> syllable; ascii alnum run -> lower token; rest = separator."""
    # Convert whole CJK runs at once: per-char conversion loses the phrase
    # dict that resolves polyphones (bank manager would come out wrong).
    out = []
    for run in re.findall(r"[\u4e00-\u9fff]+|[A-Za-z0-9]+", text):
        if _CJK.match(run[0]):
            out.extend(lazy_pinyin(run, errors="ignore"))
        else:
            out.append(run.lower())
    return [t for t in out if t]


def make_slug(text: str, max_len: int = 60) -> str:
    toks = tokens(text)
    if not toks:
        raise ValueError("no slug-able content (emoji/punctuation only?)")
    slug = ""
    for t in toks:  # truncate at token boundary, never mid-syllable
        cand = t if not slug else f"{slug}-{t}"
        if len(cand) > max_len:
            break
        slug = cand
    if not slug:
        raise ValueError("first token exceeds max_len")
    return slug


def initials_key(text: str) -> str:
    parts = pinyin(text, style=Style.FIRST_LETTER, errors="ignore")
    return "".join(p[0] for p in parts if p and p[0].isascii() and p[0].isalpha()).lower()


def ambiguous_chars(text: str) -> list[str]:
    """Chars whose reading the phrase dict did NOT resolve to one."""
    chars = [c for c in text if _CJK.match(c)]
    readings = pinyin(text, heteronym=True, errors="ignore")
    # heteronym lists align with CJK chars only when errors='ignore' drops rest
    return [c for c, r in zip(chars, readings) if len(r) > 1]


if __name__ == "__main__":
    # 1 phrase dict resolves polyphones in context
    assert make_slug("银行行长") == "yin-hang-hang-zhang"
    assert make_slug("重庆音乐") == "chong-qing-yin-yue"
    assert ambiguous_chars("银行行长") == []
    # 2 lone polyphone is ambiguous: flag, don't silently trust the pick
    assert ambiguous_chars("行") == ["行"]
    assert lazy_pinyin("行") == ["xing"]  # the silent pick being guarded
    # 3 mixed text: ascii kept, punctuation/emoji are separators, lv kept
    assert make_slug("吕布 BTC!😀 2027") == "lv-bu-btc-2027"
    assert initials_key("唐国松") == "tgs"
    # 4 empty/emoji-only rejected; truncation at token boundary
    for bad in ("", "😀😀", "!!!"):
        try:
            make_slug(bad); raise AssertionError(bad)
        except ValueError:
            pass
    assert make_slug("唐国松唐国松", max_len=10) == "tang-guo"
    print("4/4 passed")
