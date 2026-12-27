"""复刻 MoneyPrinterTurbo 核心思想的迷你流水线（学习练习，非原项目代码）
学到的机制:
1. 四入口(WebUI/API/CLI/Agent)共用一条 pipeline: task.start(params, stop_at)
2. stop_at 阶段出口: script->terms->audio->subtitle->materials->video, 每阶段可提前停拿中间产物
3. VideoParams 统一参数校验; batch 清单先全量预检(<=100条/<=1MiB), 单任务失败不阻断后续, 输出 JSON 汇总
4. 字幕默认用 TTS 时间戳(edge模式)而非 Whisper: 快、无GPU; 这里用字数估时长模拟
"""
import json, re, subprocess, sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

STAGES = ["script", "terms", "audio", "subtitle", "materials", "video"]
ASPECTS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}

@dataclass
class VideoParams:
    video_subject: str
    video_script: str = ""          # 自定义脚本优先于 LLM 生成
    aspect: str = "9:16"
    voice_rate: float = 1.0         # 字/秒估算基准的倍率
    def validate(self):
        if not self.video_subject.strip() and not self.video_script.strip():
            raise ValueError("subject 和 script 至少给一个")
        if self.aspect not in ASPECTS:
            raise ValueError(f"aspect 只支持 {list(ASPECTS)}")
        if not (0.5 <= self.voice_rate <= 2.0):
            raise ValueError("voice_rate 须在 0.5~2.0")
        return self

def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[。！？.!?])\s*", text) if s.strip()]

def make_srt(sentences, chars_per_sec=4.5):
    """模拟 edge TTS 时间戳字幕: 按字数分配时长, 句间 0.15s 间隔"""
    out, t = [], 0.0
    for i, s in enumerate(sentences, 1):
        dur = max(1.0, len(s) / chars_per_sec)
        fmt = lambda x: f"{int(x//3600):02d}:{int(x%3600//60):02d}:{x%60:06.3f}".replace(".", ",")
        out += [str(i), f"{fmt(t)} --> {fmt(t+dur)}", s, ""]
        t += dur + 0.15
    return "\n".join(out), round(t - 0.15, 2) if sentences else 0.0

def run_pipeline(params: VideoParams, stop_at="video", out_dir=None):
    params.validate()
    if stop_at not in STAGES:
        raise ValueError(f"stop_at 只支持 {STAGES}")
    state = {"params": asdict(params), "progress": 0}
    # 1 script: 有自定义脚本就跳过 LLM(原项目同理, 省钱且可控事实)
    state["script"] = params.video_script or f"{params.video_subject}。先讲清概念，再给一个能照做的检查清单，最后提醒风险。"
    state["progress"] = 10
    if stop_at == "script": return state
    # 2 terms: 素材搜索词(原项目 LLM 提炼; 本地素材模式跳过)
    state["terms"] = [params.video_subject, "checklist", "risk management"]
    state["progress"] = 20
    if stop_at == "terms": return state
    # 3 audio: 原项目 Edge TTS 免费无Key; 这里只估时长
    sentences = split_sentences(state["script"])
    _, dur = make_srt(sentences, 4.5 * params.voice_rate)
    state["audio_duration_sec"] = dur; state["progress"] = 30
    if stop_at == "audio": return state
    # 4 subtitle
    state["subtitle_srt"], _ = make_srt(sentences, 4.5 * params.voice_rate)
    state["progress"] = 40
    if stop_at == "subtitle": return state
    # 5 materials: 原项目 Pexels/Pixabay/Coverr 或本地; 这里占位清单
    state["materials"] = [f"stock:{t}" for t in state["terms"]]
    state["progress"] = 50
    if stop_at == "materials": return state
    # 6 video: ffmpeg 合成(缩小分辨率验证, 保持画幅比)
    w, h = ASPECTS[params.aspect]; w, h = w // 4, h // 4
    out = Path(out_dir or ".") / "mini.mp4"; out.parent.mkdir(parents=True, exist_ok=True)
    sec = min(max(dur, 2), 6)
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x0b1e3a:s={w}x{h}:r=24:d={sec}",
                    "-f", "lavfi", "-i", f"sine=frequency=440:d={sec}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)],
                   check=True, capture_output=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,codec_type",
                            "-of", "json", str(out)], check=True, capture_output=True, text=True)
    state["video"] = str(out); state["probe"] = json.loads(probe.stdout)["streams"]
    state["progress"] = 100
    return state

def run_batch(manifest_path, out_dir):
    """原项目 batch 规则: <=100条, <=1MiB, 全部预检后才跑第一个, 失败不阻断, JSON汇总"""
    raw = Path(manifest_path).read_bytes()
    if len(raw) > 1024 * 1024: raise ValueError("清单超过 1 MiB")
    items = [json.loads(l) for l in raw.decode().splitlines() if l.strip()] \
        if manifest_path.endswith(".jsonl") else json.loads(raw)
    if len(items) > 100: raise ValueError("清单超过 100 条")
    parsed = [VideoParams(**it).validate() for it in items]  # 全量预检: 一条参数错, 一条都不跑
    results = []
    for i, p in enumerate(parsed):
        try:
            r = run_pipeline(p, stop_at="subtitle", out_dir=out_dir)
            results.append({"index": i, "ok": True, "duration": r["audio_duration_sec"]})
        except Exception as e:  # 单任务失败不阻断后续
            results.append({"index": i, "ok": False, "error": str(e)})
    return {"total": len(results), "succeeded": sum(r["ok"] for r in results), "results": results}

if __name__ == "__main__":
    here = Path(__file__).parent
    # 测试1 stop_at 提前停
    r = run_pipeline(VideoParams(video_subject="开仓前算这3个数"), stop_at="script")
    assert r["progress"] == 10 and "terms" not in r, r
    # 测试2 自定义脚本 + 字幕时间单调递增
    r = run_pipeline(VideoParams(video_subject="x", video_script="先算仓位。再定止损。最后看强平距离！"), stop_at="subtitle")
    assert r["subtitle_srt"].count("-->") == 3 and r["audio_duration_sec"] > 3, r
    # 测试3 参数校验
    for bad in [VideoParams(video_subject=""), VideoParams(video_subject="x", aspect="4:3")]:
        try: bad.validate(); raise AssertionError("应报错")
        except ValueError: pass
    # 测试4 真渲染 + ffprobe 核对画幅 9:16(270x480)
    r = run_pipeline(VideoParams(video_subject="合约基础", video_script="标记价不是最新价。强平看标记价。"), out_dir=here)
    v = [s for s in r["probe"] if s["codec_type"] == "video"][0]
    assert (v["width"], v["height"]) == (270, 480) and Path(r["video"]).stat().st_size > 1000, r
    # 测试5 batch 预检: 第2条参数错 -> 整批不跑(抛错), 而非跑完第1条才发现
    mf = here / "tasks.jsonl"
    mf.write_text('{"video_subject":"a"}\n{"video_subject":"b","aspect":"bad"}\n')
    try: run_batch(str(mf), here); raise AssertionError("预检应拦截")
    except ValueError: pass
    mf.write_text('{"video_subject":"开仓前算仓位"}\n{"video_subject":"资金费率是什么"}\n')
    s = run_batch(str(mf), here)
    assert s["total"] == 2 and s["succeeded"] == 2, s
    print("ALL 5 TESTS PASSED")
    print(json.dumps(s, ensure_ascii=False))
