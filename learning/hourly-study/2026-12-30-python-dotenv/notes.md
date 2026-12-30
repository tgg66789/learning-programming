# theskumar/python-dotenv（配置/密钥管理）— 2026-12-30 03:19 轮

- 仓库：https://github.com/theskumar/python-dotenv ，8,929 stars / 678 forks，pip 实测 1.2.5（venv 隔离装）。12-factor：配置从环境变量来，开发时用 .env 文件喂。
- 两种入口：`load_dotenv()` 写进 os.environ；`dotenv_values()` 只返回 dict 不动环境，可分层叠加 `.env.shared` < `.env.secret` < `os.environ`。

## 实测坑（探针跑过）
- `override=False` 是默认：真实环境变量赢过 .env 文件，想让文件覆盖要显式 `override=True`。
- 缺文件静默：`load_dotenv(不存在)` 返回 False、`dotenv_values` 返回 {}，不抛错——必填配置必须自己校验大声报错。
- 无 `=` 的行解析成 `None`（不是空串），`EMPTY=` 是 `''`，两种都要拦。
- 重复键后者静默覆盖前者。
- `${VAR}` 展开（来源含 os.environ），裸 `$VAR` 不展开，原样留下。
- 所有值都是字符串：`bool("false")` 是 True，布尔/整数必须严格解析。
- 双引号多行值含真实换行；行内 `# comment` 被剥；`export K=V` 和空格等号可接受。
- .env 含密钥必须进 .gitignore，绝不上传仓库；日志里配置要打码。

## 练习
`config_practice.py`：分层配置加载器（shared < secret < 环境）+ 必填/None/空值聚合报错 + 严格 bool/int + 密钥打码，4/4 过。

## 用到 pp
发布/行情/热点流水线的 API key、频道 ID 等配置统一走 .env 分层，缺配置启动即报错不带病运行；与 pydantic 校验、loguru 打码日志拼完整流水线。
