---
name: voice-cut-check
description: Remove silences from a spoken recording with auto-editor and check that no word was clipped, using WhisperX forced-alignment timestamps. Use when cleaning narration, a podcast, a talking head or an interview, or when automatic silence removal is eating the ends of words. Not for sung lyrics.
---

# Voice cut check

```bash
S=<skill-dir>/scripts
python $S/transcribe.py voice.wav transcript.json --lang en
python $S/align.py voice.wav transcript.json words.json --lang en
auto-editor voice.wav --export v1 -o cuts.json --no-open
python $S/check_cuts.py cuts.json words.json
```

`check_cuts.py` exits 1 and lists every word that loses more than 0.05 s (`--tol`). When it is RED, raise
auto-editor's `--margin` or leave that cut out. Listen to the listed spots before deciding.

Pass `--device cpu` to the first two scripts without an NVIDIA GPU. For video input, give `check_cuts.py`
the video's `--fps`; audio-only timelines use 30.

## Setup

```bash
pip install faster-whisper whisperx
uv tool install auto-editor        # tested with 29.3.1
```

If transcription and alignment fight over CUDA libraries, give each its own virtual environment. That is
why they are two scripts.

## Why align at all

Transcription timestamps stretch words over the pauses around them, so they report clips that are not
there. On a 117 s recording with 153 words, 25 words fell on "silence" with faster-whisper timestamps and
1 with aligned ones.

## Limits

- **Model license.** The alignment model depends on the language. Spanish uses an Apache-2.0 model here
  (1.26 GB download). WhisperX's default for French, German and Italian is non-commercial (CC BY-NC 4.0):
  for paid work pass `--align-model` with one whose license fits. See `NOTICE`.
- On five Spanish recordings (3 voices, about 4.5 min, run on CPU) each Spanish model raised 1 false alarm on normal
  cuts, and both flagged every deliberately bad cut. Other languages were not measured.
- A very quiet recording makes auto-editor remove real speech. If most words show as clipped, normalize the
  volume first.
- A word missing from the transcript cannot be checked. Words without timing, often numbers, are listed
  as not checked and do not turn the result RED. If no word has timing, the script exits with an error.
- Do not use it for lyrics. On one song, alignment ran about 0.5 s late against the approved timing.
