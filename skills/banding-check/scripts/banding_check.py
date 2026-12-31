#!/usr/bin/env python3
"""Banding gate: Netflix's CAMBI index (ffmpeg + libvmaf) of a video AFTER a streaming-class encode.

The banding a viewer sees is the one that survives the platform's re-encode, so the source alone is
not enough. This encodes a slice to VP9 at a constant 2.5 Mbps / 1080p, an approximation of what a
platform serves (not YouTube's actual encoder), and measures both.

  python banding_check.py video.mp4 [--start 0 --dur 8] [--bitrate 2500k] [--max 5]

Exit 1 when the encoded mean is over --max.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

# short side to 1080, for landscape and vertical video alike
SCALE = "scale=w='if(gte(iw,ih),-2,1080)':h='if(gte(iw,ih),1080,-2)'"


def ffmpeg(args: list[str], cwd: str | None = None) -> None:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", *args], capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        sys.exit(f"ffmpeg failed:\n{r.stderr.strip()[-1500:]}")


def cambi(name: str, tmp: str) -> float:
    # relative log path + cwd: Windows drive colons break libvmaf's filter-option parsing
    ffmpeg(["-i", name, "-i", name, "-lavfi",
            "libvmaf=feature=name=cambi:log_fmt=json:log_path=cambi.json", "-f", "null", "-"], cwd=tmp)
    with open(os.path.join(tmp, "cambi.json"), encoding="utf-8") as f:
        return json.load(f)["pooled_metrics"]["cambi"]["mean"]


def measure(video: str, start: float, dur: float, bitrate: str) -> tuple[float, float]:
    with tempfile.TemporaryDirectory(prefix="banding_") as tmp:
        ffmpeg(["-ss", str(start), "-t", str(dur), "-i", os.path.abspath(video), "-an", "-vf", SCALE,
                "-c:v", "ffv1", "src.mkv"], cwd=tmp)
        ffmpeg(["-i", "src.mkv", "-vf", "format=yuv420p", "-c:v", "libvpx-vp9", "-b:v", bitrate,
                "-minrate", bitrate, "-maxrate", bitrate, "-deadline", "good", "-cpu-used", "4",
                "-row-mt", "1", "enc.webm"], cwd=tmp)
        return cambi("src.mkv", tmp), cambi("enc.webm", tmp)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("video")
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--dur", type=float, default=8)
    p.add_argument("--bitrate", default="2500k")
    p.add_argument("--max", type=float, default=5.0)
    a = p.parse_args()
    src, enc = measure(a.video, a.start, a.dur, a.bitrate)
    print(f"CAMBI source {src:.2f} | after VP9 {a.bitrate} {enc:.2f} (max {a.max:g})")
    print("RESULT:", "RED" if enc > a.max else "GREEN")
    return 1 if enc > a.max else 0


if __name__ == "__main__":
    sys.exit(main())
