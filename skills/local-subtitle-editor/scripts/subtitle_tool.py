#!/usr/bin/env python3
"""
Local Subtitle Editor CLI (Low-Token + GPU Faster-Whisper + ASS Styling + Hardsub Masking)
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PRESETS_FILE = SKILL_DIR / "presets" / "styles.json"
SHARED_VENV_PY = Path.home() / ".gemini" / "config" / "skills" / "local-video-toolkit" / ".venv" / "Scripts" / "python.exe"


def require_bin(name: str) -> str:
    path = shutil.which(name)
    if not path:
        print(f"ERROR: '{name}' not found in PATH.", file=sys.stderr)
        sys.exit(2)
    return path


def probe_video(path: str) -> tuple[int, int, float]:
    ffprobe = require_bin("ffprobe")
    res = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", path],
        check=True, text=True, capture_output=True,
    )
    data = json.loads(res.stdout)
    v = next(s for s in data["streams"] if s["codec_type"] == "video")
    return int(v["width"]), int(v["height"]), float(data["format"]["duration"])


def hex_to_ass_color(hex_str: str) -> str:
    """Convert #RRGGBB or #AARRGGBB (CSS alpha: FF=opaque, 00=transparent) to ASS &HAABBGGRR (00=opaque, FF=transparent)."""
    s = hex_str.strip().lstrip("#")
    if len(s) == 6:
        r, g, b = s[0:2], s[2:4], s[4:6]
        a_ass = "00"
    elif len(s) == 8:
        a_css = int(s[0:2], 16)
        a_ass = f"{255 - a_css:02X}"
        r, g, b = s[2:4], s[4:6], s[6:8]
    else:
        raise ValueError(f"Invalid hex color: {hex_str}")
    return f"&H{a_ass}{b.upper()}{g.upper()}{r.upper()}"


