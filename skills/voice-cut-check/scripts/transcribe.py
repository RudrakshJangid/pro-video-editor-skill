#!/usr/bin/env python3
"""faster-whisper transcript of a voice recording -> JSON [{start, end, text}].

  python transcribe.py voice.wav transcript.json --lang en [--model medium] [--device cuda|cpu]

Kept apart from align.py on purpose: loading ctranslate2 and torch's cuDNN in one process crashed on
Windows (cudnnGetLibConfig, error 127).
"""
import argparse
import json

p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
p.add_argument("audio")
p.add_argument("out")
p.add_argument("--lang", required=True, help="ISO code: en, es, fr...")
p.add_argument("--model", default="medium")
p.add_argument("--device", choices=["cuda", "cpu"], default="cuda")
a = p.parse_args()

from faster_whisper import WhisperModel  # noqa: E402  (after parsing, so --help needs no GPU stack)

model = WhisperModel(a.model, device=a.device, compute_type="int8_float16" if a.device == "cuda" else "int8")
segments = [{"start": s.start, "end": s.end, "text": s.text} for s in model.transcribe(a.audio, language=a.lang)[0]]
with open(a.out, "w", encoding="utf-8") as f:
    json.dump(segments, f, ensure_ascii=False)
print(f"{a.out}: {len(segments)} segments")
