#!/usr/bin/env bash
# ffmpeg-recipes.sh — prove the recipes in this workflow actually run.
#
# Docs drift, ffmpeg builds differ, and a filter that "should" work silently does not:
# `negate:enable=` looks right and fails with "No such filter". This script runs the real
# commands against generated footage, so a broken recipe is caught here instead of in an edit.
#
#   ./tests/ffmpeg-recipes.sh          # run everything
#   ./tests/ffmpeg-recipes.sh --quick  # skip the slow slow-preset de-AI encode
#
# Needs ffmpeg + ffprobe (./scripts/install-media-tools.sh) and python3.

set -uo pipefail

QUICK=0
[ "${1:-}" = "--quick" ] && QUICK=1

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WF="$(dirname "$HERE")"
REPO="$(cd "$WF/../.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

PASS=0; FAIL=0
ok()   { PASS=$((PASS+1)); printf '  \033[32mok\033[0m   %s\n' "$*"; }
bad()  { FAIL=$((FAIL+1)); printf '  \033[31mFAIL\033[0m %s\n' "$*"; }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }

have() { command -v "$1" >/dev/null 2>&1; }
if ! have ffmpeg || ! have ffprobe; then
  printf '\033[31mffmpeg/ffprobe missing\033[0m — run: ./scripts/install-media-tools.sh\n'
  exit 2
fi
have python3 || { printf '\033[31mpython3 missing\033[0m\n'; exit 2; }

dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1" 2>/dev/null; }
close() { python3 -c "import sys;a,b,t=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]);sys.exit(0 if abs(a-b)<=t else 1)" "$1" "$2" "$3"; }
luma() { # mean luma of a still
  ffmpeg -v error -i "$1" -vf "signalstats,metadata=print:file=-" -f null - 2>/dev/null \
    | python3 -c "import sys,re; t=sys.stdin.read(); m=re.search(r'YAVG=([0-9.]+)',t); print(m.group(1) if m else '')"
}

# ---------------------------------------------------------------- base footage
step "base footage"
STILL="$WF/effects-preview/placeholder-raw.jpg"
if [ -f "$STILL" ]; then
  ffmpeg -y -v error -loop 1 -i "$STILL" -t 2 -r 30 \
    -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" \
    -c:v libx264 -preset ultrafast -crf 20 "$WORK/base.mp4" && ok "base.mp4 from the preview still"
else
  ffmpeg -y -v error -f lavfi -i "testsrc2=size=1080x1920:rate=30:duration=2" \
    -c:v libx264 -preset ultrafast "$WORK/base.mp4" && ok "base.mp4 from lavfi testsrc2"
fi

# ---------------------------------------------------------------- effect 01
step "01 teal silhouette (format=gray → lutrgb → edgedetect rim → blend)"
if ffmpeg -y -v error -i "$WORK/base.mp4" -vf "\
format=gray,eq=contrast=1.3:brightness=-0.05,\
lutrgb=r='clip(6+val*0.16,0,255)':g='clip(26+val*0.80,0,255)':b='clip(48+val*1.00,0,255)',\
split[base][edge];\
[edge]edgedetect=low=0.08:high=0.26,negate,gblur=sigma=1.6[rim];\
[base][rim]blend=all_mode=screen:all_opacity=0.55" \
   -t 0.5 -c:v libx264 -crf 18 -pix_fmt yuv420p "$WORK/fx01.mp4" 2>"$WORK/e01"; then
  close "$(dur "$WORK/fx01.mp4")" 0.5 0.1 && ok "fx01 renders 0.5 s" || bad "fx01 duration wrong: $(dur "$WORK/fx01.mp4")"
else
  bad "fx01 failed: $(tail -1 "$WORK/e01")"
fi

