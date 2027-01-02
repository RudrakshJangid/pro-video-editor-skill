#!/usr/bin/env bash
# verify-export.sh — ECC verification-loop runner for pro-video-editor-skill.
#
# Runs the locked RULES.md definition-of-done gates plus a redacted secret scan, and
# prints a single PASS/FAIL/SKIP verdict per gate. Missing job files are reported as
# SKIP (never silently as PASS). A FAIL means DO NOT DELIVER (HR-8).
#
# Usage:
#   bash ecc/scripts/verify-export.sh [options]
#
# Options:
#   --final FILE             delivered mp4
#   --ref FILE               reference scan JSON (ref/reference.scan.json)
#   --edl FILE               edit decision list JSON
#   --spec FILE              style-spec.json
#   --effects-plan FILE      effects-plan.json
#   --faces FILE             faces.json
#   --events FILE            picture events JSON
#   --cues FILE              sound cues JSON
#   --fps N                  fps for cue_sync (default 30)
#   --sfx-root DIR           sound library root (default assets/sfx)
#   --loudness               also check final.mp4 loudness with ffmpeg loudnorm
#   --recipes                also run ffmpeg-recipes.sh (needs ffmpeg + ffprobe)
#   --all                    enable --loudness and --recipes
#   -h | --help              show this help
#
# With no file options, runs the offline gate self-tests (always safe, no footage needed).

set -uo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

FINAL=""; REF=""; EDL=""; SPEC=""; EFFECTS=""; FACES=""; EVENTS=""; CUES=""
FPS=30; SFX_ROOT="assets/sfx"; LOUDNESS=0; RECIPES=0

usage() { sed -n '2,26p' "${BASH_SOURCE[0]}"; }

while [ $# -gt 0 ]; do
  case "$1" in
    --final)        FINAL="$2"; shift 2 ;;
    --ref)          REF="$2"; shift 2 ;;
    --edl)          EDL="$2"; shift 2 ;;
    --spec)         SPEC="$2"; shift 2 ;;
    --effects-plan) EFFECTS="$2"; shift 2 ;;
    --faces)        FACES="$2"; shift 2 ;;
    --events)       EVENTS="$2"; shift 2 ;;
    --cues)         CUES="$2"; shift 2 ;;
    --fps)          FPS="$2"; shift 2 ;;
    --sfx-root)     SFX_ROOT="$2"; shift 2 ;;
    --loudness)     LOUDNESS=1; shift ;;
    --recipes)      RECIPES=1; shift ;;
    --all)          LOUDNESS=1; RECIPES=1; shift ;;
    -h|--help)      usage; exit 0 ;;
    *)              echo "unknown option: $1" >&2; usage; exit 2 ;;
  esac
done

PASS=0; FAIL=0; SKIP=0
say()  { printf '%-34s %s\n' "$1" "$2"; }
ok()   { PASS=$((PASS+1)); say "$1" "PASS"; }
bad()  { FAIL=$((FAIL+1)); say "$1" "FAIL — $2"; }
skip() { SKIP=$((SKIP+1)); say "$1" "SKIP — $2"; }

echo "=== ECC verification-loop: pro-video-editor-skill ==="
echo "repo: $REPO_ROOT"
echo

# Phase 6.1 — gate self-tests
for g in \
  "workflows/reference-match/reference_match.py:selftest" \
  "workflows/reference-match/scripts/caption_placement.py:selftest" \
  "workflows/reference-match/scripts/cue_sync.py:selftest"; do
  script="${g%%:*}"; action="${g##*:}"
  label="selftest $(basename "$script")"
  if python3 "$script" "$action" >/dev/null 2>&1; then ok "$label"
  else bad "$label" "gate self-test failed"; fi
done

echo

# Phase 6.2 — reference match (HR-1)
if [ -n "$EDL" ] && [ -f "$EDL" ] && [ -n "$REF" ] && [ -f "$REF" ]; then
  if python3 workflows/reference-match/reference_match.py lint-edl "$EDL" --ref "$REF" --check-files >/dev/null 2>&1; then
    ok "lint-edl (HR-1)"
  else bad "lint-edl (HR-1)" "see reference_match.py lint-edl"; fi
else skip "lint-edl (HR-1)" "needs --edl and --ref"; fi

if [ -n "$REF" ] && [ -f "$REF" ] && [ -n "$FINAL" ] && [ -f "$FINAL" ]; then
  CMD=(python3 workflows/reference-match/reference_match.py check "$REF" "$FINAL")
  [ -n "$SPEC" ] && [ -f "$SPEC" ] && CMD+=(--spec "$SPEC")
  if "${CMD[@]}" >/dev/null 2>&1; then ok "reference match (HR-1)"
  else bad "reference match (HR-1)" "MATCH not achieved"; fi
