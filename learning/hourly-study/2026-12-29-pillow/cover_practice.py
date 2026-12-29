"""Pillow practice: Xiaohongshu/TikTok cover generation with safe margins.

Key lessons exercised:
- Chinese has no spaces: wrap by measured pixel width (draw.textlength),
  not by character count or textwrap.
- Auto-shrink font until title fits max_lines; fail loudly if it never fits
  (never ship a cover with clipped/overflowing title).
- RGBA -> JPEG raises OSError; flatten onto background first.
- ImageOps.fit center-crops to exact size; thumbnail() keeps aspect ratio.
"""
from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
BG = (18, 24, 38)
FG = (255, 255, 255)
ACCENT = (255, 193, 7)


def wrap_by_pixel(draw, text, font, max_width):
    """Greedy char wrap measured in pixels (works for CJK without spaces)."""
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if cur and draw.textlength(cur + ch, font=font) > max_width:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def fit_title(draw, text, max_width, max_lines, start=110, floor=40):
    """Shrink font until wrapped title fits; raise if even floor overflows."""
    size = start
    while size >= floor:
        font = ImageFont.truetype(FONT, size)
        lines = wrap_by_pixel(draw, text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines
        size -= 6
    raise ValueError(f"title too long to fit {max_lines} lines: {text!r}")


def make_cover(title, subtitle, size=(1080, 1440), margin=80):
    img = Image.new("RGB", size, BG)
    draw = ImageDraw.Draw(img)
    max_w = size[0] - 2 * margin
    font, lines = fit_title(draw, title, max_w, max_lines=3)
    y = 320
    draw.rectangle([margin, y - 40, margin + 120, y - 24], fill=ACCENT)
    for line in lines:
        assert draw.textlength(line, font=font) <= max_w, "line overflows margin"
        draw.text((margin, y), line, font=font, fill=FG)
        y += int(font.size * 1.25)
    sub_font = ImageFont.truetype(FONT, 44)
    for line in wrap_by_pixel(draw, subtitle, sub_font, max_w):
        draw.text((margin, y + 30), line, font=sub_font, fill=(180, 190, 205))
        y += 60
    return img


def flatten_for_jpeg(img, bg=(255, 255, 255)):
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        base = Image.new("RGB", img.size, bg)
        base.paste(img, mask=img.split()[3])
        return base
    return img.convert("RGB")


def test_wrap_pixel():
    img = Image.new("RGB", (1080, 200)); d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, 80)
    lines = wrap_by_pixel(d, "仓位怎么算开仓前先算这三个数别再凭感觉下单了", font, 920)
    assert len(lines) >= 2
    assert all(d.textlength(l, font=font) <= 920 for l in lines)
    assert "".join(lines) == "仓位怎么算开仓前先算这三个数别再凭感觉下单了"
    print("ok wrap_by_pixel", lines)


def test_fit_and_reject():
    img = Image.new("RGB", (1080, 200)); d = ImageDraw.Draw(img)
    font, lines = fit_title(d, "资金费率到底是什么为什么多空要互相付钱", 920, max_lines=2)
    assert len(lines) <= 2 and font.size < 110  # had to shrink
    try:
        fit_title(d, "长" * 200, 920, max_lines=2)
        raise AssertionError("overlong title not rejected")
    except ValueError:
        pass
    print("ok fit_title shrink to", font.size, "and rejects overlong")


def test_cover_pixels():
    cover = make_cover("仓位怎么算？", "开仓前先算这 3 个数 · 新手避坑")
    assert cover.size == (1080, 1440) and cover.mode == "RGB"
    # title area must contain non-background pixels; corners stay background
    region = cover.crop((80, 280, 1000, 800))
    assert any(px != BG for px in region.getdata())
    assert cover.getpixel((5, 5)) == BG and cover.getpixel((1075, 1435)) == BG
    cover.save("/tmp/cover_test.png")
    print("ok cover 1080x1440, text drawn inside margins")


def test_alpha_and_fit():
    rgba = Image.new("RGBA", (400, 300), (255, 0, 0, 128))
    try:
        rgba.save("/tmp/bad.jpg"); raise AssertionError("RGBA jpeg should fail")
    except (OSError, ValueError):
        pass
    flat = flatten_for_jpeg(rgba)
    flat.save("/tmp/flat.jpg")
    assert Image.open("/tmp/flat.jpg").mode == "RGB"
    wide = Image.new("RGB", (1920, 1080), (0, 128, 255))
    fitted = ImageOps.fit(wide, (1080, 1440))  # center-crop, exact size
    assert fitted.size == (1080, 1440)
    thumb = wide.copy(); thumb.thumbnail((540, 540))  # keep aspect
    assert thumb.size == (540, 304) or thumb.size == (540, 303), thumb.size
    print("ok RGBA flatten + ImageOps.fit crop + thumbnail aspect", thumb.size)


if __name__ == "__main__":
    test_wrap_pixel(); test_fit_and_reject(); test_cover_pixels(); test_alpha_and_fit()
    print("ALL 4 TESTS PASSED")
