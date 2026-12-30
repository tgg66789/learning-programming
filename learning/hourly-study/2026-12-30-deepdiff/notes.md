# DeepDiff（快照差异检测）— 2026-12-30 16:19

仓库：https://github.com/qlustered/deepdiff （原 seperman/deepdiff），2,546 stars / 333 forks，pip 实测 deepdiff 9.3.0。DeepDiff 比任意 Python 对象、DeepHash 按内容哈希、Delta 存差异重建、DeepSearch 深层搜索。

## 实测要点
- 结果按类分组：dictionary_item_added/removed、values_changed、type_changes、repetition_change，路径形如 `root['BTC']['last']`，空差异 bool 为 False。
- 列表默认按位置比，重排全是 values_changed 噪音；`ignore_order=True` 按内容对齐。
- 坑1：`ignore_order=True` 不开 `report_repetition=True` 时，[1,1,2]→[1,2,2] 返回 {}，数量变化被静默吞掉。
- 坑2：浮点容差用 `math_epsilon`（绝对容差）；`significant_digits` 对大价格无效（87000.0 vs 87000.4 仍报差异，小数才被抑制）。
- 坑3：`ignore_order+math_epsilon` 匹配不了「重排+价格小抖动」的 dict 列表，会报整行互换；先按 id/symbol 把行列表转 dict 再比。
- 类型变化单独报 type_changes："87000.0"(str) vs 87000.0(float) 不算相等也不算价格变动——正好抓不同 API 字段类型不一致。
- 易变字段（ts/fetched_at/request_id）用 exclude_regex_paths 排除，否则每次快照都报变化。

## 练习
snapshot_diff_practice.py：护栏版 snapshot_changes（按 id 键化行、ignore_order+report_repetition、排除易变字段、math_epsilon 容差、类型变化单列），4/4 过。

## 用到 pp
行情/热点/账号数据快照对比只报真变化：模拟盘持仓与上一轮比、热点榜新增/消失、发布台账与平台状态对账；类型变化抓交易所 API 字段口径不一致。
