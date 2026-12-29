"""Subtitle QC before compose: cdown/srt silently drops bad entries and
does not check overlaps or reading speed, so validate first, then compose."""
import sys
sys.path.insert(0, "/tmp/srtlib")  # pip install srt (3.5.3 tested)
from datetime import timedelta
import srt

def qc(subs, max_cps=20, min_dur=0.8, max_dur=7.0):
    problems = []
    prev_end = None
    for i, s in enumerate(sorted(subs, key=lambda x: x.start), 1):
        dur = (s.end - s.start).total_seconds()
        if not s.content.strip():
            problems.append(f"#{i} empty content")
        if dur <= 0:
            problems.append(f"#{i} end<=start (compose would silently drop it)")
            continue
        if dur < min_dur:
            problems.append(f"#{i} too short {dur:.2f}s")
        if dur > max_dur:
            problems.append(f"#{i} too long {dur:.2f}s, split it")
        cps = len(s.content.replace("\n", "")) / dur
        if cps > max_cps:
            problems.append(f"#{i} reading speed {cps:.1f} chars/s > {max_cps}")
        if prev_end is not None and s.start < prev_end:
            problems.append(f"#{i} overlaps previous subtitle")
        prev_end = max(prev_end or s.end, s.end)
    return problems

def build_srt(lines):
    """lines: [(start_s, end_s, text)] -> SRT text, or raise with all problems."""
    subs = [srt.Subtitle(i, timedelta(seconds=a), timedelta(seconds=b), t)
            for i, (a, b, t) in enumerate(lines, 1)]
    problems = qc(subs)
    if problems:
        raise ValueError("; ".join(problems))
    return srt.compose(subs)

if __name__ == "__main__":
    # 1. good lines round-trip through parse
    text = build_srt([(0, 2.5, "先分清标记价和最新价"), (2.5, 5, "差价就是滑点来源")])
    back = list(srt.parse(text))
    assert [s.content for s in back] == ["先分清标记价和最新价", "差价就是滑点来源"]
    assert back[1].start == timedelta(seconds=2.5)
    print("PASS 1 round-trip parse/compose")

    # 2. overlap + too-fast + bad time all reported at once (compose alone
    #    would silently drop the bad one and keep the overlap)
    try:
        build_srt([(0, 5, "第一句"), (3, 4, "这句和上一句重叠而且字很多很多很多很多很多"),
                   (6, 6, "零时长")])
        raise AssertionError("should have raised")
    except ValueError as e:
        msg = str(e)
        assert "overlaps" in msg and "reading speed" in msg and "end<=start" in msg, msg
    print("PASS 2 overlap/CPS/bad-time aggregated, nothing silently dropped")

    # 3. blank line inside content: strict compose legalises it away
    out = srt.compose([srt.Subtitle(1, timedelta(0), timedelta(seconds=2), "上\n\n下")])
    assert "上\n下" in out and "\n\n下" not in out
    print("PASS 3 strict compose legalises blank lines (don't rely on them)")

    # 4. garbage block merges into previous content instead of erroring:
    #    parse is tolerant, so QC the parsed result, don't trust raw files
    broken = ("1\n00:00:01,000 --> 00:00:02,000\n好\n\nGARBAGE\n\n"
              "2\n00:00:03,000 --> 00:00:04,000\n好2\n")
    parsed = list(srt.parse(broken))
    assert "GARBAGE" in parsed[0].content  # silently absorbed!
    assert qc(parsed, max_cps=100) == []   # timing fine, content is the risk
    print("PASS 4 tolerant parse absorbs garbage into content (eyeball imports)")
    print("ALL 4 PASS")