def parse_srt(srt_path: Path) -> list[tuple[str, str, str]]:
    text = srt_path.read_text(encoding="utf-8-sig")
    blocks = re.split(r"\r?\n\r?\n+", text.strip())
    items = []
    for blk in blocks:
        lines = [l.strip() for l in blk.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        ts_idx = 1 if "-->" in lines[1] else 0
        if "-->" not in lines[ts_idx]:
            continue
        start_raw, end_raw = [t.strip() for t in lines[ts_idx].split("-->")]
        content = r"\N".join(lines[ts_idx + 1:])
        items.append((srt_ts_to_ass(start_raw), srt_ts_to_ass(end_raw), content))
    return items


def srt_ts_to_ass(ts: str) -> str:
    # 00:01:23,456 -> 0:01:23.45
    ts = ts.replace(",", ".")
    parts = ts.split(":")
    h = int(parts[0])
    m = int(parts[1])
    s_parts = parts[2].split(".")
    sec = int(s_parts[0])
    cs = int((s_parts[1] + "00")[:2]) if len(s_parts) > 1 else 0
    return f"{h}:{m:02d}:{sec:02d}.{cs:02d}"


def load_presets() -> dict:
    return json.loads(PRESETS_FILE.read_text(encoding="utf-8"))


def cmd_presets(_args):
    presets = load_presets()
    for name, cfg in presets.items():
        print(f"- {name}: {cfg.get('description', '')} (font={cfg['font']}, size={cfg['size']}, color={cfg['color']}, margin_v={cfg['margin_v']})")


def cmd_transcribe(args):
    if not SHARED_VENV_PY.exists():
        print(f"ERROR: Shared GPU venv not found at {SHARED_VENV_PY}", file=sys.stderr)
        sys.exit(2)
    in_path = Path(args.input).resolve()
    out_srt = Path(args.output).resolve() if args.output else in_path.with_suffix(".srt")
    out_srt.parent.mkdir(parents=True, exist_ok=True)

    worker_code = r'''
import os, sys, pathlib
# Ensure torch's bundled CUDA 12 / cuDNN DLLs are discoverable by ctranslate2 on Windows
torch_lib = pathlib.Path(sys.executable).parent.parent / "Lib" / "site-packages" / "torch" / "lib"
if torch_lib.exists():
    os.add_dll_directory(str(torch_lib))
    os.environ["PATH"] = str(torch_lib) + os.pathsep + os.environ.get("PATH", "")

from faster_whisper import WhisperModel

in_file, out_srt, model_name, lang, device, max_chars_s = sys.argv[1:7]
max_chars = int(max_chars_s)

def fmt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

compute = "float16" if device == "cuda" else "int8"
model = WhisperModel(model_name, device=device, compute_type=compute)
prompt = "以下是简体中文字幕。" if lang == "zh" else None
segments, info = model.transcribe(
    in_file,
    language=None if lang == "auto" else lang,
    vad_filter=True,
    initial_prompt=prompt,
    word_timestamps=(max_chars > 0),
)

lines = []
idx = 1
for seg in segments:
    text = seg.text.strip()
    if not text:
        continue
    if max_chars > 0 and len(text) > max_chars and seg.words:
        cur_txt, cur_start, cur_end = "", seg.words[0].start, seg.words[0].end
        for w in seg.words:
            if cur_txt and len(cur_txt) + len(w.word.strip()) > max_chars:
                lines.append(f"{idx}\n{fmt_ts(cur_start)} --> {fmt_ts(cur_end)}\n{cur_txt.strip()}\n")
                idx += 1
                cur_txt = w.word
                cur_start = w.start
            else:
                cur_txt += w.word
            cur_end = w.end
        if cur_txt.strip():
            lines.append(f"{idx}\n{fmt_ts(cur_start)} --> {fmt_ts(cur_end)}\n{cur_txt.strip()}\n")
            idx += 1
    else:
        lines.append(f"{idx}\n{fmt_ts(seg.start)} --> {fmt_ts(seg.end)}\n{text}\n")
        idx += 1

pathlib.Path(out_srt).write_text("\n".join(lines), encoding="utf-8")
print(f"Transcribed ({info.language}, {idx-1} cues) -> {out_srt}")
'''
    cmd = [
        str(SHARED_VENV_PY), "-c", worker_code,
        str(in_path), str(out_srt), args.model, args.lang, "cpu" if args.cpu else "cuda", str(args.max_chars),
    ]
    subprocess.run(cmd, check=True)


def cmd_style(args):
    presets = load_presets()
    if args.preset not in presets:
        print(f"ERROR: Unknown preset '{args.preset}'. Available: {', '.join(presets.keys())}", file=sys.stderr)
        sys.exit(2)
    cfg = dict(presets[args.preset])

    # Apply CLI overrides
    if args.font: cfg["font"] = args.font
    if args.size is not None: cfg["size"] = args.size
    if args.bold is not None: cfg["bold"] = args.bold
    if args.color: cfg["color"] = args.color
    if args.outline_color: cfg["outline_color"] = args.outline_color
    if args.back_color: cfg["back_color"] = args.back_color
    if args.outline is not None: cfg["outline"] = args.outline
    if args.shadow is not None: cfg["shadow"] = args.shadow
    if args.margin_v is not None: cfg["margin_v"] = args.margin_v
    if args.alignment is not None: cfg["alignment"] = args.alignment
    if args.border_style is not None: cfg["border_style"] = args.border_style

    res_w, res_h = [int(x) for x in args.res.lower().split("x")]
    srt_path = Path(args.input).resolve()
    out_ass = Path(args.output).resolve() if args.output else srt_path.with_suffix(".ass")

    c_primary = hex_to_ass_color(cfg["color"])
    c_outline = hex_to_ass_color(cfg["outline_color"])
    c_back = hex_to_ass_color(cfg["back_color"])
    bold_flag = -1 if cfg.get("bold") else 0
    italic_flag = -1 if cfg.get("italic") else 0

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {res_w}
PlayResY: {res_h}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{cfg['font']},{cfg['size']},{c_primary},{c_primary},{c_outline},{c_back},{bold_flag},{italic_flag},0,0,100,100,{cfg.get('spacing', 1)},0,{cfg.get('border_style', 1)},{cfg['outline']},{cfg['shadow']},{cfg.get('alignment', 2)},{cfg.get('margin_lr', 40)},{cfg.get('margin_lr', 40)},{cfg['margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    items = parse_srt(srt_path)
    keywords = [k.strip() for k in (args.highlight or "").split(",") if k.strip()]
    hl_tag = f"{{\\c{hex_to_ass_color(args.highlight_color)}}}" if keywords else ""
    reset_tag = f"{{\\c{c_primary}}}" if keywords else ""

    events = []
    for st, ed, txt in items:
        for kw in keywords:
            txt = txt.replace(kw, f"{hl_tag}{kw}{reset_tag}")
        events.append(f"Dialogue: 0,{st},{ed},Default,,0,0,0,,{txt}")

    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8-sig")
    print(f"Generated ASS ({len(events)} cues, preset={args.preset}): {out_ass}")


def cmd_preview_bar(args):
    ffmpeg = require_bin("ffmpeg")
    w, h, dur = probe_video(args.input)
    at = args.at if args.at is not None else min(15.0, max(1.0, dur * 0.25))
    strip_h = min(args.height, h)
    y0 = h - strip_h
    vf = (
        f"crop={w}:{strip_h}:0:{y0},"
        f"drawgrid=w=100:h=20:t=1:c=yellow@0.65,"
        f"drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':text='Bottom strip y={y0}..{h} (grid 100x20px, {w}x{h})':x=8:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.75"
    )
    out = args.output or str(Path(args.input).with_suffix(".sub_bar.png"))
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-ss", str(at), "-i", args.input, "-frames:v", "1", "-vf", vf, out], check=True)
    print(f"Saved bottom subtitle strip (y={y0}..{h}): {out}")


def cmd_mask_hardsub(args):
    ffmpeg = require_bin("ffmpeg")
    w, h, _ = probe_video(args.input)
    x = args.x if args.x is not None else 40
    bw = args.w if args.w is not None else (w - 2 * x)
    y = max(1, min(args.y, h - 2))
    bh = max(2, min(args.h, h - y - 1))
    out = args.output or str(Path(args.input).with_stem(Path(args.input).stem + "_masked"))

    if args.mode == "delogo":
        vf = f"delogo=x={x}:y={y}:w={bw}:h={bh}"
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", args.input, "-vf", vf]
    elif args.mode == "box":
        vf = f"drawbox=x={x}:y={y}:w={bw}:h={bh}:color={args.box_color}:t=fill"
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", args.input, "-vf", vf]
    else:  # blur
        fc = (
            f"[0:v]split=2[base][sub];"
            f"[sub]crop={bw}:{bh}:{x}:{y},boxblur={args.blur_radius}:2[blurred];"
            f"[base][blurred]overlay={x}:{y}[out]"
        )
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", args.input, "-filter_complex", fc, "-map", "[out]", "-map", "0:a?"]

    cmd += ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", out]
    subprocess.run(cmd, check=True)
    print(f"Masked hardsub ({args.mode}, x={x}, y={y}, w={bw}, h={bh}) -> {out}")


def escape_ass_path(p: str) -> str:
    # Escape Windows path for FFmpeg ass= filter
    return p.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def cmd_preview_style(args):
    ffmpeg = require_bin("ffmpeg")
    _, _, dur = probe_video(args.video)
    at = args.at if args.at is not None else min(15.0, max(1.0, dur * 0.25))
    ass_esc = escape_ass_path(str(Path(args.ass).resolve()))
    out = args.output or str(Path(args.video).with_suffix(".style_preview.png"))
    # Seek after -i or use -copyts so ASS timestamps match the preview timestamp
    subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-ss", str(at), "-copyts", "-i", args.video, "-vf", f"ass='{ass_esc}'", "-frames:v", "1", out],
        check=True,
    )
    print(f"Saved style preview frame (at {at}s): {out}")


def cmd_burn(args):
    ffmpeg = require_bin("ffmpeg")
    ass_esc = escape_ass_path(str(Path(args.ass).resolve()))
    out = args.output or str(Path(args.video).with_stem(Path(args.video).stem + "_subbed"))
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", args.video]
    if args.test:
        cmd += ["-t", str(args.test)]
    cmd += ["-vf", f"ass='{ass_esc}'", "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", out]
    subprocess.run(cmd, check=True)
    print(f"Burned subtitles -> {out}")


def main():
    p = argparse.ArgumentParser(description="Local low-token subtitle toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_pre = sub.add_parser("presets", help="List available subtitle style presets")
    p_pre.set_defaults(func=cmd_presets)

    p_tr = sub.add_parser("transcribe", help="Transcribe video/audio to SRT using GPU Faster-Whisper")
    p_tr.add_argument("input")
    p_tr.add_argument("-o", "--output")
    p_tr.add_argument("--model", default="large-v3-turbo", help="Whisper model (default: large-v3-turbo)")
    p_tr.add_argument("--lang", default="zh", help="Language code or 'auto' (default: zh)")
    p_tr.add_argument("--max-chars", type=int, default=18, help="Max characters per cue (default: 18, 0=no split)")
    p_tr.add_argument("--cpu", action="store_true")
    p_tr.set_defaults(func=cmd_transcribe)

    p_st = sub.add_parser("style", help="Convert SRT to styled ASS")
    p_st.add_argument("input")
    p_st.add_argument("-o", "--output")
    p_st.add_argument("--preset", default="cinema_clean")
    p_st.add_argument("--res", default="1920x1080", help="PlayRes WxH (default: 1920x1080)")
    p_st.add_argument("--font")
    p_st.add_argument("--size", type=int)
    p_st.add_argument("--bold", type=lambda v: v.lower() in ("1", "true", "yes"))
    p_st.add_argument("--color")
    p_st.add_argument("--outline-color")
    p_st.add_argument("--back-color")
    p_st.add_argument("--outline", type=float)
    p_st.add_argument("--shadow", type=float)
    p_st.add_argument("--margin-v", type=int)
    p_st.add_argument("--alignment", type=int)
    p_st.add_argument("--border-style", type=int, choices=[1, 3])
    p_st.add_argument("--highlight", help="Comma-separated keywords to highlight")
    p_st.add_argument("--highlight-color", default="#FFE64D")
    p_st.set_defaults(func=cmd_style)

    p_pb = sub.add_parser("preview-bar", help="Extract 1 bottom strip with 20px rulers to locate hardsubs")
    p_pb.add_argument("input")
    p_pb.add_argument("-o", "--output")
    p_pb.add_argument("--at", type=float)
    p_pb.add_argument("--height", type=int, default=220)
    p_pb.set_defaults(func=cmd_preview_bar)

    p_mh = sub.add_parser("mask-hardsub", help="Mask or blur existing hard-coded subtitles")
    p_mh.add_argument("input")
    p_mh.add_argument("-o", "--output")
    p_mh.add_argument("--mode", choices=["blur", "delogo", "box"], default="blur")
    p_mh.add_argument("--x", type=int)
    p_mh.add_argument("--w", type=int)
    p_mh.add_argument("--y", type=int, required=True)
    p_mh.add_argument("--h", type=int, required=True)
    p_mh.add_argument("--blur-radius", type=int, default=16)
    p_mh.add_argument("--box-color", default="black@0.85")
    p_mh.set_defaults(func=cmd_mask_hardsub)

    p_ps = sub.add_parser("preview-style", help="Render 1 frame with ASS subtitles overlaid")
    p_ps.add_argument("video")
    p_ps.add_argument("ass")
    p_ps.add_argument("-o", "--output")
    p_ps.add_argument("--at", type=float)
    p_ps.set_defaults(func=cmd_preview_style)

    p_bn = sub.add_parser("burn", help="Burn ASS subtitles into video")
    p_bn.add_argument("video")
    p_bn.add_argument("ass")
    p_bn.add_argument("-o", "--output")
    p_bn.add_argument("--test", type=float, help="Only render first N seconds")
    p_bn.set_defaults(func=cmd_burn)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
