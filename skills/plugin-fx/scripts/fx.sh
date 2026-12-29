#!/usr/bin/env bash
# plugin-fx — the looks & motion effects of the big AE/Resolve plugin suites,
# rebuilt as FFmpeg filtergraphs so they run headless in this workspace.
#
#   fx.sh list
#   fx.sh apply <preset> <in.mp4> <out.mp4> [opts]
#   fx.sh overlay <base> <overlay> <out.mp4> [opts]
#   fx.sh xfade <a.mp4> <b.mp4> <out.mp4> [transition] [opts]
#
# opts: --start S      seconds into the clip where the effect begins (default 0)
#       --duration S   how long it lasts (default = rest of clip)
#       --strength F   0.25 / 0.5 / 1 / 2 multiplier on the preset (default 1)
#       --rate N       output frame rate (default = source rate)
#       --crf N        output quality (default 18)
#       --blend M      overlay blend: screen|lighten|addition|softlight (default screen)
#       --no-audio     drop audio
#
# Everything here is plain ffmpeg: no plugin, no GPU, no license. Verified with
# ffmpeg n9.0.2 on a 640x360/30fps clip; every preset in `list` renders clean.
set -uo pipefail

export PATH="$HOME/.local/bin:$PATH"
command -v ffmpeg >/dev/null || { echo "ffmpeg missing - run ./scripts/bootstrap.sh" >&2; exit 1; }
awk_() { awk "BEGIN{printf \"%s\", $1}"; }
dur_of() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
w_of()   { ffprobe -v error -select_streams v:0 -show_entries stream=width  -of csv=p=0 "$1"; }
h_of()   { ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$1"; }
rate_of(){ ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$1" | head -n1; }
has_audio() { [ -n "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$1" | head -n1)" ]; }

MODE=""; PRESET=""; IN=""; IN2=""; OV=""; OUT=""
START=""; DUR=""; STR="1"; RATE=""; CRF="18"; AUDIO=1; TRANS="fade"; BLEND="screen"

usage() { sed -n '2,20p' "$0"; }

while [ $# -gt 0 ]; do
  case "$1" in
    list|apply|overlay|xfade) MODE="$1" ;;
    -p|--preset) PRESET="$2"; shift ;;
    -s|--start) START="$2"; shift ;;
    -d|--duration) DUR="$2"; shift ;;
    --strength) STR="$2"; shift ;;
    --rate) RATE="$2"; shift ;;
    --crf) CRF="$2"; shift ;;
    --blend) BLEND="$2"; shift ;;
    --no-audio) AUDIO=0 ;;
    -t|--transition) TRANS="$2"; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "unknown flag $1" >&2; exit 1 ;;
    *) case "$MODE" in
         apply)   if   [ -z "$PRESET" ]; then PRESET="$1"
                  elif [ -z "$IN" ];      then IN="$1"
                  else OUT="$1"; fi ;;
         overlay) if   [ -z "$IN" ];  then IN="$1"
                  elif [ -z "$OV" ];  then OV="$1"
                  else OUT="$1"; fi ;;
         xfade)   if   [ -z "$IN" ];  then IN="$1"
                  elif [ -z "$IN2" ]; then IN2="$1"
                  elif [ -z "$OUT" ]; then OUT="$1"
                  else TRANS="$1"; fi ;;
         *)       IN="$1" ;;
       esac ;;
  esac
  shift
done

if [ "$MODE" = list ]; then
  cat <<'EOF'
GRADES (Magic Bullet Looks / Mojo / Continuum Stylize)
  cine-teal        teal shadows + orange highlights, film contrast
  cine-warm        amber print look, lifted blacks, fine grain
  cine-night       cold moody night, crushed blacks
  clean-corp       denoise + skin-safe neutral, rescues phone raw
  bleach           high-contrast desaturated (Fincher outdoor look)
  vintage-16mm     warmth + vignette + grain + frame blend
  korean-drama     soft, low-contrast, pastel skin

GLOW / LIGHT (Sapphire S_Glow/S_Bloom, aescripts Deep Glow, Continuum Light)
  glow-soft        single-pass bloom
  deep-glow        3-stage perceptual glow (Deep Glow workflow)
  light-rays       highlights pulled into streaks
  lens-flare-wash  screen-blown highlight wash for backlit shots

GLITCH / STYLIZED (Glitchify, Sapphire S_Physical, Continuum Pixels)
  rgb-split        chromatic aberration / channel offset
  datamosh         blocky compression-artefact look
  vhs              tape look: chroma bleed, noise, field smear
  broken-signal    aggressive channel jump + noise

