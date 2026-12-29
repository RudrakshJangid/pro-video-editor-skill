#!/usr/bin/env python3
"""
audio_scan_vosk.py — word-level timings from a video/audio file, fully OFFLINE.

Why this exists: `audio_scan.py` in this folder uses faster-whisper, whose model weights
come from huggingface.co. This sandbox cannot reach huggingface.co, cdn-lfs.huggingface.co,
objects.githubusercontent.com or raw.githubusercontent.com (verified 2026-12-29, all 000) —
so any ASR path that needs those hosts is dead. Vosk's small English model IS reachable,
because it sits as a committed blob in a GitHub repo and `github.com` is on the allowlist:

    mkdir -p assets/asr && cd assets/asr
    git clone --depth 1 --filter=blob:none --sparse https://github.com/kercre123/vosk-models
    cd vosk-models && git sparse-checkout set vosk-model-small-en-us-0.15.zip   # 41 MB
    python3 -m venv /tmp/asr && /tmp/asr/bin/pip install vosk numpy             # pypi is allowed

    /tmp/asr/bin/python skills/edit-first-draft/scripts/audio_scan_vosk.py RAW.mp4 words.json

Output JSON: {"language":"en","dur_s":..,"words":[[start_s,end_s,word,conf],...],
              "phrases":[[start,end,"text"],...], "silences":[[start,end],...]}
Vosk timestamps are per-word and frame-accurate enough for caption syncing. It is a small
model: expect 5-15 % wrong words on accents/noisy rooms — READ the transcript and fix spellings
before putting words on screen. Never invent a word you did not hear in the audio.
"""
import json, os, subprocess, sys

if len(sys.argv) < 3:
    print(__doc__, file=sys.stderr); sys.exit(2)
src, out = sys.argv[1], sys.argv[2]
model_dir = os.environ.get("VOSK_MODEL", "/tmp/keep/vosk-model-small-en-us-0.15")
if not os.path.isdir(model_dir):
    z = model_dir + ".zip" if not model_dir.endswith(".zip") else model_dir
    if os.path.exists(os.path.join("/tmp/keep", "vosk-model-small-en-us-0.15.zip")):
        subprocess.run(["unzip", "-q", "-o", "/tmp/keep/vosk-model-small-en-us-0.15.zip",
                        "-d", "/tmp/keep"], check=True)
    else:
        print("vosk model missing - see this file's docstring for the fetch command", file=sys.stderr)
        sys.exit(1)

wav = "/tmp/_asr16k.wav"
subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", src,
                "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav], check=True)

from vosk import KaldiRecognizer, Model, SetLogLevel  # noqa: E402
SetLogLevel(-1)
model = Model(model_dir if os.path.isdir(model_dir) else "/tmp/keep/vosk-model-small-en-us-0.15")
rec = KaldiRecognizer(model, 16000)
rec.SetWords(True)

words = []
wf = open(wav, "rb")
wf.read(44)  # skip RIFF header
CH = 4000
while True:
    data = wf.read(CH)
    if not data:
        break
    if rec.AcceptWaveform(data):
        for w in json.loads(rec.Result()).get("result", []):
            words.append([round(w["start"], 3), round(w["end"], 3), w["word"].strip(), round(w["conf"], 3)])
for w in json.loads(rec.FinalResult()).get("result", []):
    words.append([round(w["start"], 3), round(w["end"], 3), w["word"].strip(), round(w["conf"], 3)])

dur = os.path.getsize(wav) / 32000.0
# group into caption-sized phrases: break on pause > 0.45 s or every 4 words
phrases, silences = [], []
cur = []
for i, w in enumerate(words):
    cur.append(w)
    nxt = words[i + 1] if i + 1 < len(words) else None
    if len(cur) >= 4 or (nxt and nxt[0] - w[1] > 0.45) or not nxt:
        phrases.append([cur[0][0], cur[-1][1], " ".join(x[2] for x in cur)])
        if nxt and nxt[0] - w[1] > 0.12:
            silences.append([cur[-1][1], nxt[0]])
        cur = []

json.dump({"language": "en", "dur_s": round(dur, 3), "n_words": len(words),
           "mean_conf": round(sum(w[3] for w in words) / max(1, len(words)), 3),
           "words": words, "phrases": phrases, "silences": silences},
          open(out, "w"), indent=1)
print(f"{len(words)} words, {len(phrases)} phrases, {dur:.1f}s, mean conf "
      f"{sum(w[3] for w in words)/max(1,len(words)):.2f} -> {out}")
print(" ".join(w[2] for w in words)[:900])
