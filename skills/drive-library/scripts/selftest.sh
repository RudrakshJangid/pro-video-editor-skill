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


# ---- library / index layer (library.json, analyze.py facts, locate.py, name resolution)
SK="$(cd "$(dirname "$MB")/.." && pwd)"     # skills/drive-library
ROOT="$(cd "$SK/../.." && pwd)"             # repo root
python3 - "$SK/library.json" <<'PYCHK'
import json, os, sys
lib = json.load(open(sys.argv[1]))
t = lib["background_music"]["tracks"] + lib["music_sfx_folder"]["tracks"]
bad = [x["file"] for x in t if x.get("tier") not in ("ok","credit","unknown","risk")]
bad += [x["file"] for x in t if not x.get("id")]
bad += [x["file"] for x in t if not x.get("measured_duration_s")]
bad += [x["file"] for x in t if not x.get("local_path")]
if bad:
    print("  bad:", bad[:4], file=sys.stderr)
sys.exit(1 if bad or len(t) != 49 else 0)
PYCHK
check "library.json: 49 tracks, tier+id+measurements+path on all" "$?" "0"
PV=$(ls "$SK"/music/*.m4a 2>/dev/null | wc -l | tr -d ' ')
check "previews on disk (licence-clean tiers)" "$PV" "17"
PVOK=1
for f in "$SK"/music/*.m4a; do
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  awk -v d="$d" 'BEGIN{exit !(d>60)}' || PVOK=0
done
check "every preview decodes and is > 60s" "$PVOK" "1"
LOC=$(python3 "$SK/scripts/locate.py" "purple-js" 2>/dev/null)
check "locate.py resolves a name to a local file" "$([ -f "$LOC" ] && echo yes || echo no)" "yes"
AMBIG=$(python3 "$SK/scripts/locate.py" mixkit 2>&1 >/dev/null; echo "rc$?")
check "locate.py refuses to guess when ambiguous" "$(echo "$AMBIG" | grep -c rc1)" "1"
bash "$MB" voice3.mp4 purple-js nb.mp4 >/dev/null 2>&1
check_near "mixbed.sh accepts a track NAME" "$(adur nb.mp4)" 3.0 0.15
TOP=$(cd "$ROOT" && python3 "$SK/scripts/pick.py" --mood "calm lofi talking head" --json --limit 1 | python3 -c "import json,sys; print(json.load(sys.stdin)[0]['path'])" 2>/dev/null)
check "pick.py --json returns a usable local path" "$([ -f "$ROOT/$TOP" ] && echo yes || echo no)" "yes"
NOCP=$(cd "$ROOT" && python3 "$SK/scripts/pick.py" --mood "zzz nothing matches qqq" --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d))" 2>/dev/null)
check "pick.py still returns candidates for a bad brief" "$([ "${NOCP:-0}" -ge 1 ] && echo yes || echo no)" "yes"

echo; [ "$fails" = 0 ] && echo "ALL CLEAN ($T)" || echo "$fails FAILURE(S) ($T)"
exit "$fails"
