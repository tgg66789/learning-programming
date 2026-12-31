"""Safe parsing of untrusted XML (sitemap / RSS / supplier feed) with defusedxml.

Guard rules learned by probing defusedxml 0.7.1:
- forbid_entities / forbid_external default True, but forbid_dtd defaults
  False: a bare <!DOCTYPE ... SYSTEM "http://..."> declaration passes.
  Untrusted input must pass forbid_dtd=True explicitly.
- Predefined entities (&amp; etc.) still work; only declared entities block.
- defusedxml stops entity/DTD attacks, not size/depth bombs: cap bytes and
  element count/depth ourselves before trusting the tree.
"""
from defusedxml import ElementTree as DET
from defusedxml.common import DefusedXmlException

MAX_BYTES = 2_000_000
MAX_ELEMENTS = 50_000


def parse_untrusted(data: bytes):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("expected bytes")
    if len(data) > MAX_BYTES:
        raise ValueError(f"xml too large: {len(data)} > {MAX_BYTES}")
    # Raises DTDForbidden / EntitiesForbidden / ExternalReferenceForbidden,
    # all subclasses of DefusedXmlException; ParseError for malformed XML.
    root = DET.fromstring(bytes(data), forbid_dtd=True,
                          forbid_entities=True, forbid_external=True)
    count = sum(1 for _ in root.iter())
    if count > MAX_ELEMENTS:
        raise ValueError(f"too many elements: {count}")
    return root


def sitemap_urls(data: bytes) -> list[str]:
    root = parse_untrusted(data)
    urls = []
    for el in root.iter():
        if el.tag.rsplit("}", 1)[-1] == "loc" and el.text:
            url = el.text.strip()
            if url.startswith(("https://", "http://")):
                urls.append(url)
    return urls


def _blocked(data: bytes) -> bool:
    try:
        parse_untrusted(data)
        return False
    except DefusedXmlException:
        return True


def main() -> None:
    # 1. Normal sitemap with namespace + predefined entity parses.
    sm = (b'<?xml version="1.0" encoding="UTF-8"?>'
          b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          b'<url><loc>https://example.com/a?x=1&amp;y=2</loc></url>'
          b'<url><loc>https://example.com/b</loc></url>'
          b'<url><loc>javascript:alert(1)</loc></url></urlset>')
    assert sitemap_urls(sm) == ["https://example.com/a?x=1&y=2",
                                "https://example.com/b"]

    # 2. Billion-laughs style nested entities blocked.
    bomb = (b'<!DOCTYPE r [<!ENTITY a "0123456789">'
            b'<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">'
            b'<!ENTITY c "&b;&b;&b;&b;&b;&b;&b;&b;">]><r>&c;</r>')
    assert _blocked(bomb)

    # 3. XXE local-file entity blocked, file content never returned.
    xxe = (b'<!DOCTYPE r [<!ENTITY x SYSTEM "file:///etc/passwd">]>'
           b'<r>&x;</r>')
    assert _blocked(xxe)

    # 4. The default pitfall: forbid_dtd=False lets an external DTD
    #    declaration through; our guard (True) blocks it.
    ext_dtd = b'<!DOCTYPE r SYSTEM "http://127.0.0.1:9/x.dtd"><r>ok</r>'
    assert DET.fromstring(ext_dtd).text == "ok"  # library default passes
    assert _blocked(ext_dtd)                      # guard blocks

    # 5. Oversize input rejected before parsing.
    try:
        parse_untrusted(b"<r>" + b"x" * MAX_BYTES + b"</r>")
        raise AssertionError("oversize not rejected")
    except ValueError:
        pass

    print("5/5 passed: sitemap+&amp;, entity bomb, XXE, "
          "external-DTD default pitfall, oversize cap")


if __name__ == "__main__":
    main()
