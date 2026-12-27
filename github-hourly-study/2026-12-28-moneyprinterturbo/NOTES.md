# GitHub 每小时学习笔记

## 2026-12-28 00:56 首轮：harry0703/MoneyPrinterTurbo（AI短视频流水线）
- 仓库：https://github.com/harry0703/MoneyPrinterTurbo ，151,039 stars / 24,429 forks，MIT，Python 3.11+，uv 管理依赖。
- 它不是文生视频模型，是编排流水线：LLM 写脚本+提炼素材搜索词 → TTS 配音 → 字幕 → Pexels/Pixabay/Coverr 素材或本地素材 → FFmpeg 合成 9:16/16:9/1:1 成片，可跨发 TikTok/Instagram/YouTube Shorts。
- 核心架构（深挖结论）：四入口 WebUI(Streamlit 8501)/API(FastAPI 8080)/CLI(cli.py)/Agent Skill 共用一条 pipeline `app/services/task.py: start(task_id, VideoParams, stop_at)`；专家模块 llm.py/voice.py/subtitle.py/material.py/video.py 互不直调，只被流水线调用。
- stop_at 阶段出口：script→terms→audio→subtitle→materials→video，每阶段落状态后可提前停拿中间产物；API 的单步接口和 CLI `--stop-at` 都走同一函数，预检（ffmpeg、BGM key）只跑一次。
- 关键取舍：字幕默认 edge 模式用 TTS 时间戳（快、无GPU、Edge TTS 免费无 Key），whisper 本地转写更准但要下 ~3GB large-v3 模型；自定义脚本可跳过 LLM 写脚本（省钱+事实可控）；本地素材模式跳过 terms 生成。
- CLI 批量：`--batch-file` JSON/JSONL 清单 ≤100 条、≤1MiB，全部条目先预检再跑第一条，单条失败不阻断后续，最后输出统一 JSON 汇总；参数优先级 命令行 > config.toml [ui] > 内置默认。
- 配置：config.toml 首次由 config.example.toml 自动生成，LLM/TTS/素材 provider 全在里面选；最低 4核/4GB，GPU 非必须（本地 Whisper/批量才吃显卡）。
- 坑/局限：库存素材按关键词匹配，容易“词对句不对”（泛办公室/天际线）；LLM 脚本没人核事实，量产科普会一本正经说错——pp 的币圈科普必须用自定义脚本+人工复查，不能全自动发；README 前半是赞助商墙，配置项多，新手部署有门槛；默认 BGM 来自 YouTube 有侵权风险提示。
- 练习验证：`practice-2026-12-28/mini_pipeline.py` 复刻 VideoParams 校验+stop_at+字幕SRT+batch预检+ffmpeg真渲染，5 项测试全过（stop_at提前停、3句字幕、参数拦截、270x480竖屏ffprobe核对、batch预检拦截坏参数整批不跑/正常2条全成）。产物 mini.mp4 38K。
- 用到 pp 哪件事：TikTok/小红书日更视频可借这条流水线提速——我们写死脚本（保事实/红线），只借它的配音+字幕+合成+批量；外贸产品视频同理（本地产品素材+英文脚本）。下一步若要真装：pip 包名是 `mpt`（不是 MoneyPrinterTurbo，那是第三方），或 uv sync 源码部署；装之前先确认 Pexels Key 和 LLM Key 来源。
- 已学主题清单（防重复）：MoneyPrinterTurbo(2026-12-28)；此前晨间：Transitions.dev、lightweight-charts v5。
