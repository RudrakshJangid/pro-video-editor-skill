# Kinetic reference-style edit pipeline

Reusable renderer built for the 2026-12-29 HyperVisuals-style edit
(see `learnings/2026-12-29-hypervisuals-reference-style.md`).

Run from repo root (expects `work/` layout — create it if missing):

```bash
export PATH="$HOME/.local/bin:$PATH"
# deps: ffmpeg (imageio-ffmpeg), pillow, opencv-python-headless==4.10.0.84,
# mediapipe==0.10.21 (--no-deps), numpy, faster-whisper + local whisper-small
# fonts: work/fonts/{Anton-Regular,ArchivoBlack-Regular,Montserrat}.ttf
#        (sparse clone of google/fonts — see learnings)

# 1) tight clip: cut dead air + grade landscape source
ffmpeg -i work/raw/raw.mp4 -filter_complex "[0:v]trim=0:1.10,setpts=PTS-STARTPTS[v0];[0:v]trim=1.60,setpts=PTS-STARTPTS[v1];[0:a]atrim=0:1.10,asetpts=PTS-STARTPTS[a0];[0:a]atrim=1.60,asetpts=PTS-STARTPTS[a1];[v0][v1]concat=n=2:v=1:a=0,eq=saturation=1.18:contrast=1.07:brightness=0.015:gamma=1.02,unsharp=5:5:0.55:3:3:0.35,format=yuv420p[v];[a0][a1]concat=n=2:v=0:a=1[a]" -map "[v]" -map "[a]" -c:v libx264 -preset veryfast -crf 10 -c:a pcm_s16le -r 30 work/raw/tight.mp4

# 2) render vertical kinetic video (edit ELEMENTS/PUNCHES timings in the script
#    from faster-whisper word timestamps first!)
python3 scripts/kinetic-reference-edit/render_edit.py   # -> work/out/edit_video_only.mp4

# 3) music + SFX, then mix and mux
python3 scripts/kinetic-reference-edit/make_audio.py
ffmpeg -i work/raw/tight.mp4 -vn -c:a pcm_s16le -ar 44100 -ac 2 work/audio/voice.wav
ffmpeg -i work/audio/voice.wav -i work/audio/bgm.wav -i work/audio/sfx.wav \
  -filter_complex "[0:a][1:a][2:a]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9,alimiter=limit=0.95[a]" \
  -map "[a]" work/audio/final_mix.wav
ffmpeg -i work/out/edit_video_only.mp4 -i work/audio/final_mix.wav -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 160k -movflags +faststart work/out/FINAL.mp4
```

Adaptation checklist for a new clip: transcript word times → ELEMENTS list;
per-shot crop centres from frame inspection; back-word y≈160 for close-ups
(y≈540 only if subject is wide-shot like the reference); hero front words in
y≈1300–1700 zone; verify with extracted QC frames before delivery.
