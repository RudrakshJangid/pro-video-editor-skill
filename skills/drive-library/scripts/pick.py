#!/usr/bin/env python3
"""
pick.py — choose a track from the local Drive music library.

Two libraries are indexed, both mirrored into skills/drive-library/library.json:
  lib_a (bgm) "Background Music" folder  — 30 tracks, curated, licence-free or CC-By
  lib_b (sfx) "music SFX" folder         — 19 tracks, MIXED: 3 clean, 4 credit-required,
                                        12 unverified / rips of commercial songs
By default only freely usable tiers (ok, credit) are ranked, so the tool cannot hand you
a copyrighted song for a client deliverable by accident.

Every track carries MEASURED audio facts (analyze.py wrote them): duration, tempo,
loudness, peak, whether the source is already clipping, and the local path — the safe
tracks are transcoded into skills/drive-library/music/ so no download is ever needed.

  python3 skills/drive-library/scripts/pick.py --mood "uplifting tech explainer"
  python3 skills/drive-library/scripts/pick.py --mood "gym motivation" --video-sec 95
  python3 skills/drive-library/scripts/pick.py --mood "chase" --bpm 128 --json
  python3 skills/drive-library/scripts/pick.py --mood "sad cinematic" --lib sfx --allow-risk
  python3 skills/drive-library/scripts/pick.py --list

Ranking is deliberate and explainable, not a black box:
  * mood keywords vs (name, mood, use, licence)  — token overlap
  * duration fit   — long enough, not 4x longer than the cut (no dead air to trim)
  * tempo fit      — --bpm or a pace word in the mood (fast / slow / driving)
  * loudness headroom — tracks already peaking above 0 dBFS lose points: the bed has
    less room under dialogue without distortion
  * licence tier    — "risk" and "unknown" excluded unless --allow-risk
  * tie-break       — smaller file
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))  # repo root; paths in library.json are relative to it
LIB = json.load(open(os.path.join(HERE, "..", "library.json")))

# json key -> (folder, label)
LIBS = {"bgm": ("background_music", "lib_a  Background Music"),
        "sfx": ("music_sfx_folder", "lib_b  music SFX")}
SAFE_TIERS = ("ok", "credit")

# pace words people use instead of a BPM number
PACE = {"slow": 85, "calm": 88, "ambient": 80, "bed": 95, "sad": 82, "lofi": 90,
        "mid": 110, "driving": 128, "energetic": 130, "fast": 150, "hype": 150,
        "gym": 145, "action": 140, "chase": 150, "trap": 140, "dance": 126,
        "epic": 115, "motivation": 120, "corporate": 115, "explainer": 110}
STOP = set("a an the and or of for to with beat track bed loop background music song "
           "voice over talking head cut reel short video clips royalty free type".split())


def norm(raw):
    raw = (raw or "").strip().lower()
    if not raw:
        return "unknown"
    if raw in ("ok", "credit", "risk", "unknown"):   # already normalised in library.json
        return raw
    if raw.startswith("risk"):
        return "risk"
    if raw.startswith("clean-with-credit") or "credit required" in raw or "credit expected" in raw:
        return "credit"
    if raw.startswith("clean"):
        return "ok"
    if raw.startswith("conditional") or raw.startswith("unknown"):
        return "unknown"
    if any(k in raw for k in ("free", "cc-by", "royalty", "mixkit", "neffex", "ncs",
                              "creator-supplied", "brian bolger", "algrow", "humbot")):
        return "ok"
    return "unknown"


def tokens(s):
    return set(re.findall(r"[a-z0-9']+", (s or "").lower())) - STOP


def dur_fit(dur, need):
    """1.0 when the loop covers the cut with a little to spare; penalises both too
    short (audible loop seam) and absurdly long (dead air to trim)."""
    if not need or not dur:
        return 0
    r = dur / float(need)
    if r < 1.0:
        return 1.0
    if r <= 2.0:
        return 2.0
    return 0.5


def score(t, q, need, bpm):
    hay = tokens(t.get("name", "")) | tokens(t.get("mood", "")) | tokens(t.get("use", "")) \
        | tokens(t.get("licence", "")) | tokens(t.get("note", "")) | tokens(t.get("licence_note", ""))
    s = 3.0 * len(q & hay) + 1.0 * len(q & tokens(" ".join(str(v) for v in t.values())))
    s += dur_fit(t.get("measured_duration_s") or (t.get("bytes", 0) / 16000.0), need)
    tb = bpm
    if tb is None:  # infer tempo target from pace words in the query
        for w in q:
            if w in PACE:
                tb = PACE[w]
                break
    est = t.get("measured_bpm")
    if tb and est:
        dev = abs(est - tb) / float(tb)
        s += 2.0 if dev < 0.10 else (1.0 if dev < 0.25 else 0.0)
    if t.get("measured_peak_dbfs") is not None:
        s += 1.0 if t["measured_peak_dbfs"] <= -1.0 else 0.0   # headroom for the duck
    if t.get("intro_db_below_peak") is not None and t["intro_db_below_peak"] >= 6:
        s += 0.5                                               # quiet intro = easy dialogue start
    return s


def resolve(p):
    """library.json stores repo-relative paths; work from any cwd."""
    if not p:
        return None
    for cand in (p, os.path.join(ROOT, p), os.path.join(HERE, "..", p)):
        if os.path.exists(cand):
            return os.path.relpath(os.path.abspath(cand), ROOT) if os.path.commonpath(
                [os.path.abspath(cand), ROOT]) == ROOT else cand
    return None


def path_of(t):
    """Best file to use right now: git-tracked preview > full local > Drive id."""
    for key, how in (("local_preview", "preview"), ("local_path", "full")):
        r = resolve(t.get(key))
        if r:
            return r, how
    return None, "drive:" + t["id"]


def main():
    ap = argparse.ArgumentParser(description="rank local Drive music for a video")
    ap.add_argument("--mood", help="plain-language brief: mood, genre, use case")
    ap.add_argument("--lib", default="all", choices=list(LIBS) + ["all"])
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--video-sec", type=float, default=None,
                    help="duration of the cut, so longer-than-needed beds lose points")
    ap.add_argument("--bpm", type=float, default=None, help="target tempo")
    ap.add_argument("--allow-risk", action="store_true",
                    help="also rank unverified/ripped tracks (with a licence warning)")
    ap.add_argument("--ids", action="store_true", help="print one Drive file id per line")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--list", action="store_true", help="list the whole index, no ranking")
    a = ap.parse_args()

    keys = list(LIBS) if a.lib == "all" else [a.lib]
    rows, skipped = [], []
    for k in keys:
        for t in LIB.get(LIBS[k][0], {}).get("tracks", []):
            t = dict(t)
            t.setdefault("name", re.sub(r"\.mp3$", "", t["file"], flags=re.I))
            t["_lib"] = LIBS[k][1]
            t["_tier"] = norm(t.get("tier") or t.get("license") or t.get("licence"))
            p, how = path_of(t)
            t["_path"], t["_how"] = p, how
            if t["_tier"] not in SAFE_TIERS and not a.allow_risk:
                skipped.append(t)
                continue
            rows.append(t)

    if a.list:
        for t in sorted(rows, key=lambda x: (x["_lib"], x["name"])):
            print(f"[{t['_tier']:>7}] {t.get('measured_duration_s', 0):6.0f}s "
                  f"{str(t.get('measured_bpm')):>6} bpm {t['_how']:<12} {t['name'][:56]}")
        print(f"\nusable tiers: ok = licence-clean, credit = free + attribution required. "
              f"Not shown: {len(skipped)} tracks in tier risk/unknown (--allow-risk to see them).")
        return 0

    if not a.mood:
        ap.error("--mood is required (or use --list)")
    q = tokens(a.mood)
    for t in rows:
        t["_score"] = score(t, q, a.video_sec, a.bpm)
    rows.sort(key=lambda x: (-x["_score"], x["bytes"]))

    out = []
    for t in rows[:a.limit]:
        out.append({"name": t["name"], "lib": t["_lib"], "tier": t["_tier"], "score": t["_score"],
                    "dur_s": t.get("measured_duration_s"), "bpm": t.get("measured_bpm"),
                    "lufs": t.get("measured_lufs"), "peak_dbfs": t.get("measured_peak_dbfs"),
                    "path": t["_path"], "source": t["_how"], "id": t["id"],
                    "url": t.get("url") or "https://drive.google.com/file/d/" + t["id"] + "/view",
                    "licence_note": t.get("licence") or t.get("license") or t.get("licence_note") or t.get("note") or ""})
    if a.json:
        print(json.dumps(out, indent=2))
        return 0
    if a.ids:
        for o in out:
            print(o["id"])
        return 0

    print(f"mood: {a.mood}" + (f"  |  cut {a.video_sec:.0f}s" if a.video_sec else "")
          + (f"  |  {a.bpm:.0f} bpm" if a.bpm else ""))
    print(f"{len(rows)} usable tracks ranked"
          + (f"  ({len(skipped)} skipped: unverified licence, --allow-risk to include)" if skipped else ""))
    print("-" * 104)
    for i, o in enumerate(out, 1):
        mark = {"ok": " ", "credit": "C", "unknown": "?", "risk": "RISK"}[o["tier"]]
        clip = "  PEAK-CLIP +%.1f dB" % o["peak_dbfs"] if (o["peak_dbfs"] or -99) > 0 else ""
        print(f" {i}. [{mark}] {o['name'][:44]:<44} {o['dur_s'] or 0:5.0f}s "
              f"{str(o['bpm']):>6} bpm {o['lufs']:6.1f} LU{clip}")
        print(f"      {o['lib']}  score {o['score']:.1f}  ->  {o['path'] or o['source']}")
        if o["tier"] == "credit":
            print(f"      credit: {o['licence_note']}")
        if o["tier"] == "risk":
            print(f"      RISK — {o['licence_note']}")
    if out and out[0]["score"] == 0:
        print("\nno keyword match — top item is only the best duration/tempo fit.")
        print("run --list to see the actual vocabulary, or pass --video-sec / --bpm.")
    print("C = attribution required in the video or description.")
    if out and out[0]["path"]:
        print("\nlay it in with:\n  ffmpeg -i video.mp4 -i " + out[0]["path"] +
              " -filter_complex \"[1:a]aloop=loop=-1:size=2e9[m];[0:a][m]amix=inputs=2:"
              "duration=first:normalize=0[mix];[mix]loudnorm=I=-14:TP=-1.5:LRA=11[a]\" "
              "-map 0:v -map \"[a]\" -c:v copy -c:a aac out.mp4")
    return 0


if __name__ == "__main__":
    sys.exit(main())
