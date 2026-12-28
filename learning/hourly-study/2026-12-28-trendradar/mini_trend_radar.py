"""Mini TrendRadar: replicate sansan0/TrendRadar core ideas (study practice).

Learned from trendradar/core/frequency.py + README:
- frequency_words.txt syntax: blank-line separated groups; normal word = OR,
  +word = required (AND), !word = filter, @N = per-group cap,
  [GLOBAL_FILTER] section = highest priority, /regex/ + `=> alias`.
- NOTE (source finding): ! filter words are collected into one flat list,
  so they apply globally across groups, not only inside their group.
- Hotness weight: rank 0.6 / frequency 0.3 / hotness 0.1 (must sum to 1.0).
- Push modes: daily / current / incremental (incremental = only unseen).
No network, no scraping: input is already-fetched titles.
"""
import re
from dataclasses import dataclass, field


def _parse_word(raw: str) -> dict:
    display = None
    if "=>" in raw:
        parts = re.split(r"\s*=>\s*", raw, 1)
        raw = parts[0].strip()
        if len(parts) > 1 and parts[1].strip():
            display = parts[1].strip()
    m = re.match(r"^/(.+)/[a-z]*$", raw)
    if m:
        try:
            return {"word": m.group(1), "pattern": re.compile(m.group(1), re.I),
                    "display": display}
        except re.error:
            pass  # invalid regex falls back to plain word (as upstream)
    return {"word": raw, "pattern": None, "display": display}


def _hit(w: dict, title_lower: str) -> bool:
    return bool(w["pattern"].search(title_lower)) if w["pattern"] \
        else w["word"].lower() in title_lower


@dataclass
class Rules:
    groups: list = field(default_factory=list)       # {normal, required, max_count, display}
    filter_words: list = field(default_factory=list)  # flat: global in effect
    global_filters: list = field(default_factory=list)


def parse_rules(text: str) -> Rules:
    rules, section = Rules(), "WORD_GROUPS"
    for block in [b.strip() for b in text.split("\n\n") if b.strip()]:
        lines = [l.strip() for l in block.splitlines()
                 if l.strip() and not l.strip().startswith("#")]
        if not lines:
            continue
        if lines[0].startswith("[") and lines[0].endswith("]"):
            name = lines[0][1:-1].upper()
            if name in ("GLOBAL_FILTER", "WORD_GROUPS"):
                section, lines = name, lines[1:]
        if section == "GLOBAL_FILTER":
            rules.global_filters += [_parse_word(l) for l in lines
                                     if not l.startswith(("!", "+", "@"))]
            continue
        normal, required, cap = [], [], 0
        for line in lines:
            if line.startswith("@"):
                try:
                    cap = int(line[1:]) if int(line[1:]) > 0 else cap
                except ValueError:
                    pass
            elif line.startswith("!"):
                rules.filter_words.append(_parse_word(line[1:]))
            elif line.startswith("+"):
                required.append(_parse_word(line[1:]))
            else:
                normal.append(_parse_word(line))
        if normal or required:
            display = " / ".join(w["display"] or w["word"]
                                 for w in normal + required)
            rules.groups.append({"normal": normal, "required": required,
                                 "max_count": cap, "display": display})
    return rules


def match_group(title: str, rules: Rules):
    """Return matched group dict or None. Priority: global > !filter > group."""
    if not title or not title.strip():
        return None
    low = title.lower()
    if any(_hit(w, low) for w in rules.global_filters):
        return None
    if not rules.groups:
        return {"display": "ALL", "max_count": 0}
    if any(_hit(w, low) for w in rules.filter_words):
        return None
    for g in rules.groups:
        if g["required"] and not all(_hit(w, low) for w in g["required"]):
            continue
        if g["normal"] and not any(_hit(w, low) for w in g["normal"]):
            continue
        return g
    return None


def score(rank: int, appearances: int, hotness: float,
          weights=(0.6, 0.3, 0.1), max_rank: int = 50) -> float:
    if abs(sum(weights) - 1.0) > 1e-9:
        raise ValueError("weights must sum to 1.0")
    rank_s = max(0.0, 1 - (rank - 1) / max_rank)          # rank 1 -> ~1
    freq_s = min(1.0, appearances / 10)                   # seen 10x -> 1
    return weights[0] * rank_s + weights[1] * freq_s + weights[2] * hotness


def digest(items, rules: Rules, mode: str = "incremental", seen=None):
    """items: [{title, platform, rank, appearances, hotness}].
    Applies rules + per-group @cap, sorts by weighted score.
    incremental drops titles in `seen` and returns updated seen set."""
    seen = set(seen or set())
    out, per_group = [], {}
    for it in items:
        g = match_group(it["title"], rules)
        if g is None:
            continue
        if mode == "incremental" and it["title"] in seen:
            continue
        seen.add(it["title"])  # matched = seen, even if @cap drops it now
        cap = g["max_count"]
        if cap and per_group.get(g["display"], 0) >= cap:
            continue
        per_group[g["display"]] = per_group.get(g["display"], 0) + 1
        out.append({**it, "group": g["display"],
                    "score": round(score(it["rank"], it["appearances"],
                                         it["hotness"]), 4)})
    out.sort(key=lambda x: -x["score"])
    return out, seen