MOTION (Shooter Suite, ReTimer, Continuum)
  slowmo-2x        optical-flow 2x slow
  slowmo-4x        4x slow (clean footage only)
  shutter-180      180-degree-shutter motion blur
  film-blend       24-on-60 cadence look
  stabilize        deshake handheld raw
  sharpen-up       2x lanczos upscale + unsharp
  speedramp        fast-in / slow-out time ramp
EOF
  exit 0
fi

[ -n "$IN" ] && [ -n "$OUT" ] || { usage; exit 1; }
[ -f "$IN" ] || { echo "no such input: $IN" >&2; exit 1; }
[ "$MODE" != overlay ] || [ -f "${OV:-}" ] || { echo "no such overlay: ${OV:-}" >&2; exit 1; }
[ "$MODE" != xfade ]   || [ -f "${IN2:-}" ] || { echo "no such input2: ${IN2:-}" >&2; exit 1; }

SRC_DUR=$(dur_of "$IN"); W=$(w_of "$IN"); H=$(h_of "$IN")
RATE_NUM=$(awk_ "split(\"$(rate_of "$IN")\",a,\"/\"); (a[2]>0? a[1]/a[2] : a[1])")
[ -n "$RATE" ] || RATE=$(awk_ "int(${RATE_NUM:-30}+0.5)")
[ "${RATE:-0}" -ge 1 ] 2>/dev/null || RATE=30
S="$STR"

ENC=(-loglevel error -nostdin -y -crf "$CRF" -preset veryfast -pix_fmt yuv420p)
[ "$AUDIO" = 1 ] && ENC+=(-c:a aac -b:a 192k) || ENC+=(-an)

# ---------------------------------------------------------------- overlay mode
if [ "$MODE" = overlay ]; then
  S0="${START:-0}"; D0="${DUR:-1.5}"
  FIN=$(awk_ "$D0*0.35"); FOUT=$(awk_ "$D0*0.4"); STOUT=$(awk_ "$D0*0.6"); OP=$(awk_ "0.85*$S")
  echo ">> overlay [$BLEND] t=${S0}s dur=${D0}s -> ${W}x${H}"
  ffmpeg -nostdin -y -loglevel error -i "$IN" -stream_loop -1 -i "$OV" -filter_complex \
"[1:v]fps=${RATE},scale=${W}:${H},setsar=1,trim=duration=${D0},setpts=PTS-STARTPTS,format=yuv420p,fade=t=in:st=0:d=${FIN},fade=t=out:st=${STOUT}:d=${FOUT},tpad=start_mode=add:start_duration=${S0}:color=black,trim=duration=${SRC_DUR},setpts=PTS-STARTPTS[ov];
 [0:v]fps=${RATE},scale=${W}:${H},setsar=1,format=yuv420p[bs];
 [bs][ov]blend=all_mode=${BLEND}:all_opacity=${OP},format=yuv420p[outv]" \
    -map "[outv]" $(has_audio "$IN" && echo '-map 0:a' || echo '-an') "${ENC[@]}" "$OUT" || exit 1
  echo "   -> $OUT"; exit 0
fi

# ---------------------------------------------------------------- xfade mode
if [ "$MODE" = xfade ]; then
  D1=$(dur_of "$IN"); DD="${DUR:-0.6}"; OFF=$(awk_ "$D1-$DD")
  echo ">> xfade [$TRANS] offset=${OFF}s dur=${DD}s"
  GRAPH="[0:v]fps=${RATE},scale=${W}:${H},setsar=1,format=yuv420p[a];
[1:v]fps=${RATE},scale=${W}:${H},setsar=1,format=yuv420p[b];
[a][b]xfade=transition=${TRANS}:duration=${DD}:offset=${OFF},format=yuv420p[outv]"
  MAPS=(-map "[outv]")
  if has_audio "$IN" && has_audio "$IN2"; then
    GRAPH="${GRAPH};
[0:a][1:a]acrossfade=d=${DD}[outa]"; MAPS+=(-map "[outa]")
  elif has_audio "$IN"; then MAPS+=(-map "0:a")
  else MAPS+=(-an); fi
  ffmpeg -nostdin -y -i "$IN" -i "$IN2" -filter_complex "$GRAPH" "${MAPS[@]}" "${ENC[@]}" "$OUT" || exit 1
  echo "   -> $OUT"; exit 0
fi

