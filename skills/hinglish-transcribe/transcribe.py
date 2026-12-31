#!/usr/bin/env python3
"""
transcribe.py — offline Hinglish ASR with word timestamps (no network at runtime).

Usage: python3 transcribe.py VIDEO_OR_AUDIO OUT.json
Model: .cache/asr_model/whisper-small-int8  (fetch with scripts/fetch_asr_model.sh)
Requires: faster-whisper, indic-transliteration (pip).
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import os

MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "..", "..", ".cache", "asr_model", "whisper-small-int8")


def to_16k_wav(src: str) -> str:
    out = tempfile.mktemp(suffix=".wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", out], check=True)
    return out


def devanagari_to_roman(text: str) -> str:
    """ISO-15919 romanization with common-styled diacritic stripping (Kya haal hai style)."""
    try:
        from indic_transliteration import sanscript
        from indic_transliteration.sanscript import transliterate
        roman = transliterate(text, sanscript.DEVANAGARI, sanscript.ISO)
    except Exception:
        return text
    replace = {"ā": "a", "ī": "i", "ū": "u", "ē": "e", "ō": "o", "ṭ": "t", "ḍ": "d",
               "ṇ": "n", "ḷ": "l", "ś": "sh", "ṣ": "sh", "ṅ": "n", "ñ": "n", "ṃ": "n",
               "ḥ": "h", "ṛ": "ri", "r̥": "ri", "â": "a", "ê": "e", "ô": "o", "û": "u", "â": "a"}
    for k, v in replace.items():
        roman = roman.replace(k, v).replace(k.upper(), v.upper())
    return roman


def run_pass(model, wav, lang, prompt):
    segments, _ = model.transcribe(wav, language=lang, task="transcribe", word_timestamps=True,
                                   vad_filter=False, condition_on_previous_text=False,
                                   beam_size=5, temperature=0.0, initial_prompt=prompt)
    out = []
    for seg in segments:
        out.append(dict(start=round(seg.start, 2), end=round(seg.end, 2), text=seg.text.strip(),
                        lp=round(seg.avg_logprob, 2),
                        words=[dict(w=w.word, s=round(w.start, 3), e=round(w.end, 3),
                                    p=round(w.probability, 2)) for w in seg.words]))
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out_path = sys.argv[1], sys.argv[2]
    if not os.path.isdir(MODEL_DIR):
        sys.exit("Model missing. Run: scripts/fetch_asr_model.sh")
    from faster_whisper import WhisperModel
    model = WhisperModel(MODEL_DIR, device="cpu", compute_type="int8", cpu_threads=6)
    wav = to_16k_wav(src)
    hi_prompt = ("Hinglish bol raha hai: content creator, influencer, phone, viral, "
                 "sustainable income, quality matters, camera, lighting")
    en_prompt = ("Hinglish speech: content creator, influencer, phone chahiye, viral, "
                 "sustainable income, quality matters, camera, lighting, setup")
    hi = run_pass(model, wav, "hi", hi_prompt)
    en = run_pass(model, wav, "en", en_prompt)
    os.unlink(wav)
    result = dict(
        hi=dict(segments=hi,
                roman=[dict(start=s["start"], end=s["end"], text=devanagari_to_roman(s["text"])) for s in hi]),
        en=dict(segments=en),
        note="Merge passes manually; 'hi' = exact Hindi phonetics (romanized), 'en' = clean Latin phrasing.",
    )
    with open(out_path, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
