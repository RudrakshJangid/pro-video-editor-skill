#!/usr/bin/env python3
"""Prove that every SFX lands on a picture event — and that no SFX is decoration.

The user's hard rules: **never copy the reference's SFX or music**, use the provided SFX
library, and **SFX + BGM must always be perfectly in sync**. "Perfectly" is a number:
every cue sits within N frames of the picture event it belongs to (default 2 frames at
the project's fps), every required event has a cue, and no cue exists without an event.

  cue_sync.py check --events events.json --cues cues.json --fps 30 [--music bgm.json]
  cue_sync.py selftest

events.json: [{"t": 2.767, "type": "cut"}, {"t": 4.500, "type": "effect-hit", "id": "whip-blur"}, ...]
cues.json:   [{"t": 2.767, "sfx": "whoosh-short.mp3", "event": 0}, ...]   ("event" optional)
bgm.json:    {"file": "assets/music/bed.mp3", "bpm": 92, "first_beat": 0.32, "target_lufs": -14}

Exit codes: 0 = in sync, 1 = out of sync (list printed), 2 = bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_REQUIRED = ["cut", "transition", "text-pop", "effect-hit", "whip", "reveal", "stamp"]
DEFAULT_EXEMPT = ["silence", "music-start", "music-end", "breath"]


def load(path: Path, what: str):
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError:
        print(f"error: no such {what} file: {path}", file=sys.stderr)
        raise SystemExit(2)
    except json.JSONDecodeError as exc:
        print(f"error: {path} is not valid JSON ({exc})", file=sys.stderr)
        raise SystemExit(2)
    if isinstance(data, dict):
        data = data.get(what + "s", data.get("items", []))
    return data


def check(events: list[dict], cues: list[dict], fps: float = 30.0, tol_frames: int = 2,
          required: list[str] | None = None, exempt: list[str] | None = None,
          max_per_event: int = 2, music: dict | None = None,
          sfx_root: Path | None = None) -> dict:
    required = required if required is not None else DEFAULT_REQUIRED
    exempt = exempt if exempt is not None else DEFAULT_EXEMPT
    tol = tol_frames / fps if fps else 0.067

    findings: list[dict] = []
    used_cue_idx: set[int] = set()
    matched: list[dict] = []

    # 1. every required event gets a cue inside the tolerance window
    for i, ev in enumerate(events):
        etype = str(ev.get("type", "")).strip()
        if etype in exempt:
            continue
        t = float(ev.get("t", 0.0))
        window = [j for j, c in enumerate(cues) if abs(float(c.get("t", 0.0)) - t) <= tol]
        if not window:
            if etype in required:
                findings.append({"kind": "missing-cue", "event": i, "t": round(t, 3), "type": etype,
                                 "fix": f"add an SFX within ±{tol_frames} frames of {t:.3f}s ({etype})"})
            continue
        window.sort(key=lambda j: abs(float(cues[j].get("t", 0.0)) - t))
        used_cue_idx.update(window[:max_per_event])
        matched.append({"event": i, "t": round(t, 3), "type": etype,
                        "cues": [cues[j].get("sfx") for j in window[:max_per_event]],
                        "offset_frames": round((float(cues[window[0]].get("t", 0.0)) - t) * fps, 2)})

    # 2. no cue without a picture reason
    for j, c in enumerate(cues):
        if j in used_cue_idx:
            continue
        t = float(c.get("t", 0.0))
        near = [e for e in events if abs(float(e.get("t", 0.0)) - t) <= tol
                and str(e.get("type", "")).strip() not in exempt]
        if not near:
            findings.append({"kind": "orphan-cue", "cue": j, "t": round(t, 3), "sfx": c.get("sfx"),
                             "fix": "attach it to an event (move it to the frame) or delete it — "
                                    "an SFX with no visual reason is noise"})

    # 3. the SFX files exist in the library
    if sfx_root is not None:
        for j, c in enumerate(cues):
            name = str(c.get("sfx") or "")
            if not name:
                findings.append({"kind": "cue-without-file", "cue": j, "fix": "give the cue an sfx file"})
                continue
            if not any((sfx_root / name).exists() for _ in (0,)):
                findings.append({"kind": "file-not-found", "cue": j, "sfx": name,
                                 "fix": f"{name} is not in {sfx_root} — use the provided library, "
                                        f"never the reference's audio"})

    # 4. BGM: tempo + where the events fall against the beat grid (informational, or a gate)
    beat_report = None
    if music and music.get("bpm"):
        bpm = float(music["bpm"])
        first = float(music.get("first_beat", 0.0))
        beat = 60.0 / bpm
        on_beat = 0
        considered = 0
        worst = 0.0
        for ev in events:
            if str(ev.get("type", "")) in exempt:
                continue
            t = float(ev.get("t", 0.0))
            if t < first:
                continue
            phase = ((t - first) % beat)
            dist = min(phase, beat - phase) * fps          # in frames
            considered += 1
            worst = max(worst, dist)
            if dist <= tol_frames:
                on_beat += 1
        beat_report = {
            "bpm": bpm,
            "beat_seconds": round(beat, 3),
            "events_considered": considered,
            "events_on_beat": on_beat,
            "on_beat_pct": round(100 * on_beat / considered, 1) if considered else 0.0,
            "worst_offset_frames": round(worst, 2),
        }

    return {
        "status": "IN SYNC" if not findings else "OUT OF SYNC",
        "fps": fps,
        "tolerance_frames": tol_frames,
        "events": len(events),
        "cues": len(cues),
        "matched": matched,
        "findings": findings,
        "beat_report": beat_report,
    }


def print_report(r: dict) -> None:
    print(f"events {r['events']}  cues {r['cues']}  fps {r['fps']}  tolerance ±{r['tolerance_frames']} frames")
    if r["matched"]:
        print("\n  event      type          cue(s)                         offset")
        for m in r["matched"]:
            print(f"  {m['t']:>8.3f}  {m['type']:<12}  {', '.join(m['cues'] or ['-']):<30} {m['offset_frames']:+.2f}f")
    if r["beat_report"]:
        b = r["beat_report"]
        print(f"\n  BGM {b['bpm']} BPM ({b['beat_seconds']}s/beat): {b['events_on_beat']}/{b['events_considered']} "
              f"events on the beat ({b['on_beat_pct']}%), worst {b['worst_offset_frames']}f")
    if r["findings"]:
        print("\n  problems:")
        for f in r["findings"]:
            where = f.get("t", "")
            print(f"  - {f['kind']:<16} {where}  {f.get('sfx') or f.get('type') or ''}  → {f['fix']}")
    print(f"\n{r['status']}")


def selftest() -> int:
    failures = 0

    def expect(name: str, cond: bool, got=None) -> None:
        nonlocal failures
        print(f"  {'ok  ' if cond else 'FAIL'} {name}" + ("" if cond else f"  (got {got})"))
        failures += 0 if cond else 1

    print("selftest — cue sync (no ffmpeg needed)")
    fps = 30.0
    events = [{"t": 1.0, "type": "cut"}, {"t": 2.5, "type": "effect-hit"}, {"t": 4.0, "type": "text-pop"}]
    good = [{"t": 1.0, "sfx": "whoosh-short.mp3"}, {"t": 2.5, "sfx": "glitch-1.mp3"},
            {"t": 4.0, "sfx": "pop.mp3"}]

    r = check(events, good, fps)
    expect("perfect sync passes", r["status"] == "IN SYNC", r["status"])
    expect("all three matched", len(r["matched"]) == 3, len(r["matched"]))

    # one frame late is still inside a 2-frame tolerance
    r2 = check(events, [{"t": 1.0, "sfx": "a.mp3"}, {"t": 2.5, "sfx": "b.mp3"}, {"t": 4.033, "sfx": "c.mp3"}], fps)
    expect("1 frame late passes", r2["status"] == "IN SYNC", r2["status"])

    # 5 frames late must fail
    r3 = check(events, [{"t": 1.0, "sfx": "a.mp3"}, {"t": 2.5 + 5 / fps, "sfx": "b.mp3"}, {"t": 4.0, "sfx": "c.mp3"}], fps)
    expect("5 frames late fails", r3["status"] == "OUT OF SYNC", r3["status"])
    kinds = {f["kind"] for f in r3["findings"]}
    expect("late cue reported as missing + orphan", {"missing-cue", "orphan-cue"} <= kinds, kinds)

    # a dropped cue must fail
    r4 = check(events, good[:2], fps)
    expect("dropped cue fails", r4["status"] == "OUT OF SYNC", r4["status"])
    expect("missing-cue reported", any(f["kind"] == "missing-cue" for f in r4["findings"]))

    # an SFX with nothing on screen must fail
    r5 = check(events, good + [{"t": 3.2, "sfx": "chime.mp3"}], fps)
    expect("orphan cue fails", r5["status"] == "OUT OF SYNC", r5["status"])

    # stricter tolerance: the 1-frame-late cue now fails
    r6 = check(events, [{"t": 1.0, "sfx": "a.mp3"}, {"t": 2.5, "sfx": "b.mp3"}, {"t": 4.033, "sfx": "c.mp3"}],
               fps, tol_frames=0)
    expect("zero-frame tolerance rejects 1 frame", r6["status"] == "OUT OF SYNC", r6["status"])

    # music tempo report: events on a 120 BPM grid (0.5s) from 0.0
    r7 = check([{"t": 0.5, "type": "cut"}, {"t": 1.0, "type": "cut"}, {"t": 1.75, "type": "cut"}], [], fps,
               required=[], music={"bpm": 120, "first_beat": 0.0})
    expect("beat report computed", r7["beat_report"]["events_on_beat"] == 2, r7["beat_report"])
    expect("beat report percent", r7["beat_report"]["on_beat_pct"] == 66.7, r7["beat_report"]["on_beat_pct"])

    # exempt events need no cue
    r8 = check([{"t": 0.0, "type": "music-start"}, {"t": 1.0, "type": "cut"}],
               [{"t": 1.0, "sfx": "a.mp3"}], fps)
    expect("exempt events need no cue", r8["status"] == "IN SYNC", r8["status"])

    print("selftest:", "PASS" if failures == 0 else f"{failures} FAILED")
    return 0 if failures == 0 else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="cue_sync.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", default="check", choices=["check", "selftest"])
    ap.add_argument("--events", type=Path)
    ap.add_argument("--cues", type=Path)
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--tol-frames", type=int, default=2)
    ap.add_argument("--music", type=Path, help="bgm.json: {file, bpm, first_beat, target_lufs}")
    ap.add_argument("--sfx-root", type=Path, help="folder the cue files must exist in")
    ap.add_argument("--max-per-event", type=int, default=2)
    args = ap.parse_args(argv)

    if args.action == "selftest":
        return selftest()

    if not args.events or not args.cues:
        print("error: --events and --cues are required", file=sys.stderr)
        return 2
    events = load(args.events, "event")
    cues = load(args.cues, "cue")
    music = load(args.music, "bgm") if args.music else None
    if isinstance(music, list):
        music = music[0] if music else None

    r = check(events, cues, args.fps, args.tol_frames, music=music,
              max_per_event=args.max_per_event, sfx_root=args.sfx_root)
    print_report(r)
    return 0 if r["status"] == "IN SYNC" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
