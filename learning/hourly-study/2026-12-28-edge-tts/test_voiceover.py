"""Offline tests for voiceover.py (no network). Run: python test_voiceover.py"""
from voiceover import build_srt, chunk_script, make_ssml
from edge_tts.config import TTSConfig

passed = 0

# 1. Long CJK script splits within byte limit, at sentence punctuation, lossless
script = "开仓前先算这三个数，仓位大小、止损距离、强平距离。" * 30
chunks = chunk_script(script, byte_limit=120)
assert len(chunks) > 1
assert all(len(c.encode()) <= 120 for c in chunks), [len(c.encode()) for c in chunks]
assert "".join(chunks).replace(" ", "") == script.replace(" ", "")
assert all(c.rstrip().endswith(("。", "，")) for c in chunks[:-1]), chunks[:2]
passed += 1
print(f"1 ok: {len(script)} chars -> {len(chunks)} chunks, each <=120 bytes, split at punctuation")

# 2. Boundary ticks -> exact SRT timestamps (10,000,000 ticks = 1s)
srt = build_srt([
    {"type": "SentenceBoundary", "offset": 0, "duration": 15_000_000,
     "text": "开仓前先算这三个数。"},
    {"type": "SentenceBoundary", "offset": 16_000_000, "duration": 20_000_000,
     "text": "仓位，止损，强平距离。"},
])
assert "00:00:00,000 --> 00:00:01,500" in srt, srt
assert "00:00:01,600 --> 00:00:03,600" in srt, srt
passed += 1
print("2 ok: ticks->SRT timestamps exact")
print(srt)

# 3. SSML escapes XML and carries voice + rate; control chars cleaned
ssml = make_ssml("涨幅 > 5% & 跌幅 < 3%\x0b别追高", rate="+10%")
assert "&gt;" in ssml and "&amp;" in ssml and "&lt;" in ssml
assert "XiaoxiaoNeural" in ssml and "+10%" in ssml and "\x0b" not in ssml
passed += 1
print("3 ok: SSML escaped, voice/rate present, vertical-tab cleaned")

# 4. Config validation rejects bad voice / bad rate format
for voice, rate in [("bad voice", "+0%"), ("zh-CN-XiaoxiaoNeural", "10")]:
    try:
        TTSConfig(voice, rate, "+0%", "+0Hz", "SentenceBoundary")
        raise AssertionError(f"should reject {voice} {rate}")
    except ValueError:
        pass
passed += 1
print("4 ok: invalid voice/rate rejected")

print(f"\n{passed}/4 tests passed")
