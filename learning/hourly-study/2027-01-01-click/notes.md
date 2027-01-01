# pallets/click（流水线 CLI 入口护栏）2027-01-01 06:19

- 仓库：https://github.com/pallets/click ，17,904 stars / 2,647 forks，pip 实测 8.5.1。装饰器定义命令/选项，自动生成 --help，可任意嵌套子命令。
- 好处实测：Choice/IntRange/Path(exists=True, dir_okay=False) 校验失败 exit=2 且函数体不执行，坏参数进不了发布逻辑；Choice 默认大小写敏感（'TikTok' 被拒）。
- 坑1：envvar 能悄悄改行为——给 --dry-run/--live 绑 envvar 后，环境里 DRY=false 就能不带命令行参数切到 live。安全开关绝不绑 envvar，只许显式 --live；envvar 只给非安全配置（如平台名），命令行值优先于 envvar。
- 坑2：prompt/confirmation 在 cron 里挂等 stdin 或 EOF 直接 Abort（exit=1）。定时入口用 required 选项，缺失 exit=2 秒退；confirmation 只给人工入口，默认 No，--yes 直通。
- 练习：publish_cli_practice.py 护栏版发布 CLI（平台 Choice+envvar、count IntRange、video Path 校验、dry-run 默认开且 env 切不掉、confirmation 默认 No），4/4 过。
- 用到 pp：小红书/TikTok 发布、热点抓取、模拟盘脚本统一 click 入口，坏参数发布前拦下、默认 dry-run 防误发、cron 缺参秒退不挂死；与 pydantic（数据校验）/tenacity（重试）/filelock（单实例）拼完整流水线，它是入口层。
