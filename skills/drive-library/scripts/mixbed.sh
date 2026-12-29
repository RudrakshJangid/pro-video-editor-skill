#!/usr/bin/env bash
# mixbed.sh — lay a background-music track under an edited video, correctly.
#
#   mixbed.sh <video> <music> <out.mp4> [opts]
#
# <music> is a path OR any substring of a track name in library.json — the
# licence-clean tracks are already local in skills/drive-library/music/*.m4a,
# so there is no download step:
#   mixbed.sh cut.mp4 purple-js out.mp4 --gain 0.14
#   mixbed.sh cut.mp4 "Humbot" out.mp4 --duck
#
# opts: --gain F        music linear gain (default 0.16 ≈ 12-18 dB under speech)
#       --duck          side-chain duck the music against the video's own audio
#       --start S       music in-point inside the video (default 0)
#       --fadein S      default 1.0
#       --fadeout S     default 2.0
#       --noloop        stop the music where the file ends (default: loops to fill)
#       --target N      final loudness, LUFS integrated (default -14)
#
# Video is stream-copied, so this never re-grades or re-encodes picture.
# Verified: ffmpeg n9.0.2, 640x360 fixtures — lands at -14.0 LUFS integrated,
# fills 6s of video from a 2s looped track, and keeps running after the voice
# stream ends. See selftest.sh in this folder.
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
command -v ffmpeg >/dev/null || { echo "ffmpeg missing - run ./scripts/bootstrap.sh" >&2; exit 1; }

V="${1:-}"; M="${2:-}"; O="${3:-}"; shift 3 2>/dev/null || true
GAIN="0.16"; DUCK=0; START=0; FI=1.0; FO=2.0; LOOP=1; TARGET=-14
while [ $# -gt 0 ]; do
  case "$1" in
    --gain) GAIN="$2"; shift ;; --duck) DUCK=1 ;; --start) START="$2"; shift ;;
    --fadein) FI="$2"; shift ;; --fadeout) FO="$2"; shift ;; --noloop) LOOP=0 ;;
    --target) TARGET="$2"; shift ;;
    *) echo "unknown flag $1" >&2; exit 1 ;;
  esac; shift
done
[ -n "$O" ] && [ -f "$V" ] || { sed -n '2,30p' "$0"; exit 1; }
if [ ! -f "$M" ]; then                 # <music> may be a track name, not a path
  M2=$(python3 "$(dirname "$0")/locate.py" "$M" 2>/dev/null)
  if [ -z "$M2" ]; then echo "music \"$M\" is not a readable file and has no local copy - see: python3 skills/drive-library/scripts/pick.py --list" >&2; exit 1; fi
  echo ">> track \"$M\" -> $M2"; M="$M2"
fi

DV=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
DM=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$M")
HAS_VA=$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$V" | head -n1)
FOST=$(awk "BEGIN{d=($DV-$START)-$FO; if(d<0)d=0; printf \"%.2f\", d}")
echo ">> video ${DV}s | music ${DM}s | gain $GAIN | in ${START}s | duck $DUCK | target ${TARGET} LUFS"

DEL=$(awk "BEGIN{printf \"%d\", $START*1000}")
# adelay (not asetpts) — it inserts real silence, so the bed cannot leak before its in-point
CHAIN="[1:a]volume=${GAIN},afade=t=in:st=0:d=${FI},afade=t=out:st=${FOST}:d=${FO}"
[ "$DEL" -gt 0 ] && CHAIN="${CHAIN},adelay=delays=${DEL}:all=1"
PAD="[0:a]apad=whole_dur=${DV},atrim=end=${DV},asetpts=PTS-STARTPTS"
NORM="atrim=end=${DV},asetpts=PTS-STARTPTS,loudnorm=I=${TARGET}:TP=-1.5:LRA=11[outa]"

if [ "$DUCK" = 1 ] && [ -n "$HAS_VA" ]; then
  GRAPH="${PAD}[vc];
${CHAIN}[bg];
[vc][bg]sidechaincompress=threshold=0.03:ratio=8:attack=25:release=350:makeup=1[duck];
[vc][duck]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[mix];
[mix]${NORM}"
elif [ -n "$HAS_VA" ]; then
  GRAPH="${PAD}[vc];
${CHAIN}[bg];
[vc][bg]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[mix];
[mix]${NORM}"
else
  GRAPH="${CHAIN}[bg];
[bg]apad=whole_dur=${DV},${NORM}"
fi

mkdir -p "$(dirname "$O")"
PRE=(-nostdin -y -loglevel error -i "$V")
[ "$LOOP" = 1 ] && PRE+=(-stream_loop -1)
PRE+=(-i "$M")
ffmpeg "${PRE[@]}" -filter_complex "$GRAPH" -map 0:v -map "[outa]" \
  -c:v copy -c:a aac -b:a 192k -movflags +faststart "$O" || exit 1
echo "   -> $O  (picture stream-copied, no re-encode)"
