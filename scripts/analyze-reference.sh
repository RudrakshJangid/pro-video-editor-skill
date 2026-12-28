#!/usr/bin/env bash
# Reverse-engineer how a reference video is edited, so the same recipe can be
# applied to your own raw footage.
#
#   ./scripts/analyze-reference.sh <video> [outdir]
#
# Produces, in <outdir> (default: analysis/<basename>/):
#   contact.jpg         12-frame contact sheet (look at this first)
#   frames/f_*.jpg      one still per detected shot
#   report.json         machine-readable measurements
#   RECIPE.md           human-readable edit recipe (pacing, colour, audio, format)
#
# Inspects only — never modifies the source. Requires ffmpeg + ffprobe.
set -uo pipefail

SRC="${1:-}"
[ -z "$SRC" ] && { echo "usage: analyze-reference.sh <video> [outdir]"; exit 1; }
[ -f "$SRC" ] || { echo "not a file: $SRC"; exit 1; }

NAME="$(basename "$SRC")"; NAME="${NAME%.*}"
OUT="${2:-analysis/$NAME}"
mkdir -p "$OUT/frames"
SRC_ABS="$(cd "$(dirname "$SRC")" && pwd)/$(basename "$SRC")"

hr() { printf '\n------------------------------------------------------------\n%s\n------------------------------------------------------------\n' "$1"; }

hr "1/5  container + stream facts"
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$SRC_ABS")
W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "$SRC_ABS")
H=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$SRC_ABS")
FPS=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$SRC_ABS")
VCODEC=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$SRC_ABS")
ACODEC=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$SRC_ABS")
ABITRATE=$(ffprobe -v error -select_streams a:0 -show_entries stream=bit_rate -of csv=p=0 "$SRC_ABS" 2>/dev/null)
FPS_NUM=$(echo "$FPS" | awk -F/ '{printf "%.2f", $1/($2?$2:1)}')
RATIO=$(awk -v w="$W" -v h="$H" 'BEGIN{r=w/h; if(r>1.6)"16:9"; }')
if   awk -v w="$W" -v h="$H" 'BEGIN{exit !(w/h>1.6)}'; then ORIENT="horizontal ($W x $H)"; else ORIENT="vertical ($W x $H)"; fi
printf 'duration   %ss\nvideo      %s %s fps  %s\naudio      %s\n' "$DUR" "$W x $H" "$FPS_NUM" "$VCODEC" "${ACODEC:-none}"

hr "2/5  shot boundaries (cut detection)"
: > "$OUT/shots.txt"
for TH in 0.30 0.20 0.10; do
  ffmpeg -hide_banner -loglevel error -i "$SRC_ABS" \
    -vf "select='gt(scene,$TH)',metadata=print:file=-" -an -f null - 2>/dev/null \
    | grep -o "pts_time:[0-9.]*" | cut -d: -f2 | sort -nu > "$OUT/shots.txt"
  N=$(wc -l < "$OUT/shots.txt")
  [ "$N" -ge 2 ] && { echo "threshold $TH -> $N cuts"; break; }
done
N=$(wc -l < "$OUT/shots.txt")
TOTAL_SHOTS=$((N + 1))
AVG_SHOT=$(awk -v d="$DUR" -v n="$TOTAL_SHOTS" 'BEGIN{printf "%.2f", d/n}')
CUTS_PER_MIN=$(awk -v n="$N" -v d="$DUR" 'BEGIN{ if (n>0) printf "%.1f", n/(d/60); else printf "0.0" }')
echo "shots      $TOTAL_SHOTS   avg shot length ${AVG_SHOT}s   cuts/min $CUTS_PER_MIN"
[ "$TOTAL_SHOTS" -lt 4 ] && echo "note       very few cuts — this is a single-take / continuous-motion piece, style comes from in-shot animation, not editing"

hr "3/5  contact sheet + one still per shot"
ffmpeg -hide_banner -loglevel error -y -i "$SRC_ABS" \
  -vf "fps=12/$DUR,scale=320:-1,tile=4x3" -frames:v 1 "$OUT/contact.jpg" 2>/dev/null
i=0
{ echo 0; cat "$OUT/shots.txt"; } | while read -r t; do
  i=$((i+1)); ffmpeg -hide_banner -loglevel error -y -ss "$t" -i "$SRC_ABS" -frames:v 1 -q:v 3 \
    "$OUT/frames/shot_$(printf '%02d' "$i")_t${t}.jpg" 2>/dev/null
done
echo "wrote      $OUT/contact.jpg + $(ls "$OUT/frames" | wc -l) shot still(s)"

hr "4/5  look + audio measurements"
LOOK=$(ffmpeg -hide_banner -i "$SRC_ABS" -vf "signalstats,metadata=print:file=-" -frames:v 60 -an -f null - 2>/dev/null \
  | awk -F= '/YAVG/{y+=$2; n++} /SATAVG/{s+=$2; m++} END{if(n)printf "{\"luma\":%.1f,\"sat\":%.1f}", y/n, (m? s/m:0)}')
echo "look       $LOOK"
LUFS=$(ffmpeg -hide_banner -nostats -i "$SRC_ABS" -af "ebur128" -f null - 2>&1 \
  | awk '/Integrated loudness/{f=1} f&&/I:/{print $2; exit}')
PEAK=$(ffmpeg -hide_banner -nostats -i "$SRC_ABS" -af "ebur128=peak=true" -f null - 2>&1 \
  | awk '/True peak/{f=1} f&&/Peak:/{print $2; exit}')
echo "audio      integrated ${LUFS:--} LUFS   true peak ${PEAK:--} dBTP"

hr "5/5  RECIPE.md"
cat > "$OUT/RECIPE.md" <<EOF
# Reference recipe — \`$(basename "$SRC_ABS")\`

| Property | Measured |
|---|---|
| Duration | ${DUR}s |
| Format | $ORIENT, $FPS_NUM fps, $VCODEC |
| Audio | ${ACODEC:-none}, ${LUFS:--} LUFS, peak ${PEAK:--} dBTP |
| Shots | $TOTAL_SHOTS (avg ${AVG_SHOT}s, ${CUTS_PER_MIN} cuts/min) |
| Look | $LOOK |

## What this means for your raw footage
- **Cut rhythm:** target ${AVG_SHOT}s per shot (${CUTS_PER_MIN} cuts/min).
- **Frame size:** deliver at $W x $H, $FPS_NUM fps.
- **Grading:** match average luma \`$(echo "$LOOK" | grep -o '"luma":[0-9.]*' | cut -d: -f2)\`
  and saturation \`$(echo "$LOOK" | grep -o '"sat":[0-9.]*' | cut -d: -f2)\`.
- **Loudness:** master to ${LUFS:--} LUFS integrated, keep peaks ≤ ${PEAK:--} dBTP.

## Next step
Look at \`contact.jpg\` and the shot stills, then copy the *structure*
(shot lengths, transitions, caption position/size, overlay density, music cues)
onto your raw footage — never the original footage or music itself.
EOF
echo "done       $OUT/RECIPE.md"
