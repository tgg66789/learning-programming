# yt-dlp 学习笔记（2026-12-28 每小时学习）

仓库：https://github.com/yt-dlp/yt-dlp ，218,967 stars / 19,439 forks，Unlicense，Python。
pip 实测装到 2026.12.12。支持数千站点（YouTube/TikTok/B站等 extractor），
是 youtube-dl 的活跃 fork。只学公开视频的元数据/字幕/格式选择，不绕付费墙。

## 核心机制

- 三段式：extractor（每站一个，抽出 formats/subtitles 元数据）→
  格式选择/排序 → downloader + postprocessor（ffmpeg 合并、抽音频、嵌字幕）。
- 格式选择是一门小语言：`bv*+ba/b` 是默认（最佳含视频流 + 最佳纯音频合并，
  不行退回最佳音视频合一文件，合并要 ffmpeg）；`bv` 纯视频、`bv*` 含视频、
  `ba` 纯音频、`b` 音视频合一；`/` 是备选优先级，`+` 是合并，`,` 是多下。
- 过滤器写在方括号：`bv[height<=720]`、`[ext=mp4]`、`[vcodec~='^avc']`；
  字段未知默认排除，运算符加 `?`（`height<=?720`）才放行未知。
- “最佳”由排序决定（`-S/--format-sort`）。源码 `yt_dlp/utils/_utils.py`
  的 `FormatSorter.default`：hidden, aud_or_vid, hasvid, ie_pref, lang,
  quality, res, fps, hdr:12, vcodec, channels, acodec, size, br, asr,
  proto, ext, hasaud, source, id。编码排在体积/码率前面，所以同为 1080p
  时 vp9 优先于 h264，哪怕码率更低（练习实测 248 胜 137）。
  `res:720` = 不超过 720p 里最大；`+size` = 体积最小优先（`+` 表示反转）。
- 字幕：`--write-subs/--write-auto-subs --sub-langs "en.*,zh.*"
  --sub-format srt`，语言可写正则，`-` 前缀排除（如 `all,-live_chat`）。
- 增量抓取：`--download-archive archive.txt` 记录已下视频（extractor+id
  一行一条），下次自动跳过；`--dump-json/-j`、`--skip-download` 只拿元数据
  不下视频，`--print` 按模板打印字段，适合做选题库。
- 输出模板：`-o "%(uploader)s/%(upload_date)s-%(title)s.%(ext)s"`。
- 更新节奏：stable 约月更易被站点改版打挂，官方推荐 nightly
  （pip `--pre`）；版本超过 90 天会警告。下载慢/被限时有
  `--sleep-requests/--sleep-interval` 节流。

## 坑

- `-S +size` 可能选到音视频合一的小文件，此时 `+ba` 因默认不开
  multistreams 被忽略，结果只有一个低清合一文件（练习实测）。
- 想要剪辑友好的 h264/mp4 要显式写 `bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]`
  或 `-S vcodec:h264`，默认会给你 vp9/webm，剪映/Premiere 可能不认。
- 合并音视频、抽 mp3、嵌字幕都依赖 ffmpeg，没装时默认选择退化为 `b`。
- 站点反爬一直在变：YouTube 有 PO token / JS 挑战等 extractor 参数，
  工具本身合法，但下载内容要守版权和平台条款，只做学习拆解不搬运发布。

## 练习

`format_selector_practice.py`：用 yt-dlp 真实的 `sort_formats` +
`build_format_selector` 离线跑选择器，5 项测试全过：
默认选择 vp9 胜 h264、height 过滤、b/ba、`res:720` 与 `+size` 的坑、
download-archive 去重 + sub-langs 正则/排除。

## 用到 pp 哪件事

- 社交运营拆热点：给对标账号/爆款链接，`--skip-download --write-auto-subs
  --dump-json` 批量拿标题、播放量、字幕文本，拆钩子和结构，不用手动抄；
  archive 文件保证每天只处理新增视频。
- 币圈科普选题：抓英文 KOL 视频字幕做素材库（只学结构和观点，自己重写，
  不搬运）；外贸同理抓竞品产品视频字幕看卖点话术。
- 和前几轮拼起来：TrendRadar 发现热点 → yt-dlp 拿字幕/元数据 →
  edge-tts 配音 → MoneyPrinterTurbo/Remotion 成片。
