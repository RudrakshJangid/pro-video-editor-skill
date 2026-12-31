#!/usr/bin/env bash
# apply_whip.sh — effect 10: Whip Blur transition between two clips.
#
# Usage: apply_whip.sh A.mp4 B.mp4 OUT.mp4 [--dur 0.30] [--angle 1.5708] [--radius 46]
#
# Takes the last dur/2 of A and the first dur/2 of B, smears both with heavy
# directional blur (dblur), and slides them through each other (xfade slideleft).
# Add a whoosh SFX at the cut (see EFFECTS_LIBRARY.md).
set -euo pipefail

A="$1"; B="$2"; OUT="$3"; shift 3 || true
DUR=0.30; ANGLE=0; RADIUS=120
while [ $# -gt 0 ]; do
  case "$1" in
    --dur) DUR="$2"; shift 2;;
    --angle) ANGLE="$2"; shift 2;;
    --radius) RADIUS="$2"; shift 2;;
    *) echo "unknown arg $1" >&2; exit 1;;
  esac
done

HALF=$(python3 -c "print($DUR)")
XF=$(python3 -c "print($DUR*0.5)")

ffmpeg -y -v error \
  -i "$A" -i "$B" \
  -filter_complex "\
[0:v]trim=end=$HALF,setpts=PTS-STARTPTS,setsar=1,dblur=angle=$ANGLE:radius=$RADIUS,format=yuv420p[ao];\
[1:v]trim=start=0:duration=$HALF,setpts=PTS-STARTPTS,setsar=1,dblur=angle=$ANGLE:radius=$RADIUS,format=yuv420p[bo];\
[ao][bo]xfade=transition=slideleft:duration=$XF:offset=$XF,trim=duration=$HALF[v]" \
  -map "[v]" "$OUT"
echo "whip transition -> $OUT (${HALF}s) — splice: A(mirror at cut) + whip + B(from cut)"