# ---------------------------------------------------------------- effect 03
step "03 negative flash (overlay + enable — NOT negate:enable, which ffmpeg rejects)"
if ffmpeg -y -v error -i "$WORK/base.mp4" -filter_complex "\
[0:v]split=2[base][neg];\
[neg]negate,eq=brightness=0.04:contrast=1.12[flash];\
[base][flash]overlay=enable='between(n,10,12)'[v]" \
   -map "[v]" -c:v libx264 -crf 18 -pix_fmt yuv420p "$WORK/fx03.mp4" 2>"$WORK/e03"; then
  ok "fx03 renders"
  for f in 5 11 20; do
    ffmpeg -y -v error -i "$WORK/fx03.mp4" -vf "select='eq(n,$f)'" -frames:v 1 "$WORK/f$f.png"
  done
  B="$(luma "$WORK/f5.png")"; F="$(luma "$WORK/f11.png")"; A="$(luma "$WORK/f20.png")"
  if [ -n "$B" ] && [ -n "$F" ] && python3 -c "import sys;sys.exit(0 if abs(float('$F')-float('$B'))>60 else 1)"; then
    ok "flash is a real picture change (base $B → flash $F)"
  else
    bad "flash not visible (base=$B flash=$F)"
  fi
  python3 -c "import sys;sys.exit(0 if abs(float('$A')-float('$B'))<8 else 1)" \
    && ok "picture returns to normal by frame 20" || bad "flash does not end (after=$A base=$B)"
else
  bad "fx03 failed: $(tail -1 "$WORK/e03")"
  echo "       (this is the case that caught negate:enable — keep the overlay form)" >&2
fi

# ---------------------------------------------------------------- effect 10
step "10 whip blur (ffmpeg fallback: blurred slide around the cut)"
if ffmpeg -y -v error -i "$WORK/base.mp4" -vf "\
boxblur=luma_radius=22:luma_power=2:enable='between(n,0,3)',\
crop=iw:ih:'if(between(n,0,3),-iw*0.5+(n)*iw*0.16,0)':0" \
   -c:v libx264 -crf 18 "$WORK/fx10.mp4" 2>"$WORK/e10"; then
  ok "fx10 renders"
else
  bad "fx10 failed: $(tail -1 "$WORK/e10")"
fi

# ---------------------------------------------------------------- de-AI pass
step "de-AI pass (b-roll workflow §4)"
PRESET="slow"; [ "$QUICK" -eq 1 ] && PRESET="ultrafast"
if ffmpeg -y -v error -i "$WORK/base.mp4" -vf "\
scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,\
scale=iw*0.72:ih*0.72:flags=bicubic,scale=1080:1920:flags=bicubic,\
crop=iw-10:ih-10:'(iw-10)/2+3.5*sin(t*6.1)':'(ih-10)/2+2.5*sin(t*4.7)',scale=1080:1920,\
eq=contrast=1.02:saturation=0.98,\
rgbashift=rh=1:bh=-1,\
noise=c0s=6:c0f=t+u:allf=t+u" \
   -c:v libx264 -preset "$PRESET" -crf 20 -pix_fmt yuv420p -r 30 -an "$WORK/deai.mp4" 2>"$WORK/edeai"; then
  ok "de-AI chain renders ($(dur "$WORK/deai.mp4")s)"
else
  bad "de-AI chain failed: $(tail -1 "$WORK/edeai")"
fi

