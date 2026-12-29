# cdown/srt 字幕解析/生成（2026-12-29 11:49 轮）

- 仓库 https://github.com/cdown/srt ，539 stars / 67 forks，MIT，pip 实测 srt 3.5.3，零依赖约200行，manim 等在用。默认分支 develop。
- API 就两个：`srt.parse(text)` -> Subtitle(index,start,end,content)（timedelta）；`srt.compose(subs)` -> SRT 文本（默认 reindex+strict）。另有 sort_and_reindex、make_legal_content 和 srt 命令行工具链（fixed-timeshift/mux/lines-matching 可管道串）。
- 实测坑（都跑过）：
  1. compose 不查字幕重叠，重叠原样输出，播放器显示会乱。
  2. end<=start / 空内容 / 负开始的条目 compose 时被 sort_and_reindex 静默丢弃，不报错——少一句字幕没人知道。
  3. strict=True 把内容里的空行 legalise 掉（"上\n\n下"->"上\n下"），别靠空行排版；strict=False 原样保留但生成的是坏 SRT。
  4. parse 极宽容：垃圾块不报错，被并进上一条 content（实测 "GARBAGE" 进了第1条），导入外部字幕必须人工/QC 过一遍内容，不能只看没抛错。
- 所以发布前自己加 QC：重叠、时长 0.8~7s、阅读速度 CPS（中文约 ≤20字/秒）、空内容、坏时间，一次聚合报错，过了才 compose。
- 练习 subtitle_qc.py 4/4 过：round-trip、重叠+CPS+零时长聚合拦截、空行 legalise、垃圾块被吸收。
- 用到 pp：edge-tts 逐句字幕 -> srt QC -> 烧录/上传前的最后一道检查，防重叠/闪太快/静默丢句；拆对标视频 yt-dlp 拿的字幕先 parse+QC 再拆钩子。接在 MoneyPrinterTurbo/edge-tts 流水线字幕环节。
