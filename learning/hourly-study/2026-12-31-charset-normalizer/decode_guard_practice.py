"""Guarded decoding of customer files with unknown encoding.

charset_normalizer (Ousret/charset_normalizer, tested 3.5.3) guesses an
encoding from raw bytes. Measured pitfalls this guard handles:
- Tiny input is misdetected: b'caf\\xe9' (cp1252) -> utf_16_be garbage,
  short GBK -> big5hkscs garbage. Short non-ASCII needs a declared encoding.
- Empty input returns utf_8 (not None); real binary returns None.
- str(match) strips a BOM, raw.decode(match.encoding) keeps \\ufeff.
- Coherence is 0.0 for correctly detected Chinese: never gate CJK on it.
- Detection may return a superset (gbk bytes -> gb18030): fine to decode,
  wrong to assert equality with the declared name.
- A declared encoding (HTTP/XML/CSV header) wins when it decodes cleanly.
"""
from charset_normalizer import from_bytes

MIN_BYTES_TO_GUESS = 32
MAX_CHAOS = 0.2


class UndecodableError(ValueError):
    pass


def decode_customer_file(raw: bytes, declared: str | None = None) -> dict:
    if not raw:
        raise UndecodableError("empty input: detector would say utf_8, but there is no text")
    if declared:
        try:
            text = raw.decode(declared)  # strict: wrong declaration fails loudly
            return {"text": text.lstrip("\ufeff"), "encoding": declared, "source": "declared"}
        except (UnicodeDecodeError, LookupError):
            pass  # fall through to detection, flagged in the result
    has_bom = raw.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff"))
    if not has_bom and len(raw) < MIN_BYTES_TO_GUESS and any(b > 127 for b in raw):
        raise UndecodableError(
            f"only {len(raw)} bytes with non-ASCII: guessing is unreliable, ask for declared encoding"
        )
    best = from_bytes(raw).best()
    if best is None:
        raise UndecodableError("no charset match: input looks binary, not text")
    if best.chaos > MAX_CHAOS:
        raise UndecodableError(f"chaos {best.chaos:.2f} too high for {best.encoding}, needs human check")
    return {
        "text": str(best),  # BOM already stripped by the library
        "encoding": best.encoding,
        "source": "detected" if not declared else "detected_after_declared_failed",
        "chaos": best.chaos,
    }


def _expect_error(fn) -> bool:
    try:
        fn()
    except UndecodableError:
        return True
    return False


if __name__ == "__main__":
    gbk = ("客户名单：张三，湖南郴州，订单金额五千美元，交货期三十天。" * 10).encode("gbk")

    # 1. Long GBK detected (as gb18030 superset) and decoded correctly.
    r = decode_customer_file(gbk)
    assert r["encoding"] in {"gb18030", "gbk"} and "张三" in r["text"] and r["source"] == "detected", r

    # 2. Declared wins when clean; wrong declaration falls back, flagged.
    r = decode_customer_file("café, prix 10 euros".encode("cp1252"), declared="cp1252")
    assert r["text"].startswith("café") and r["source"] == "declared", r
    r = decode_customer_file(gbk, declared="utf-8")
    assert "张三" in r["text"] and r["source"] == "detected_after_declared_failed", r

    # 3. Tiny non-ASCII without declaration is refused, not guessed.
    assert _expect_error(lambda: decode_customer_file("café".encode("cp1252")))
    assert _expect_error(lambda: decode_customer_file("张三郴州".encode("gbk")))

    # 4. Binary and empty refused; BOM stripped from detected text.
    import os
    assert _expect_error(lambda: decode_customer_file(os.urandom(2048)))
    assert _expect_error(lambda: decode_customer_file(b""))
    r = decode_customer_file(b"\xef\xbb\xbfname,city\nZhang,Chenzhou\n")
    assert not r["text"].startswith("\ufeff") and r["text"].startswith("name"), r

    print("4/4 passed")
