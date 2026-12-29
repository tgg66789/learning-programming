# 2026-12-29 08:49 APScheduler（定时任务）

- 仓库：https://github.com/agronholm/apscheduler ，7,805 stars / 902 forks。pip 实测 3.11.4。
- 版本坑：仓库 master 的 v4.0 是 pre-release，README 明说不要上生产；生产装 `apscheduler>=3.10,<4`。
- 三种触发：cron（对齐墙钟，如每小时 :05）、interval（从 start_date 起算，不对齐整点）、date（一次性）。
- 默认值坑（实测）：`misfire_grace_time=1` 秒——进程卡/重启错过触发点超过 1 秒，这轮直接跳过不补；汇报/发布类必须显式放大（如 600）。`coalesce=True` 积压多次只补跑一次，`max_instances=1` 同任务不并发，这两个默认是对的。
- scheduler 未 start 前 job 是 pending，访问 coalesce/misfire_grace_time 抛 AttributeError；重复 id 抛 ConflictingIdError，改任务用 `replace_existing=True`。
- 时区显式传 `Asia/Shanghai`，别靠机器本地时区；持久化可用 SQLAlchemyJobStore（SQLite），重启不丢任务。
- 练习 `schedule_practice.py` 4/4 过：cron 下一触发 09:05、interval 锚点 10:49、默认值+宽限改 600、重复 id 拦截。
- 用到 pp：模拟盘每小时 :05 汇报、每日定时发布、热点增量抓取这类自建脚本的调度层；和 tenacity（重试）+ pydantic（发布单校验）拼成发布流水线。注意它只管"到点触发"，任务本身失败重试仍靠 tenacity。
