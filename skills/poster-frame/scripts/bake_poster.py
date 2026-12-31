#!/usr/bin/env python3
"""Bake the best settled frame as frame 0 of an mp4, the idle thumbnail most players show.

  look:  bake_poster.py video.mp4 --candidates 1.5,3.2,8.0  -> video.cand-<t>.jpg
  bake:  bake_poster.py video.mp4 --at 3.2                  -> video.poster.mp4 + video.poster.jpg

Technique from latent-spaces/brag (MIT): overlay only n==0, copy audio, same frame count and duration.
The result is checked with ffprobe and discarded if anything drifted. The input is never modified
unless you pass it as --out yourself. Earlier .poster and .cand files are overwritten.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{cmd[0]} failed:\n{r.stderr.strip()[-1500:]}")
    return r.stdout


def probe(path: Path) -> dict:
    data = json.loads(run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                           "stream=codec_type,nb_read_packets,r_frame_rate:format=duration",
                           "-of", "json", str(path)]))
    v = next(s for s in data["streams"] if s["codec_type"] == "video")
    return {"frames": int(v["nb_read_packets"]), "fps": v["r_frame_rate"],
            "duration": float(data["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in data["streams"])}


def grab(video: Path, t: float, out: Path) -> None:
    out.unlink(missing_ok=True)  # a frame from an earlier run must not pass for this one
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(video),
         "-frames:v", "1", "-update", "1", "-q:v", "2", str(out)])
    if not out.exists():
        sys.exit(f"no frame at {t}s: is it past the end of the video?")


def drifted(before: dict, after: dict) -> bool:
    return (before["frames"] != after["frames"] or before["audio"] != after["audio"]
            or abs(before["duration"] - after["duration"]) > 0.05)


def bake(video: Path, t: float, out: Path, crf: int) -> None:
    tmp = out.with_name(out.stem + ".poster-tmp.mp4")
    try:
        # frame taken straight from the video: a round trip through JPEG shifts the color
        run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-ss", str(t), "-i", str(video),
             "-filter_complex", "[1:v]trim=end_frame=1,setpts=0[p];[0:v][p]overlay=0:0:enable='eq(n,0)'[v]",
             "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", str(crf), "-preset", "slow",
             "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(tmp)])
        before, after = probe(video), probe(tmp)
        if drifted(before, after):
            sys.exit(f"ABORT: output drifted {before} -> {after}")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    print(f"OK {out}: {after['frames']} frames, {after['fps']} fps, {after['duration']:.3f}s, audio {after['audio']}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("video", type=Path)
    p.add_argument("--candidates", help="comma-separated seconds to dump as jpgs")
    p.add_argument("--at", type=float, help="seconds of the chosen settled frame")
    p.add_argument("--out", type=Path, help="default: <name>.poster.mp4 next to the input")
    p.add_argument("--crf", type=int, default=18)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.candidates and a.at is None:
        p.error("pass --candidates and/or --at")
    video = a.video.resolve()
    for t in (a.candidates or "").split(","):
        if t.strip():
            dest = video.with_name(f"{video.stem}.cand-{float(t):.2f}.jpg")
            grab(video, float(t), dest)
            print(dest)
    if a.at is not None:
        poster = video.with_name(video.stem + ".poster.jpg")
        grab(video, a.at, poster)
        bake(video, a.at, (a.out or video.with_name(video.stem + ".poster.mp4")).resolve(), a.crf)
        print(poster)


if __name__ == "__main__":
    main()
