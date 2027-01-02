#!/usr/bin/env python3
"""Face-safe caption gate: captions NEVER overlap the main character's face.

Usage:
    caption_placement.py --size 1080x1920 --faces faces.json

faces.json is a list of face boxes in output-frame coordinates:
    [{"t": [0.0, 2.5], "box": [x, y, w, h]}, ...]
(t is optional; without it the box applies to the whole video. Boxes with all
values <= 1 are treated as normalized fractions of the frame.)

Default caption bands (y as fraction of height):
    bottom: 0.76 - 0.92   (preferred)
    top:    0.06 - 0.20   (fallback)
"""
import argparse
import json
import sys

MARGIN = 0.02  # safety padding around the face


def overlap(a, b):
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def norm_box(box, w, h):
    if all(0 <= v <= 1 for v in box):
        return [box[0], box[1], box[0] + box[2], box[1] + box[3]]
    x, y, bw, bh = box
    return [x / w, y / h, (x + bw) / w, (y + bh) / h]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--faces", required=True)
    ap.add_argument("--bands", help="optional JSON: {'bottom': [y0,y1], ...}")
    args = ap.parse_args()

    w, h = (int(x) for x in args.size.lower().split("x"))
    with open(args.faces, encoding="utf-8") as f:
        faces = json.load(f)
    bands = json.loads(args.bands) if args.bands else {
        "bottom": [0.76, 0.92], "top": [0.06, 0.20]
    }
    band_rects = {name: [0.04, y0, 0.96, y1] for name, (y0, y1) in bands.items()}

    clean = {name: True for name in bands}
    hits = []
    for idx, item in enumerate(faces):
        box = norm_box(item["box"], w, h)
        padded = [box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN]
        for name, rect in band_rects.items():
            if overlap(padded, rect):
                clean[name] = False
                hits.append({"face": idx, "t": item.get("t"), "band": name,
                             "face_box": [round(v, 3) for v in box]})
        if not any(clean.values()):
            break

    winner = next((n for n in bands if clean[n]), None)
    if winner:
        print(f"OK  caption band = {winner} ({args.size})")
        if hits:
            print(f"    note: {len(hits)} face overlap(s) in other band(s); "
                  f"use the {winner} band only")
        return 0

    print("FAIL  no caption band clears the face")
    for hit in hits:
        print(f"    face {hit['face']} t={hit['t']} overlaps band {hit['band']} "
              f"at {hit['face_box']}")
    print("    Fix: reframe / split / use a card. Do NOT shrink the rule.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
