#!/usr/bin/env python3
"""Reading-time gate: every line a viewer must READ stays settled long enough.

Floor (rule from latent-spaces/brag, MIT): 1-3 words -> 0.8s settled; longer -> 0.3s/word, min 1.2s.
Settled = visible time minus entry/exit animation (ASS \\fad, or enter/exit in JSON).

Inputs:
  *.ass  -> lines with \\k/\\kf tags or in a --caption-style, are voice/song-synced: timing only WARNS (flashes < --flash);
            every other line is an overlay (FAIL if under the floor).
  *.json -> [{"text": "...", "start": s, "end": s, "enter": s?, "exit": s?, "kind": "overlay"|"caption"?}]
Exit 1 when anything fails. Duplicate layers (same start/end/text, e.g. Glow+Front) count once.

Also checked:
  cps  -> overlay over --max-cps (default 17) characters/second of settled time FAILS.
  cpl  -> any \\N line over 42 characters WARNS (renderer wrap is not visible to the gate).
  zone -> vertical canvases (ASS PlayResY > PlayResX): text in the platform UI band FAILS, captions too,
          on a 1080x1920 base: bottom 480 px, top 240 px, sides 90 px (scaled to PlayRes).
          These bands are a conservative guess, not a published spec: tune with --zone-bottom.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TAG = re.compile(r"\{[^}]*\}")
FAD = re.compile(r"\\fad\(\s*(\d+)\s*,\s*(\d+)\s*\)")
KARAOKE = re.compile(r"\\k[fo]?\d", re.I)
POS = re.compile(r"\\pos\(\s*([\d.-]+)\s*,\s*([\d.-]+)\s*\)")
MOVE = re.compile(r"\\move\(\s*([\d.-]+)\s*,\s*([\d.-]+)\s*,\s*([\d.-]+)\s*,\s*([\d.-]+)")
AN = re.compile(r"\\an(\d)")
DRAWING = re.compile(r"\\p[1-9]")
EPS = 1e-6  # an exact 0.80 s hold must not fail on float noise
MAX_CPL = 42
ZONE = {"bottom": 480, "top": 240, "side": 90}  # px on a 1080x1920 base


def required(words: int) -> float:
    return 0.8 if words <= 3 else max(1.2, 0.3 * words)


def _ts(t: str) -> float:
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def parse_ass(text: str, caption_styles: frozenset = frozenset()) -> list[dict]:
    fmt, sfmt, styles, items = None, None, {}, []
    canvas = [0, 0]
    for line in text.splitlines():
        if line.startswith("PlayResX:"):
            canvas[0] = int(line.split(":")[1])
        elif line.startswith("PlayResY:"):
            canvas[1] = int(line.split(":")[1])
        elif line.startswith("Format:") and "Text" in line and "Start" in line:
            fmt = [f.strip() for f in line[7:].split(",")]
        elif line.startswith("Format:") and "Name" in line:
            sfmt = [f.strip() for f in line[7:].split(",")]
        elif line.startswith("Style:") and sfmt:
            st = dict(zip(sfmt, (v.strip() for v in line[6:].split(","))))
            styles[st.get("Name", "")] = st
        elif line.startswith("Dialogue:") and fmt:
            parts = line[9:].split(",", len(fmt) - 1)
            row = dict(zip(fmt, (p.strip() for p in parts)))
            raw = row.get("Text", "")
            if DRAWING.search(raw):
                continue  # vector shape, not text
            fad, an = FAD.search(raw), AN.search(raw)
            pos, move = POS.search(raw), MOVE.search(raw)
            points = [float(n) for m in (pos or move,) if m for n in m.groups()]
            st = styles.get(row.get("Style", ""), {})
            margin = lambda k: int(row.get(k, 0) or 0) or int(st.get(k, 0) or 0)
            items.append({
                "text": TAG.sub("", raw).replace("\\N", " ").strip(),
                "lines": [TAG.sub("", x).strip() for x in raw.split("\\N")],
                "start": _ts(row["Start"]), "end": _ts(row["End"]),
                "enter": int(fad.group(1)) / 1000 if fad else 0.0,
                "exit": int(fad.group(2)) / 1000 if fad else 0.0,
                "style": row.get("Style", ""),
                "kind": "caption" if KARAOKE.search(raw) or row.get("Style", "") in caption_styles else "overlay",
                "canvas": tuple(canvas),
                "align": int(an.group(1)) if an else int(st.get("Alignment", 2) or 2),
                "pos": list(zip(points[::2], points[1::2])),
                "ml": margin("MarginL"), "mr": margin("MarginR"), "mv": margin("MarginV"),
            })
    return items


def zone_issue(it: dict) -> str | None:
    w, h = it.get("canvas", (0, 0))
    if not w or h <= w:
        return None
    sx, sy = w / 1080, h / 1920
    bottom, top, side = ZONE["bottom"] * sy, ZONE["top"] * sy, ZONE["side"] * sx
    a = it["align"]
    if it.get("pos"):
        for x, y in it["pos"]:
            if not top <= y <= h - bottom:
                return f"y={y:.0f} in UI band"
            if not side <= x <= w - side:
                return f"x={x:.0f} in side band"
        return None
    if a in (1, 2, 3) and it["mv"] < bottom:
        return f"bottom margin {it['mv']} < {bottom:.0f}"
    if a in (7, 8, 9) and it["mv"] < top:
        return f"top margin {it['mv']} < {top:.0f}"
    if min(it["ml"], it["mr"]) < side:
        return f"side margin {min(it['ml'], it['mr'])} < {side:.0f}"
    return None


def check(items: list[dict], flash: float = 0.25, max_cps: float = 17.0) -> tuple[list[dict], list[dict]]:
    seen, fails, warns = set(), [], []
    for it in items:
        text = it["text"].strip()
        key = (round(it["start"], 2), round(it["end"], 2), text)
        if not text or key in seen:
            continue
        seen.add(key)
        settled = it["end"] - it["start"] - it.get("enter", 0) - it.get("exit", 0)
        words = len(text.split())
        rec = {**it, "words": words, "settled": round(settled, 2), "need": round(required(words), 2)}
        caption = it.get("kind", "overlay") == "caption"
        fail, warn = [], []
        if caption:
            if it["end"] - it["start"] < flash - EPS:
                warn.append(f"caption flash {it['end'] - it['start']:.2f}s")
        else:
            if settled < rec["need"] - EPS:
                fail.append(f"settled {settled:.2f}s < {rec['need']:.2f}s ({words}w)")
            cps = len(text) / settled if settled > 0 else float("inf")
            if cps > max_cps + EPS:
                fail.append(f"{cps:.1f} cps > {max_cps:g}")
        long = max((len(x) for x in it.get("lines", [text])), default=0)
        if long > MAX_CPL:
            warn.append(f"{long} chars/line > {MAX_CPL}")
        z = zone_issue(it) if "canvas" in it else None
        if z:
            fail.append(f"safe zone: {z}")
        if fail:
            fails.append({**rec, "why": "; ".join(fail)})
        if warn:
            warns.append({**rec, "why": "; ".join(warn)})
    return fails, warns


def load(path: Path, caption_styles: frozenset) -> list[dict]:
    raw = path.read_text(encoding="utf-8-sig")
    return parse_ass(raw, caption_styles) if path.suffix.lower() == ".ass" else json.loads(raw)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--flash", type=float, default=0.25, help="caption lines shorter than this are flagged")
    p.add_argument("--caption-style", action="append", default=[],
                   help="ASS style synced to voice/singing (timing only warns); repeatable")
    p.add_argument("--zone-bottom", type=int, default=ZONE["bottom"],
                   help="bottom UI band in px on a 1080x1920 base (templates disagree: 480-672)")
    p.add_argument("--max-cps", type=float, default=17.0, help="characters per second ceiling for overlays")
    a = p.parse_args()
    ZONE["bottom"] = a.zone_bottom
    sys.stdout.reconfigure(encoding="utf-8")
    total_fail = 0
    for f in a.files:
        items = load(f, frozenset(a.caption_style))
        if not any(i["text"].strip() for i in items):
            sys.exit(f"{f.name}: no text found, nothing was checked")
        fails, warns = check(items, a.flash, a.max_cps)
        total_fail += len(fails)
        n_over = sum(1 for i in items if i.get("kind", "overlay") == "overlay")
        print(f"{f.name}: {len(items)} lines ({n_over} overlay) -> {len(fails)} FAIL, {len(warns)} warn")
        for r in fails:
            print(f"  FAIL {r['start']:7.2f}s {r['why']}: {r['text'][:70]}")
        for r in warns:
            print(f"  warn {r['start']:7.2f}s {r['why']}: {r['text'][:70]}")
    print("RESULT:", "RED" if total_fail else "GREEN")
    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
