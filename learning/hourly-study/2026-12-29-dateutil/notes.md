# dateutil/dateutil 学习笔记（2026-12-29 19:19轮）

- 仓库：https://github.com/dateutil/dateutil ，2,651 stars / 682 forks，本地实测 python-dateutil 2.8.2。标准库 datetime 的扩展：parser / relativedelta / rrule / tz。
- parser.parse 能吃几乎任何日期串，但坑在歧义：01/02/2026 默认按月/日，欧洲客户是日/月，必须显式 dayfirst，不许静默猜；解析出 naive datetime（无时区）直接拒绝入库。
- relativedelta 做月/年运算并钳制月末：1月31日+1个月=2月28日（timedelta(days=30) 会漂到3月）。发票到期、月度账单用它。
- rrule 做重复排期：WEEKLY+byweekday(MO,WE,FR)+count 生成发布槽位；count/until 必须给一个，无界 rrule 迭代不完。
- tz.gettz 用 IANA 名（Asia/Shanghai / America/New_York），夏令时偏移自动切换（实测2026-03-08纽约 -05→-04）；转换永远从带时区时间出发，naive 不能 astimezone 猜。
- 练习：schedule_practice.py，4/4 过（歧义+naive拦截、月末钳制、周一三五19:24排期、DST偏移）。
- 用到 pp：每日两条视频排期（rrule）、外贸发票到期日（relativedelta）、客户日期按国家 dayfirst 解析、海外受众时区换算发帖时间。接 APScheduler 触发、pydantic 校验拼流水线。
