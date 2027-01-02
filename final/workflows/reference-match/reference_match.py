#!/usr/bin/env python3
"""Reference-match gate (HR-1). Compares an output scan with a reference scan.

Usage:
    reference_match.py scan VIDEO --out scan.json        # wraps scripts/probe.py
    reference_match.py check REF.scan.json OUT.scan.json
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROBE = os.path.join(HERE, "..", "..", "scripts", "probe.py")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def check(ref, out):
    rows, ok = [], True

    def cmp(name, r, o, passed, detail):
        nonlocal ok
        ok = ok and passed
        rows.append((name, str(r), str(o), "PASS" if passed else "FAIL", detail))

    rd, od = ref["duration"], out["duration"]
    dd = abs(od - rd) / rd * 100 if rd else 100
    cmp("duration", f"{rd:.2f}s", f"{od:.2f}s", dd <= 3, f"{dd:.1f}% (limit 3%)")

    rc, oc = ref["shot_count"], out["shot_count"]
    cmp("shot count", rc, oc, abs(oc - rc) <= 1, f"diff {oc - rc} (limit ±1)")

    rm, om = ref["mean_shot_len"], out["mean_shot_len"]
    dm = abs(om - rm) / rm * 100 if rm else 100
    cmp("mean shot length", f"{rm:.2f}s", f"{om:.2f}s", dm <= 10, f"{dm:.1f}% (limit 10%)")

    cmp("fps", ref["fps"], out["fps"], ref["fps"] == out["fps"], "must match")

    # Pacing shape: compare share of cuts in the first vs second half of each video.
    def front_share(scan):
        cuts, d = scan.get("shot_cuts", []), scan["duration"] or 1
        return sum(1 for c in cuts if c < d / 2) / max(len(cuts), 1)

    shape_ok = abs(front_share(ref) - front_share(out)) <= 0.2
    cmp("pacing shape", f"{front_share(ref):.2f}", f"{front_share(out):.2f}",
        shape_ok, "front-half cut share, limit ±0.20")

    w = max(len(r[0]) for r in rows)
    for name, r, o, st, d in rows:
        print(f"{st:4}  {name:<{w}}  ref={r}  out={o}  {d}")
    print("MATCH" if ok else "MISMATCH — adjust edit (HR-1)")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("video")
    s.add_argument("--out", required=True)
    c = sub.add_parser("check")
    c.add_argument("ref")
    c.add_argument("out")
    a = ap.parse_args()
    if a.cmd == "scan":
        return subprocess.call([sys.executable, PROBE, a.video, "--out", a.out])
    return check(load(a.ref), load(a.out))


if __name__ == "__main__":
    sys.exit(main())
