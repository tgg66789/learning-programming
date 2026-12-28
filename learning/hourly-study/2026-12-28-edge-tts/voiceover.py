"""Hourly study practice: rany2/edge-tts (free Edge neural TTS + SRT).

Learned mechanism:
- Communicate(text, voice).save(mp3, srt): opens a WebSocket to
  speech.platform.bing.com readaloud, sends a config frame (boundary type)
  then one SSML frame per text chunk; audio frames + Word/SentenceBoundary
  metadata (offset/duration in 100ns ticks) stream back.
- Text is XML-escaped, cleaned of incompatible control chars, then split
  by *byte* length (4096) preferring newline/space, then CJK sentence
  punctuation (。！？… before ，、；：), never inside a UTF-8 char or XML entity.
- SubMaker turns boundary ticks into SRT cues (1s = 10,000,000 ticks).
- No API key; auth is a trusted-client token + Sec-MS-GEC DRM token
  (SHA-256 over 5-minute-rounded Windows-epoch ticks) + MUID cookie.
  Custom SSML is rejected by the service; only rate/volume/pitch/voice.

Real synthesis needs direct/proxied WSS to speech.platform.bing.com.
In the Muse VM that host is blocked by the egress proxy (SSL errors),
so synthesize() below is for a normal network; tests cover offline parts.
"""
import asyncio
from xml.sax.saxutils import escape

import edge_tts
from edge_tts.config import TTSConfig
from edge_tts.protocol import mkssml
from edge_tts.submaker import SubMaker
from edge_tts.text import remove_incompatible_characters, split_text_by_byte_length

VOICE_ZH = "zh-CN-XiaoxiaoNeural"   # 小红书中文配音
VOICE_EN = "en-US-EmmaMultilingualNeural"  # TikTok 英文配音（库默认）


def chunk_script(script: str, byte_limit: int = 4096) -> list[str]:
    """Split a video script the same way Communicate does before sending."""
    cleaned = escape(remove_incompatible_characters(script))
    return [c.decode("utf-8") if isinstance(c, bytes) else c
            for c in split_text_by_byte_length(cleaned, byte_limit)]


def build_srt(boundaries: list[dict]) -> str:
    """Boundary events (ticks) -> SRT, via the library's SubMaker."""
    maker = SubMaker()
    for msg in boundaries:
        maker.feed(msg)
    return maker.get_srt()


def make_ssml(text: str, voice: str = VOICE_ZH, rate: str = "+0%") -> str:
    cfg = TTSConfig(voice, rate, "+0%", "+0Hz", "SentenceBoundary")
    return mkssml(cfg, escape(remove_incompatible_characters(text)))


async def synthesize(script: str, mp3: str, srt: str,
                     voice: str = VOICE_ZH, rate: str = "+0%") -> None:
    """One call: script -> MP3 + sentence-level SRT (needs open network)."""
    await edge_tts.Communicate(script, voice, rate=rate).save(mp3, srt)


if __name__ == "__main__":
    asyncio.run(synthesize("开仓前先算这三个数。", "demo.mp3", "demo.srt"))
