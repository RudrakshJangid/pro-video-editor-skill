#!/usr/bin/env python3
"""Track a subject through a shot and hand the result to ffmpeg — effect 04 (Tracking Box) and the
plate work for 08 both need a box that follows the subject, and neither should be eyeballed.

Method: template matching in a search window around the previous position (opencv). It is not a
neural tracker; it is the honest thing that works on a phone-shot talking head without a model
download. When the score drops it records a gap instead of inventing a position — a box that jumps
is worse than a box that blinks out.

  python3 auto_track.py --video shot.mp4 --box 420,300,240,240 --start-frame 0 -o track.json
  python3 auto_track.py --video shot.mp4 --box 420,300,240,240 --emit-drawbox track.filter
  python3 auto_track.py selftest

Output JSON: fps, source size, per-frame boxes with scores, and `segments` (runs of stable frames
that `ffmpeg drawbox` can draw with one `enable=` window each).

Exit codes: 0 = tracked, 1 = selftest failed, 2 = bad input / opencv missing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover - environment guard
    print(
        "opencv + numpy are missing.\n"
        "  ./scripts/install-media-tools.sh --with-python\n"
        "  then: ~/.local/media-tools/venv/bin/python auto_track.py ...",
        file=sys.stderr,
    )
    raise SystemExit(2)

DEFAULT_MIN_SCORE = 0.55


def frames_of(video: Path):
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise SystemExit(f"cannot open {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        yield frame
    cap.release()
    _ = count
    return


def track_gray(gray_frames: list, box: tuple[int, int, int, int], min_score: float = DEFAULT_MIN_SCORE,
               padding: float = 0.35) -> list[dict]:
    """Track `box` (x, y, w, h) across grayscale frames. Returns one record per frame."""
    x, y, w, h = (int(v) for v in box)
    first = gray_frames[0]
    tpl = first[y:y + h, x:x + w]
    if tpl.size == 0:
        raise SystemExit("the seed box is outside the frame")

    out: list[dict] = []
    cur = (x, y)
    for i, frame in enumerate(gray_frames):
        if i == 0:
            out.append({"f": 0, "x": x, "y": y, "w": w, "h": h, "score": 1.0, "held": False})
            continue
        pad_x, pad_y = int(w * padding), int(h * padding)
        sx0 = max(0, cur[0] - pad_x)
        sy0 = max(0, cur[1] - pad_y)
        sx1 = min(frame.shape[1], cur[0] + w + pad_x)
        sy1 = min(frame.shape[0], cur[1] + h + pad_y)
        window = frame[sy0:sy1, sx0:sx1]
        if window.shape[0] < h or window.shape[1] < w:
            out.append({"f": i, "x": cur[0], "y": cur[1], "w": w, "h": h, "score": 0.0, "held": True})
            continue
        res = cv2.matchTemplate(window, tpl, cv2.TM_CCOEFF_NORMED)
        _min_v, max_v, _min_l, max_l = cv2.minMaxLoc(res)
        nx, ny = sx0 + max_l[0], sy0 + max_l[1]
        if max_v >= min_score:
            cur = (nx, ny)
            out.append({"f": i, "x": nx, "y": ny, "w": w, "h": h, "score": round(float(max_v), 3),
                        "held": False})
        else:
            out.append({"f": i, "x": cur[0], "y": cur[1], "w": w, "h": h, "score": round(float(max_v), 3),
                        "held": True})
    return out


def segments(records: list[dict], step: int = 5) -> list[dict]:
    """Sample every `step` frames into windows ffmpeg can draw with one drawbox each."""
    segs, i = [], 0
    while i < len(records):
        r = records[i]
        end = min(len(records) - 1, i + step - 1)
        segs.append({"start_frame": r["f"], "end_frame": records[end]["f"],
                     "x": r["x"], "y": r["y"], "w": r["w"], "h": r["h"],
                     "mean_score": round(float(np.mean([q["score"] for q in records[i:end + 1]])), 3),
                     "held": any(q["held"] for q in records[i:end + 1])})
        i = end + 1
    return segs


def drawbox_filter(segs: list[dict], colour: str = "0x00E5FF", thickness: int = 4) -> str:
    """One ffmpeg filter chain that draws the tracked box, segment by segment."""
    parts = []
    for s in segs:
        if s["held"] and s["mean_score"] < 0.4:
            continue  # do not draw a box the tracker itself does not believe
        parts.append(
            f"drawbox=x={s['x']}:y={s['y']}:w={s['w']}:h={s['h']}:color={colour}@{0.95}:"
            f"t={thickness}:enable='between(n,{s['start_frame']},{s['end_frame']})'")
    return ",".join(parts) if parts else "null"


def run(video: Path, box: tuple[int, int, int, int], start: int, end: int | None,
        min_score: float) -> dict:
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise SystemExit(f"cannot open {video}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    grays, idx = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx >= start and (end is None or idx <= end):
            grays.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        idx += 1
    cap.release()
    if not grays:
        raise SystemExit("no frames in the requested range")
    records = track_gray(grays, box, min_score)
    for r in records:
        r["f"] += start
    segs = segments(records)
    return {"video": str(video), "fps": fps, "size": [width, height], "seed_box": list(box),
            "start_frame": start, "min_score": min_score,
            "frames": records, "segments": segs,
            "held_frames": sum(1 for r in records if r["held"]),
            "mean_score": round(float(np.mean([r["score"] for r in records])), 3)}


def selftest() -> int:
    failures = 0

    def expect(name: str, cond: bool, extra: str = "") -> None:
        nonlocal failures
        print(f"  {'ok  ' if cond else 'FAIL'} {name}" + ("" if cond else f"  {extra}"))
        failures += 0 if cond else 1

    print("selftest — template tracking on synthetic frames")
    n, size = 24, (320, 240)
    box = (40, 60, 48, 48)
    truth = []
    frames = []
    for i in range(n):
        img = np.full((size[1], size[0]), 40, np.uint8)
        x = box[0] + i * 6
        y = box[1] + i * 2
        cv2.rectangle(img, (x, y), (x + box[2], y + box[3]), 230, -1)
        cv2.circle(img, (x + 10, y + 12), 6, 90, -1)   # a little internal texture
        frames.append(img)
        truth.append((x, y))

    recs = track_gray(frames, box)
    expect("one record per frame", len(recs) == n, str(len(recs)))
    errs = [abs(r["x"] - t[0]) + abs(r["y"] - t[1]) for r, t in zip(recs, truth)]
    expect("tracks the moving box within 3 px", max(errs) <= 3, f"max error {max(errs)}")
    expect("scores stay high on a clean target", min(r["score"] for r in recs) > 0.8,
           f"min score {min(r['score'] for r in recs)}")

    segs = segments(recs, step=5)
    expect("segments cover every frame",
           segs[0]["start_frame"] == 0 and segs[-1]["end_frame"] == n - 1, str(segs[:1]))
    flt = drawbox_filter(segs)
    expect("drawbox filter mentions every segment", flt.count("drawbox=") == len(segs),
           f"{flt.count('drawbox=')} vs {len(segs)}")
    expect("drawbox filter is a valid filter list", "enable='between(n," in flt)

    # a target that vanishes must be recorded as a gap, not invented
    hidden = [f.copy() for f in frames[:8]] + [np.full((size[1], size[0]), 40, np.uint8) for _ in range(8)]
    recs2 = track_gray(hidden, box)
    expect("a vanished target is held, not hallucinated",
           any(r["held"] for r in recs2[8:]), f"held={sum(r['held'] for r in recs2)}")

    print("selftest:", "PASS" if failures == 0 else f"{failures} FAILED")
    return 0 if failures == 0 else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="auto_track.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", default="track", choices=["track", "selftest"])
    ap.add_argument("--video", type=Path)
    ap.add_argument("--box", help="seed box x,y,w,h (pixels, in the start frame)")
    ap.add_argument("--start-frame", type=int, default=0)
    ap.add_argument("--end-frame", type=int)
    ap.add_argument("--min-score", type=float, default=DEFAULT_MIN_SCORE)
    ap.add_argument("-o", "--out", type=Path, default=Path("track.json"))
    ap.add_argument("--emit-drawbox", type=Path,
                    help="write an ffmpeg drawbox filter chain for the tracked path")
    args = ap.parse_args(argv)

    if args.action == "selftest":
        return selftest()

    if not args.video or not args.box:
        print("error: --video and --box x,y,w,h are required", file=sys.stderr)
        return 2
    try:
        box = tuple(int(v) for v in args.box.split(","))
        if len(box) != 4:
            raise ValueError
    except ValueError:
        print("error: --box must look like 420,300,240,240", file=sys.stderr)
        return 2

    result = run(args.video, box, args.start_frame, args.end_frame, args.min_score)  # type: ignore[arg-type]
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"{len(result['frames'])} frames tracked, mean score {result['mean_score']}, "
          f"{result['held_frames']} held → {args.out}")
    if args.emit_drawbox:
        args.emit_drawbox.write_text(drawbox_filter(result["segments"]) + "\n")
        print(f"drawbox filter → {args.emit_drawbox}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
