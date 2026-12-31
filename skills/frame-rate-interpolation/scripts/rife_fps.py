#!/usr/bin/env python3
"""Convert a clip to a target fps by RIFE motion interpolation (no duplicated frames), keeping
duration and audio. GPU via Vulkan (rife-ncnn-vulkan, model rife-v4.6).

  python rife_fps.py in.mp4 out.mp4 [--fps 30] [--crf 14] [--rife /path/to/rife-ncnn-vulkan]

The binary is looked up in --rife, then $RIFE_BIN, then PATH. Every frame is written to a temporary
folder as PNG: use it on clips, not on whole films.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile


def run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{os.path.basename(cmd[0])} failed:\n{r.stderr.strip()[-1500:]}")
    return r.stdout.strip()


MATRIX = {"bt709": "bt709", "smpte170m": "bt601", "bt470bg": "bt601"}


def probe(path: str) -> dict:
    data = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=duration,height,color_space,color_transfer,color_primaries"
                           ":format=duration", "-of", "json", path]))
    v = data["streams"][0]
    v["seconds"] = float(v.get("duration") or data["format"]["duration"])  # mkv has no stream duration
    return v


def evenly_paced(path: str) -> bool:
    """Timestamps, not declared rates: AI clips are often 24 fps snapped to a 60 fps grid (gaps of 33 and
    50 ms, declared as 60). That is even motion. A real pause or jump puts frames far from their place."""
    data = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                           "-of", "json", path]))
    times = sorted(float(p["pts_time"]) for p in data["packets"] if "pts_time" in p)
    if len(times) < 2:
        sys.exit("need at least two frames")
    step = (times[-1] - times[0]) / (len(times) - 1)
    return all(abs(t - times[0] - i * step) <= step for i, t in enumerate(times))


def color_args(v: dict) -> tuple[str, list[str]]:
    """Same YUV matrix on the way to RGB and back, and the source's tags on the output."""
    if v.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        sys.exit("HDR input is not supported: the output is 8-bit SDR")
    if v.get("color_space") in (None, "unknown"):  # untagged: what players assume by size
        v = {**v, "color_space": "bt709" if v["height"] >= 720 else "smpte170m"}
    tags = []
    for key, flag in (("color_space", "-colorspace"), ("color_transfer", "-color_trc"), ("color_primaries", "-color_primaries")):
        if v.get(key) not in (None, "unknown", "reserved", "gbr"):
            tags += [flag, v[key]]
    return MATRIX.get(v.get("color_space"), "bt601"), tags


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("src")
    p.add_argument("dst")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--crf", type=int, default=14)
    p.add_argument("--rife", default=os.environ.get("RIFE_BIN") or shutil.which("rife-ncnn-vulkan"))
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.rife or not os.path.isfile(a.rife):
        sys.exit("rife-ncnn-vulkan not found: put it on PATH, set RIFE_BIN or pass --rife\n"
                 "https://github.com/nihui/rife-ncnn-vulkan/releases")
    src, dst = os.path.abspath(a.src), os.path.abspath(a.dst)
    if os.path.exists(dst):
        sys.exit(f"{dst} already exists")
    info = probe(src)
    if not evenly_paced(src):
        sys.exit("variable frame rate input: convert it to a constant rate first (ffmpeg -fps_mode cfr)")
    matrix, tags = color_args(info)
    with tempfile.TemporaryDirectory(prefix="rife_") as tmp:
        frames, out = os.path.join(tmp, "in"), os.path.join(tmp, "out")
        os.makedirs(frames)
        os.makedirs(out)
        run(["ffmpeg", "-v", "error", "-i", src, "-map", "0:v:0", "-vf", f"scale=in_color_matrix={matrix},format=rgb24",
             "-fps_mode", "passthrough", os.path.join(frames, "%08d.png")])
        n = len(os.listdir(frames))
        target = round(info["seconds"] * a.fps)
        run([a.rife, "-i", frames, "-o", out, "-n", str(target), "-m",
             os.path.join(os.path.dirname(os.path.realpath(a.rife)), "rife-v4.6")])
        made = len(os.listdir(out))
        if made != target:
            sys.exit(f"RIFE wrote {made} frames, expected {target}")
        done = os.path.join(tmp, "done" + os.path.splitext(dst)[1])
        run(["ffmpeg", "-v", "error", "-y", "-framerate", str(a.fps), "-i", os.path.join(out, "%08d.png"),
             "-i", src, "-map", "0:v", "-map", "1:a?",
             "-vf", f"scale=out_color_matrix={matrix}:out_range=tv,format=yuv420p", *tags, "-color_range", "tv",
             "-c:v", "libx264", "-crf", str(a.crf), "-c:a", "copy", done])
        drift = abs(probe(done)["seconds"] - info["seconds"])
        if drift > 1 / a.fps + 0.03:  # audio packets may outlast the video by a few ms
            sys.exit(f"RED: duration drifted {drift:.3f}s, nothing was written")
        shutil.move(done, dst)
    print(f"{dst}: {n} -> {target} frames @ {a.fps} fps, duration drift {drift:.3f}s")


if __name__ == "__main__":
    main()
