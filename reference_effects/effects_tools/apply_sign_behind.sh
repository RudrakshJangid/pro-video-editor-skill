#!/usr/bin/env bash
# apply_sign_behind.sh — effect 08: Sign Behind Her.
#
# Places big signage text BEHIND the subject: background stays under the sign,
# the rotoscoped subject sits on top of it (text passes behind the person).
#
# Usage:
#   apply_sign_behind.sh BG_CLIP SUBJECT_CLIP SIGN.png OUT.mp4 [--t0 0 --dur 2.5] [--fps 30]
#
# Requires: cutout_video step done first (see EFFECTS_LIBRARY.md) — SUBJECT_CLIP
# here means the directory of cut_*.png RGBA frames (pass the dir as 2nd arg).
# Subject frames must match BG_CLIP geometry (same crop/scale — the script
# scales the frame dir to 1080x1920 automatically).
set -euo pipefail

BG="$1"; SUBJ_DIR="$2"; SIGN="$3"; OUT="$4"; shift 4 || true
T0=0; DUR=2.5; FPS=30
while [ $# -gt 0 ]; do
  case "$1" in
    --t0) T0="$2"; shift 2;;
    --dur) DUR="$2"; shift 2;;
    --fps) FPS="$2"; shift 2;;
    *) echo "unknown arg $1" >&2; exit 1;;
  esac
done

NFRAMES=$(ls "$SUBJ_DIR"/cut_*.png | wc -l)
DUR_ACT=$(python3 -c "print(min($DUR, $NFRAMES / $FPS))")

# layers: bg (subtle push-in) -> sign (drifts up 30px, like a storefront passing)
#         -> subject RGBA frames on top. Sign y: centered; tweak SIGN_Y as needed.
ffmpeg -y -v error \
  -ss "$T0" -i "$BG" \
  -framerate "$FPS" -i "$SUBJ_DIR/cut_%04d.png" \
  -i "$SIGN" \
  -filter_complex "\
[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,\
zoompan=z='min(1.05,1+0.05*on/($FPS*$DUR_ACT))':d=1:s=1080x1920:fps=$FPS[b];\
[2:v]scale=900:-1[sg];\
[1:v]scale=1080:1920[sj];\
[b][sg]overlay=(W-w)/2:H*0.18+'40*t'[bs];\
[bs][sj]overlay=0:0:format=auto,trim=duration=$DUR_ACT,setpts=PTS-STARTPTS,\
format=yuv420p[v]" \
  -map "[v]" -an "$OUT"
echo "sign-behind -> $OUT (${DUR_ACT}s, $NFRAMES subject frames)"
