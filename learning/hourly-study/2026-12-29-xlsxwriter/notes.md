# jmcnamara/XlsxWriter（生成 Excel 报价单/报表）

- 仓库：https://github.com/jmcnamara/XlsxWriter ，4,008 stars / 700 forks，pip 实测 XlsxWriter 3.3.7，纯标准库零依赖，Python 3.8+。
- 定位：只写不改——从零生成 xlsx（格式/公式/图表/条件格式/数据验证/冻结窗格/筛选/打印设置全支持）；改已有文件用 openpyxl（其 GitHub 只是旧镜像，官方在 GitLab）。大文件有 constant_memory 模式，但必须逐行顺序写。
- 实测坑 1：write_formula() 公式缓存值默认 0，不传 value= 时 Excel 打开会重算没事，但 openpyxl data_only、部分预览器读到总价 0。报价单必须把 Python 算好的值传 value=。
- 实测坑 2：write() 默认 strings_to_formulas=True，"=2+2" 被当公式写入（data_type=f）。客户给的产品名/SKU 一律 write_string()，数字 write_number()，别用万能 write() 图省事——这是公式注入面。
- 其他：SKU "00123" 用 write_string 保前导零；日期 write_datetime + num_format，不加格式显示序列号；忘记 wb.close() 文件损坏；merge_range 只有左上角有值。
- 练习 quote_practice.py：外贸报价单生成器（SKU/产品/数量/单价美元/金额公式+TOTAL、冻结表头、筛选、横向打印适配），4/4 过（公式+缓存值 1255.00 可读、"=2+2 promo" 保持字符串、SKU 前导零+日期、空/坏条目写前拦截不落文件）。
- 用到 pp：外贸报价单/装箱单按数据批量生成，公式留给客户改数量自动重算、缓存值保预览不显 0；模拟盘月报、内容数据表同理。与 pydantic 校验拼：先验条目再生成。
