#!/usr/bin/env python3
"""Gate for the 10 mandatory effects and their placement rules.

Usage:
    effects_plan.py check --plan effects-plan.json

effects-plan.json:
{
  "fps": 30,
  "captions": [[start, end], ...],
  "face_bands": [[start, end], ...],
  "effects": [
    {"name": "teal-silhouette", "start": 1.0, "end": 1.5, "layer": "background"},
    ...
  ]
}
"""
import argparse
import json
import sys

REQUIRED = [
    "teal-silhouette", "comic-bubble", "negative-flash", "tracking-box",
    "comic-panels", "newspaper", "marker-circle", "sign-behind-her",
    "neon-script", "whip-blur",
]
MIN_GAP = 2.5


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--plan", required=True)
    args = ap.parse_args()

    with open(args.plan, encoding="utf-8") as f:
        plan = json.load(f)
    effects = plan.get("effects", [])
    caps = plan.get("captions", [])
    faces = plan.get("face_bands", [])
    errors = []

    names = [e["name"].lower() for e in effects]
    missing = [n for n in REQUIRED if n not in names]
    if missing:
        errors.append("missing mandatory effects: " + ", ".join(missing))

    spans = sorted(((float(e["start"]), float(e["end"]), e["name"]) for e in effects),
                   key=lambda s: s[0])
    for a, b in zip(spans, spans[1:]):
        gap = b[0] - a[1]
        if gap < MIN_GAP and a[2] != b[2]:
            errors.append(f"effects too close: {a[2]} ({a[0]}-{a[1]}s) and "
                          f"{b[2]} ({b[0]}-{b[1]}s), gap {gap:.2f}s < {MIN_GAP}s")

    for s, e, name in spans:
        span = (s, e)
        if any(overlaps(span, (float(a), float(b))) for a, b in faces):
            errors.append(f"{name} overlaps the face band at {s}-{e}s")
        if any(overlaps(span, (float(a), float(b))) for a, b in caps):
            errors.append(f"{name} overlaps an active caption at {s}-{e}s")

    if errors:
        print(f"FAIL  {len(errors)} effect-plan issue(s)")
        for err in errors[:30]:
            print(f"  - {err}")
        return 1
    print(f"READY  {len(effects)} effects, all 10 mandatory present, "
          f"spacing >= {MIN_GAP}s, face/caption clear")
    return 0


if __name__ == "__main__":
    sys.exit(main())
