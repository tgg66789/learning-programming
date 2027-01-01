# mozillazg/python-pinyin (pypinyin) — 2027-01-01 19:19

Repo: https://github.com/mozillazg/python-pinyin (5,413 stars / 666 forks)
Tested: pip pypinyin 0.56.0. Practice: `pinyin_slug_practice.py`, 4/4 passed.

## What it does
- `lazy_pinyin(text)` -> toneless syllables; `pinyin(text, style=...)` for
  tones (TONE3), initials, first letters; `heteronym=True` lists all readings.
- A phrase dictionary resolves polyphones in context:
  bank manager, Chongqing, music all come out right.

## Measured pitfalls
- Per-character conversion destroys phrase context and polyphones go wrong;
  convert whole Chinese runs at once (first test run caught exactly this).
- A lone polyphone silently picks one reading; `heteronym=True` still
  listing >1 reading is the ambiguity signal — flag it, don't trust the pick.
- Non-Chinese text returns as whole chunks (`'hello '`, `' 123'`, emoji
  unchanged), and `slug()` leaves spaces — neither is a safe URL slug alone.
- U-umlaut becomes `lv`, not `lu`. Neutral tone is unmarked (TONE3 gives
  ma1 ma1 for mama), so tone output is a search key, not pronunciation truth.
- Empty string returns `[]`, emoji-only returns the emoji: a slug guard must
  reject content with no slug-able tokens instead of emitting junk.

## Guarded practice
`make_slug` (CJK-run conversion, ascii tokens kept, punctuation/emoji as
separators, truncation at token boundary, empty rejected),
`initials_key` (tgs-style search key), `ambiguous_chars`.

## Use for pp
Chinese video titles / product names -> stable pinyin slugs and initials
search keys for the portfolio, shop and content ledger; foreign-trade
customer or product names get a searchable ascii key without hand-typing.
