"""Segno practice: channel QR + error correction + micro trap + vCard.

Run: pip install segno && python3 qr_practice.py
"""
import io
import struct

import segno
from segno import helpers
from segno.encoder import DataOverflowError


def png_size(data: bytes) -> tuple[int, int]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    return struct.unpack(">II", data[16:24])  # IHDR width, height


def make_channel_qr(url: str, error: str = "m") -> segno.QRCode:
    # make_qr never returns a Micro QR; scanners/covers expect normal QR.
    if not url.startswith("https://"):
        raise ValueError(f"refuse non-https QR target: {url!r}")
    return segno.make_qr(url, error=error)


def test_channel_qr_png_dimensions():
    qr = make_channel_qr("https://t.me/dilichianxing")
    assert qr.designator == "2-M" and not qr.is_micro
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=10, border=4)
    # version 2 = 25 modules; (25 + 2*4 border) * 10 scale = 330 px
    assert png_size(buf.getvalue()) == (330, 330)
    buf0 = io.BytesIO()
    qr.save(buf0, kind="png", scale=10, border=0)
    assert png_size(buf0.getvalue()) == (250, 250)  # no quiet zone: risky to scan


def test_boost_error_and_micro_trap():
    # boost_error (default True) raises EC level for free within same version
    assert segno.make_qr("hello", error="l", boost_error=True).designator == "1-H"
    assert segno.make_qr("hello", error="l", boost_error=False).designator == "1-L"
    # segno.make() silently returns Micro QR for short content
    assert segno.make("RAIN").is_micro
    assert not segno.make_qr("RAIN").is_micro


def test_vcard_and_overflow_guard():
    card = helpers.make_vcard(
        name="Tang;Guosong", displayname="pp", org="Foreign Trade",
        url="https://t.me/dilichianxing",
    )
    assert not card.is_micro
    svg = io.BytesIO()
    card.save(svg, kind="svg", scale=4)
    assert b"<svg" in svg.getvalue()
    try:
        segno.make_qr("x" * 3000)
    except DataOverflowError:
        pass
    else:
        raise AssertionError("oversized content must raise DataOverflowError")
    try:
        make_channel_qr("http://example.com")
    except ValueError:
        pass
    else:
        raise AssertionError("non-https target must be refused")


if __name__ == "__main__":
    test_channel_qr_png_dimensions()
    test_boost_error_and_micro_trap()
    test_vcard_and_overflow_guard()
    print("3/3 tests passed")
