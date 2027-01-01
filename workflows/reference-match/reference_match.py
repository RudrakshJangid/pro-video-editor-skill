#!/usr/bin/env python3
"""Measure a reference video and check your edit against it.

The point of this tool is *evidence*, not eyeballing: a reference video is a set of
numbers (cut times, shot lengths, rhythm, loudness, frame geometry) and so is your
output. Compare the numbers, then spend your eyes on the things numbers cannot see
(type, taste, metaphor) — see README.md for the full workflow.

Commands
--------
  scan    <video> [-o out.json] [--threshold 0.30]   measure one video (needs ffmpeg/ffprobe)
  check   <ref.json> <out.json|video> [--spec spec.json]
                                                    compare, print a table, exit 1 on FAIL
  lint-edl <edl.json> [--ref ref.json]               validate an EDL before rendering (no ffmpeg)
  check-effects <plan.json>                          all 10 mandatory effects placed legally (no ffmpeg)
  compare <ref.json> <out.json>                      same as check but always exit 0
  selftest                                           run the built-in fixtures (no ffmpeg)

`scan` needs ffmpeg + ffprobe on PATH (run ../../scripts/bootstrap.sh in a fresh
sandbox). `compare`/`check` on two existing JSON files need nothing but python3, so the
matching logic can be verified and reviewed anywhere.

Exit codes: 0 = PASS, 1 = FAIL (mismatch), 2 = usage/environment error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

DEFAULT_TOLERANCES = {
    # A "same to same" edit keeps the time; these are the tolerances for calling it a match.
    "duration_pct": 3.0,      # total runtime within 3% of the reference
    "cut_count_delta": 1,     # at most 1 more/less cut than the reference
    "mean_shot_pct": 10.0,    # mean shot length within 10%
    "rhythm_score_min": 0.80,  # 1 - (mean |pacing difference|) per timeline decile
    "loudness_lu": 1.5,       # integrated loudness within 1.5 LU
    "fps_delta": 0.01,        # fps must match (NTSC fractions compare as floats)
}

# --------------------------------------------------------------------------- utils


def die(msg: str, code: int = 2) -> "NoReturn":  # type: ignore[valid-type]
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(code)


def need_ffmpeg() -> tuple[str, str]:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        die(
            "ffmpeg/ffprobe not found on PATH.\n"
            "  In this repo's sandbox run:  ./scripts/bootstrap.sh\n"
            "  Then verify:                 ./scripts/bootstrap.sh --check\n"
            "  (Tip: you can still run `reference_match.py compare a.json b.json` — "
            "the matching logic needs no ffmpeg.)",
            code=2,
        )
    return ffmpeg, ffprobe


def run(cmd: list[str]) -> str:
    """Run a command, return stdout; raise with stderr tail on failure."""
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").strip().splitlines()[-6:])
        die(f"command failed ({proc.returncode}): {' '.join(cmd)}\n{tail}")
    return proc.stdout


def run_diag(cmd: list[str]) -> str:
    """Run a command and return stdout+stderr merged.

    ffmpeg writes filter diagnostics to **stderr**: `metadata=print` for the scene score and
    `loudnorm=print_format=json` for loudness. Parsing stdout alone silently returns nothing,
    which is how this tool first reported "1 shot" for a six-cut video and "n/a" for loudness.
    """
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").strip().splitlines()[-6:])
        die(f"command failed ({proc.returncode}): {' '.join(cmd)}\n{tail}")
    return (proc.stdout or "") + "\n" + (proc.stderr or "")


def parse_rate(rate: str) -> float:
    """'30000/1001' -> 29.97, '30' -> 30.0."""
    if not rate:
        return 0.0
    if "/" in rate:
        num, _, den = rate.partition("/")
        try:
            den_f = float(den)
            return float(num) / den_f if den_f else 0.0
        except ValueError:
            return 0.0
    try:
        return float(rate)
    except ValueError:
        return 0.0


def aspect_label(width: int, height: int) -> str:
    if not width or not height:
        return "unknown"
    ratio = width / height
    for label, target in (("9:16", 9 / 16), ("16:9", 16 / 9), ("1:1", 1.0), ("4:5", 0.8), ("4:3", 4 / 3)):
        if abs(ratio - target) < 0.02:
            return label
    if ratio < 0.62:
        return "9:16-ish"
    if ratio > 1.5:
        return "16:9-ish"
    return f"{ratio:.2f}:1"


# ---------------------------------------------------------------------- probing/scans


def probe(video: Path, ffprobe: str) -> dict:
    raw = run(
        [
            ffprobe,
            "-v", "error",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            str(video),
        ]
    )
    data = json.loads(raw)
    vstream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    astream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if vstream is None:
        die(f"{video} has no video stream")
    fps = parse_rate(vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "0")
    duration = float(data.get("format", {}).get("duration") or vstream.get("duration") or 0.0)
    width, height = int(vstream.get("width") or 0), int(vstream.get("height") or 0)
    frames = None
    if fps:
        frames = int(round(duration * fps))
    return {
        "path": str(video),
        "duration_s": round(duration, 3),
        "fps": round(fps, 3),
        "width": width,
        "height": height,
        "aspect": aspect_label(width, height),
        "frames": frames,
        "has_audio": astream is not None,
        "audio_sample_rate": int(astream.get("sample_rate") or 0) if astream else 0,
        "video_codec": vstream.get("codec_name"),
        "pix_fmt": vstream.get("pix_fmt"),
    }


CUT_LINE = re.compile(r"pts_time:(?P<t>[0-9.]+)")
SCORE_LINE = re.compile(r"lavfi\.scene_score=(?P<s>[0-9.]+)")

# Thresholds tried by auto-calibration, best first. 0.30 is right for footage with strong
# contrast between shots; flat content (a talking head on one wall) barely scores 0.1, and a
# fixed 0.30 then reports the whole clip as ONE shot — which silently breaks the match gate.
AUTO_THRESHOLDS = (0.30, 0.20, 0.12, 0.08, 0.05)
# A reference video is an *edited* video, so its shots are short. 0.35-4.0 s per shot is the
# window where a detection pass is describing real edits rather than missing them; outside it
# the result is reported as ambiguous instead of being trusted.
MAX_PLAUSIBLE_SHOT_S = 4.0
MIN_PLAUSIBLE_SHOT_S = 0.35
FLAT_FOOTAGE_MAX_SCORE = 0.15   # below this, nothing on the curve looks like an edit
SINGLE_TAKE_MAX_SCORE = 0.15
DEBOUNCE_S = 0.12          # two cuts closer than this are one cut (a flash, not an edit)


def frame_scores(video: Path, ffmpeg: str) -> list[tuple[float, float]]:
    """Scene score for every frame, in one ffmpeg pass: [(t, score), ...].

    Selecting every frame (`gte(scene,0)`) and reading the printed metadata means thresholds
    cost nothing afterwards — no second decode, and the caller can see the whole curve.
    """
    out = run_diag(
        [
            ffmpeg, "-hide_banner", "-nostats",
            "-i", str(video),
            "-filter:v", "select='gte(scene,0)',metadata=print",
            "-an", "-f", "null", "-",
        ]
    )
    scores: list[tuple[float, float]] = []
    pending: float | None = None
    for line in (out or "").splitlines():
        line = line.strip()
        m = CUT_LINE.search(line)
        if m:
            pending = float(m.group("t"))
            continue
        m = SCORE_LINE.search(line)
        if m and pending is not None:
            scores.append((pending, float(m.group("s"))))
            pending = None
    return scores


def cuts_at(scores: list[tuple[float, float]], threshold: float) -> list[float]:
    """Cut times for a threshold, debounced so one edit does not count three times."""
    hits = [t for t, s in scores if s >= threshold]
    cuts: list[float] = []
    for t in hits:
        if not cuts or t - cuts[-1] >= DEBOUNCE_S:
            cuts.append(round(t, 3))
    return cuts


def plausible(cuts: list[float], duration: float) -> bool:
    if duration <= 0:
        return False
    shots = len(cuts) + 1
    mean = duration / shots
    return MIN_PLAUSIBLE_SHOT_S <= mean <= MAX_PLAUSIBLE_SHOT_S and len(cuts) < 500


def otsu_threshold(scores: list[tuple[float, float]]) -> float | None:
    """Split the score curve into "motion" and "cut" with Otsu's method.

    A fixed threshold cannot work across footage: 0.30 describes a punchy ad and calls a
    talking head a single take. Otsu finds the split the data itself supports — between-class
    variance maximised — so the same reference and its output are measured the same way.
    """
    values = sorted(s for _, s in scores if s > 0)
    if len(values) < 10 or values[-1] == values[0]:
        return None
    total = len(values)
    sum_all = sum(values)
    sum_back = 0.0
    weight_back = 0
    best = (-1.0, None)
    for i in range(total - 1):
        sum_back += values[i]
        weight_back += 1
        if values[i] == values[i + 1]:
            continue
        weight_fore = total - weight_back
        mean_back = sum_back / weight_back
        mean_fore = (sum_all - sum_back) / weight_fore
        between = weight_back * weight_fore * (mean_back - mean_fore) ** 2
        if between > best[0]:
            # split midway in the gap, so a score exactly on the boundary is not ambiguous
            best = (between, (values[i] + values[i + 1]) / 2)
    if best[1] is None:
        return None
    return round(max(best[1], AUTO_THRESHOLDS[-1] / 4), 4)


def auto_threshold(scores: list[tuple[float, float]], duration: float) -> tuple[float, list[float], bool]:
    """Pick the highest threshold whose cuts still describe real edits.

    Returns (threshold, cuts, calibrated):
      * the first threshold whose mean shot length lands in the plausible window wins
        (highest threshold = fewest false cuts from camera motion);
      * nothing plausible, and a flat curve → single take: report 0 cuts rather than invent them;
      * nothing plausible but the curve has spikes → ambiguous: closest to the window, and
        `calibrated=False` so the report tells the analyst to check the frame sheets.
    """
    peak = max((s for _, s in scores), default=0.0)
    if peak < SINGLE_TAKE_MAX_SCORE:
        return AUTO_THRESHOLDS[0], [], False

    # 1. the data decides: Otsu split between ordinary motion and real edits
    th = otsu_threshold(scores)
    if th is not None:
        cuts = cuts_at(scores, th)
        if plausible(cuts, duration):
            return th, cuts, True

    best: tuple[float, list[float], float] | None = None   # th, cuts, distance to window
    for th in AUTO_THRESHOLDS:
        cuts = cuts_at(scores, th)
        shots = len(cuts) + 1
        mean = duration / shots if shots else duration
        if MIN_PLAUSIBLE_SHOT_S <= mean <= MAX_PLAUSIBLE_SHOT_S and len(cuts) < 500:
            return th, cuts, th != AUTO_THRESHOLDS[0]
        distance = abs(mean - MAX_PLAUSIBLE_SHOT_S)
        if best is None or distance < best[2]:
            best = (th, cuts, distance)
    if best is None:
        return AUTO_THRESHOLDS[0], [], False
    return best[0], best[1], False


def measure_loudness(video: Path, ffmpeg: str) -> dict:
    out = run_diag(
        [
            ffmpeg,
            "-hide_banner", "-nostats",
            "-i", str(video),
            "-af", "loudnorm=print_format=json",
            "-f", "null", "-",
        ]
    )
    blob = out[out.rfind("{") :] if "{" in out else "{}"
    try:
        data = json.loads(blob[: blob.rfind("}") + 1])
    except (json.JSONDecodeError, ValueError):
        return {}
    def num(key: str) -> float | None:
        try:
            return round(float(data[key]), 2)
        except (KeyError, TypeError, ValueError):
            return None
    return {
        "integrated_lufs": num("input_i"),
        "true_peak_db": num("input_tp"),
        "lra": num("input_lra"),
        "threshold": num("input_thresh"),
    }


def rhythm_profile(cuts: list[float], duration: float, buckets: int = 10) -> list[float]:
    """Cuts per decile of the runtime — the shape of the pacing, scale-free."""
    if duration <= 0:
        return [0.0] * buckets
    profile = [0.0] * buckets
    for t in cuts:
        idx = min(buckets - 1, max(0, int(t / duration * buckets)))
        profile[idx] += 1.0
    return profile


def shot_lengths(cuts: list[float], duration: float) -> list[float]:
    bounds = [0.0] + [c for c in cuts if 0.0 < c < duration] + [duration]
    return [round(b - a, 3) for a, b in zip(bounds, bounds[1:]) if b - a > 0]


def scan(video: Path, threshold: float | None = None, cuts_file: Path | None = None,
         threshold_from: Path | None = None) -> dict:
    ffmpeg, ffprobe = need_ffmpeg()
    if not video.exists():
        die(f"no such file: {video}")
    info = probe(video, ffprobe)
    duration = info["duration_s"]

    scores: list[tuple[float, float]] = []
    calibrated = False
    used_threshold = threshold
    if cuts_file:
        cuts = sorted({round(float(x), 3) for x in json.loads(cuts_file.read_text()) if float(x) > 0})
        cut_source = f"cuts-file:{cuts_file}"
    else:
        scores = frame_scores(video, ffmpeg)
        if threshold_from is not None:
            ref_scan = load_scan(threshold_from)
            threshold = ref_scan.get("threshold_used")
            if threshold is None:
                die(f"{threshold_from} has no threshold_used — re-scan the reference with this version")
        if threshold is None:
            used_threshold, cuts, calibrated = auto_threshold(scores, duration)
            cut_source = f"ffmpeg-scene>={used_threshold} (auto)"
        else:
            used_threshold = threshold
            cuts = cuts_at(scores, threshold)
            cut_source = f"ffmpeg-scene>={threshold}" + (
                " (matches reference scan)" if threshold_from is not None else "")
        if not cuts and duration > 2:
            cut_source += " — no cut found: single take, or lower --threshold / use a cuts-file"

    shots = shot_lengths(cuts, duration)
    info.update(
        {
            "cuts": cuts,
            "cut_count": len(cuts) + (1 if duration > 0 else 0),  # shots, not boundaries
            "cut_source": cut_source,
            "threshold_used": used_threshold,
            "threshold_auto_calibrated": calibrated,
            "scene_score_curve": [round(s, 4) for _, s in scores] if scores else [],
            "shot_lengths": shots,
            "mean_shot_s": round(statistics.fmean(shots), 3) if shots else 0.0,
            "median_shot_s": round(statistics.median(shots), 3) if shots else 0.0,
            "rhythm_profile": rhythm_profile(cuts, duration),
            "loudness": measure_loudness(video, ffmpeg) if info["has_audio"] else {},
        }
    )
    return info


# ------------------------------------------------------------------------- comparing


def load_scan(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        die(f"no such file: {path}")
    except json.JSONDecodeError as exc:
        die(f"{path} is not scan JSON ({exc}). Produce it with: reference_match.py scan <video> -o {path.name}")


def rhythm_score(ref: dict, out: dict) -> float:
    """1 - mean absolute difference between the two pacing profiles (normalised)."""
    a = ref.get("rhythm_profile") or []
    b = out.get("rhythm_profile") or []
    if not a or not b or len(a) != len(b):
        return 0.0
    total = sum(abs(x - y) for x, y in zip(a, b))
    scale = max(sum(a), sum(b), 1.0)
    return max(0.0, 1.0 - total / scale)


def pct_delta(ref_val: float, out_val: float) -> float:
    if not ref_val:
        return 0.0 if not out_val else 100.0
    return (out_val - ref_val) / ref_val * 100.0


def compare(ref: dict, out: dict, tolerances: dict | None = None) -> dict:
    tol = dict(DEFAULT_TOLERANCES)
    if tolerances:
        tol.update({k: v for k, v in tolerances.items() if v is not None})

    rows: list[dict] = []

    def row(name: str, ref_v, out_v, ok: bool, detail: str = "") -> None:
        rows.append({"check": name, "reference": ref_v, "output": out_v, "pass": bool(ok), "detail": detail})

    # 1. runtime
    d_pct = pct_delta(ref["duration_s"], out["duration_s"])
    row("duration", f"{ref['duration_s']:.2f}s", f"{out['duration_s']:.2f}s",
        abs(d_pct) <= tol["duration_pct"], f"{d_pct:+.2f}% (tol ±{tol['duration_pct']}%)")

    # 2. number of shots
    c_delta = out["cut_count"] - ref["cut_count"]
    row("shot count", ref["cut_count"], out["cut_count"],
        abs(c_delta) <= tol["cut_count_delta"], f"{c_delta:+d} (tol ±{tol['cut_count_delta']})")

    # 3. mean shot length (the pacing headline)
    m_pct = pct_delta(ref["mean_shot_s"], out["mean_shot_s"])
    row("mean shot length", f"{ref['mean_shot_s']:.2f}s", f"{out['mean_shot_s']:.2f}s",
        abs(m_pct) <= tol["mean_shot_pct"], f"{m_pct:+.1f}% (tol ±{tol['mean_shot_pct']}%)")

    # 4. pacing shape
    r_score = rhythm_score(ref, out)
    row("rhythm shape", "profile", f"{r_score:.2f}",
        r_score >= tol["rhythm_score_min"], f"min {tol['rhythm_score_min']}")

    # 5. fps / geometry
    fps_ok = abs(ref["fps"] - out["fps"]) <= tol["fps_delta"]
    row("fps", ref["fps"], out["fps"], fps_ok, "must match (NTSC stays 30000/1001)")
    row("aspect", ref["aspect"], out["aspect"], ref["aspect"] == out["aspect"],
        f"{out['width']}x{out['height']} vs {ref['width']}x{ref['height']}")

    # 6. loudness (only when both have audio measured)
    ref_l = (ref.get("loudness") or {}).get("integrated_lufs")
    out_l = (out.get("loudness") or {}).get("integrated_lufs")
    if ref_l is not None and out_l is not None:
        d_lu = out_l - ref_l
        row("integrated loudness", f"{ref_l} LUFS", f"{out_l} LUFS",
            abs(d_lu) <= tol["loudness_lu"], f"{d_lu:+.2f} LU (tol ±{tol['loudness_lu']})")
    else:
        row("integrated loudness", ref_l if ref_l is not None else "n/a",
            out_l if out_l is not None else "n/a", True, "not measured — check by ear")

    passed = sum(1 for r in rows if r["pass"])
    score = round(100 * passed / len(rows)) if rows else 0
    verdict = "MATCH" if passed == len(rows) else ("CLOSE" if score >= 70 else "OFF")
    return {"rows": rows, "score": score, "passed": passed, "total": len(rows), "verdict": verdict}


def print_report(result: dict, ref_path: str = "", out_path: str = "") -> None:
    if ref_path or out_path:
        print(f"reference: {ref_path}\noutput:    {out_path}\n")
    width = max(len(r["check"]) for r in result["rows"]) + 2
    print(f"{'check'.ljust(width)}{'reference'.ljust(14)}{'output'.ljust(14)}result  detail")
    print("-" * (width + 50))
    for r in result["rows"]:
        mark = "PASS" if r["pass"] else "FAIL"
        print(f"{r['check'].ljust(width)}{str(r['reference']).ljust(14)}{str(r['output']).ljust(14)}{mark}    {r['detail']}")
    print("-" * (width + 50))
    print(f"{result['verdict']}: {result['passed']}/{result['total']} checks passed (score {result['score']})")
    if result["verdict"] != "MATCH":
        print("\nFix the FAIL lines before delivering. Numbers alone are not a match:")
        print("open the side-by-side sheet (README §7) and check type, taste and timing by eye.")


# -------------------------------------------------------------------- effects check

MANIFEST_PATH = Path(__file__).resolve().parent / "effects.json"


def load_manifest(path: Path | None = None) -> dict:
    p = path or MANIFEST_PATH
    try:
        return json.loads(p.read_text())
    except FileNotFoundError:
        die(f"effects manifest not found: {p}")
    except json.JSONDecodeError as exc:
        die(f"{p} is not valid JSON ({exc})")


def check_effects(plan: dict, manifest: dict | None = None, allow_pairs: bool = False) -> dict:
    """Every mandatory effect used, spaced, off the face and off the captions."""
    manifest = manifest or load_manifest()
    effects = {e["id"]: e for e in manifest.get("effects", [])}
    density = manifest.get("_density", {})
    min_gap = float(density.get("min_gap_s", 2.5))
    rows: list[dict] = []

    def row(name: str, value, ok: bool, detail: str = "") -> None:
        rows.append({"check": name, "value": value, "pass": bool(ok), "detail": detail})

    uses = plan.get("uses") or []
    fps = float(plan.get("fps") or 30.0)
    used_ids = [str(u.get("effect")) for u in uses]

    unknown = sorted({i for i in used_ids if i not in effects})
    row("known effects", f"{len(set(used_ids) & set(effects))}/{len(effects)}",
        not unknown, f"unknown: {unknown}" if unknown else "")

    missing = sorted(set(effects) - set(used_ids))
    row("all 10 present", f"{len(effects) - len(missing)}/10", not missing,
        f"missing: {missing}" if missing else "")

    # spacing: no two effects closer than min_gap unless explicitly paired (different layers)
    timed = sorted(((float(u.get("t", 0.0)), u) for u in uses), key=lambda pair: pair[0])
    too_close, same_frame_bad = [], []
    for (ta, ua), (tb, ub) in zip(timed, timed[1:]):
        gap = tb - ta
        paired = allow_pairs and ta == tb and effects.get(ua.get("effect"), {}).get("layer") != \
            effects.get(ub.get("effect"), {}).get("layer")
        if ta == tb and not paired:
            same_frame_bad.append(f"{ua.get('effect')}+{ub.get('effect')} @{ta:.2f}s")
        elif gap < min_gap and not paired:
            too_close.append(f"{ua.get('effect')}→{ub.get('effect')} {gap:.2f}s")
    row("spacing ≥ min_gap", f"{min_gap}s", not too_close, "; ".join(too_close[:4]))
    row("never same frame", "pairs allowed" if allow_pairs else "single", not same_frame_bad,
        "; ".join(same_frame_bad[:4]))

    # face safety
    on_face = [u.get("effect") for u in uses
               if u.get("face_overlap") and effects.get(u.get("effect"), {}).get("must_avoid_face")]
    row("off the face", "clear" if not on_face else "overlapping", not on_face,
        f"over the face: {on_face}" if on_face else "")

    # caption collisions: a text-bearing layer may not share time with a caption
    captions = plan.get("captions") or []
    if captions:
        collisions = []
        for u in uses:
            e = effects.get(u.get("effect"), {})
            if e.get("layer") not in {"overlay", "cutaway"}:
                continue
            t0 = float(u.get("t", 0.0))
            t1 = t0 + float(u.get("frames", e.get("default_duration_frames", 0))) / fps
            for c in captions:
                if t0 < float(c.get("out", 0.0)) and t1 > float(c.get("in", 0.0)):
                    collisions.append(f"{u.get('effect')} vs caption @{t0:.2f}-{t1:.2f}s")
        row("no caption collision", "clear" if not collisions else "overlapping", not collisions,
            "; ".join(collisions[:4]))

    passed = sum(1 for r in rows if r["pass"])
    return {"rows": rows, "passed": passed, "total": len(rows),
            "verdict": "READY" if passed == len(rows) else "NOT READY"}


def effects_fixtures() -> tuple[dict, dict]:
    manifest = {"_density": {"min_gap_s": 2.5},
                "effects": [{"id": f"e{i}", "layer": "overlay", "default_duration_frames": 30,
                             "must_avoid_face": i % 2 == 0} for i in range(10)]}
    uses = [{"effect": f"e{i}", "t": i * 3.0, "frames": 30} for i in range(10)]
    return {"fps": 30, "uses": uses}, manifest


# ------------------------------------------------------------------------ edl lint


def lint_edl(edl: dict, ref: dict | None = None, tolerances: dict | None = None,
             check_files: bool = False, base_dir: Path | None = None) -> dict:
    """Catch the mistakes that cost a render: gaps, overlaps, wrong count, bad sources."""
    tol = dict(DEFAULT_TOLERANCES)
    if tolerances:
        tol.update({k: v for k, v in tolerances.items() if v is not None})
    base_dir = base_dir or Path(".")
    rows: list[dict] = []

    def row(name: str, value, ok: bool, detail: str = "") -> None:
        rows.append({"check": name, "value": value, "pass": bool(ok), "detail": detail})

    shots = edl.get("timeline") or []
    row("has timeline rows", len(shots), len(shots) > 0)

    # a template with nulls must never read as READY: every row needs real numbers
    required = ("timeline_in", "timeline_out", "len_s")
    blanks = []
    for i, s in enumerate(shots, 1):
        missing = [k for k in required if s.get(k) is None]
        src = s.get("source") or {}
        missing += [f"source.{k}" for k in ("file", "in", "out") if src.get(k) in (None, "")]
        if missing:
            blanks.append(f"row {i}: {', '.join(missing)}")
    row("rows fully filled", f"{len(shots) - len(blanks)}/{len(shots)}", not blanks,
        "; ".join(blanks[:4]))

    # continuity: every row starts where the previous ended
    cursor = 0.0
    gaps: list[str] = []
    for i, s in enumerate(shots, 1):
        if s.get("timeline_in") is None or s.get("timeline_out") is None:
            continue
        tin = float(s["timeline_in"])
        tout = float(s["timeline_out"])
        if abs(tin - cursor) > 0.05:
            gaps.append(f"row {i} starts {tin:.3f}, expected {cursor:.3f}")
        if tout <= tin:
            gaps.append(f"row {i} has out {tout:.3f} <= in {tin:.3f}")
        cursor = tout
    row("continuous, no gaps/overlaps", f"{len(shots)} rows", not gaps, "; ".join(gaps[:4]))

    # len_s agrees with in/out
    bad_len = [i for i, s in enumerate(shots, 1)
               if None not in (s.get("timeline_in"), s.get("timeline_out"), s.get("len_s"))
               and abs((float(s["timeline_out"]) - float(s["timeline_in"]))
                       - float(s["len_s"])) > 0.01]
    row("len_s matches in/out", f"{len(bad_len)} mismatched", not bad_len,
        f"rows {bad_len[:6]}" if bad_len else "")

    # sources are specified and inside their own range
    bad_src = []
    for i, s in enumerate(shots, 1):
        src = s.get("source") or {}
        f, fin, fout = src.get("file"), src.get("in"), src.get("out")
        if not f or fin is None or fout is None:
            bad_src.append(f"row {i} missing file/in/out")
        elif float(fout) <= float(fin):
            bad_src.append(f"row {i} source out<=in")
        elif check_files and not (base_dir / str(f)).exists():
            bad_src.append(f"row {i} file not found: {f}")
    row("sources valid", f"{len(shots) - len(bad_src)}/{len(shots)}", not bad_src,
        "; ".join(bad_src[:4]))

    # against the reference's numbers
    total = float(shots[-1]["timeline_out"]) if shots and shots[-1].get("timeline_out") is not None else 0.0
    if ref:
        d_pct = pct_delta(ref["duration_s"], total)
        row("duration vs reference", f"{total:.2f}s", abs(d_pct) <= tol["duration_pct"],
            f"{d_pct:+.2f}% (tol ±{tol['duration_pct']}%)")
        delta = len(shots) - ref["cut_count"]
        row("shot count vs reference", len(shots), abs(delta) <= tol["cut_count_delta"],
            f"{delta:+d} (tol ±{tol['cut_count_delta']})")
        if shots:
            mean = statistics.fmean(float(s.get("len_s") or 0) for s in shots)
            m_pct = pct_delta(ref["mean_shot_s"], mean)
            row("mean shot vs reference", f"{mean:.2f}s", abs(m_pct) <= tol["mean_shot_pct"],
                f"{m_pct:+.1f}% (tol ±{tol['mean_shot_pct']}%)")

    passed = sum(1 for r in rows if r["pass"])
    verdict = "READY" if passed == len(rows) else "NOT READY"
    return {"rows": rows, "passed": passed, "total": len(rows), "verdict": verdict}


def lint_fixtures() -> tuple[dict, dict]:
    """A minimal good EDL + reference scan, used by selftest."""
    ref = {"duration_s": 4.0, "cut_count": 4, "mean_shot_s": 1.0}
    shots = []
    for i in range(4):
        shots.append({
            "n": i + 1, "timeline_in": float(i), "timeline_out": float(i + 1), "len_s": 1.0,
            "source": {"file": "raw/master.mp4", "in": float(i), "out": float(i + 1)},
        })
    return {"timeline": shots}, ref


# -------------------------------------------------------------------------- selftest


FIXTURE_REF = {
    "path": "fixtures/ref.mp4", "duration_s": 12.0, "fps": 30.0, "width": 1080, "height": 1920,
    "aspect": "9:16", "frames": 360, "has_audio": True, "audio_sample_rate": 48000,
    "cut_count": 12, "cuts": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0],
    "shot_lengths": [1.0] * 12, "mean_shot_s": 1.0, "median_shot_s": 1.0,
    "rhythm_profile": [1, 1, 1, 1, 1, 1, 1, 1, 2, 3],
    "loudness": {"integrated_lufs": -14.0, "true_peak_db": -1.0},
}

# A good match: same clock (12.3s = +2.5%, inside tolerance), same pacing, quiet by 0.8 LU.
FIXTURE_GOOD = {
    **FIXTURE_REF,
    "path": "fixtures/good.mp4", "duration_s": 12.3,
    "loudness": {"integrated_lufs": -14.8, "true_peak_db": -1.2},
}

# A bad match: 16:9, 20 s, half the cuts, 2x slower, loud.
FIXTURE_BAD = {
    **FIXTURE_REF,
    "path": "fixtures/bad.mp4", "duration_s": 20.0, "width": 1920, "height": 1080, "aspect": "16:9",
    "cut_count": 6, "shots": 6,
    "shot_lengths": [3.33] * 6, "mean_shot_s": 3.33, "median_shot_s": 3.33,
    "rhythm_profile": [1, 1, 0, 0, 1, 1, 0, 0, 1, 1],
    "loudness": {"integrated_lufs": -9.0, "true_peak_db": 0.5},
}


def selftest() -> int:
    failures = 0

    def expect(name: str, got, want) -> None:
        nonlocal failures
        ok = got == want
        print(f"  {'ok  ' if ok else 'FAIL'} {name}: {got!r}" + ("" if ok else f" (want {want!r})"))
        failures += 0 if ok else 1

    print("selftest — matching logic on fixtures (no ffmpeg needed)")

    good = compare(FIXTURE_REF, FIXTURE_GOOD)
    expect("good match verdict", good["verdict"], "MATCH")
    expect("good match score", good["score"], 100)

    bad = compare(FIXTURE_REF, FIXTURE_BAD)
    expect("bad match verdict", bad["verdict"], "OFF")
    failed_checks = sorted(r["check"] for r in bad["rows"] if not r["pass"])
    expect("bad match failing checks", failed_checks,
           sorted(["duration", "shot count", "mean shot length", "rhythm shape", "aspect", "integrated loudness"]))

    # tolerance overrides must be honoured
    strict = compare(FIXTURE_REF, FIXTURE_GOOD, {"loudness_lu": 0.5})
    expect("strict loudness tolerance flips result", strict["verdict"], "CLOSE")

    # a missing/empty rhythm profile must not crash
    no_profile = compare({**FIXTURE_REF, "rhythm_profile": []}, FIXTURE_GOOD)
    expect("missing rhythm profile handled", no_profile["verdict"] in {"MATCH", "CLOSE", "OFF"}, True)

    # identical files are a perfect match
    expect("self comparison", compare(FIXTURE_REF, FIXTURE_REF)["score"], 100)

    edl, edl_ref = lint_fixtures()
    expect("edl lint: good edl", lint_edl(edl, edl_ref)["verdict"], "READY")

    broken = json.loads(json.dumps(edl))
    broken["timeline"][2]["timeline_in"] = 2.5          # opens a gap
    expect("edl lint: gap caught", lint_edl(broken, edl_ref)["verdict"], "NOT READY")

    short = json.loads(json.dumps(edl))
    del short["timeline"][3]                            # one shot short
    del short["timeline"][-1]
    expect("edl lint: short edl caught", lint_edl(short, edl_ref)["verdict"], "NOT READY")

    plan, man = effects_fixtures()
    expect("effects: all ten placed", check_effects(plan, man)["verdict"], "READY")

    short = {"fps": 30, "uses": plan["uses"][:9]}
    missing = check_effects(short, man)
    expect("effects: one missing caught", missing["verdict"], "NOT READY")
    expect("effects: names the missing one", "e9" in "".join(r["detail"] for r in missing["rows"]), True)

    tight = {"fps": 30, "uses": [{"effect": f"e{i}", "t": i * 1.0, "frames": 30} for i in range(10)]}
    expect("effects: too close caught", check_effects(tight, man)["verdict"], "NOT READY")

    onface = {"fps": 30, "uses": [dict(u) for u in plan["uses"]]}
    onface["uses"][0]["face_overlap"] = True
    expect("effects: on the face caught", check_effects(onface, man)["verdict"], "NOT READY")

    cap = {"fps": 30, "uses": [dict(u) for u in plan["uses"]],
           "captions": [{"in": 0.0, "out": 2.0}]}
    expect("effects: caption collision caught", check_effects(cap, man)["verdict"], "NOT READY")

    paired = {"fps": 30, "uses": [{"effect": "e0", "t": 0.0, "frames": 30},
                                  {"effect": "e1", "t": 0.0, "frames": 30}]}
    expect("effects: same frame rejected by default", check_effects(paired, man)["verdict"], "NOT READY")

    print("selftest:", "PASS" if failures == 0 else f"{failures} FAILED")
    return 0 if failures == 0 else 1


# ------------------------------------------------------------------------------- cli


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        prog="reference_match.py",
        description="Measure a reference video and check your edit against it.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="measure a video into JSON (needs ffmpeg)")
    p_scan.add_argument("video", type=Path)
    p_scan.add_argument("-o", "--out", type=Path, help="write JSON here (default: <video>.scan.json)")
    p_scan.add_argument("--threshold", type=float, default=None,
                        help="force a scene-cut score; default auto-calibrates (0.30→0.05) so flat "
                             "footage is not reported as a single shot")
    p_scan.add_argument("--cuts-file", type=Path, help="JSON list of cut times to use instead of detection")
    p_scan.add_argument("--threshold-from", type=Path,
                        help="reuse the threshold that was calibrated for this reference scan — "
                             "required for a fair comparison when scanning the output")

    p_check = sub.add_parser("check", help="compare output against reference; exit 1 on FAIL")
    p_check.add_argument("ref", type=Path, help="reference scan JSON")
    p_check.add_argument("out", type=Path, help="output scan JSON, or a video to scan on the fly")
    p_check.add_argument("--spec", type=Path, help="style-spec.json (may carry a 'tolerances' object)")

    p_lint = sub.add_parser("lint-edl", help="validate an EDL before rendering; exit 1 on FAIL")
    p_lint.add_argument("edl", type=Path)
    p_lint.add_argument("--ref", type=Path, help="reference scan JSON to check the count/clock against")
    p_lint.add_argument("--spec", type=Path, help="style-spec.json (may carry 'tolerances')")
    p_lint.add_argument("--check-files", action="store_true", help="also require source files to exist")

    p_fx = sub.add_parser("check-effects", help="verify the 10 mandatory effects are placed legally")
    p_fx.add_argument("plan", type=Path, help="effects plan JSON: {fps, captions, uses:[{effect,t,frames}]}")
    p_fx.add_argument("--manifest", type=Path, help="effects.json (default: next to this script)")
    p_fx.add_argument("--allow-pairs", action="store_true",
                      help="allow two effects on the same frame when their layers differ")

    p_cmp = sub.add_parser("compare", help="compare two scan JSONs (never fails the shell)")
    p_cmp.add_argument("ref", type=Path)
    p_cmp.add_argument("out", type=Path)
    p_cmp.add_argument("--spec", type=Path)

    sub.add_parser("selftest", help="verify the comparison logic without ffmpeg")

    args = ap.parse_args(argv)

    if args.cmd == "selftest":
        return selftest()

    if args.cmd == "scan":
        result = scan(args.video, threshold=args.threshold, cuts_file=args.cuts_file,
                      threshold_from=args.threshold_from)
        out_path = args.out or args.video.with_suffix(".scan.json")
        out_path.write_text(json.dumps(result, indent=2) + "\n")
        print(f"{out_path}: {result['duration_s']}s, {result['fps']} fps, {result['aspect']}, "
              f"{result['cut_count']} shots, mean {result['mean_shot_s']}s ({result['cut_source']})")
        return 0

    if args.cmd == "check-effects":
        plan = load_scan(args.plan)
        result = check_effects(plan, load_manifest(args.manifest), allow_pairs=args.allow_pairs)
        print(f"effects plan: {args.plan}")
        width = max(len(r["check"]) for r in result["rows"]) + 2
        print(f"{'check'.ljust(width)}{'value'.ljust(22)}result  detail")
        print("-" * (width + 54))
        for r in result["rows"]:
            print(f"{r['check'].ljust(width)}{str(r['value']).ljust(22)}{'PASS' if r['pass'] else 'FAIL'}    {r['detail']}")
        print("-" * (width + 54))
        print(f"{result['verdict']}: {result['passed']}/{result['total']} checks passed")
        return 0 if result["verdict"] == "READY" else 1

    if args.cmd == "lint-edl":
        edl = load_scan(args.edl)
        ref = load_scan(args.ref) if args.ref else None
        spec_tolerances = None
        if args.spec and args.spec.exists():
            spec_tolerances = (json.loads(args.spec.read_text()) or {}).get("tolerances")
        result = lint_edl(edl, ref, spec_tolerances, check_files=args.check_files,
                          base_dir=args.edl.parent)
        print(f"edl: {args.edl}" + (f"  (vs {args.ref})" if args.ref else ""))
        width = max(len(r["check"]) for r in result["rows"]) + 2
        print(f"{'check'.ljust(width)}{'value'.ljust(20)}result  detail")
        print("-" * (width + 52))
        for r in result["rows"]:
            mark = "PASS" if r["pass"] else "FAIL"
            print(f"{r['check'].ljust(width)}{str(r['value']).ljust(20)}{mark}    {r['detail']}")
        print("-" * (width + 52))
        print(f"{result['verdict']}: {result['passed']}/{result['total']} checks passed")
        return 0 if result["verdict"] == "READY" else 1

    tolerances = None
    if args.spec and args.spec.exists():
        try:
            tolerances = (json.loads(args.spec.read_text()) or {}).get("tolerances")
        except json.JSONDecodeError:
            die(f"{args.spec} is not valid JSON")

    ref = load_scan(args.ref)
    if args.out.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}:
        out = scan(args.out, threshold_from=args.ref)
    else:
        out = load_scan(args.out)

    result = compare(ref, out, tolerances)
    print_report(result, str(args.ref), str(args.out))
    if args.cmd == "compare":
        return 0
    return 0 if result["verdict"] == "MATCH" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
