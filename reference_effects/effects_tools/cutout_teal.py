#!/usr/bin/env python3
"""
cutout_teal.py — subject cutout + flat teal silhouette (effect 01: Teal Silhouette).

Subcommands:
  cutout IMAGE OUT.png        remove background from a still (needs `rembg`)
  cutout_video IN.mp4 --t0 --dur [OUTDIR]   per-frame alpha cutout (needs `rembg`)
  teal CUTOUT.png OUT.png     fill a cutout with flat teal (optional offset shadow)

Install once (internet needed, ~200MB): pip install rembg onnxruntime
The u2net model auto-downloads on first use.

Teal fill keeps the alpha channel, so the silhouette can be overlaid on any
scene with plain ffmpeg `overlay` (recipe in EFFECTS_LIBRARY.md).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

from PIL import Image

TEAL_MAIN = (46, 230, 200)
TEAL_SHADOW = (23, 175, 152)


def _rembg_available() -> bool:
    try:
        import rembg  # noqa: F401
        return True
    except ImportError:
        return False


def cmd_cutout(a):
    if not _rembg_available():
        sys.exit("rembg not installed. Run: pip install rembg onnxruntime  (then retry)")
    from rembg import remove
    img = Image.open(a.image).convert("RGB")
    out = remove(img)
    out.save(a.out)
    print(a.out, out.size)


def cmd_cutout_video(a):
    if not _rembg_available():
        sys.exit("rembg not installed. Run: pip install rembg onnxruntime  (then retry)")
    from rembg import remove
    os.makedirs(a.outdir, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(a.t0), "-i", a.video, "-t", str(a.dur),
           "-vf", f"fps={a.fps},scale={a.width}:-2", os.path.join(a.outdir, "raw_%04d.png")]
    subprocess.run(cmd, check=True)
    raws = sorted(f for f in os.listdir(a.outdir) if f.startswith("raw_"))
    for f in raws:
        img = Image.open(os.path.join(a.outdir, f)).convert("RGB")
        remove(img).save(os.path.join(a.outdir, f.replace("raw_", "cut_")))
    print(f"done: {len(raws)} frames -> {a.outdir}/cut_*.png")


def cmd_teal(a):
    """Fill cutout alpha with flat teal; optional darker offset copy behind."""
    src = Image.open(a.cutout).convert("RGBA")
    color = tuple(int(a.color[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    shadow_color = tuple(int(a.shadow[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    alpha = src.getchannel("A")
    main = Image.new("RGBA", src.size, color)
    main.putalpha(alpha)
    if a.offset > 0:
        dx = dy = a.offset
        sh = Image.new("RGBA", (src.width + dx, src.height + dy), shadow_color)
        sh_a = Image.new("L", (src.width + dx, src.height + dy), 0)
        sh_a.paste(alpha, (dx, dy))
        sh.putalpha(sh_a)
        canvas = Image.alpha_composite(sh, main)
    else:
        canvas = main
    canvas.save(a.out)
    print(a.out, canvas.size)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("cutout"); sp.add_argument("image"); sp.add_argument("out")
    sp = sub.add_parser("cutout_video")
    sp.add_argument("video"); sp.add_argument("--t0", type=float, default=0.0)
    sp.add_argument("--dur", type=float, default=2.0)
    sp.add_argument("--fps", type=int, default=30)
    sp.add_argument("--width", type=int, default=1080)
    sp.add_argument("outdir")
    sp = sub.add_parser("teal"); sp.add_argument("cutout"); sp.add_argument("out")
    sp.add_argument("--color", default="#2EE6C8")
    sp.add_argument("--shadow", default="#17AF98")
    sp.add_argument("--offset", type=int, default=14)
    a = p.parse_args()
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
