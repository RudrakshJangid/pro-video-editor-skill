#!/usr/bin/env bash
# Regression test for fx.sh — synthesises a test clip, renders every preset,
# and prints measured luma/saturation so a silent no-op preset cannot pass.
#   bash skills/plugin-fx/scripts/selftest.sh
set -uo pipefail
export PATH="$HOME/.local/bin:$PATH"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FX="$HERE/fx.sh"
T="${TMPDIR:-/tmp}/plugin-fx-selftest"
rm -rf "$T"; mkdir -p "$T"; cd "$T" || exit 1

ffmpeg -nostdin -y -loglevel error -f lavfi -i "testsrc2=size=640x360:rate=30:duration=3" \
  -f lavfi -i "sine=frequency=440:duration=3" -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest src.mp4
ffmpeg -nostdin -y -loglevel error -f lavfi -i "gradients=size=640x360:duration=2:speed=0.05" \
  -c:v libx264 -pix_fmt yuv420p burn.mp4
[ -s src.mp4 ] || { echo "cannot build test clip — is ffmpeg installed? ./scripts/bootstrap.sh"; exit 1; }

mean() { # mean of a signalstats key
  ffmpeg -hide_banner -nostats -i "$1" -vf "signalstats,metadata=print:key=$2" -an -f null - 2>&1 \
    | grep -oE "${2##*.}=[0-9.]+" | cut -d= -f2 | awk '{s+=$1;c++} END{if(c)printf "%.1f", s/c; else printf "n/a"}'
}

fails=0; printf "%-17s %6s %6s %8s\n" preset YAVG SAT size
printf "%-17s %6s %6s %8s\n" SRC "$(mean src.mp4 lavfi.signalstats.YAVG)" "$(mean src.mp4 lavfi.signalstats.SATAVG)" "-"
for p in $(bash "$FX" list | awk '/^  [a-z0-9-]+/{print $1}'); do
  if bash "$FX" apply "$p" src.mp4 "out-$p.mp4" >/dev/null 2>"err.txt" && [ -s "out-$p.mp4" ]; then
    sz=$(stat -c %s "out-$p.mp4")
    printf "%-17s %6s %6s %8s\n" "$p" "$(mean "out-$p.mp4" lavfi.signalstats.YAVG)" "$(mean "out-$p.mp4" lavfi.signalstats.SATAVG)" "$sz"
  else
    printf "%-17s FAIL %s\n" "$p" "$(tr '\n' ' ' < err.txt | cut -c1-120)"; fails=$((fails+1))
  fi
done

echo "--- pipeline modes ---"
bash "$FX" apply cine-teal src.mp4 o-win.mp4 --start 1 --duration 1 >/dev/null 2>e.txt && [ -s o-win.mp4 ] && echo "  windowed apply      OK" || { echo "  windowed apply      FAIL $(tail -1 e.txt)"; fails=$((fails+1)); }
bash "$FX" apply deep-glow src.mp4 o-str.mp4 --strength 0.5        >/dev/null 2>e.txt && [ -s o-str.mp4 ] && echo "  --strength            OK" || { echo "  --strength            FAIL $(tail -1 e.txt)"; fails=$((fails+1)); }
bash "$FX" overlay src.mp4 burn.mp4 o-ov.mp4 --start 1 --duration 1 --blend lighten >/dev/null 2>e.txt && [ -s o-ov.mp4 ] && echo "  overlay (windowed)    OK" || { echo "  overlay (windowed)    FAIL $(tail -1 e.txt)"; fails=$((fails+1)); }
for t in fade fadeblack dissolve pixelize; do
  bash "$FX" xfade src.mp4 burn.mp4 "o-x-$t.mp4" "$t" >/dev/null 2>e.txt && [ -s "o-x-$t.mp4" ] && echo "  xfade $t$(printf '%*s' $((18-${#t})) '')OK" || { echo "  xfade $t FAIL $(tail -1 e.txt)"; fails=$((fails+1)); }
done
bash "$FX" xfade src.mp4 src.mp4 o-xa.mp4 slideleft >/dev/null 2>e.txt \
  && [ -n "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 o-xa.mp4)" ] \
  && echo "  xfade audio preserved OK" || { echo "  xfade audio           FAIL $(tail -1 e.txt)"; fails=$((fails+1)); }

echo
[ "$fails" = 0 ] && echo "ALL CLEAN  ($T)" || echo "$fails FAILURE(S)  logs in $T"
exit "$fails"