else skip "reference match (HR-1)" "needs --ref and --final"; fi

# Phase 6.3 — captions never on face (HR-2)
if [ -n "$FACES" ] && [ -f "$FACES" ]; then
  if python3 workflows/reference-match/scripts/caption_placement.py --size 1080x1920 --faces "$FACES" >/dev/null 2>&1; then
    ok "caption band (HR-2)"
  else bad "caption band (HR-2)" "face overlap or no safe band"; fi
else skip "caption band (HR-2)" "needs --faces"; fi

# Phase 6.4 — all 10 effects + no fights (HR-6, HR-7)
if [ -n "$EFFECTS" ] && [ -f "$EFFECTS" ]; then
  if python3 workflows/reference-match/reference_match.py check-effects "$EFFECTS" >/dev/null 2>&1; then
    ok "effects + spacing (HR-6, HR-7)"
  else bad "effects + spacing (HR-6, HR-7)" "check-effects did not return READY"; fi
else skip "effects + spacing (HR-6, HR-7)" "needs --effects-plan"; fi

# Phase 6.5 — sound sync, library only (HR-3, HR-4)
if [ -n "$EVENTS" ] && [ -f "$EVENTS" ] && [ -n "$CUES" ] && [ -f "$CUES" ]; then
  if python3 workflows/reference-match/scripts/cue_sync.py check --events "$EVENTS" --cues "$CUES" --fps "$FPS" --sfx-root "$SFX_ROOT" >/dev/null 2>&1; then
    ok "cue sync (HR-3, HR-4)"
  else bad "cue sync (HR-3, HR-4)" "not IN SYNC or non-library cue"; fi
else skip "cue sync (HR-3, HR-4)" "needs --events and --cues"; fi

# Phase 6.6 — loudness (HR-8)
if [ "$LOUDNESS" -eq 1 ]; then
  if [ -z "$FINAL" ] || [ ! -f "$FINAL" ]; then
    skip "loudness (HR-8)" "needs --final"
  elif ! command -v ffmpeg >/dev/null 2>&1; then
    skip "loudness (HR-8)" "ffmpeg not installed"
  else
    STATS="$(ffmpeg -nostats -i "$FINAL" -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | tail -14)"
    I="$(printf '%s' "$STATS" | sed -n 's/.*"input_i"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p')"
    TP="$(printf '%s' "$STATS" | sed -n 's/.*"input_tp"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p')"
    if [ -z "$I" ] || [ -z "$TP" ]; then
      bad "loudness (HR-8)" "could not parse loudnorm output"
    elif python3 -c '
import sys
i, tp = float(sys.argv[1]), float(sys.argv[2])
sys.exit(0 if (-15.5 <= i <= -12.5 and tp <= -1.0) else 1)' "$I" "$TP"; then
      ok "loudness (HR-8) [$I LUFS, $TP dBTP]"
    else
      bad "loudness (HR-8)" "[$I LUFS, $TP dBTP]; need -14 ±1.5 LUFS, <= -1 dBTP"
    fi
  fi
else skip "loudness (HR-8)" "pass --loudness or --all"; fi

# Phase 6.7 — recipes tripwire
if [ "$RECIPES" -eq 1 ]; then
  if [ ! -x workflows/reference-match/tests/ffmpeg-recipes.sh ]; then
    bad "recipes tripwire" "script missing or not executable"
  elif workflows/reference-match/tests/ffmpeg-recipes.sh >/dev/null 2>&1; then
    ok "recipes tripwire"
  else bad "recipes tripwire" "one or more effect recipes failed"; fi
else skip "recipes tripwire" "pass --recipes or --all"; fi

# Phase 6.8 — secret scan (security habit; file:line only, never prints the match)
echo
SECRET_OUT="$(bash ecc/scripts/security-scan.sh --quiet 2>&1)"; SECRET_RC=$?
if [ "$SECRET_RC" -eq 0 ]; then ok "secret scan"
else bad "secret scan" "$SECRET_OUT"; fi

echo
echo "=== Summary: PASS=$PASS FAIL=$FAIL SKIP=$SKIP ==="
if [ "$FAIL" -gt 0 ]; then
  echo "VERDICT: NOT READY — do not deliver (HR-8). Fix every FAIL first."
  exit 1
fi
echo "VERDICT: READY for applicable gates (SKIP = job files not supplied; never claim SKIP as PASS)."
exit 0
