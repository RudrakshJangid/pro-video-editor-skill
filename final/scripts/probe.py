#!/usr/bin/env python3
"""Measure a video with ffprobe/ffmpeg and print a JSON scan.

Usage:
    probe.py VIDEO [--quick] [--out scan.json]

Fields: duration, fps, size, codec, audio, shot_cuts, shot_count, mean_shot_len,
        loudness_i (LUFS), true_peak (dBTP). Values are measured, never estimated.
"""
import argparse
import json
import re
import subprocess
import sys


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.stdout, p.stderr, p.returncode


def scan_basic(path):
    out, err, rc = run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                        "-of", "json", path])
    if rc != 0:
        raise RuntimeError(f"ffprobe failed: {err.strip()}")
    data = json.loads(out)
    fmt = data.get("format", {})
    v = next((s for s in data["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)

    fps = None
    rate = v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1"
    num, den = (rate.split("/") + ["1"])[:2]
    try:
        if float(den):
            fps = round(float(num) / float(den), 4)
    except ValueError:
        fps = None

    duration = float(fmt.get("duration") or v.get("duration") or 0)
    return {
        "file": path,
        "duration": round(duration, 3),
        "fps": fps,
        "width": v.get("width"),
        "height": v.get("height"),
        "size": f"{v.get('width')}x{v.get('height')}",
        "video_codec": v.get("codec_name"),
        "audio": bool(a),
        "audio_codec": a.get("codec_name") if a else None,
        "bitrate": int(fmt.get("bit_rate") or 0),
    }


def scan_cuts(path, threshold=0.35):
    _, err, _ = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
                     "-vf", f"select='gt(scene,{threshold})',showinfo",
                     "-an", "-f", "null", "-"])
    cuts = [float(t) for t in re.findall(r"pts_time:([0-9.]+)", err)]
    return sorted(set(round(t, 3) for t in cuts))


def scan_loudness(path):
    _, err, _ = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
                     "-af", "ebur128=peak=true", "-f", "null", "-"])
    summary = err.rsplit("Summary:", 1)[-1] if "Summary:" in err else err
    i = re.search(r"I:\s*(-?[0-9.]+)\s*LUFS", summary)
    peak = re.search(r"Peak:\s*(-?[0-9.]+)\s*dBFS", summary)
    return (float(i.group(1)) if i else None,
            float(peak.group(1)) if peak else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--quick", action="store_true", help="skip cuts + loudness")
    ap.add_argument("--cut-threshold", type=float, default=0.35)
    ap.add_argument("--out")
    args = ap.parse_args()

    result = scan_basic(args.video)
    if not args.quick:
        cuts = scan_cuts(args.video, args.cut_threshold)
        result["shot_cuts"] = cuts
        result["shot_count"] = len(cuts) + 1
        bounds = [0.0] + cuts + [result["duration"]]
        lengths = [round(b - a, 3) for a, b in zip(bounds, bounds[1:]) if b > a]
        result["mean_shot_len"] = round(sum(lengths) / len(lengths), 3) if lengths else 0
        i, peak = scan_loudness(args.video)
        result["loudness_i"] = i
        result["true_peak"] = peak

    text = json.dumps(result, indent=2)
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
