#!/usr/bin/env python3
"""
Local Video Toolkit CLI (Low-Token + GPU Accelerated)
Zero external Python dependencies; wraps ffmpeg, ffprobe, and demucs.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
LOCAL_VENV_SCRIPTS = SKILL_DIR / ".venv" / "Scripts"


def find_bin(name: str) -> str | None:
    if os.name == "nt":
        for ext in (".exe", ".cmd", ".bat", ""):
            candidate = LOCAL_VENV_SCRIPTS / f"{name}{ext}"
            if candidate.exists():
                return str(candidate)
    return shutil.which(name)


def require_bin(name: str, install_hint: str) -> str:
    path = find_bin(name)
    if not path:
        print(f"ERROR: '{name}' not found in PATH or skill .venv.\nInstall: {install_hint}", file=sys.stderr)
        sys.exit(2)
    return path


def run_cmd(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess:
    print(">>", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    if capture:
        return subprocess.run(cmd, check=True, text=True, capture_output=True)
    return subprocess.run(cmd, check=True)


def probe_video(input_path: str) -> dict:
    ffprobe = require_bin("ffprobe", "winget install -e --id Gyan.FFmpeg")
    res = subprocess.run(
        [
            ffprobe,
            "-v", "error",
            "-show_entries", "format=duration,size,bit_rate:stream=index,codec_type,codec_name,width,height,r_frame_rate,channels,sample_rate",
            "-of", "json",
            input_path,
        ],
        check=True,
        text=True,
        capture_output=True,
    )
    data = json.loads(res.stdout)
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    audio = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    fmt = data.get("format", {})
    return {
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "vcodec": video.get("codec_name", ""),
        "fps": video.get("r_frame_rate", ""),
        "duration_sec": round(float(fmt.get("duration", 0)), 2),
        "size_mb": round(int(fmt.get("size", 0)) / (1024 * 1024), 2),
        "audio_streams": [
            {"index": a.get("index"), "codec": a.get("codec_name"), "channels": a.get("channels"), "sample_rate": a.get("sample_rate")}
            for a in audio
        ],
    }


def has_nvenc(ffmpeg: str) -> bool:
    try:
        res = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=128x128:d=0.04", "-c:v", "h264_nvenc", "-f", "null", "-"],
            text=True,
            capture_output=True,
        )
        return res.returncode == 0
    except Exception:
        return False


def video_encode_args(ffmpeg: str, force_cpu: bool = False) -> list[str]:
    if not force_cpu and has_nvenc(ffmpeg):
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "20", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p"]


def resolve_box(args, width: int, height: int) -> tuple[int, int, int, int]:
    w, h = args.w, args.h
    if args.corner:
        m = args.margin
        if args.corner == "tl":
            x, y = m, m
        elif args.corner == "tr":
            x, y = width - w - m, m
        elif args.corner == "bl":
            x, y = m, height - h - m
        elif args.corner == "br":
            x, y = width - w - m, height - h - m
        else:
            raise ValueError(f"Unknown corner: {args.corner}")
    else:
        if args.x is None or args.y is None:
            print("ERROR: Provide either --corner {tl,tr,bl,br} or both --x and --y.", file=sys.stderr)
            sys.exit(2)
        x, y = args.x, args.y

    # Clamp inside frame (delogo requires box strictly inside [1, width-1])
    x = max(1, min(x, width - 2))
    y = max(1, min(y, height - 2))
    w = max(1, min(w, width - x - 1))
    h = max(1, min(h, height - y - 1))
    return x, y, w, h


def cmd_info(args):
    info = probe_video(args.input)
    print(json.dumps(info, indent=2, ensure_ascii=False))


def cmd_preview(args):
    ffmpeg = require_bin("ffmpeg", "winget install -e --id Gyan.FFmpeg")
    info = probe_video(args.input)
    at = args.at if args.at is not None else min(5.0, max(0.0, info["duration_sec"] * 0.2))
    step = args.grid
    vf = f"drawgrid=w={step}:h={step}:t=2:c=yellow@0.65"
    out = args.output or str(Path(args.input).with_suffix(".preview_grid.png"))
    run_cmd([ffmpeg, "-y", "-ss", str(at), "-i", args.input, "-frames:v", "1", "-vf", vf, out])
    print(f"Saved gridded preview ({info['width']}x{info['height']}, grid={step}px): {out}")


def cmd_delogo(args):
    ffmpeg = require_bin("ffmpeg", "winget install -e --id Gyan.FFmpeg")
    info = probe_video(args.input)
    x, y, w, h = resolve_box(args, info["width"], info["height"])
    vf = f"delogo=x={x}:y={y}:w={w}:h={h}:show={1 if args.show_box else 0}"
    out = args.output or str(Path(args.input).with_stem(Path(args.input).stem + "_clean"))
    cmd = [ffmpeg, "-y", "-i", args.input]
    if args.test:
        cmd += ["-t", str(args.test)]
    cmd += ["-vf", vf] + video_encode_args(ffmpeg, args.cpu) + ["-c:a", "copy", out]
    run_cmd(cmd)
    print(f"Done (delogo x={x}, y={y}, w={w}, h={h}): {out}")


def cmd_batch_delogo(args):
    ffmpeg = require_bin("ffmpeg", "winget install -e --id Gyan.FFmpeg")
    in_dir = Path(args.input_dir)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    exts = {".mp4", ".mov", ".mkv", ".avi", ".webm"}
    files = sorted(p for p in in_dir.iterdir() if p.is_file() and p.suffix.lower() in exts)
    if not files:
        print(f"No video files found in {in_dir}")
        return
    enc = video_encode_args(ffmpeg, args.cpu)
    for f in files:
        info = probe_video(str(f))
        x, y, w, h = resolve_box(args, info["width"], info["height"])
        out_file = out_dir / f.name
        cmd = [ffmpeg, "-y", "-i", str(f), "-vf", f"delogo=x={x}:y={y}:w={w}:h={h}", *enc, "-c:a", "copy", str(out_file)]
        run_cmd(cmd)
    print(f"Batch complete: {len(files)} file(s) -> {out_dir}")


def cmd_crop(args):
    ffmpeg = require_bin("ffmpeg", "winget install -e --id Gyan.FFmpeg")
    info = probe_video(args.input)
    x = args.left
    y = args.top
    w = info["width"] - args.left - args.right
    h = info["height"] - args.top - args.bottom
    if w <= 0 or h <= 0:
        print("ERROR: Crop margins exceed video dimensions.", file=sys.stderr)
        sys.exit(2)
    out = args.output or str(Path(args.input).with_stem(Path(args.input).stem + "_cropped"))
    cmd = [ffmpeg, "-y", "-i", args.input, "-vf", f"crop={w}:{h}:{x}:{y}"] + video_encode_args(ffmpeg, args.cpu) + ["-c:a", "copy", out]
    run_cmd(cmd)
    print(f"Done (crop {w}x{h} at {x},{y}): {out}")


def cmd_trim(args):
    ffmpeg = require_bin("ffmpeg", "winget install -e --id Gyan.FFmpeg")
    out = args.output or str(Path(args.input).with_stem(Path(args.input).stem + "_clip"))
    cmd = [ffmpeg, "-y"]
    if args.start:
        cmd += ["-ss", args.start]
    cmd += ["-i", args.input]
    if args.end:
        cmd += ["-to", args.end]
    elif args.duration:
        cmd += ["-t", args.duration]
    if args.accurate:
        cmd += video_encode_args(ffmpeg, args.cpu) + ["-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-c", "copy"]
    cmd.append(out)
    run_cmd(cmd)
    print(f"Done (trim): {out}")


def cmd_stems(args):
    ffmpeg = require_bin("ffmpeg", "winget install -e --id Gyan.FFmpeg")
    demucs = require_bin("demucs", "Install Demucs into skill .venv (see SKILL.md)")
    in_path = Path(args.input)
    out_dir = Path(args.output or (in_path.parent / "stems_out"))
    out_dir.mkdir(parents=True, exist_ok=True)

    # Extract WAV first if input is a video container so demucs never fails on video codecs
    audio_input = in_path
    temp_wav = None
    if in_path.suffix.lower() not in {".wav", ".flac", ".mp3", ".ogg"}:
        temp_wav = out_dir / f"{in_path.stem}.wav"
        run_cmd([ffmpeg, "-y", "-i", str(in_path), "-vn", "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2", str(temp_wav)])
        audio_input = temp_wav

    cmd = [demucs, "-n", args.model, "-o", str(out_dir)]
    if args.two_stems:
        cmd += ["--two-stems", args.two_stems]
    if args.cpu:
        cmd += ["-d", "cpu"]
    if args.mp3:
        cmd += ["--mp3"]
    cmd.append(str(audio_input))
    run_cmd(cmd)

    if temp_wav and temp_wav.exists() and not args.keep_wav:
        temp_wav.unlink()
    print(f"Stems saved under: {out_dir / args.model / in_path.stem}")


def cmd_mux(args):
    ffmpeg = require_bin("ffmpeg", "winget install -e --id Gyan.FFmpeg")
    out = args.output or str(Path(args.video).with_stem(Path(args.video).stem + "_muxed"))
    cmd = [
        ffmpeg, "-y",
        "-i", args.video,
        "-i", args.audio,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        out,
    ]
    run_cmd(cmd)
    print(f"Muxed: {out}")


def main():
    p = argparse.ArgumentParser(description="Local low-token video toolkit (FFmpeg + GPU NVENC + Demucs)")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Print video metadata as JSON")
    p_info.add_argument("input")
    p_info.set_defaults(func=cmd_info)

    p_prev = sub.add_parser("preview", help="Extract 1 frame with pixel gridlines")
    p_prev.add_argument("input")
    p_prev.add_argument("-o", "--output")
    p_prev.add_argument("--at", type=float, help="Timestamp in seconds")
    p_prev.add_argument("--grid", type=int, default=100, help="Grid spacing in pixels (default 100)")
    p_prev.set_defaults(func=cmd_preview)

    def add_box_args(sp):
        sp.add_argument("--corner", choices=["tl", "tr", "bl", "br"], help="Corner shortcut")
        sp.add_argument("--margin", type=int, default=16, help="Margin from edges when using --corner")
        sp.add_argument("--x", type=int)
        sp.add_argument("--y", type=int)
        sp.add_argument("--w", type=int, required=True)
        sp.add_argument("--h", type=int, required=True)
        sp.add_argument("--cpu", action="store_true", help="Force libx264 CPU encoding")

    p_delogo = sub.add_parser("delogo", help="Remove fixed watermark using FFmpeg delogo")
    p_delogo.add_argument("input")
    p_delogo.add_argument("-o", "--output")
    p_delogo.add_argument("--test", type=float, help="Only process first N seconds to preview result")
    p_delogo.add_argument("--show-box", action="store_true", help="Draw green rectangle around delogo box")
    add_box_args(p_delogo)
    p_delogo.set_defaults(func=cmd_delogo)

    p_batch = sub.add_parser("batch-delogo", help="Batch remove fixed watermark for all videos in a folder")
    p_batch.add_argument("input_dir")
    p_batch.add_argument("-o", "--output-dir", required=True)
    add_box_args(p_batch)
    p_batch.set_defaults(func=cmd_batch_delogo)

    p_crop = sub.add_parser("crop", help="Crop margins from edges")
    p_crop.add_argument("input")
    p_crop.add_argument("-o", "--output")
    p_crop.add_argument("--top", type=int, default=0)
    p_crop.add_argument("--bottom", type=int, default=0)
    p_crop.add_argument("--left", type=int, default=0)
    p_crop.add_argument("--right", type=int, default=0)
    p_crop.add_argument("--cpu", action="store_true")
    p_crop.set_defaults(func=cmd_crop)

    p_trim = sub.add_parser("trim", help="Trim video by timestamp")
    p_trim.add_argument("input")
    p_trim.add_argument("-o", "--output")
    p_trim.add_argument("--start", help="Start timestamp (e.g. 00:00:10 or 10)")
    p_trim.add_argument("--end", help="End timestamp")
    p_trim.add_argument("--duration", help="Duration in seconds")
    p_trim.add_argument("--accurate", action="store_true", help="Re-encode for frame-exact cut")
    p_trim.add_argument("--cpu", action="store_true")
    p_trim.set_defaults(func=cmd_trim)

    p_stems = sub.add_parser("stems", help="Separate audio stems using Demucs")
    p_stems.add_argument("input")
    p_stems.add_argument("-o", "--output")
    p_stems.add_argument("--model", default="htdemucs", help="Demucs model (default: htdemucs)")
    p_stems.add_argument("--two-stems", choices=["vocals", "drums", "bass", "other"], help="Split into 2 stems (e.g. vocals + no_vocals)")
    p_stems.add_argument("--mp3", action="store_true", help="Save stems as MP3 instead of WAV")
    p_stems.add_argument("--keep-wav", action="store_true", help="Keep extracted source WAV")
    p_stems.add_argument("--cpu", action="store_true", help="Force CPU mode")
    p_stems.set_defaults(func=cmd_stems)

    p_mux = sub.add_parser("mux", help="Replace video audio track with another audio file")
    p_mux.add_argument("video")
    p_mux.add_argument("audio")
    p_mux.add_argument("-o", "--output")
    p_mux.set_defaults(func=cmd_mux)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
