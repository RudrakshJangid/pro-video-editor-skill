#!/usr/bin/env bash
# Raw-footage editing recipes built on ffmpeg. Every command writes a new file.
#
#   render.sh trim     IN OUT START END            # cut a segment (re-encodes for frame accuracy)
#   render.sh speed    IN OUT FACTOR               # 0.5 = slow-mo, 2 = fast (audio follows)
#   render.sh vertical IN OUT                      # center-crop to 1080x1920 (9:16)
#   render.sh concat   OUT LIST.txt                # join clips listed as: file 'path'
#   render.sh captions IN OUT SUBS.ass             # burn ASS subtitles
#   render.sh loudnorm IN OUT                      # two-pass EBU R128: -14 LUFS, TP -1.5 dBTP
#   render.sh sfx      IN OUT CUES.tsv             # mix cues: "time_seconds<TAB>file" (file in assets/sfx)
#   render.sh freeze-check IN                      # report black / frozen stretches (HR-8)
#
# Requires ffmpeg on PATH (bootstrap.sh --tools-only installs it to ~/.local/bin).
set -euo pipefail

need() { command -v ffmpeg >/dev/null || { echo "ffmpeg missing: run ./bootstrap.sh --tools-only" >&2; exit 1; }; }
need

CMD="${1:-}"; shift || true
ENC=(-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart)

case "$CMD" in
  trim)
    in="$1"; out="$2"; s="$3"; e="$4"
    ffmpeg -hide_banner -loglevel error -y -i "$in" -ss "$s" -to "$e" "${ENC[@]}" "$out" ;;
  speed)
    in="$1"; out="$2"; f="$3"
    pts=$(awk -v f="$f" 'BEGIN{printf "%.6f", 1/f}')
    ffmpeg -hide_banner -loglevel error -y -i "$in" \
      -filter_complex "[0:v]setpts=${pts}*PTS[v];[0:a]atempo=${f}[a]" \
      -map "[v]" -map "[a]" "${ENC[@]}" "$out" ;;
  vertical)
    in="$1"; out="$2"
    ffmpeg -hide_banner -loglevel error -y -i "$in" \
      -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1" \
      "${ENC[@]}" "$out" ;;
  concat)
    out="$1"; list="$2"
    ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$list" "${ENC[@]}" "$out" ;;
  captions)
    in="$1"; out="$2"; subs="$3"
    ffmpeg -hide_banner -loglevel error -y -i "$in" -vf "ass=${subs}" "${ENC[@]}" "$out" ;;
  loudnorm)
    in="$1"; out="$2"
    m=$(ffmpeg -hide_banner -nostats -i "$in" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 \
        | sed -n '/^{/,/^}/p')
    get() { printf '%s' "$m" | python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
    ffmpeg -hide_banner -loglevel error -y -i "$in" -af \
      "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(get input_i):measured_TP=$(get input_tp):measured_LRA=$(get input_lra):measured_thresh=$(get input_thresh):offset=$(get target_offset):linear=true" \
      -c:v copy -c:a aac -b:a 192k "$out" ;;
  sfx)
    in="$1"; out="$2"; cues="$3"
    args=(-i "$in"); filt=""; labels=""; n=1
    while IFS=$'\t' read -r t file; do
      [ -z "${t:-}" ] && continue
      case "$file" in assets/sfx/*|*/assets/sfx/*) ;; *) echo "cue outside assets/sfx: $file" >&2; exit 1 ;; esac
      args+=(-i "$file")
      ms=$(awk -v t="$t" 'BEGIN{printf "%d", t*1000}')
      filt+="[${n}:a]adelay=${ms}|${ms},volume=0.9[s${n}];"
      labels+="[s${n}]"; n=$((n+1))
    done < "$cues"
    ffmpeg -hide_banner -loglevel error -y "${args[@]}" \
      -filter_complex "${filt}[0:a]${labels}amix=inputs=$((n)):normalize=0[a]" \
      -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k "$out" ;;
  freeze-check)
    in="$1"
    echo "-- black frames:"
    ffmpeg -hide_banner -nostats -i "$in" -vf blackdetect=d=0.5:pix_th=0.10 -an -f null - 2>&1 | grep -o 'black_start.*' || echo "   none"
    echo "-- frozen frames:"
    ffmpeg -hide_banner -nostats -i "$in" -vf freezedetect=n=-60dB:d=1 -an -f null - 2>&1 | grep -o 'freeze_start.*' || echo "   none" ;;
  *)
    sed -n '2,14p' "$0"; exit 2 ;;
esac
