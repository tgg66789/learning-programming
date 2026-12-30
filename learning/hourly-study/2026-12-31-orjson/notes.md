# 2026-12-31 orjson（ijl/orjson）

- 仓库：https://github.com/ijl/orjson ，8,311 stars / 399 forks，pip 实测 3.13.0。Rust 实现，dumps 约 10x、loads 约 2x 于标准库 json；原生支持 dataclass/datetime/UUID/numpy。
- dumps 返回 bytes 不是 str，中文直接 UTF-8 不转义；option 位掩码组合：OPT_SORT_KEYS 键排序（台账可 diff 对账）、OPT_APPEND_NEWLINE 直接出 JSONL 行、OPT_UTC_Z、OPT_STRICT_INTEGER、OPT_INDENT_2。
- 实测坑：NaN/Infinity dumps 静默变 null（数据丢失不报错），loads 反而严格拒绝非法 NaN；naive datetime 序列化成无时区字符串，OPT_NAIVE_UTC 会把本地时间冒充 UTC；Decimal 不原生支持，default 必须对未知类型抛错（隐式 None 会变 null）；int 默认 64 位，给 JS 消费加 OPT_STRICT_INTEGER 限 53 位；重复键 loads 后者覆盖不报错；int 键默认报错，OPT_NON_STR_KEYS 才转字符串键。
- 练习：ledger_jsonl_practice.py 护栏版台账 JSONL 写入（递归拦 NaN/Inf/naive 时间/非 str 键，Decimal 保精确字符串，键排序+换行），4/4 过。
- 用到 pp：内容台账/模拟盘记录 JSONL 落盘确定性输出可对账；行情 API 大 JSON 解析提速；金额 Decimal 字符串不经 float，坏数据写入前拦下不静默变 null。
