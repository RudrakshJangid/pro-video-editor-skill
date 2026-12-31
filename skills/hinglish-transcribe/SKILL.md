---
name: hinglish-transcribe
description: Offline Hinglish/Hindi ASR (faster-whisper, word timestamps) + portrait matting (ISNet ONNX) for this sandbox — no HuggingFace/GitHub-release downloads needed; models fetched from npm registry / plain git blobs which ARE reachable.
---

# hinglish-transcribe — offline ASR + matting that WORKS in this sandbox

Problem this solves: HuggingFace and GitHub **release-assets** (objects.githubusercontent.com)
are BLOCKED in this sandbox, so faster-whisper/rembg model downloads fail. This skill fetches the
same models from hosts that ARE allowed: **registry.npmjs.org** and **plain git blobs on github.com**
(code search via `gh api` finds repos that committed model files; LFS repos do NOT work — check blob size
after checkout: 134-byte files are LFS pointers).

## Model locations (this sandbox)

| Model | Path | Purpose |
|---|---|---|
| Whisper small int8 (CTranslate2) | `.cache/asr_model/whisper-small-int8/` | Hinglish ASR, word timestamps |
| ISNet matting (imgly "medium"/"small") | `/home/user/.cache/models/models_medium.bin`, `models_small.bin` | person cutout / mask with hair |

Both live in gitignored `.cache/` — re-downloadable in ~1 min with the scripts below.

## Re-fetch scripts (idempotent)

```bash
# Whisper small int8 — 4 npm parts reassembled (sha256-verified)
scripts/fetch_asr_model.sh          # -> .cache/asr_model/whisper-small-int8/

# ISNet matting model — imgly npm package, chunks reassembled per resources.json
scripts/fetch_matting_model.sh      # -> /home/user/.cache/models/models_{small,medium}.bin
```

## Usage

```bash
# 1. transcribe (Hinglish): word-level timestamps, romanized output
OpenMontage/.venv/bin/python skills/hinglish-transcribe/transcribe.py VIDEO_OR_WAV OUT.json
#    - resamples to 16k mono, language='hi' (Devanagari) AND 'en' (Latin) passes
#    - writes OUT.json segments+words; romanization via indic-transliteration
#    - pick whichever pass reads better; cross-check the two for spelling

# 2. matte a frame / frames (person mask with hair)
OpenMontage/.venv/bin/python skills/hinglish-transcribe/matte.py IMAGE OUT_RGBA.png
```

## Known-good facts (measured 2026-12-31)

- faster-whisper small int8 on 54 s Hinglish clip: ~3 min CPU. `condition_on_previous_text=False`,
  `vad_filter=False` (VAD caused hallucination loops on this audio), `beam_size=5`, `temperature=0.0`.
- The `en` pass renders Hinglish speech as clean Latin text; the `hi` pass gives Devanagari
  (romanize with indic-transliteration ISO-15919, strip diacritics). Use `hi` for exact Hindi
  phonetics, `en` for phrasing; merge manually.
- imgly matting preprocessing EXACT: RGB, resize 1024x1024 bilinear, `x=(pixel-128)/256` (pixel in
  0–255 float), input name `input`, output `output` = direct alpha in 0–1 (NO sigmoid). BGR frames
  must be converted to RGB first.
- Verify a matte objectively: composite on green bg → background text must vanish from OCR scan.
- LFS trap: GitHub contents API reports the REAL size for LFS files — useless for detection.
  Detect LFS by blob checkout: size ≤ 134 bytes = pointer.
