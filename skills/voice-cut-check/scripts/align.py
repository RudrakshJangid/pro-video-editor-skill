#!/usr/bin/env python3
"""WhisperX forced alignment of a transcript -> accurate word timestamps [{w, s, e}].

  python align.py voice.wav transcript.json words.json --lang en [--device cuda|cpu]

The alignment model is downloaded per language and has its OWN license. Spanish uses an
Apache-2.0 one here; WhisperX's defaults for French, German and Italian are non-commercial (see NOTICE).
--align-model picks another one.
"""
import argparse
import json
import re

FREE_MODELS = {"es": "jonatasgrosman/wav2vec2-large-xlsr-53-spanish"}  # Apache-2.0; WhisperX's own is non-commercial
# The aligner can hand the pause after a word to its last letter: measured 0.5 to 1.8 s, against 0.3 s at most
# for a normal one. A stuck letter gets an ordinary length instead.
STUCK_LETTER, NORMAL_LETTER = 0.3, 0.15


def spoken(text: str) -> list[tuple[str, str]]:
    """[(word as written, word without punctuation)]. A period left in stretches its word into the next pause."""
    pairs = [(w, re.sub(r"[^\w'-]+", "", w).strip("'-")) for w in text.split()]
    return [(w, c) for w, c in pairs if c]


def to_words(aligned: list[dict], segments: list[dict]) -> list[dict]:
    """WhisperX segments with characters -> [{w, s, e}], pauses trimmed off and punctuation restored."""
    words = []
    for seg in aligned:
        letters = [[]]
        for c in seg["chars"]:
            if c["char"] == " ":
                letters.append([])
            else:
                letters[-1].append(c)
        letters = [x for x in letters if x]
        for i, w in enumerate(seg["words"]):
            s, e = w.get("start"), w.get("end")
            last = letters[i][-1].get("start") if len(letters) == len(seg["words"]) else None
            if e is not None and last is not None:
                e = round(last + NORMAL_LETTER, 3) if e - last > STUCK_LETTER else e
            words.append({"w": w["word"], "s": s, "e": e})
    written = [w for seg in segments for w, _ in spoken(seg["text"])]
    if len(written) == len(words):
        for w, text in zip(words, written):
            w["w"] = text
    return words


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("audio")
    p.add_argument("transcript")
    p.add_argument("out")
    p.add_argument("--lang", required=True)
    p.add_argument("--device", choices=["cuda", "cpu"], default="cuda")
    p.add_argument("--align-model", help="torchaudio pipeline or Hugging Face model id")
    a = p.parse_args()

    import whisperx

    with open(a.transcript, encoding="utf-8") as f:
        segments = json.load(f)
    clean = [{"start": s["start"], "end": s["end"], "text": " ".join(c for _, c in spoken(s["text"]))} for s in segments]
    audio = whisperx.load_audio(a.audio)
    name = a.align_model or FREE_MODELS.get(a.lang)
    model, meta = whisperx.load_align_model(language_code=a.lang, device=a.device, model_name=name)
    result = whisperx.align(clean, model, meta, audio, a.device, return_char_alignments=True)
    words = to_words(result["segments"], segments)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False, default=float)
    print(f"{len(words)} words aligned, {sum(w['s'] is None for w in words)} without timing")


if __name__ == "__main__":
    main()
