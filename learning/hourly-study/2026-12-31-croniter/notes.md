# 2026-12-31 05:19 本轮：pallets-eco/croniter（cron 表达式下一次运行）

- 仓库：https://github.com/pallets-eco/croniter ，572 stars / 166 forks，
  Pallets 生态维护（原 taichino/croniter 的现行版），pip 实测 8.0.1。
  `croniter(expr, base).get_next(datetime)` 迭代触发时间，另有 get_prev、
  is_valid、expand；支持 mon/fri、`#`（第几个周几）、`L5`（最后一个周五）、`W`。
- 实测坑：
  - get_next 不含 base 本身：base 正好在触发点返回下一轮。
    查"现在该不该跑"要用 get_prev 对比窗口，不能拿 get_next==now 判断。
  - 日/星期默认 OR（标准 cron）：`24 19 1 * wed` = 每月1号 OR 每周三，
    不是"1号且周三"；AND 必须显式 `day_or=False`。
  - `is_valid` 默认只查单字段范围：`0 0 31 2 *`（2月31号）默认 True，
    `strict=True` 才跨字段拦截。坏表达式构造抛 CroniterBadCronError。
  - 6 字段不加 `second_at_beginning=True` 实测每秒触发一次
    （`*/20 * * * * *` 从 00:00:05 给 06、07、08…），不报错。
    护栏只收 5 字段，秒级需求显式传参。
  - DST（America/New_York 实测）：春跳不存在的 02:30 顺延到 03:00 EDT
    不跳过整天；秋回 01:30 触发两次（墙钟相同、偏移 -4/-5，
    timestamp 差 3600 秒）。按墙钟去重的台账会把第二次误判重复。
    同 tzinfo 的 aware 相减按墙钟算（秋回两次差 0），实际间隔用 timestamp。
  - naive datetime 不报错、按墙钟算；跨时区排期必须传 aware。
- 练习：schedule_check_practice.py 护栏版 next_runs
  （aware 必填、只收 5 字段、strict 校验），4/4 过
  （每日排期+base 不含自身、OR/AND 语义、坏表达式拦截、DST 双边）。
- 用到 pp：给现有 cron 排期（每小时学习、11:23/19:24 发布、模拟盘检查）
  做配置期校验和"下一次几点"预览，2月31号这类永不触发的表达式提前拦；
  海外受众时区排期时 DST 春跳顺延/秋回双触发提前知道，
  配 filelock 单实例+台账幂等防秋回重复发。
