#!/usr/bin/env python3
"""List the words an auto-editor cut would clip, using aligned word timestamps.

  auto-editor voice.wav --export v1 -o cuts.json --no-open
  python check_cuts.py cuts.json words.json [--fps 30] [--tol 0.05]

cuts.json: auto-editor v1 timeline, chunks [start, end, speed]; speed 99999 = removed.
words.json: [{w, s, e}] from align.py. Exit 1 if any word loses more than --tol seconds.
Use --fps with the timeline's frame rate (30 for audio-only input, the video's own fps otherwise).
"""
import argparse
import json
import sys


def clipped(chunks: list, words: list[dict], fps: float = 30, tol: float = 0.05):
    cuts = [(s / fps, e / fps) for s, e, speed in chunks if speed >= 99999]
    hits, untimed = [], []
    for w in words:
        if w["s"] is None or w["e"] is None:
            untimed.append(w["w"])
            continue
        lost = sum(max(0.0, min(w["e"], e) - max(w["s"], s)) for s, e in cuts)
        if lost > tol:
            hits.append((w["w"].strip(), w["s"], w["e"], round(lost, 2)))
    return cuts, hits, untimed


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("cuts")
    p.add_argument("words")
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--tol", type=float, default=0.05)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    with open(a.cuts, encoding="utf-8") as f:
        chunks = json.load(f)["chunks"]
    with open(a.words, encoding="utf-8") as f:
        words = json.load(f)
    if not words:
        sys.exit("words.json is empty: nothing was checked")
    cuts, hits, untimed = clipped(chunks, words, a.fps, a.tol)
    if len(untimed) == len(words):
        sys.exit("no word has timing: nothing was checked")
    print(f"{len(cuts)} cuts, {sum(e - s for s, e in cuts):.1f}s removed, {len(words)} words, {len(hits)} clipped")
    for w, s, e, lost in hits:
        print(f"  '{w}' {s:.2f}-{e:.2f}s loses {lost}s")
    if untimed:
        print(f"  not checked (no timing): {' '.join(untimed)}")
    print("RESULT:", "RED" if hits else "GREEN")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
