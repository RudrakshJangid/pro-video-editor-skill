#!/usr/bin/env bash
# Self-test: synthetic clip -> probe -> gates -> recipes. No external media needed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:$PATH"
cd "$ROOT"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok()  { echo "  [ok]   $1"; pass=$((pass+1)); }
bad() { echo "  [FAIL] $1"; fail=$((fail+1)); }

command -v ffmpeg >/dev/null || { echo "ffmpeg missing: run ./bootstrap.sh --tools-only"; exit 1; }

echo "== synthetic clip"
ffmpeg -hide_banner -loglevel error -y \
  -f lavfi -i "testsrc2=size=1080x1920:rate=30:duration=6" \
  -f lavfi -i "sine=frequency=440:duration=6" -shortest \
  -c:v libx264 -pix_fmt yuv420p -c:a aac "$T/clip.mp4" && ok "generated clip"

echo "== probe"
python3 scripts/probe.py "$T/clip.mp4" --quick --out "$T/scan.json" >/dev/null && ok "probe --quick"
python3 scripts/probe.py "$T/clip.mp4" --out "$T/full.json" >/dev/null && ok "probe full (cuts + loudness)"
python3 -c "import json;d=json.load(open('$T/full.json'));assert d['fps']==30.0 and d['width']==1080" && ok "probe values fps/size"

echo "== reference match"
python3 workflows/reference-match/reference_match.py check "$T/full.json" "$T/full.json" >/dev/null && ok "identical scans -> MATCH"

echo "== face-safe captions"
printf '[{"t":[0,6],"box":[0.3,0.3,0.4,0.4]}]' > "$T/faces.json"
python3 scripts/caption_placement.py --size 1080x1920 --faces "$T/faces.json" | grep -q '^OK' && ok "face clear of caption band" || bad "caption gate"
printf '[{"t":[0,6],"box":[0.1,0.1,0.8,0.8]}]' > "$T/faces_big.json"
python3 scripts/caption_placement.py --size 1080x1920 --faces "$T/faces_big.json" >/dev/null 2>&1 && bad "big face should FAIL" || ok "big face blocks captions"

echo "== effects"
python3 - "$T" <<'PY'
import json,sys
names=["teal-silhouette","comic-bubble","negative-flash","tracking-box","comic-panels",
       "newspaper","marker-circle","sign-behind-her","neon-script","whip-blur"]
eff=[{"name":n,"start":i*4.0,"end":i*4.0+1.0} for i,n in enumerate(names)]
json.dump({"fps":30,"captions":[[100,101]],"face_bands":[],"effects":eff},open(sys.argv[1]+"/fx.json","w"))
json.dump({"fps":30,"effects":eff[:9]},open(sys.argv[1]+"/fx_bad.json","w"))
PY
python3 scripts/effects_plan.py check --plan "$T/fx.json" | grep -q '^READY' && ok "all 10 effects READY" || bad "effects READY"
python3 scripts/effects_plan.py check --plan "$T/fx_bad.json" >/dev/null 2>&1 && bad "missing effect should FAIL" || ok "missing effect blocks"

echo "== sfx sync"
mkdir -p "$T/sfx"; : > "$T/sfx/whoosh.wav"
python3 - "$T" <<'PY'
import json,sys
d=sys.argv[1]
json.dump([{"t":1.0,"name":"cut"}],open(d+"/ev.json","w"))
json.dump([{"t":1.0,"file":d+"/sfx/whoosh.wav","kind":"sfx"}],open(d+"/cues.json","w"))
PY
python3 scripts/cue_sync.py check --events "$T/ev.json" --cues "$T/cues.json" --fps 30 --sfx-root "$T/sfx" | grep -q '^IN SYNC' && ok "cue in sync" || bad "cue sync"

echo "== recipes"
bash scripts/render.sh trim "$T/clip.mp4" "$T/t.mp4" 0 2 && ok "trim"
bash scripts/render.sh vertical "$T/clip.mp4" "$T/v.mp4" && ok "vertical 9:16"
bash scripts/render.sh loudnorm "$T/clip.mp4" "$T/ln.mp4" && ok "loudnorm"
bash scripts/render.sh freeze-check "$T/clip.mp4" >/dev/null && ok "freeze-check runs"

echo
echo "self-test: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
