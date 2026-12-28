# 2026-12-28 每小时学习：rany2/edge-tts（免费神经配音 + 字幕）

仓库：https://github.com/rany2/edge-tts ，13,007 stars / 1,293 forks，Python，`pip install edge-tts`（实测装到 7.4.3，约 10 秒）。
用途：不用 API Key、不用装 Edge，直接用微软 Edge 在线神经语音合成 MP3，并同步生成 SRT 字幕。

## 机制（读 README + communicate.py / text.py / submaker.py / drm.py / constants.py）

- `edge_tts.Communicate(text, voice, rate=...).save(mp3, srt)`：WebSocket 连 `speech.platform.bing.com` 的 readaloud 服务，先发配置帧（选 WordBoundary 逐词 / SentenceBoundary 逐句，默认逐句），再逐段发 SSML；音频帧和边界元数据（offset/duration，单位 100 纳秒 tick，1 秒 = 10,000,000 ticks）流式返回。长文本多段时靠已收音频字节数做 offset 补偿，字幕时间轴才不断裂。
- 分段：文本先清掉 XML 不兼容控制字符、做 XML 转义，再按**字节**长（4096）切分；切点优先换行/空格，中文优先句号类标点（。！？…）其次逗号类（，、；：），且不切进 UTF-8 多字节字符中间、不切进 `&amp;` 这类 XML 实体中间。
- 字幕：`SubMaker.feed(边界事件)` → `get_srt()`，tick 换算成时间戳；两种边界类型不能混喂，会报错。
- 鉴权：无 Key。靠内置 trusted client token + `Sec-MS-GEC` DRM 令牌（对 5 分钟取整的 Windows 纪元 tick 做 SHA-256）+ MUID cookie，伪装成 Edge 浏览器。也就是说它本质是借用 Edge 的免费通道，微软改规则就可能失效（历史上多次靠更新 DRM 算法修复）；自定义 SSML 不被服务端接受，只能调 voice/rate/volume/pitch。
- 常用音色：中文 `zh-CN-XiaoxiaoNeural`，英文默认 `en-US-EmmaMultilingualNeural`；`edge-tts --list-voices` 查全部。负数参数要写 `--rate=-50%` 形式。

## 练习与测试

`voiceover.py`：脚本分段（复用库逻辑）、边界事件生成 SRT、SSML 生成、真实合成函数 `synthesize()`。
`test_voiceover.py` 离线 4/4 过：750 字中文脚本按 120 字节切 30 段且都在标点处切、无损拼回；tick→SRT 时间戳精确（0→1.500s、1.600→3.600s）；SSML 转义 `> & <` 且清掉垂直制表符；坏音色/坏语速格式被校验拦截。测试中抓到一个真问题：`split_text_by_byte_length` 返回的是 bytes 不是 str，已修复。

**未验证**：真实合成在本 VM 没跑通——直连 `speech.platform.bing.com:443` 被出口代理拦（SSL WRONG_VERSION_NUMBER），走环境代理又因代理 MITM 证书不被 aiohttp 信任失败（CERTIFICATE_VERIFY_FAILED）。代码本身在普通网络可直接跑；要在这台 VM 用，需先解决出口/证书信任，或在 pp 本机跑。

## 用到 pp 哪件事

- 小红书/TikTok 日更视频配音+字幕：我们写死脚本（保事实和红线），edge-tts 出配音和逐句 SRT，再进剪辑合成；中文用 Xiaoxiao、英文用 Emma，免费无 Key，比 MoneyPrinterTurbo 那条流水线更轻，适合先单独接上。
- 注意：机器配音+大字卡有被判低原创的风险（TikTok 冷启动复盘结论），配音只是提速工具，画面仍要做录屏/手写等真人感形式；借用通道有失效风险，重要视频留好脚本可随时换 TTS 重跑。
