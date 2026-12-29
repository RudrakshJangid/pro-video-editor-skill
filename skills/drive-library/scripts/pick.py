#!/usr/bin/env python3
"""pick.py — choose a background track from the user's indexed Drive libraries.

Reads library.json (same folder) and ranks tracks against a mood/need phrase.
Copyright tiers gate the result: RISK / conditional tracks are excluded unless
--allow-risk is passed, because dropping a commercial song under a monetised or
client edit triggers Content ID claims (revenue diverted, muted, or taken down).

  scripts/pick.py --mood "epic motivational sports"
  scripts/pick.py --mood "lofi calm talking head" --limit 5
  scripts/pick.py --mood "desi flute trap reel" --lib all --ids
  scripts/pick.py --mood "sad cinematic" --allow-risk

Then fetch the chosen file with the google_drive connector (download_file,
fileId = the printed id) or ask the user to attach it in chat.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "library.json")

def tier_of(t):
    """Normalise each library's licence wording into ok | credit | unknown | risk."""
    raw = (t.get("tier") or t.get("license") or t.get("licence") or "").lower()
    if not raw:
        return "unknown"
    if "risk" in raw:
        return "risk"
    if raw.startswith("clean-with-credit") or "credit required" in raw or "with credit" in raw or "expected" in raw:
        return "credit"
    if raw == "clean":
        return "ok"
    if "conditional" in raw or "check" in raw or "verify" in raw or "unknown" in raw or "audition" in raw:
        return "unknown"
    if any(k in raw for k in ("free", "cc-by", "royalty", "mixkit", "neffex", "ncs", "creator-supplied")):
        return "ok"
    return "unknown"


LIBS = {
    "bgm": ("background_music", "Background Music"),
    "sfx": ("music_sfx_folder", "music SFX"),
}


def words(text):
    return {w.strip(".,()[]'\"/|-") for w in text.lower().split() if len(w) > 2}


def score(query, track):
    hay = words(" ".join([track.get("mood", ""), track.get("use", ""), track.get("file", ""),
                          track.get("licence", ""), track.get("licence_note", "")]))
    return len(query & hay)


def main():
    ap = argparse.ArgumentParser(description="rank the user's Drive music by mood/need")
    ap.add_argument("--mood", required=True, help="what the video needs, in plain words")
    ap.add_argument("--lib", default="all", choices=["all", "bgm", "sfx"], help="which library to search")
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--allow-risk", action="store_true",
                    help="include commercial/rip tracks (never for monetised or client work)")
    ap.add_argument("--ids", action="store_true", help="print Drive ids only, one per line")
    a = ap.parse_args()

    data = json.load(open(LIB, encoding="utf-8"))
    q = words(a.mood)
    rows = []
    for libkey, (json_key, label) in LIBS.items():
        if a.lib != "all" and a.lib != libkey:
            continue
        for t in data.get(json_key, {}).get("tracks", []):
            tier = tier_of(t)
            if tier in ("risk", "unknown") and not a.allow_risk:
                continue
            rows.append((score(q, t), label, t, tier))

    if not rows:
        print("no safe match — rerun with --allow-risk (and accept the claim risk) "
              "or with a different --mood", file=sys.stderr)
        return 1

    rows.sort(key=lambda r: (-r[0], r[2]["bytes"]))
    if a.ids:
        for _, _, t, _ in rows[: a.limit]:
            print(t["id"])
        return 0

    print(f"query: {a.mood!r}   lib={a.lib}   allow-risk={a.allow_risk}\n")
    if rows[0][0] == 0:
        print("  note: no mood/keyword overlap in the indexed tags — these are only the"
              " safest, smallest candidates.\n        Audition them, or re-run with richer"
              " --mood words, or --allow-risk.\n", file=sys.stderr)
    for s, lib, t, flag in rows[: a.limit]:
        mb = t["bytes"] / 1048576
        print(f"  {s:>2}  {flag:<5} {lib:<15} {mb:5.1f} MB  {t['file'][:62]}")
        print(f"          mood: {t.get('mood','-')}")
        print(f"          use : {t.get('use','-')}")
        lic = t.get("licence") or t.get("licence_note") or t.get("license") or "-"
        print(f"          lic : {lic}")
        print(f"          id  : {t['id']}\n")
    print("Fetch: google_drive download_file {fileId: id} — one track per edit, "
          "or have the user attach it (free, and it can be committed).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
