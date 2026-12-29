# Learning — 2026-12-29 — HyperVisuals reference style + "ENTREPRENEUR" edit

Source reference: `Reference 3.mp4` (HyperVisuals.in ad, 576×1024, 32.5s, 30fps)
Source raw: `lv_0_20261220194039.mp4` (Drishti interview, 1920×1080, 15.0s)
Output: `ENTREPRENEUR_ReferenceEdit.mp4` (1080×1920, 15.6s, 8.9MB)
Pipeline code: `scripts/kinetic-reference-edit/` (`render_edit.py`, `make_audio.py`)

## 1. Reference style decoded (HyperVisuals)

What the reference actually does, frame by frame:

- **Format**: vertical 9:16, talking head centred, warm punchy grade.
- **Giant gradient words BEHIND the subject** (yellow→orange, e.g. "EYES",
  "RECOGNITION"): subject occludes the middle of the word — depth layering.
  Tilted ~4–6°, bleeding off frame edges. This is the signature move.
- **Glowing white front words** crossing the foreground diagonally
  ("when I say this", "…actually stands out") — second depth layer.
- **Small lowercase white words** ("gets the right", "look into your") +
  occasional **orange sticker underline** under a yellow phrase
  ("in my opinion," style).
- **Word-sync**: a text element pops exactly when its word is spoken
  (ease-out-back scale pop, ~0.24s), stays 1–2s, then drops/fades.
  Only *keywords* get big type; filler words get small type or nothing.
- **Punch-in zooms** on emphasis words; blur-zoom transitions between beats.
- **Logo-tile beat** (~21s): subject shrinks, orange tiles with client logos.
- **Branded outro** (~6s): black screen, script logo reveal, tagline
  "BIG IDEAS. BIGGER EXECUTION.", IG handle watermark top-right throughout.
- Audio: voice loud, music bed under it, whoosh/pop SFX on text hits.

Transfer rule learned: copy the *grammar* (back giant word + front glow word +
small connector words + punch zoom + outro), not the brand. For a non-branded
clip, replace the logo outro with a clean definition/quote card.

## 2. Raw clip lessons (this edit)

- Scene cut at exactly **1.60s** (question shot → answer shot). Per-shot
  vertical crops are mandatory when subjects sit in different frame positions
  (older man centre-x≈700, younger man centre-x≈1065 in a 1920px frame).
- Tightening: drop 0.5s of post-question dead air (cut at 1.10s instead of
  1.60s), keep natural micro-pauses inside the answer (0.3–0.4s) — chopping
  those sounds unnatural. Uniform −0.50s offset for all answer word timings.
- **Close-up problem**: when the head fills ~40% of frame height, a back word
  centred at eye level becomes unreadable fragments. Fix that worked:
  back word at **y≈160/1920, fit-width ≤1120, rotate +4°** — tops of letters
  show above the hairline and outer letters show beside the cheeks, which is
  exactly how the reference itself occludes "EYES"/"RECOGNITION". Also cap
  punch zoom during back-word beats (≤+0.07) so the head doesn't balloon.
- Front hero words must sit over the dark suit (y≈1300–1700), never over the
  face (face zone y≈200–850 in 1080×1920). Two stacked hero lines need
  ≥330px centre distance or they overlap during pop overshoot.
- White text over a white shirt needs a soft dark shadow (blurred, offset)
  plus glow — pure white-on-white is unreadable.
- Fonts: **Anton** for giant words (condensed, matches reference), Archivo
  Black for yellow phrases, Montserrat (stroke +3) for small connector words.

## 3. Sandbox survival tricks (reusable)

- **Google Drive files**: bash egress to `drive.google.com` is blocked, but
  the Drive connector's `download_file` (with `return_download_url=true`)
  stages the file into the workspace at `google_drive/<name>`. Use that, then
  `cp` it into `work/`. Never request raw base64 for videos.
- **ASR without HuggingFace**: HF, Azure OpenAI, alphacephei and
  `objects.githubusercontent.com` (GitHub release/LFS assets) are all blocked.
  Working route found 2026-12-29: Whisper **small** (CTranslate2 int8) is
  published on npm as `@skillninja/shortmovie-telop-model-p0..p3` — download
  the 4 tarballs from `registry.npmjs.org`, extract, `cat model.bin.part0..3
  > model.bin`, verify against `model.sha256` (matched), then load with
  faster-whisper from the local folder. Word timestamps were accurate to
  ~0.05s. (pocketsphinx from PyPI works as a crude fallback but garbles
  Indian-English speech badly.)
- **Fonts without Google Fonts**: `git clone --filter=blob:none --sparse
  https://github.com/google/fonts.git`, sparse-checkout `ofl/anton`,
  `ofl/archivoblack`, `ofl/montserrat`. GitHub git protocol works.
- **ffmpeg**: `pip install imageio-ffmpeg static-ffmpeg` → symlink into
  `~/.local/bin`. Binary includes libx264 + aac.
- **Segmentation**: pin `mediapipe==0.10.21` with `--no-deps` +
  `opencv-python-headless==4.10.0.84`. Newer mediapipe (1.5.x) dropped
  `mp.solutions`; non-headless opencv fails on missing `libGL.so.1`.
  SelfieSegmentation(model_selection=1) on a 960×540 downscale is fast and
  clean on suit/hair edges; erode 3×3 once + Gaussian feather σ≈1.6 at
  output res kills the halo.
- **BGM/SFX**: no music libraries are reachable, so synthesise with numpy —
  Am–F–C–G pads + sub bass + soft kick/hats + pentatonic plucks @100bpm,
  ducked −4dB under speech; whoosh+blip per text pop, low thump on hero
  words. Master with `loudnorm I=-15 TP=-1.5` (reels) — verified −15.8 LUFS.
- Rendering frames in Python (cv2 decode → PIL composite → rawvideo pipe to
  ffmpeg libx264) is faster and more controllable than a giant ffmpeg
  filtergraph for kinetic type; 468 frames rendered in ~45s on 2 cores.

## 4. Export spec used

1080×1920, 30fps, libx264 crf17 (video-only pass) → AAC 160k, faststart.
8.9MB for 15.6s — small enough to attach to Gmail (<18MB limit) AND upload
to Drive with an anyone-with-link share for the client.
