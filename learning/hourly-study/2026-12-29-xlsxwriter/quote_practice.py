"""XlsxWriter practice: foreign-trade quotation sheet.

Key lessons verified here:
1. write_formula() cached value defaults to 0 -- readers that don't recalc
   (openpyxl data_only, some previewers) see 0 unless value= is passed.
2. write() treats strings starting with "=" as formulas (strings_to_formulas
   defaults True) -> customer-supplied text must go through write_string().
3. SKU "00123" must stay a string (leading zero), qty/price stay numbers.
4. XlsxWriter is write-only: it cannot edit an existing xlsx (use openpyxl).
"""
from datetime import date
from pathlib import Path

import xlsxwriter
from openpyxl import load_workbook

OUT = Path(__file__).parent / "quote.xlsx"


def build_quote(path: Path, items: list[dict], quote_date: date) -> float:
    if not items:
        raise ValueError("empty items")
    for it in items:
        if it["qty"] <= 0 or it["unit_price"] < 0 or not it["name"].strip():
            raise ValueError(f"bad item: {it}")

    wb = xlsxwriter.Workbook(str(path))
    ws = wb.add_worksheet("Quotation")
    bold = wb.add_format({"bold": True, "bg_color": "#D9E2F3", "border": 1})
    money = wb.add_format({"num_format": '"$"#,##0.00', "border": 1})
    plain = wb.add_format({"border": 1})
    date_fmt = wb.add_format({"num_format": "yyyy-mm-dd"})

    ws.write_string(0, 0, "Quotation date", bold)
    ws.write_datetime(0, 1, quote_date, date_fmt)
    headers = ["SKU", "Product", "Qty", "Unit Price (USD)", "Amount (USD)"]
    for col, h in enumerate(headers):
        ws.write_string(1, col, h, bold)
    ws.set_column(0, 0, 12); ws.set_column(1, 1, 36)
    ws.set_column(2, 4, 18)
    ws.freeze_panes(2, 0)
    ws.autofilter(1, 0, 1 + len(items), 4)

    total = 0.0
    for i, it in enumerate(items):
        r = 2 + i
        amount = round(it["qty"] * it["unit_price"], 2)
        total += amount
        ws.write_string(r, 0, it["sku"], plain)       # keep leading zeros
        ws.write_string(r, 1, it["name"], plain)      # never write(): "=" injection
        ws.write_number(r, 2, it["qty"], plain)
        ws.write_number(r, 3, it["unit_price"], money)
        # value=amount: cached result, so non-Excel readers don't see 0
        ws.write_formula(r, 4, f"=C{r+1}*D{r+1}", money, value=amount)

    tr = 2 + len(items)
    ws.write_string(tr, 3, "TOTAL", bold)
    ws.write_formula(tr, 4, f"=SUM(E3:E{tr})", money, value=round(total, 2))
    ws.set_landscape(); ws.fit_to_pages(1, 0)
    wb.close()  # forgetting close() leaves a corrupt/incomplete file
    return round(total, 2)


def main() -> None:
    items = [
        {"sku": "00123", "name": "LED Strip Light 5m", "qty": 500, "unit_price": 2.35},
        {"sku": "00456", "name": "=2+2 promo sample", "qty": 100, "unit_price": 0.80},
    ]
    total = build_quote(OUT, items, date(2026, 12, 29))
    assert total == 1255.00, total

    # Test 1: formula present + cached value readable without Excel recalc
    ws = load_workbook(OUT, data_only=False)["Quotation"]
    assert ws["E3"].value == "=C3*D3" and ws["E5"].value == "=SUM(E3:E4)"
    ws_cached = load_workbook(OUT, data_only=True)["Quotation"]
    assert ws_cached["E3"].value == 1175.00 and ws_cached["E5"].value == 1255.00
    print("PASS 1 formula + cached value (no 0-total for previewers)")

    # Test 2: "=2+2 ..." stayed a string, not a formula (injection guard)
    assert ws["B4"].value == "=2+2 promo sample" and ws["B4"].data_type == "s"
    print("PASS 2 write_string blocks formula injection")

    # Test 3: SKU leading zero kept, numbers are numbers, date is a date
    assert ws["A3"].value == "00123" and ws["C3"].value == 500
    assert str(ws["B1"].value)[:10] == "2026-12-29"
    print("PASS 3 SKU string / qty number / date cell")

    # Test 4: bad input rejected before writing
    for bad in ([], [{"sku": "x", "name": "y", "qty": 0, "unit_price": 1}]):
        try:
            build_quote(OUT.with_name("bad.xlsx"), bad, date(2026, 12, 29))
            raise AssertionError("should have raised")
        except ValueError:
            pass
    assert not OUT.with_name("bad.xlsx").exists()
    print("PASS 4 empty/bad items rejected, no file written")
    print("ALL 4 TESTS PASSED")


if __name__ == "__main__":
    main()