# ---------------------------------------------------------------- preset table
VF=""; GLO=""; SLOW=""
case "${PRESET:-}" in
  cine-teal)
    a=$(awk_ "-0.06*$S"); b=$(awk_ "0.07*$S"); c=$(awk_ "0.05*$S"); d=$(awk_ "-0.04*$S"); u=$(awk_ "0.6*$S")
    VF="curves=preset=medium_contrast,eq=contrast=1.06:saturation=0.94:gamma=0.98,colorbalance=rs=${a}:bs=${b}:rm=${c}:gm=0.01:bm=${d}:rh=0.03:bh=-0.02,unsharp=5:5:${u}" ;;
  cine-warm)
    n=$(awk_ "6*$S")
    VF="curves=master='0/0.04 0.25/0.28 0.75/0.78 1/1':red='0/0 0.5/0.55 1/1':blue='0/0 0.5/0.45 1/0.94',eq=saturation=0.92:contrast=1.04,colorbalance=rm=0.05:bm=-0.03,noise=alls=${n}:allf=u,vignette=PI/5" ;;
  cine-night)
    h=$(awk_ "6*$S"); n=$(awk_ "8*$S")
    VF="curves=master='0/0 0.25/0.18 0.75/0.7 1/0.97',eq=saturation=0.8:contrast=1.12,colorbalance=rs=-0.04:bs=0.06:rh=-0.02:bh=0.04,hue=h=${h},noise=alls=${n}:allf=u" ;;
  clean-corp)
    u=$(awk_ "0.5*$S")
    VF="nlmeans=s=3.5:p=9:r=5,eq=contrast=1.05:brightness=0.02:saturation=1.05:gamma=1.02,unsharp=5:5:${u}:5:5:0.3,colorbalance=rm=0.01:bm=0.01" ;;
  bleach)
    ct=$(awk_ "1+0.28*$S"); sa=$(awk_ "1-0.55*$S")
    VF="eq=contrast=${ct}:saturation=${sa},curves=preset=increase_contrast,unsharp=5:5:1.0" ;;
  vintage-16mm)
    n=$(awk_ "14*$S"); sa=$(awk_ "1-0.18*$S"); op=$(awk_ "0.18*$S")
    VF="curves=master='0/0.05 0.5/0.52 1/0.95':blue='0/0.06 1/0.9',eq=saturation=${sa}:contrast=1.05,noise=alls=${n}:allf=u,vignette=PI/4,tblend=all_mode=normal:all_opacity=${op}" ;;
  korean-drama)
    VF="eq=contrast=0.95:brightness=0.03:saturation=1.04:gamma=1.04,curves=master='0/0.03 0.5/0.55 1/1',colorbalance=rm=0.02:bm=0.02,nlmeans=s=2.5:p=7,smartblur=lr=0.4:ls=-0.5" ;;
  glow-soft)  GLO="soft" ;;
  deep-glow)  GLO="deep" ;;
  light-rays) GLO="rays" ;;
  lens-flare-wash) GLO="wash" ;;
  rgb-split)
    r=$(awk_ "8*$S"); v=$(awk_ "2*$S")
    VF="rgbashift=rh=${r}:bh=-${r}:rv=${v}:bv=-${v}" ;;
  datamosh)
    k=$(awk_ "int(2+4*$S)")
    VF="scale=iw/${k}:ih/${k}:flags=neighbor,scale=iw*${k}:ih*${k}:flags=neighbor,rgbashift=rh=3:bh=-3" ;;
  vhs)
    n=$(awk_ "18*$S"); sa=$(awk_ "1+0.25*$S")
    VF="tmix=frames=3:weights='1 3 1',noise=alls=${n}:allf=t+u,hue=s=${sa},eq=contrast=1.12:saturation=1.1,drawgrid=w=iw:h=3:thickness=1:color=black@0.22,gradfun" ;;
  broken-signal)
    r=$(awk_ "14*$S"); n=$(awk_ "26*$S"); sa=$(awk_ "1+0.35*$S")
    VF="rgbashift=rh=${r}:bh=-${r}:gh=2:rv=4:bv=-4,noise=alls=${n}:allf=t+u,eq=saturation=${sa}" ;;
  slowmo-2x) SLOW="2.0" ;;
  slowmo-4x) SLOW="4.0" ;;
  shutter-180) VF="tmix=frames=$(awk_ "int(2+2*$S)"):weights='1 2 1'" ;;
  film-blend) VF="tblend=all_mode=average" ;;
  stabilize) VF="deshake=rx=16:ry=16:edge=clamp:blocksize=16" ;;
  sharpen-up)
    u=$(awk_ "1.0*$S"); u2=$(awk_ "0.4*$S")
    VF="scale=iw*2:ih*2:flags=lanczos,unsharp=5:5:${u}:5:5:${u2},smartblur=lr=1:ls=-0.3" ;;
  speedramp) VF="setpts=PTS*(0.55+0.9*T/${SRC_DUR}),fps=${RATE}" ;;
  "") echo "no preset given (see: fx.sh list)" >&2; exit 1 ;;
  *) echo "unknown preset: $PRESET (see: fx.sh list)" >&2; exit 1 ;;
