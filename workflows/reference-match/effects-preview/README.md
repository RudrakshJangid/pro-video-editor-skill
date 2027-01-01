# effects-preview — the 10 effects, running in a browser

A one-page **look check** for the ten mandatory effects (`../EFFECTS.md`, rule HR-6). Every effect
runs live here on a placeholder phone-selfie frame, so placement, timing and the caption band can be
judged before a single frame is rendered.

```bash
cd workflows/reference-match/effects-preview
python3 -m http.server 8080 --bind 0.0.0.0     # open http://localhost:8080
```

| File | What it is |
|---|---|
| `index.html` | all 10 effects as CSS/SVG scenes, one 9:16 card each, + replay buttons and a caption-band toggle. No CDN, no build step. |
| `placeholder-raw.jpg` | stand-in footage (720×1280 phone selfie) — replace it with a real frame of the user's video to judge the effects on the actual face. |
| `faces.json` | the face box used for the caption band below. |

## What this page is not

It is **not** the renderer. The delivered video is built from the recipes in `../EFFECTS.md`
(ffmpeg for 01/03/10, HyperFrames/alpha overlays for the rest), because those give grain, rim light,
halation and seekable frame-exact timing. The browser version is an approximation for approval.

## Caption band used here

```bash
python3 ../scripts/caption_placement.py --size 1080x1920 --faces faces.json --height 190
# → OK, band y 1240–1430 of 1920 (below the face, above the platform's bottom UI)
```

Five of the ten effects carry a caption in this preview, all inside that band — which is how HR-2 is
satisfied without guesswork. Swap `placeholder-raw.jpg` and re-run the command with the real face box
before applying the same band to a real edit.
