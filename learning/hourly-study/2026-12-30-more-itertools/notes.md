# more-itertools（迭代器工具箱）2026-12-30

- 仓库：https://github.com/more-itertools/more-itertools ，4,115 stars / 453 forks，pip 实测 11.2.1。itertools 的补充集：分组/滑窗/去重/窥视等一百多个函数。
- `chunked(it, n)` 分批，最后一批可不满；`strict=True` 不能整除就抛 ValueError，适合必须满员的场景。
- `unique_everseen(it, key=...)` 按归一键去重、保序、留首次原样，客户名单去重不用 set 打乱顺序。
- `constrained_batches(it, max_size, get_len)` 按总大小上限分批，返回 tuple；API 请求体/消息长度双限时用。
- 坑：`windowed` 数据比窗口短时默认用 None 填充（不是空），均线代码直接 sum 会 TypeError，要先查长度或显式处理 None，别把填充值当真实数据。
- 练习：batch_practice.py，4/4 过（chunked+strict、unique_everseen、constrained_batches、windowed 填充坑）。
- 用到 pp：外贸客户名单分批发送+邮箱去重保序、行情滑窗均线、热点条目按大小分批推送。
