#!/usr/bin/env python3
"""SFX/BGM sync and provenance gate.

Usage:
    cue_sync.py check --events events.json --cues cues.json --fps 30 --sfx-root assets/sfx

events.json: [{"t": 1.2, "name": "cut"}, ...]   (picture events, seconds)
cues.json:   [{"t": 1.2, "file": "whoosh.mp3", "kind": "sfx"}, ...]

Passes when every cue is within +/-2 frames of a picture event, every cue
resolves inside --sfx-root (never the reference's audio), and no event with a
cue is missing one.
"""
import argparse
import json
import os
import sys

TOL_FRAMES = 2


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--events", required=True)
    c.add_argument("--cues", required=True)
    c.add_argument("--fps", type=float, default=30.0)
    c.add_argument("--sfx-root", default="assets/sfx")
    args = ap.parse_args()

    with open(args.events, encoding="utf-8") as f:
        events = json.load(f)
    with open(args.cues, encoding="utf-8") as f:
        cues = json.load(f)

    tol = TOL_FRAMES / args.fps
    errors = []
    root = os.path.abspath(args.sfx_root)
    event_times = [float(e["t"]) for e in events]

    for cue in cues:
        t = float(cue["t"])
        nearest = min(event_times, key=lambda e: abs(e - t)) if event_times else None
        if nearest is None or abs(nearest - t) > tol + 1e-9:
            errors.append(f"cue at {t:.3f}s has no picture event within +/-{TOL_FRAMES} frames")
        path = os.path.abspath(cue["file"])
        if not (path == root or path.startswith(root + os.sep)):
            errors.append(f"cue uses audio outside {args.sfx_root}: {cue['file']}")
        elif not os.path.exists(path):
            errors.append(f"cue file missing: {cue['file']}")

    for e in events:
        if not any(abs(float(c["t"]) - float(e["t"])) <= tol + 1e-9 for c in cues):
            errors.append(f"event '{e.get('name', '')}' at {e['t']}s has no SFX/BGM cue")

    if errors:
        print(f"FAIL  {len(errors)} sync/provenance issue(s)")
        for err in errors[:30]:
            print(f"  - {err}")
        return 1
    print(f"IN SYNC  {len(cues)} cues, {len(events)} events, "
          f"tolerance +/-{TOL_FRAMES} frames ({tol:.4f}s), library={args.sfx_root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
