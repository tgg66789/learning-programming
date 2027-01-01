# python-attrs/attrs（内部记录类护栏）

- 仓库：https://github.com/python-attrs/attrs ，5,899 stars / 545 forks，本地实测 26.2.0。
- 定位：声明式定义类，自动生成 __init__/__repr__/eq，@define 默认 slots。dataclasses 的前身与超集（validators/converters/on_setattr）。
- 与 pydantic 分工：pydantic 管外部输入解析（API/文件进门），attrs 管程序内部已可信记录的结构与不变量，轻、快、无解析魔法。

## 实测坑（26.2.0）
1. 现代 `@define` 默认 `on_setattr=[convert, validate]`，赋值也转换+校验；经典 `@attr.s(auto_attribs=True)` 赋值绕过 validator（实测 x=-5 成功）。只用 @define。
2. 可变默认 `xs: list = []` 不报错且所有实例共享同一 list（实测 append 串扰）；必须 `field(factory=list)`。
3. `converter=Decimal` 对 float 给二进制展开垃圾：Decimal(0.1)=0.1000000000000000055511…；金额 converter 只收 str/int/Decimal，拒 float/bool。
4. `validators.instance_of(int)` 放行 bool（True 是 int 子类）；数量字段显式拒 bool。
5. `field(repr=False)` 只藏 repr，`asdict()` 仍含该字段——密钥/令牌落台账前走 safe_dict 排除，不能直接 asdict。
6. 下划线字段 `_api_token` 的 __init__ 参数名是 `api_token`（去下划线），传 `_api_token=` 直接 TypeError；asdict 键仍是 `_api_token`。
7. converter 在 validator 之前跑（G("3") 先转 int 再校验 >0），赋值时同样转换。
8. frozen + evolve：改字段用 evolve，走 __init__ 全套 converter/validator，不能绕校验；slots 类塞未声明属性 AttributeError。

## 练习
`record_guard_practice.py`：frozen QuoteLine（sku 非空、qty 拒 bool、单价 Decimal 护栏、tags Factory、token repr 隐藏+safe_dict 排除），4/4 过。

## 用到 pp
- 外贸报价行/客户记录、内容台账条目、模拟盘持仓快照用 frozen attrs 记录：构造即校验、改动走 evolve 留痕、金额不经 float、密钥不进 asdict 落盘。
- 入口层 pydantic 校验外部数据，进门后转 attrs 内部记录，两层分工不混用。
