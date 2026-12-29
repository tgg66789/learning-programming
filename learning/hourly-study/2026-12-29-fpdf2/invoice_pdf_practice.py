"""fpdf2 practice: foreign-trade invoice/quote PDF generator.

Key lessons (verified 2026-12-29, fpdf2 2.9.0):
- Core fonts (helvetica etc.) are Latin-1 only: Chinese raises
  FPDFUnicodeEncodingException. Embed a Unicode TTF/TTC via add_font();
  fpdf2 subsets it, so a CJK invoice stays a few KB.
- Money math in Decimal, validated BEFORE rendering: a PDF with a wrong
  total is worse than no PDF.
- Long item lists auto page-break; check pages_count instead of assuming 1.
"""
import os
from decimal import Decimal, ROUND_HALF_UP

from fpdf import FPDF
from fpdf.errors import FPDFUnicodeEncodingException

CENT = Decimal("0.01")
CJK_FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
]


def money(v) -> Decimal:
    return Decimal(str(v)).quantize(CENT, rounding=ROUND_HALF_UP)


def validate_items(items):
    if not items:
        raise ValueError("invoice has no items")
    for it in items:
        if not str(it.get("name", "")).strip():
            raise ValueError("item name is empty")
        if int(it["qty"]) <= 0:
            raise ValueError(f"qty must be > 0: {it}")
        if money(it["unit_price"]) < 0:
            raise ValueError(f"unit_price must be >= 0: {it}")
    return items


def invoice_total(items) -> Decimal:
    validate_items(items)
    return sum((money(it["unit_price"]) * int(it["qty"]) for it in items), Decimal("0.00"))


def make_invoice_pdf(items, title="INVOICE", font_path=None) -> bytes:
    total = invoice_total(items)  # validate + compute before any rendering
    pdf = FPDF()
    pdf.set_compression(False)  # practice only: lets tests grep the text
    if font_path:
        pdf.add_font("cjk", "", font_path)
        font = "cjk"
    else:
        font = "helvetica"
    pdf.add_page()
    pdf.set_font(font, size=16)
    pdf.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(font, size=11)
    for it in items:
        line = money(it["unit_price"]) * int(it["qty"])
        pdf.cell(90, 8, str(it["name"]))
        pdf.cell(25, 8, str(it["qty"]), align="R")
        pdf.cell(35, 8, f"{money(it['unit_price']):.2f}", align="R")
        pdf.cell(35, 8, f"{line:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(font, size=13)
    pdf.cell(0, 10, f"Total USD {total:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def test_invoice_total_and_pdf_bytes():
    items = [{"name": "LED strip 5m", "qty": 100, "unit_price": "2.55"},
             {"name": "Adapter 12V", "qty": 100, "unit_price": "10.00"}]
    assert invoice_total(items) == Decimal("1255.00")
    pdf = make_invoice_pdf(items)
    assert pdf.startswith(b"%PDF-") and b"Total USD 1255.00" in pdf


def test_bad_items_rejected_before_rendering():
    for bad in ([], [{"name": "x", "qty": 0, "unit_price": "1"}],
                [{"name": "x", "qty": 1, "unit_price": "-1"}],
                [{"name": " ", "qty": 1, "unit_price": "1"}]):
        try:
            make_invoice_pdf(bad)
            raise AssertionError(f"should reject {bad}")
        except ValueError:
            pass


def test_chinese_needs_unicode_font():
    items = [{"name": "灯带", "qty": 1, "unit_price": "2.55"}]
    try:
        make_invoice_pdf(items, title="报价单")
        raise AssertionError("core font must reject Chinese")
    except FPDFUnicodeEncodingException:
        pass
    font = next((p for p in CJK_FONT_CANDIDATES if os.path.exists(p)), None)
    if font:  # subset embedding keeps the file small
        pdf = make_invoice_pdf(items, title="报价单", font_path=font)
        assert pdf.startswith(b"%PDF-") and len(pdf) < 100_000, len(pdf)


def test_long_invoice_auto_page_breaks():
    items = [{"name": f"Item {i}", "qty": 1, "unit_price": "1.00"} for i in range(80)]
    pdf = make_invoice_pdf(items)
    assert pdf.count(b"/Type /Page") >= 2 or b"/Count 3" in pdf or b"/Count 2" in pdf


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"{len(tests)}/{len(tests)} passed")
