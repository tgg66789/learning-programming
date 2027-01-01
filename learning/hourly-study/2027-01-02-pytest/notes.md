# pytest（流水线机器测试闸口）

- 仓库：https://github.com/pytest-dev/pytest ，15,167 stars / 3,963 forks，MIT，pip 实测 9.2.0，Python 3.10+。
- 核心：普通 `assert` + 断言内省（失败时展开子表达式值）、自动发现 test_*.py / test_* 函数、模块化 fixtures（tmp_path/monkeypatch 等内置）、parametrize 参数化、1300+ 插件。
- 源码核对：`src/_pytest/mark/structures.py` 的 `get_empty_parameterset_mark`——parametrize 空参数集按 `empty_parameter_set_mark` 配置走 skip/xfail/fail_at_collect，默认 skip。

## 实测坑

1. 命名不对静默不收集：函数叫 `check_answer`（assert 1==2）跑出 `no tests ran`，退出码 5。CI/闸口必须把任何非 0 当失败，只 grep FAILED 会漏。
2. parametrize 空集假绿：`@parametrize("x", [])` + `assert False` 结果 `1 skipped`、退出码 0。参数表来自数据文件时读空就全绿；护栏：参数表先 `assert CASES` 非空，或配置 `empty_parameter_set_mark = fail_at_collect`。
3. 未知 mark 默认只警告：`@pytest.mark.sloww`（拼写错）照样 passed；加 `--strict-markers` 后收集期报错退出码 2。闸口命令固定带 `--strict-markers`。
4. `pytest.approx` 默认 rel=1e-6，容差随数值放大：87000.05 与 87000.00 判等。金额/台账对账禁用 approx，用 Decimal 精确比。
5. `raises(match=)` 是 `re.search` 不是全匹配，含特殊字符的报错文案要 `re.escape`。
6. `monkeypatch` 改 env/属性自动还原、`tmp_path` 每测独立目录：测发布开关和台账写入不污染真实环境与真实台账。

## 练习

`test_pipeline_guard_practice.py`：报价 Decimal 精确总价（parametrize 3 例）+ float/空单拦截 + 发布开关默认 dry-run（monkeypatch）+ 台账隔离写（tmp_path）+ approx 大价格容差对照，7/7 过（pytest 9.2.0，退出码 0）。

## 用到 pp

- 发布/抓取/模拟盘流水线的机器闸口：每轮改规则先跑 pytest，红了不发布、不上传，替代一遍肉眼复查。
- 外贸报价/台账金额精确对账（Decimal，不用 approx）；发布开关默认 dry-run 的测试锁死防误发。
- 闸口命令口径：`pytest -q --strict-markers`，退出码非 0 即失败（含 5=没收集到测试）。