esac

# ---------------------------------------------------------------- glow family
if [ -n "$GLO" ]; then
  case "$GLO" in
    soft) GRAPH="[0:v]split=2[a][b];[b]gblur=sigma=$(awk_ "18*$S"),curves=master='0/0 0.5/0.34 1/1'[b1];[a][b1]blend=all_mode=screen:all_opacity=$(awk_ "0.30*$S")[outv]" ;;
    deep) GRAPH="[0:v]split=4[a][b][c][d];[b]gblur=sigma=$(awk_ "8*$S")[b1];[c]gblur=sigma=$(awk_ "24*$S"),curves=master='0/0 0.5/0.38 1/1'[c1];[d]gblur=sigma=$(awk_ "52*$S"),curves=master='0/0 0.25/0.12 1/0.95'[d1];[a][b1]blend=all_mode=screen:all_opacity=$(awk_ "0.24*$S")[s1];[s1][c1]blend=all_mode=screen:all_opacity=$(awk_ "0.20*$S")[s2];[s2][d1]blend=all_mode=screen:all_opacity=$(awk_ "0.16*$S")[outv]" ;;
    rays) GRAPH="[0:v]split=2[a][b];[b]gblur=sigma=$(awk_ "4*$S"),convolution=0m='-1 0 1 -2 0 2 -1 0 1',gblur=sigma=$(awk_ "28*$S"),eq=brightness=0.05[b1];[a][b1]blend=all_mode=screen:all_opacity=$(awk_ "0.55*$S")[outv]" ;;
    wash) GRAPH="[0:v]split=2[a][b];[b]gblur=sigma=$(awk_ "40*$S"),eq=brightness=0.08:saturation=1.2,curves=master='0/0 0.6/0.3 1/1'[b1];[a][b1]blend=all_mode=screen:all_opacity=$(awk_ "0.18*$S")[outv]" ;;
  esac
  echo ">> apply $PRESET (strength $S)"
  ffmpeg -nostdin -y -loglevel error -i "$IN" -filter_complex "$GRAPH" \
    -map "[outv]" $(has_audio "$IN" && echo '-map 0:a' || echo '-an') "${ENC[@]}" "$OUT" || exit 1
  echo "   -> $OUT"; exit 0
fi

# ---------------------------------------------------------------- time remap
if [ -n "$SLOW" ]; then
  T1=$(awk_ "1/$SLOW"); AF="atempo=${T1}"
  [ "$(awk_ "$T1<0.5")" = "1" ] && AF="atempo=0.5,atempo=$(awk_ "$T1/0.5")"
  OFPS=$(awk_ "${RATE_NUM:-30}*$SLOW")
  echo ">> apply $PRESET (${SLOW}x slower, optical flow @ ${OFPS})"
  if has_audio "$IN"; then
    ffmpeg -nostdin -y -loglevel error -i "$IN" -filter_complex \
"[0:v]minterpolate=fps=${OFPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=${SLOW}*PTS,fps=${RATE}[outv];
 [0:a]${AF}[outa]" -map "[outv]" -map "[outa]" "${ENC[@]}" "$OUT" || exit 1
  else
    ffmpeg -nostdin -y -loglevel error -i "$IN" \
      -vf "minterpolate=fps=${OFPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=${SLOW}*PTS,fps=${RATE}" \
      -an "${ENC[@]}" "$OUT" || exit 1
  fi
  echo "   -> $OUT"; exit 0
fi

# ---------------------------------------------------------------- plain chain
echo ">> apply $PRESET (strength $S)${START:+ from ${START}s}${DUR:+ for ${DUR}s}"
if [ -n "$START" ] || [ -n "$DUR" ]; then
  S0="${START:-0}"; E=$(awk_ "$S0 + ${DUR:-$SRC_DUR}")
  ffmpeg -nostdin -y -loglevel error -i "$IN" -filter_complex \
    "[0:v]split=2[base][fx];[fx]${VF}[fx1];[base][fx1]overlay=enable='between(t,${S0},${E})':eof_action=pass[outv]" \
    -map "[outv]" $(has_audio "$IN" && echo '-map 0:a' || echo '-an') "${ENC[@]}" "$OUT" || exit 1
else
  ffmpeg -nostdin -y -loglevel error -i "$IN" -vf "$VF" -map 0:v $(has_audio "$IN" && echo '-map 0:a' || echo '-an') "${ENC[@]}" "$OUT" || exit 1
fi
echo "   -> $OUT"
