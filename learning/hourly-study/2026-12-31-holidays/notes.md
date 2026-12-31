# vacanza/holidays 学习笔记（2026-12-31 15:19 轮）

- 仓库：https://github.com/vacanza/holidays （原 python-holidays），pip 实测 holidays 0.111。按国家/州省生成政府节假日 dict，支持 categories（public/unofficial/half_day 等）、observed 补假、ICS 导出。
- 实测坑：
  - 美国 observed 与实际日双列：2026-07-03 (observed) 和 2026-07-04 都在表里，数假期天数会多算。
  - 州省差异大：德国全国 9 天、巴伐利亚 BY 12 天；2026-01-06 主显节全国是工作日、BY 是假期。客户在哪个州必须问清，不能用全国口径。
  - 中国调休：2026-01-02 是「休息日（由 2026-01-04 调休）」，但 1月4日周日本身不在假期表里——朴素「周末=休息」会把调休上班的周日误判休息。护栏从调休文案解析源日期还原上班日。
  - 坏国家/州省码抛 NotImplementedError 不是 ValueError，接错异常类型会漏。
  - unofficial 类别（情人节）默认不含，categories 不显式要求不会误报。
- 练习：holiday_guard_practice.py 护栏版 is_business_day/next_business_day（调休还原、州省、坏码转 UnknownRegion），4/4 过。
- 用到 pp：外贸客户跟进/报价发送前查客户国家+州省是否假期，避开对方放假发催单；国内供应商排期认调休上班日；海外受众发布时间避开当地大假期。节假日数据随包更新，跨年排期记得升级版本核对新一年调休（中国调休每年官方公布后才准）。
