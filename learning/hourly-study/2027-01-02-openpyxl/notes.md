# 2027-01-02 openpyxl：读供应商报价表护栏

- 官方仓不在 GitHub（foss.heptapod.net/openpyxl/openpyxl），GitHub 上 ericgazoni/openpyxl 只是 clone 镜像（206 stars）；本机实测 3.1.2。读/写 xlsx/xlsm，XlsxWriter 只写、openpyxl 读写。
- 公式坑：data_only=False 公式格是 `=B2*C2` 字符串；data_only=True 且文件无缓存值（openpyxl 写的/没被 Excel 打开过）公式格变 None，不是算好的值。金额一律自己 Decimal 重算，不信表里公式。
- 注入坑：品名格可为 `=HYPERLINK("https://evil.example","点我")`，原样转出新表等于带出注入；公式格整行标记拒绝。
- 合并单元格只有左上角有值、其余 None，按行直读丢值错位；护栏按 merged_cells.ranges 填充。
- sheetnames 含 veryHidden 隐藏表，全读会把内部成本表当数据；只读 visible，指定隐藏表直接拒绝。
- 大整数进 Excel 变 float（123456789012345678 -> 1.234...e+17 精度丢），订单号/条码按文本存读；日期格读回 datetime 不是 date；`00123` 文本保前导零、数值则丢。
- 练习 supplier_sheet_guard_practice.py：只读可见表+公式拒绝+合并填充+Decimal 重算，4/4 过（首测合并区间写错一行，修正后过）。
- 用到 pp：外贸供应商报价表/客户名单 Excel 入库护栏；与 XlsxWriter（生成报价单）、charset-normalizer（CSV 编码）拼客户文件流水线。
