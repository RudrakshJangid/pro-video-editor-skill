#!/usr/bin/env python3
"""Choose a caption band that never touches the main character's face.

The user's hard rule: **captions must never sit on the face** — not "mostly off", not
"only 3% overlap", never. Judging that by eye fails at 9:16 where the face moves.

Input is the face box over time (measured once per shot, or per frame from a tracker),
the frame size and the platform safe area. Output is the highest caption band that
clears every face box, plus the band height to use and, if no band clears at the
requested height, an explicit layout fix to make instead of shrinking the rule.

  caption_placement.py --size 1080x1920 --faces faces.json --height 190 -o plan.json
  caption_placement.py selftest

faces.json:  [{"t": 0.0, "x": 180, "y": 240, "w": 700, "h": 900}, ...]
             one box per sample; t is only used for reporting, the union is what matters.

Exit codes: 0 = a band clears the faces, 1 = no band clears (layout change needed),
2 = bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Platform safe areas. 9:16 uses the operative vertical numbers from the QC rules
# (top 220 / bottom 450 / sides 64 on 1080x1920 = skills/quality-check); 16:9 and the rest
# follow skills/video-delivery-specs/references/safe-areas.md (title-safe margins).
SAFE_AREAS = {
    "9:16": {"top": 220, "bottom": 450, "sides": 64},
    "16:9": {"top": 60, "bottom": 60, "sides": 90},
    "1:1": {"top": 120, "bottom": 260, "sides": 48},
    "4:5": {"top": 140, "bottom": 320, "sides": 48},
}

CLEARANCE = 24        # px minimum gap between the caption band and any face box
STEP = 10             # px resolution when searching for a band position
MIN_HEIGHT = 96       # a one-line caption block must not shrink below this
MAX_SHRINK_STEPS = 4  # how many smaller heights to try before demanding a layout fix


def aspect_key(w: int, h: int) -> str:
    ratio = w / h
    for key, target in (("9:16", 9 / 16), ("16:9", 16 / 9), ("1:1", 1.0), ("4:5", 0.8)):
        if abs(ratio - target) < 0.02:
            return key
    return "9:16" if ratio < 1 else "16:9"


def overlap(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> int:
    """Area of intersection of two (x, y, w, h) boxes."""
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ax2, ay2 = ax1 + aw, ay1 + ah
    bx2, by2 = bx1 + bw, by1 + bh
    dx = max(0, min(ax2, bx2) - max(ax1, bx1))
    dy = max(0, min(ay2, by2) - max(ay1, by1))
    return dx * dy


def place(width: int, height: int, faces: list[dict], caption_height: int,
          clearance: int = CLEARANCE, safe: dict | None = None,
          prefer: str = "bottom") -> dict:
    area = safe or SAFE_AREAS[aspect_key(width, height)]
    side = area["sides"]
    usable_x, usable_w = side, width - 2 * side
    top_limit = area["top"]
    bottom_limit = height - area["bottom"]

    face_boxes = []
    for f in faces:
        x, y = int(f.get("x", 0)), int(f.get("y", 0))
        w, h = int(f.get("w", 0)), int(f.get("h", 0))
        if w <= 0 or h <= 0:
            continue
        # a face box grown by the clearance margin: touching it counts as touching the face
        face_boxes.append((x - clearance, y - clearance, w + 2 * clearance, h + 2 * clearance))

    def worst_overlap(y_top: int, h: int) -> tuple[int, int]:
        """(largest single-face overlap, total overlap) for a band at y_top."""
        band = (usable_x, y_top, usable_w, h)
        per_face = [overlap(band, fb) for fb in face_boxes]
        return (max(per_face) if per_face else 0, sum(per_face))

    def preferred_distance(y_top: int, h: int) -> int:
        """Distance from the platform-typical position, so ties break sensibly."""
        if prefer == "bottom":
            target = bottom_limit - h - 40          # just above the bottom UI area
        else:
            target = top_limit + 40
        return abs(y_top - target)

    heights = [caption_height]
    h = caption_height
    while h - 30 >= max(MIN_HEIGHT, caption_height // 2) and len(heights) <= MAX_SHRINK_STEPS:
        h -= 30
        heights.append(h)

    attempts = []
    for h in heights:
        candidates = []
        y = top_limit
        while y + h <= bottom_limit:
            largest, total = worst_overlap(y, h)
            candidates.append({"y_top": y, "y_bottom": y + h, "height": h,
                               "largest_face_overlap_px2": largest, "total_face_overlap_px2": total})
            y += STEP
        candidates.sort(key=lambda c: (c["largest_face_overlap_px2"], c["total_face_overlap_px2"],
                                       preferred_distance(c["y_top"], h)))
        best = candidates[0] if candidates else None
        attempts.append({"height": h, "best": best})
        if best and best["largest_face_overlap_px2"] == 0:
            return {
                "status": "OK",
                "band": {k: best[k] for k in ("y_top", "y_bottom", "height")},
                "horizontal": {"x": usable_x, "width": usable_w},
                "safe_area": area,
                "face_boxes_checked": len(face_boxes),
                "clearance_px": clearance,
                "note": "band clears every face box; keep captions inside this y-range for the whole shot",
            }

    best_any = min((a["best"] for a in attempts if a["best"]),
                   key=lambda c: (c["largest_face_overlap_px2"], c["total_face_overlap_px2"])) \
        if any(a["best"] for a in attempts) else None
    return {
        "status": "NEEDS_LAYOUT_FIX",
        "tried_heights": heights,
        "best_possible": best_any,
        "safe_area": area,
        "reason": "every candidate band touches a face box, even at the smallest caption height",
        "fixes": [
            "reframe the shot so the face sits in the upper 45% (punch in / crop), then re-run",
            "change the layout for this shot (split screen, 'top' layout, card layout) so text has its own zone",
            "move the caption off the plate: put it in a full-width strip below the subject and crop the subject up",
            "do not shrink the font below the readability floor to make it fit — change the layout instead",
        ],
        "rule": "captions never on the face — this is a FAIL, not a warning",
    }


def selftest() -> int:
    failures = 0

    def expect(name: str, cond: bool, got=None) -> None:
        nonlocal failures
        print(f"  {'ok  ' if cond else 'FAIL'} {name}" + ("" if cond else f"  (got {got})"))
        failures += 0 if cond else 1

    print("selftest — caption band placement (no ffmpeg needed)")

    # 1. talking head, face in the upper half → band must fall below it, zero overlap
    face_top = [{"t": 0, "x": 200, "y": 260, "w": 680, "h": 760}]
    r = place(1080, 1920, face_top, 190)
    expect("face upper half → OK", r["status"] == "OK", r["status"])
    if r["status"] == "OK":
        band_bottom = r["band"]["y_bottom"]
        expect("face upper half → band below the face", band_bottom >= 260 + 760, band_bottom)
        expect("face upper half → inside safe area", r["band"]["y_bottom"] <= 1920 - 450, r["band"]["y_bottom"])

    # 2. face low in frame (looking down / seated low) → band must go above it
    face_low = [{"t": 0, "x": 240, "y": 1050, "w": 620, "h": 700}]
    r2 = place(1080, 1920, face_low, 190)
    expect("face lower half → OK", r2["status"] == "OK", r2["status"])
    if r2["status"] == "OK":
        expect("face lower half → band above the face", r2["band"]["y_bottom"] <= 1050, r2["band"]["y_bottom"])

    # 3. face moving across the whole safe area → must refuse, not squeeze
    face_all = [{"t": 0, "x": 120, "y": 250, "w": 840, "h": 1150}]
    r3 = place(1080, 1920, face_all, 190)
    expect("face fills the frame → NEEDS_LAYOUT_FIX", r3["status"] == "NEEDS_LAYOUT_FIX", r3["status"])
    expect("fixes are offered", bool(r3.get("fixes")), r3.get("fixes"))

    # 4. no faces at all → standard bottom position, never a crash
    r4 = place(1080, 1920, [], 190)
    expect("no faces → OK", r4["status"] == "OK", r4["status"])

    # 5. multiple faces across the frame → band still clears all of them
    multi = [{"x": 100, "y": 300, "w": 300, "h": 400}, {"x": 620, "y": 320, "w": 320, "h": 380}]
    r5 = place(1080, 1920, multi, 190)
    expect("two faces → OK", r5["status"] == "OK", r5["status"])
    if r5["status"] == "OK":
        expect("two faces → band below both", r5["band"]["y_bottom"] >= 700, r5["band"]["y_bottom"])

    # 6. 16:9 gets its own safe area, not the vertical one
    r6 = place(1920, 1080, [{"x": 700, "y": 120, "w": 520, "h": 700}], 120)
    expect("16:9 uses its safe area", r6["safe_area"]["bottom"] == 60, r6["safe_area"])

    # 7. a band is always inside the safe area, whatever it picked
    ok = all(r["band"]["y_top"] >= r["safe_area"]["top"] - 1 and
             r["band"]["y_bottom"] <= (1920 - r["safe_area"]["bottom"]) + 1
             for r in (r1 for r1 in (r, r2, r4, r5) if r1["status"] == "OK"))
    expect("every OK band stays inside the safe area", ok)

    print("selftest:", "PASS" if failures == 0 else f"{failures} FAILED")
    return 0 if failures == 0 else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="caption_placement.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", default="place", choices=["place", "selftest"])
    ap.add_argument("--size", help="WxH, e.g. 1080x1920")
    ap.add_argument("--faces", type=Path, help="JSON list of face boxes")
    ap.add_argument("--height", type=int, default=190, help="caption block height in px (default 190)")
    ap.add_argument("--clearance", type=int, default=CLEARANCE)
    ap.add_argument("--prefer", choices=["bottom", "top"], default="bottom")
    ap.add_argument("-o", "--out", type=Path)
    args = ap.parse_args(argv)

    if args.action == "selftest":
        return selftest()

    if not args.size:
        print("error: --size WxH is required", file=sys.stderr)
        return 2
    try:
        w, h = (int(x) for x in args.size.lower().split("x"))
    except ValueError:
        print("error: --size must look like 1080x1920", file=sys.stderr)
        return 2

    faces = []
    if args.faces:
        try:
            faces = json.loads(args.faces.read_text())
        except FileNotFoundError:
            print(f"error: no such file: {args.faces}", file=sys.stderr)
            return 2
        except json.JSONDecodeError as exc:
            print(f"error: {args.faces} is not a JSON list ({exc})", file=sys.stderr)
            return 2
        if isinstance(faces, dict):
            faces = faces.get("faces", [])

    result = place(w, h, faces, args.height, args.clearance, prefer=args.prefer)
    text = json.dumps(result, indent=2)
    if args.out:
        args.out.write_text(text + "\n")
        print(f"{args.out}: {result['status']}")
    else:
        print(text)
    return 0 if result["status"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
