#!/usr/bin/env bash
# Self-test for mixbed.sh — synthesises fixtures, then checks that the bed
# (a) reaches the target loudness, (b) matches the video duration,
# (c) actually keeps playing after the voice track ends.
#   bash skills/drive-library/scripts/selftest.sh
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MB="$HERE/mixbed.sh"
T="${TMPDIR:-/tmp}/drive-library-selftest"; rm -rf "$T"; mkdir -p "$T"; cd "$T" || exit 1

ffmpeg -nostdin -y -loglevel error -f lavfi -i "sine=frequency=440:duration=3" -f lavfi -i "nullsrc=size=640x360:rate=30:duration=3" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest voice3.mp4
ffmpeg -nostdin -y -loglevel error -f lavfi -i "nullsrc=size=640x360:rate=30:duration=6" -c:v libx264 black6.mp4
ffmpeg -nostdin -y -loglevel error -f lavfi -i "sine=frequency=220:duration=2" -f lavfi -i "sine=frequency=277:duration=2" \
  -filter_complex amix=inputs=2 -c:a libmp3lame short2.mp3
[ -s voice3.mp4 ] && [ -s black6.mp4 ] && [ -s short2.mp3 ] || { echo "fixture build failed"; exit 1; }

lufs() { ffmpeg -hide_banner -nostats -i "$1" -af ebur128 -f null - 2>&1 | grep -A6 "Integrated loudness" | grep -m1 -oE "\-[0-9]+\.[0-9]+ LUFS"; }
adur() { ffprobe -v error -select_streams a -show_entries stream=duration -of csv=p=0 "$1" | head -n1; }
rms()  { # mean volume of a window, via volumedetect (robust for digital silence)
  ffmpeg -hide_banner -nostats -ss "$2" -t "$3" -i "$1" -af volumedetect -f null - 2>&1 \
    | grep -m1 -oE "mean_volume: [-0-9.]+" | cut -d' ' -f2 | awk '{ if (NF) printf "%.1f", $1; else printf "-999" }'; }

fails=0
check() { if [ "$2" = "$3" ]; then echo "  OK   $1"; else echo "  FAIL $1 (got '$2' want '$3')"; fails=$((fails+1)); fi; }

bash "$MB" voice3.mp4 short2.mp3 m1.mp4 >/dev/null 2>&1
near() { awk -v a="$1" -v b="$2" -v t="$3" 'BEGIN{ d=a-b; if(d<0)d=-d; print (d<=t)?"ok":"bad" }'; }
check_near() { if [ "$(near "$2" "$3" "$4")" = ok ]; then echo "  OK   $1 ($2)"; else echo "  FAIL $1 (got '$2' want ~'$3' +/- $4)"; fails=$((fails+1)); fi; }
check "target loudness -14 LUFS" "$(lufs m1.mp4 | cut -d' ' -f1)" "-14.0"
check_near "audio matches video" "$(adur m1.mp4)" 3.0 0.15
bash "$MB" voice3.mp4 short2.mp3 m2.mp4 --duck >/dev/null 2>&1
check_near "ducked mix length" "$(adur m2.mp4)" 3.0 0.15
check "ducked at target" "$(lufs m2.mp4 | cut -d' ' -f1)" "-14.0"
bash "$MB" black6.mp4 short2.mp3 m3.mp4 >/dev/null 2>&1          # video with no voice track
check_near "silent-video bed length" "$(adur m3.mp4)" 6.0 0.15
check "bed keeps playing at 4-5.5s" "$(rms m3.mp4 4 1.5 | awk '{ print ($1>-30 ? "yes" : "no") }')" "yes"
bash "$MB" voice3.mp4 short2.mp3 m4.mp4 --start 1 --gain 0.3 >/dev/null 2>&1
check_near "offset in-point" "$(adur m4.mp4)" 3.0 0.15
bash "$MB" black6.mp4 short2.mp3 m5.mp4 --start 2 --fadein 0.2 >/dev/null 2>&1
check "silent before the in-point" "$(rms m5.mp4 0 1.5 | awk '{ print ($1<-45 ? "yes" : "no") }')" "yes"
check "music after the in-point"   "$(rms m5.mp4 3 1.5 | awk '{ print ($1>-30 ? "yes" : "no") }')" "yes"

echo; [ "$fails" = 0 ] && echo "ALL CLEAN ($T)" || echo "$fails FAILURE(S) ($T)"
exit "$fails"
