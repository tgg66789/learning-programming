"""Guarded text cleaning with ftfy (rspeer/python-ftfy, tested 6.3.1).

Use case: scraped hotspot titles / foreign-trade customer names that arrive
as mojibake (UTF-8 decoded as Windows-1252/Latin-1) or with HTML entities.

Measured pitfalls this guards against:
- fix_text() does MORE than encoding: by default it also unescapes HTML,
  uncurls quotes, fixes character width (fullwidth -> ASCII) and Latin
  ligatures (fi-ligature -> "fi"). Good for search/dedup keys, destructive
  if the original formatting must be preserved -> use fix_encoding() there.
- ftfy does NOT fix GBK-as-Latin-1 mojibake (Chinese legacy encoding):
  it returns it unchanged, silently. Unchanged != clean.
- It does not strip whitespace or zero-width chars; do that yourself.
- Correctly-decoded text is left alone (strong anti-false-positive goal),
  so it is safe to run on every row -- but keep the original + changed flag
  so a bad fix is auditable/reversible.
"""
import re
import unicodedata

import ftfy

# Characters that mean "still broken" after fixing: replacement char,
# C1 controls, private-use area (common in failed decodes).
_SUSPICIOUS = re.compile(r"[\ufffd\u0080-\u009f\ue000-\uf8ff]")


def clean_scraped(text: str) -> dict:
    """For scraped titles: full fix_text, but audit the change."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty/non-string text")
    explained = ftfy.fix_and_explain(text)
    fixed = " ".join(explained.text.replace("\u200b", "").split())
    return {
        "original": text,
        "cleaned": fixed,
        "changed": fixed != text,
        "explanation": explained.explanation,
        "still_suspicious": bool(_SUSPICIOUS.search(fixed)),
    }


def clean_preserving_format(text: str) -> str:
    """For customer names / display text: encoding only, keep width/quotes."""
    return ftfy.fix_encoding(text)


def dedup_key(text: str) -> str:
    """Aggressive key for dedup: full fix + NFKC + casefold."""
    return unicodedata.normalize("NFKC", ftfy.fix_text(text)).casefold().strip()


def test_mojibake_and_entities():
    r = clean_scraped("âœ” No problems")
    assert r["cleaned"] == "✔ No problems" and r["changed"]
    assert r["explanation"]  # auditable: encode sloppy-windows-1252 -> utf-8
    assert clean_scraped("P&EACUTE;REZ")["cleaned"] == "PÉREZ"
    chinese_bad = "合约止损".encode("utf-8").decode("latin-1")
    assert clean_scraped(chinese_bad)["cleaned"] == "合约止损"
    print("ok mojibake + entities + chinese utf8-mojibake")


def test_no_false_positive_on_good_text():
    for good in ["IL Y MARQUÉ…", "Café Über", "合约止损设多远"]:
        r = clean_scraped(good)
        assert r["cleaned"] == good and not r["changed"], (good, r)
    print("ok good text untouched (safe to run on every row)")


def test_fix_text_side_effects_vs_fix_encoding():
    # fix_text normalizes width/ligatures/quotes; fix_encoding does not.
    assert ftfy.fix_text("Ｈｅｌｌｏ ﬁle") == "Hello file"
    assert clean_preserving_format("Ｈｅｌｌｏ ﬁle") == "Ｈｅｌｌｏ ﬁle"
    assert ftfy.fix_text("l’humanitÃ©") == "l'humanité"  # uncurled
    assert clean_preserving_format("l’humanitÃ©") == "l’humanité"  # kept
    # ...so dedup keys use the aggressive form, display keeps the original.
    assert dedup_key("Ｈｅｌｌｏ") == dedup_key("hello")
    print("ok fix_text side effects isolated to dedup key")


def test_gbk_not_fixed_and_guards():
    gbk_bad = "合约止损".encode("gbk").decode("latin-1")
    r = clean_scraped(gbk_bad)
    assert r["cleaned"] != "合约止损"  # ftfy cannot fix GBK mojibake
    # whitespace / zero-width are our job, not ftfy's
    assert clean_scraped("  hello\u200b   world  ")["cleaned"] == "hello world"
    assert clean_scraped("bad \ufffd text")["still_suspicious"] is True
    try:
        clean_scraped("   ")
        raise AssertionError("empty should raise")
    except ValueError:
        pass
    print("ok GBK limitation + whitespace/zero-width/suspicious guards")


if __name__ == "__main__":
    test_mojibake_and_entities()
    test_no_false_positive_on_good_text()
    test_fix_text_side_effects_vs_fix_encoding()
    test_gbk_not_fixed_and_guards()
    print("4/4 passed")
