"""yt-dlp format-selection practice (offline, no downloading).

Learned from yt-dlp/yt-dlp README "FORMAT SELECTION" + yt_dlp/utils/_utils.py
FormatSorter (default order) and yt_dlp/YoutubeDL.py build_format_selector.

Key ideas:
- Default selector is bv*+ba/b: best format containing video, merged with
  best audio-only; fall back to best combined format. Merge needs ffmpeg.
- bv = video-only, bv* = contains video (may also contain audio),
  ba = audio-only, b = contains both video and audio.
- Filters in brackets: bv[height<=720], unknown values are excluded
  unless the operator gets a '?' suffix (height<=?720).
- Sorting (-S / format_sort) decides what "best" means. Default order puts
  res/fps/vcodec before size/br, so at equal resolution vp9 beats h264
  even at a lower bitrate. res:720 caps preference at 720p; +size prefers
  the smallest file (and can pick a combined format, making +ba a no-op
  because multistreams are off by default).

Run:  pip install yt-dlp && python format_selector_practice.py
"""
import copy
import re

FORMATS = [
    {"format_id": "137", "ext": "mp4", "height": 1080, "width": 1920,
     "vcodec": "avc1", "acodec": "none", "tbr": 4500, "fps": 30,
     "protocol": "https", "filesize": 50_000_000},
    {"format_id": "248", "ext": "webm", "height": 1080, "width": 1920,
     "vcodec": "vp9", "acodec": "none", "tbr": 2600, "fps": 30,
     "protocol": "https", "filesize": 30_000_000},
    {"format_id": "136", "ext": "mp4", "height": 720, "width": 1280,
     "vcodec": "avc1", "acodec": "none", "tbr": 2300, "fps": 30,
     "protocol": "https", "filesize": 25_000_000},
    {"format_id": "140", "ext": "m4a", "vcodec": "none", "acodec": "mp4a",
     "abr": 128, "tbr": 128, "protocol": "https", "filesize": 3_000_000},
    {"format_id": "18", "ext": "mp4", "height": 360, "width": 640,
     "vcodec": "avc1", "acodec": "mp4a", "tbr": 600, "fps": 30,
     "protocol": "https", "filesize": 8_000_000},
]


def select(selector, format_sort=None):
    """Run yt-dlp's real selector offline against FORMATS."""
    from yt_dlp import YoutubeDL

    opts = {"quiet": True, "no_warnings": True}
    if format_sort:
        opts["format_sort"] = format_sort
    ydl = YoutubeDL(opts)
    info = {"id": "test", "title": "t", "formats": copy.deepcopy(FORMATS)}
    ydl.sort_formats(info)  # sorts worst -> best
    fn = ydl.build_format_selector(selector)
    return [f["format_id"] for f in fn(
        {"formats": info["formats"], "incomplete_formats": False})]


class DownloadArchive:
    """Mini version of --download-archive: 'extractor id' per line,
    already-archived videos are skipped on the next run."""

    def __init__(self, text=""):
        self.seen = {line.strip() for line in text.splitlines() if line.strip()}

    def should_download(self, extractor, video_id):
        return f"{extractor} {video_id}" not in self.seen

    def record(self, extractor, video_id):
        self.seen.add(f"{extractor} {video_id}")

    def dump(self):
        return "\n".join(sorted(self.seen)) + "\n"


def pick_subtitle_langs(available, wanted="en.*,zh.*,-live_chat"):
    """Mini --sub-langs: comma list, regex allowed, '-' prefix excludes."""
    picked = []
    for lang in available:
        keep = False
        for rule in wanted.split(","):
            if rule.startswith("-"):
                if re.fullmatch(rule[1:], lang):
                    keep = False
            elif re.fullmatch(rule, lang):
                keep = True
        if keep:
            picked.append(lang)
    return picked


def main():
    # 1. Default bv*+ba/b: vp9 (248) beats h264 (137) at 1080p despite
    #    lower bitrate, because vcodec ranks before size/br by default.
    assert select("bv*+ba/b") == ["248+140"], select("bv*+ba/b")

    # 2. Height filter caps the video stream; audio still merges.
    assert select("bv[height<=720]+ba/b") == ["136+140"]

    # 3. b = best combined (single file, no merge); ba = audio only.
    assert select("b") == ["18"]
    assert select("ba") == ["140"]

    # 4. -S res:720 prefers <=720p; -S +size prefers smallest, which here
    #    picks combined 18 and makes +ba a no-op (multistreams off).
    assert select("bv*+ba/b", ["res:720"]) == ["136+140"]
    assert select("bv*+ba/b", ["+size"]) == ["18"]

    # 5. Archive dedup + subtitle language rules.
    arc = DownloadArchive("youtube abc123\n")
    assert not arc.should_download("youtube", "abc123")
    assert arc.should_download("youtube", "xyz789")
    arc.record("youtube", "xyz789")
    assert "youtube xyz789" in arc.dump()
    assert pick_subtitle_langs(
        ["en", "en-US", "zh-Hans", "ja", "live_chat"]) == ["en", "en-US", "zh-Hans"]

    print("all 5 tests passed")
    print("bv*+ba/b ->", select("bv*+ba/b"),
          "| bv[height<=720]+ba/b ->", select("bv[height<=720]+ba/b"),
          "| -S res:720 ->", select("bv*+ba/b", ["res:720"]))


if __name__ == "__main__":
    main()
