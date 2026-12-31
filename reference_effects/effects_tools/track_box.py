#!/usr/bin/env python3
"""
track_box.py — effect 04: Tracking Box.

Tracks a face (or the largest bright/moving object as fallback) across a clip and
writes an FFmpeg `sendcmd` file so a target-style rectangle + label follows the
subject frame by frame.

Usage:
  python3 track_box.py VIDEO --t0 0 --dur 3 --label AGAIN --pad 1.7 \
      [--color white|teal] [--render OUT.mp4]

Output: cmds.txt (sendcmd file). With --render, also renders the boxed video.

If a face is never detected, the box locks to the largest moving bright blob —
or pass --box x,y,w,h for a fixed manual box.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

import cv2
import numpy as np

CASCADE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "data", "haarcascade_frontalface_default.xml")


def detect_video(path, t0, dur, pad, box_arg):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        sys.exit(f"cannot open {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = int(fps * dur) if dur > 0 else int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    start = int(t0 * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    cascade = cv2.CascadeClassifier(CASCADE) if os.path.exists(CASCADE) else None

    boxes = []
    last = None
    for i in range(n):
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]
        bx = None
        if box_arg:
            bx = tuple(int(v) for v in box_arg.split(","))
        elif cascade is not None:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, 1.15, 5, minSize=(int(w * 0.08), int(w * 0.08)))
            if len(faces):
                x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
                bx = (x, y, fw, fh)
        if bx is None and last is None:
            # fallback: brightest blob (works for highlighted subject on dark bg)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            _, th = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
            cnts, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if cnts:
                c = max(cnts, key=cv2.contourArea)
                bx = tuple(int(v) for v in cv2.boundingRect(c))
        if bx is None:
            bx = last
        if bx is not None:
            if last is not None:  # EMA smoothing = slight UI lag like the reference
                k = 0.35
                bx = tuple(int(last[j] + (bx[j] - last[j]) * k) for j in range(4))
            last = bx
        boxes.append(bx)

    padded = []
    for (x, y, bw_, bh_) in boxes:
        if bw_ is None or bw_ == 0:
            padded.append(None)
            continue
        cx, cy = x + bw_ / 2, y + bh_ / 2
        size = max(bw_, bh_) * pad
        px = int(max(0, cx - size / 2)); py = int(max(0, cy - size / 2))
        padded.append((px, py, int(size), int(size)))
    return fps, padded


def write_sendcmd(cmds_path, boxes, t0, fps, lead=0.2, label_dy=64):
    """Times are relative to the rendered clip (render uses input -ss t0-lead)."""
    with open(cmds_path, "w") as f:
        prev = None
        for i, b in enumerate(boxes):
            t = i / fps + lead
            if b is None and prev is None:
                continue
            b = b or prev
            prev = b
            x, y, w, h = b
            f.write(f"{t:.3f} drawbox x {x};\n{t:.3f} drawbox y {y};\n"
                    f"{t:.3f} drawbox w {w};\n{t:.3f} drawbox h {h};\n"
                    f"{t:.3f} drawtext x {x};\n{t:.3f} drawtext y {max(0, y - label_dy)};\n")


def render(video, cmds_path, t0, dur, label, color, out, lead=0.2):
    rgb = {"white": "0xFFFFFF", "teal": "0x2EE6C8"}[color]
    box_col = {"white": "white", "teal": "0x2EE6C8"}[color]
    w0, w1 = lead, lead + dur
    vf = (f"sendcmd=f={cmds_path},"
          f"drawbox=x=0:y=0:w=0:h=0:color={rgb}@1:t=5:enable='between(t,{w0},{w1})',"
          f"drawtext=text='{label}':fontcolor=black:fontsize=44:box=1:boxcolor={box_col}:boxborderw=16:"
          f"x=0:y=0:enable='between(t,{w0},{w1})'")
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(max(0, t0 - 0.2)), "-i", video,
           "-t", str(dur + 0.4), "-vf", vf + ",format=yuv420p", "-an", out]
    subprocess.run(cmd, check=True)
    print(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("--t0", type=float, default=0.0)
    p.add_argument("--dur", type=float, default=3.0)
    p.add_argument("--pad", type=float, default=1.7)
    p.add_argument("--label", default="TARGET")
    p.add_argument("--color", choices=("white", "teal"), default="teal")
    p.add_argument("--box", default="", help="fixed manual box x,y,w,h (skips detection)")
    p.add_argument("--cmds", default="cmds.txt")
    p.add_argument("--render", default="", help="output mp4 (renders boxed clip)")
    a = p.parse_args()

    fps, boxes = detect_video(a.video, a.t0, a.dur, a.pad, a.box)
    if not boxes or all(b is None for b in boxes):
        sys.exit("nothing detected — pass --box x,y,w,h manually")
    write_sendcmd(a.cmds, boxes, a.t0, fps)
    print(f"{a.cmds}: {len(boxes)} frames @ {fps:.1f} fps")
    if a.render:
        render(a.video, a.cmds, a.t0, a.dur, a.label, a.color, a.render)


if __name__ == "__main__":
    main()
