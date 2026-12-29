# 2026-12-29 14:49 本轮：py-pdf/fpdf2（生成 PDF 发票/报价单）

- 仓库：https://github.com/py-pdf/fpdf2 ，LGPL-3.0，pip 实测 fpdf2 2.9.0。纯 Python，依赖只有 Pillow + fontTools；PyFPDF 的继任者，成熟活跃维护。
- 能力：Unicode TTF 子集嵌入、表格、自动分页、页眉页脚、图片/链接、加密/签名、HTML 转 PDF、模板批量渲染。
- 实测坑 1（最重要）：内置核心字体（helvetica 等）只支持 Latin-1，中文直接抛 `FPDFUnicodeEncodingException`，不会静默变乱码。中文单据必须 `add_font()` 嵌入 Unicode 字体；实测系统 NotoSansCJK .ttc 可用，子集嵌入后整份中文报价 PDF 只有约 5KB。
- 实测坑 2：金额先用 Decimal 校验+算总再渲染，qty<=0/负价/空品名在生成前拦截——总价错的 PDF 发出去比没发更糟。
- 实测：80 行明细自动分页到多页，不用自己算行高分页；`set_compression(False)` 可让测试直接 grep PDF 文本（生产保持默认压缩）。
- 练习：invoice_pdf_practice.py，4/4 过（总价 1255.00+PDF 字节、坏条目拦截、中文核心字体报错+嵌入 CJK 成功、长单自动分页）。
- 用到 pp：外贸报价单/形式发票 PDF 批量生成（与上一轮 XlsxWriter 报价表、itsdangerous 签名下载链接拼成：生成 xlsx+pdf → 签名过期链接发客户）；模拟盘月报、内容数据报告同理。注意 LGPL-3.0：作为库调用没问题，别改库源码再闭源分发。
