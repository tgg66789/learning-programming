# pydantic/pydantic — 数据校验（2026-12-29 05:49 轮）

- 仓库：https://github.com/pydantic/pydantic ，30,534 stars / 3,447 forks，pip 实测 pydantic 2.14.4。v2 是重写版（核心校验在 Rust 的 pydantic-core），v1 以 `pydantic.v1` 内置兼容。
- 机制：用 Python 类型标注定义 BaseModel，Field 给约束（min_length/gt/le/列表长度），field_validator 清洗单字段，model_validator(mode='after') 做跨字段规则；model_dump_json() 序列化。
- 关键好处：一次 ValidationError 列出全部问题（实测缺标题+时长0+话题超限+拼错键名=4条一次报），不用改一个跑一次。
- 坑1：默认 lax 模式会把 "67" 静默转成 67——JSON 输入方便，但金额/数量字段字符串意味着上游数据坏了，应 strict=True 拒绝（实测严格版拦下）。
- 坑2：默认 extra='ignore'，键名拼错（titel）会被静默丢弃，必须 extra='forbid'。
- 练习：publish_check_practice.py 视频发布单校验，4/4 过（合法单+话题清洗、4错聚合、小红书返佣红线跨字段拦截+AI标注必选、strict vs lax）。
- 用到 pp：发布前机器检查（标题/话题数/AI标注/小红书不带返佣链接）替代肉眼复查一遍；外贸报价单、模拟盘信号记录同理，缺字段发布前拦下。