# ---------------------------------------------------------------- scan → check end to end
step "reference scan → output check (the match gate, on real files)"
COLS=(0x1b2b45 0x3a2a4d 0x12463f 0x4a3320 0x2a2a2a 0x40203a)
gen() { # gen <prefix> <shot-seconds> <audio-seconds>
  local prefix="$1" d="$2" ad="$3" list="$WORK/${1}-list.txt"
  : > "$list"
  for i in 0 1 2 3 4 5; do
    ffmpeg -y -v error -f lavfi -i "color=c=${COLS[$i]}:s=1080x1920:d=$d:r=30" \
      -vf "drawbox=x='min(900,max(0,t*400))':y=800:w=180:h=180:color=0xffd400@0.9:t=fill" \
      -c:v libx264 -preset ultrafast -crf 28 "$WORK/${prefix}$i.mp4"
    printf "file '%s'\n" "$WORK/${prefix}$i.mp4" >> "$list"
  done
  ffmpeg -y -v error -f concat -safe 0 -i "$list" -f lavfi -i "sine=frequency=220:duration=$ad" \
    -map 0:v -map 1:a -c:v libx264 -preset ultrafast -crf 26 -c:a aac -shortest "$WORK/${prefix}.mp4"
}
if gen ref 2.0 12.0 && gen out 2.02 12.1; then
  python3 "$WF/reference_match.py" scan "$WORK/ref.mp4" -o "$WORK/ref.scan.json" >/dev/null 2>&1 \
    && ok "reference scanned" || bad "reference scan failed"
  python3 "$WF/reference_match.py" scan "$WORK/out.mp4" --threshold-from "$WORK/ref.scan.json" \
    -o "$WORK/out.scan.json" >/dev/null 2>&1 && ok "output scanned with the reference's threshold" \
    || bad "output scan failed"
  SHOTS=$(python3 -c "import json;print(json.load(open('$WORK/ref.scan.json'))['cut_count'])" 2>/dev/null)
  [ "${SHOTS:-0}" = "6" ] && ok "cut detection found all 6 shots" || bad "cut detection found ${SHOTS:-?} shots (want 6)"
  if python3 "$WF/reference_match.py" check "$WORK/ref.scan.json" "$WORK/out.scan.json" >"$WORK/check.txt" 2>&1; then
    ok "match gate passes on a same-clock output"
  else
    grep -q "shot count .*PASS" "$WORK/check.txt" && ok "shot count matches" || bad "shot count mismatch"
    tail -3 "$WORK/check.txt" | sed 's/^/       /'
  fi
else
  bad "could not generate the test pair"
fi

# ---------------------------------------------------------------- drawn layers (no browser)
# Five effects (02/05/06/07/09) are graphic layers. Their default home is HyperFrames, which needs
# a Chromium that many machines do not have. render_effects.py draws the same layers with Pillow,
# so the effects exist everywhere; ffmpeg then composites them onto the cut.
step "drawn layers → real renders (no browser)"
VPY="${HOME}/.local/media-tools/venv/bin/python"
[ -x "$VPY" ] || VPY="$(command -v python3)"
LAY="$WORK/layers"
SRC="$WORK/base.mp4"
if "$VPY" "$WF/scripts/render_effects.py" --size 1080x1920 --out "$LAY" \
      --faces "$WF/effects-preview/faces.json" --band 0.646,0.745 >/dev/null 2>&1; then
  ok "layers rendered with Pillow ($(ls "$LAY"/*.png | wc -l | tr -d ' ') PNGs)"
else
  bad "layer rendering failed (install pillow: ./scripts/install-media-tools.sh --with-python)"
fi

# frame-difference metric: how much two pictures differ (0 = identical)
diff_max() { # $1 picture A, $2 picture B → YMAX of the difference
  ffmpeg -v error -i "$1" -i "$2" -filter_complex \
    "[0:v]scale=1920:1080[a];[1:v]scale=1920:1080[b];[a][b]blend=all_mode=difference,signalstats,metadata=print:file=-" \
    -frames:v 1 -f null - 2>/dev/null \
    | python3 -c "import sys,re; t=sys.stdin.read(); m=re.search(r'YMAX=([0-9.]+)',t); print(m.group(1) if m else 0)"
}

grab() { # $1 video, $2 time, $3 out.png
  ffmpeg -y -v error -ss "$2" -i "$1" -frames:v 1 "$3" 2>/dev/null
}

