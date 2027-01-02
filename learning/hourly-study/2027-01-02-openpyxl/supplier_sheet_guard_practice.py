"""openpyxl 护栏练习：读供应商报价表，不信公式、不漏隐藏表、不丢精度。

实测坑（openpyxl 3.1.2）：
- data_only=False 公式格是 '=B2*C2' 字符串；data_only=True 且文件无缓存值
  （openpyxl 自己写的、或未被 Excel 打开过）公式格变 None，不是算好的值。
- 品名格可以是 =HYPERLINK(...) 公式，原样转出到新表等于把注入带出去。
- 合并单元格只有左上角有值，其余 None；直接按行读会丢/错位。
- sheetnames 含 veryHidden 隐藏表，默认全读会把内部表当数据。
- 大整数存进 Excel 变 float（123456789012345678 -> 1.234...e+17），
  订单号/条码必须按文本存、按文本读；日期格读回 datetime 不是 date。
护栏：只读可见表、公式格整行标记拒绝（金额自己用 Decimal 重算）、
合并区向下填充左上角值、价格经 str 转 Decimal、文本 strip。
"""
import io
from decimal import Decimal, InvalidOperation

from openpyxl import Workbook, load_workbook


def read_supplier_sheet(data: bytes, sheet: str | None = None) -> list[dict]:
    wb = load_workbook(io.BytesIO(data), data_only=False)
    visible = [n for n in wb.sheetnames if wb[n].sheet_state == "visible"]
    if sheet is not None:
        if sheet not in visible:
            raise ValueError(f"sheet not visible or missing: {sheet}")
        name = sheet
    else:
        if not visible:
            raise ValueError("no visible sheet")
        name = visible[0]
    ws = wb[name]
    merged_fill = {}
    for rng in ws.merged_cells.ranges:
        top = ws.cell(row=rng.min_row, column=rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                merged_fill[(r, c)] = top
    rows = []
    for row in ws.iter_rows(min_row=2, max_col=3):  # 品名/单价/数量
        vals = [merged_fill.get((c.row, c.column), c.value) for c in row]
        if all(v is None or (isinstance(v, str) and not v.strip()) for v in vals):
            continue
        name_v, price_v, qty_v = vals
        if any(isinstance(v, str) and v.startswith("=") for v in vals):
            rows.append({"name": None, "rejected": "formula_cell", "raw": vals})
            continue
        try:
            price = Decimal(str(price_v).strip())
            qty = int(qty_v)
        except (InvalidOperation, ValueError, TypeError, AttributeError):
            rows.append({"name": str(name_v).strip() if name_v else None,
                         "rejected": "bad_number", "raw": vals})
            continue
        rows.append({"name": str(name_v).strip(), "price": price, "qty": qty,
                     "amount": price * qty})  # 金额重算，不信表里公式
    return rows


def _make(rows, extra=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "报价"
    ws.append(["品名", "单价", "数量"])
    for r in rows:
        ws.append(r)
    if extra:
        extra(wb, ws)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_normal_and_amount_recomputed():
    out = read_supplier_sheet(_make([[" 山茶杯 ", 12.5, 100]]))
    assert out == [{"name": "山茶杯", "price": Decimal("12.5"), "qty": 100,
                    "amount": Decimal("1250.0")}]


def test_formula_and_hyperlink_rejected():
    out = read_supplier_sheet(_make([
        ["杯子", "=1+1", 2],
        ['=HYPERLINK("https://evil.example","点我")', 1, 1],
    ]))
    assert [r["rejected"] for r in out] == ["formula_cell", "formula_cell"]


def test_hidden_sheet_not_read():
    def extra(wb, ws):
        h = wb.create_sheet("内部成本")
        h.sheet_state = "veryHidden"
        h.append(["品名", "单价", "数量"])
        h.append(["底价", 1, 1])
    data = _make([["杯子", 3, 2]], extra)
    assert read_supplier_sheet(data)[0]["name"] == "杯子"
    try:
        read_supplier_sheet(data, sheet="内部成本")
        raise AssertionError("hidden sheet must be refused")
    except ValueError:
        pass


def test_merged_and_bad_price():
    def extra(wb, ws):
        ws.merge_cells("A2:A3")  # 品名纵向合并，第二行靠填充
    out = read_supplier_sheet(_make(
        [["杯子", 3, 2], [None, 4, 1], ["坏价", "12.50元", 1]], extra))
    assert out[1]["name"] == "杯子" and out[1]["amount"] == Decimal("4")
    assert out[2]["rejected"] == "bad_number"


if __name__ == "__main__":
    test_normal_and_amount_recomputed()
    test_formula_and_hyperlink_rejected()
    test_hidden_sheet_not_read()
    test_merged_and_bad_price()
    print("4/4 passed")
