# reference_effects/ — permanent effects toolkit

Learnt from the user's Google Drive reference video **"Copy styles"** (file ID
`11D_oI61gGD2fR-ngK2FDsJ2i0po48PBN`, 29.03s, 1080x1920) on 2026-12-31, at the user's request:
*"is video ma boht sre effects batao hai jo tum use karo ab sa meri raw videos ma"*.

## Contents

| Path | What it is |
|------|------------|
| `EFFECTS_LIBRARY.md` | **The 10 effect recipes** — exact verified commands, parameters, QA notes |
| `demo_all10_effects.mp4` | Verified demo: all 10 effects on synthetic footage (24.6s) |
| `effects_tools/make_assets.py` | PNG asset generators (bubble, neon, marker stages, comic panel, halftone, newspaper page, textcard/sign, beige dotted bgcard) |
| `effects_tools/cutout_teal.py` | Subject cutout (rembg) + flat teal silhouette fill; per-frame video cutout for "sign behind" |
| `effects_tools/track_box.py` | Face/blob tracking → ffmpeg `sendcmd` file → renders the tracking-box effect |
| `effects_tools/apply_whip.sh` | Whip-blur transition builder (dblur + xfade slideleft) |
| `effects_tools/apply_sign_behind.sh` | Sign-behind-her compositor (bg → sign → subject cutout) |
| `effects_tools/data/haarcascade_frontalface_default.xml` | OpenCV face detector data (OpenCV 4.x, committed) |
| `fonts/` | 7 free-font families committed for reproducible renders (see `fonts/LICENSES.md`) |

## Quick start (any future chat)

```bash
./scripts/bootstrap.sh                 # restore ffmpeg etc.
OpenMontage/.venv/bin/python -m pip install rapidocr-onnxruntime "opencv-python-headless<5"   # only for QA/OCR/tracking
cd reference_effects
python3 effects_tools/make_assets.py bubble "YOUR TEXT" bubble.png
ffmpeg ...                             # recipes in EFFECTS_LIBRARY.md
```

## Rule of use

Apply these effects to the user's raw videos **without changing the user's content, style, or script**;
assets carry the user's own words. Before showing any render, run the whole-video self-review from
`../REVIEW_RULES.md` (7 checks) and fix mistakes before delivery.

Raw reference video stays at `google_drive/Copy styles` (git-ignored, not committed).