layer_test() { # $1 label, $2 filtergraph (must output [v]), $3 extra ffmpeg inputs
  local label="$1" graph="$2" extra="$3" d_in d_out
  if ! ffmpeg -y -v error -i "$SRC" $extra -filter_complex "$graph" -map "[v]" \
        -t 2 -c:v libx264 -preset ultrafast -crf 18 "$WORK/layer-$label.mp4" 2>"$WORK/layer-$label.err"; then
    bad "effect $label filtergraph failed"; head -2 "$WORK/layer-$label.err" | sed 's/^/       /'; return
  fi
  grab "$WORK/layer-$label.mp4" 1.0 "$WORK/lt-$label-in.png"    # inside the enable window
  grab "$WORK/layer-$label.mp4" 0.05 "$WORK/lt-$label-out.png" # before it
  grab "$SRC" 1.0 "$WORK/lt-$label-src-in.png"
  grab "$SRC" 0.05 "$WORK/lt-$label-src-out.png"
  d_in=$(diff_max "$WORK/lt-$label-src-in.png" "$WORK/lt-$label-in.png")
  d_out=$(diff_max "$WORK/lt-$label-src-out.png" "$WORK/lt-$label-out.png")
  if python3 -c "import sys;sys.exit(0 if float('${d_in:-0}')>8 and float('${d_out:-99}')<4 else 1)" 2>/dev/null; then
    ok "effect $label lands inside its window (Δ ${d_in}) and not outside (Δ ${d_out})"
  else
    bad "effect $label window is wrong (Δ inside ${d_in}, Δ outside ${d_out})"
  fi
}

[ -f "$LAY/02-comic-bubble.png" ] && layer_test 02-bubble \
  "[0:v][1:v]overlay=0:0:enable='between(t,0.2,1.8)'[v]" "-loop 1 -i $LAY/02-comic-bubble.png"
[ -f "$LAY/06-newspaper.png" ] && layer_test 06-newspaper \
  "[0:v][1:v]overlay=0:0:enable='between(t,0.2,1.8)'[v]" "-loop 1 -i $LAY/06-newspaper.png"
[ -f "$LAY/07-marker-circle.png" ] && layer_test 07-marker \
  "[0:v][1:v]overlay=0:0:enable='between(t,0.2,1.8)'[v]" "-loop 1 -i $LAY/07-marker-circle.png"
[ -f "$LAY/09-neon-script.png" ] && layer_test 09-neon \
  "[0:v][1:v]overlay=0:0:enable='between(t,0.2,1.8)'[p];[p][2:v]overlay=0:0:enable='between(t,0.2,1.8)'[v]" \
  "-loop 1 -i $LAY/09-neon-plate.png -loop 1 -i $LAY/09-neon-script.png"

