---
name: poster-frame
description: Choose the best frame of a finished mp4 and bake it in as frame 0, so the preview on WhatsApp, Slack, X, Discord and most players shows that frame instead of a black fade or an empty intro. Keeps duration, frame count and audio, and checks them. Use as the last delivery step of a short, promo, music video or client video.
---

# Poster frame

Many players and chat previews show the first frame of a video and ignore embedded cover art. The control
that is left is to make frame 0 the poster. At 30 fps it lasts 1/30 s, so it goes unnoticed in playback.

This does not replace a YouTube custom thumbnail. It covers the places where you cannot upload one.

## 1. Look at candidates

```bash
python <skill-dir>/scripts/bake_poster.py final.mp4 --candidates 2.0,6.0,12.0
```

Open the images. Choose a settled moment: text fully in, no transition, no half-built graphic.

## 2. Bake

```bash
python <skill-dir>/scripts/bake_poster.py final.mp4 --at 6.0
```

Writes `final.poster.mp4` and `final.poster.jpg`. The input is left alone; files from an
earlier bake with those names are overwritten. The video is re-encoded once
(libx264, `--crf 18`) and the audio is copied. If frame count, audio or duration drift, the result is
discarded and the script exits with an error.

Do it last. Any later render needs a new bake.

## Limits

- One extra generation of compression. Keep your master.
- The output is always 8-bit H.264 yuv420p. Do not run it on an HDR or 10-bit master.
- Each app decides its own preview and can change it. Send yourself one file to check.
