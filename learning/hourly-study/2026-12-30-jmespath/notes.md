# jmespath/jmespath.py 学习笔记（2026-12-30 00:19 轮）

- 仓库：https://github.com/jmespath/jmespath.py ，2,455 stars / 248 forks，pip 实测 jmespath 1.1.0。JMESPath 是 JSON 查询语言：一条表达式声明式抽字段，替代嵌套循环；AWS CLI 的 --query 用的就是它。
- 核心语法：`foo.bar` 取嵌套、`foo.bar[*].name` 投影列表、`data[?last>\`5000\`]` 过滤、`sort_by(data, &volume)[-1]` 排序取最大、`data[].{s: symbol, p: last}` 多选哈希重组行、`length(...)` 计数。`jmespath.compile(expr)` 预编译复用，像 re.compile。
- 实测坑 1（静默丢数据）：列表投影 `data[].last` 会把缺失值直接丢掉，3 行变 2 个数、不报错，数量和 symbol 对不上；多选哈希 `data[].{...}` 保留整行、缺失填 None，护栏才能拦。
- 实测坑 2（拼错不报错）：字段名写错返回 None 或 []，不抛异常——「没报错」不等于「拿到数据」，抽完必须校验非空/必填。
- 实测坑 3（字面量类型）：数字要反引号字面量 `` `5000` ``，写 `'5000'` 是字符串，和 int 比较直接 TypeError。
- 练习：json_extract_practice.py，交易所 ticker JSON 抽取+缺价拦截，4/4 过（过滤+排序、投影丢 None 对照、缺路径 None+护栏、字符串比较报错）。
- 用到 pp：ccxt/热点 API 返回的深层 JSON 一条表达式抽 symbol/last/volume，配 pydantic 校验必填；外贸询盘 JSON 同理。表达式可配置化，不同交易所字段差异只改表达式不改代码。