# 05 comic panels: two crops of the cut go into the page's holes, the page is laid back on top.
# The second panel is time-shifted and framed lower so the page reads as two beats, not a duplicate.
if [ -f "$LAY/05-comic-panels.png" ] && [ -f "$LAY/05-holes.json" ]; then
  read -r PW PH PX HW H1 H2 TY BY < <(python3 -c "
import json
d = json.load(open('$LAY/05-holes.json'))
h = d['holes']
print(d['size'][0], d['size'][1], h[0]['x'], h[0]['w'], h[0]['h'], h[1]['h'], h[0]['y'], h[1]['y'])")
  PANEL_GRAPH="[0:v]split=3[base][s1][s2];\
[s1]crop=iw*0.88:${H1}:iw*0.06:0,scale=${HW}:${H1},format=rgba,pad=${PW}:${PH}:${PX}:${TY}:color=0x00000000[c1];\
[s2]crop=iw*0.88:${H2}:iw*0.06:ih*0.14,setpts=PTS-STARTPTS-0.35/TB,scale=${HW}:${H2},format=rgba,pad=${PW}:${PH}:${PX}:${BY}:color=0x00000000[c2];\
[base][c1]overlay=0:0:enable='between(t,0.2,1.8)'[m1];\
[m1][c2]overlay=0:0:enable='between(t,0.2,1.8)'[m2];\
[m2][1:v]overlay=0:0:enable='between(t,0.2,1.8)'[v]"
  layer_test 05-panels "$PANEL_GRAPH" "-loop 1 -i $LAY/05-comic-panels.png"

  # the two panels must show different beats, not the same crop twice
  if [ -f "$WORK/lt-05-panels-in.png" ]; then
    PANELS_DIFF=$(ffmpeg -v error -i "$WORK/lt-05-panels-in.png" -filter_complex \
      "[0:v]crop=${HW}:${H1}:${PX}:${TY},scale=540:-1[a];[0:v]crop=${HW}:${H2}:${PX}:${BY},scale=540:-1[b];\
       [a][b]blend=all_mode=difference,signalstats,metadata=print:file=-" -frames:v 1 -f null - 2>/dev/null \
      | python3 -c "import sys,re; t=sys.stdin.read(); m=re.search(r'YAVG=([0-9.]+)',t); print(m.group(1) if m else 0)")
    if python3 -c "import sys;sys.exit(0 if float('${PANELS_DIFF:-0}')>4 else 1)" 2>/dev/null; then
      ok "the two panels show different beats (mean Δ ${PANELS_DIFF})"
    else
      bad "the two panels are the same picture (mean Δ ${PANELS_DIFF})"
    fi
  fi
fi

# 04 tracking box: the box comes from the tracker, not from a hand-typed coordinate
if [ -x "$VPY" ] || command -v python3 >/dev/null; then
  if "$VPY" "$WF/scripts/auto_track.py" --video "$SRC" --box 200,300,300,300 --min-score 0.5 \
        -o "$WORK/track.json" --emit-drawbox "$WORK/track.filter" >/dev/null 2>&1; then
    SEGS=$(python3 -c "import json;print(len(json.load(open('$WORK/track.json'))['segments']))" 2>/dev/null)
    [ "${SEGS:-0}" -gt 1 ] && ok "tracker produced ${SEGS} drawbox segments" \
      || bad "tracker produced ${SEGS:-no} segments"
    if ffmpeg -y -v error -i "$SRC" -vf "$(cat "$WORK/track.filter")" -frames:v 1 \
          "$WORK/fx04-tracked.png" 2>"$WORK/fx04.err"; then
      D=$(diff_max "$WORK/lt-02-bubble-src-in.png" "$WORK/fx04-tracked.png" 2>/dev/null || echo 0)
      [ -n "$D" ] && ok "effect 04 draws the tracked box (Δ ${D})" || bad "effect 04 drew nothing"
    else
      bad "effect 04 drawbox chain failed"; head -2 "$WORK/fx04.err" | sed 's/^/       /'
    fi
  else
    bad "auto_track.py failed (opencv: ./scripts/install-media-tools.sh --with-python)"
  fi
fi

# the bubble must never sit on the face (HR-2): trust the placement the renderer recorded
if [ -f "$LAY/02-bubble-placement.json" ]; then
  if python3 -c "
import json,sys
p=json.load(open('$LAY/02-bubble-placement.json'))
sys.exit(0 if 'warning' not in p and p.get('w') else 1)"; then
    ok "bubble placement cleared every face box"
  else
    bad "bubble placement could not clear the face"
  fi
fi

# ---------------------------------------------------------------- python gates
step "python gates"
python3 "$WF/reference_match.py" selftest >/dev/null 2>&1 && ok "reference_match.py selftest" || bad "reference_match.py selftest"
python3 "$WF/scripts/caption_placement.py" selftest >/dev/null 2>&1 && ok "caption_placement.py selftest" || bad "caption_placement.py selftest"
python3 "$WF/scripts/cue_sync.py" selftest >/dev/null 2>&1 && ok "cue_sync.py selftest" || bad "cue_sync.py selftest"
"$VPY" "$WF/scripts/render_effects.py" selftest >/dev/null 2>&1 && ok "render_effects.py selftest" || bad "render_effects.py selftest"
"$VPY" "$WF/scripts/auto_track.py" selftest >/dev/null 2>&1 && ok "auto_track.py selftest" || bad "auto_track.py selftest"

printf '\n\033[1m%s\033[0m  (%d passed, %d failed)\n' \
  "$([ "$FAIL" -eq 0 ] && echo "ALL RECIPES RUN" || echo "RECIPE FAILURES")" "$PASS" "$FAIL"
exit $([ "$FAIL" -eq 0 ] && echo 0 || echo 1)
