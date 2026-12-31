#!/usr/bin/env python3
"""
audio.py — voice (user's selected segments, no speed change) + synthesized SFX at ref onsets.
Output: .cache/build_raw1/audio.wav (29.03s, 44.1k stereo)
"""
from __future__ import annotations

import os
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUTD = os.path.join(ROOT, ".cache", "build_raw1")
SRC_WAV = os.path.join(ROOT, ".cache", "ref_analysis", "raw.wav")  # 22050 mono (from raw1.mp4)

SR = 44100
TOTAL = 29.10

def load_src():
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", SRC_WAV, "-ar", str(SR), "-ac", "1",
                    os.path.join(OUTD, "raw_44k.wav")], check=True)
    w = wave.open(os.path.join(OUTD, "raw_44k.wav"))
    n = w.getnframes()
    data = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768.0
    w.close()
    return data

SEGMENTS = [  # (src_start, src_end, render_offset)
    (0.00, 7.58, 0.00),
    (7.82, 13.90, 7.78),
    (15.32, 18.72, 14.06),
    (19.42, 23.80, 17.66),
    (23.80, 27.10, 22.24),
    (27.76, 31.08, 25.74),
]

def place_voice(src):
    out = np.zeros(int(TOTAL * SR), np.float32)
    for s0, s1, off in SEGMENTS:
        i0, i1 = int(s0 * SR), int(s1 * SR)
        seg = src[i0:i1]
        o = int(off * SR)
        seg = seg[:max(0, len(out) - o)]
        out[o:o + len(seg)] += seg
    # gentle fades at boundaries to avoid clicks
    return out

def env_noise(dur, f_lo=300, f_hi=3000, amp=0.5):
    n = int(dur * SR)
    noise = np.random.default_rng(7).standard_normal(n)
    # crude bandpass via fft
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    mask = (freqs > f_lo) & (freqs < f_hi)
    spec[~mask] = 0
    noise = np.fft.irfft(spec, n)
    noise = noise / (np.abs(noise).max() + 1e-9)
    env = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return noise * env * amp

def click(amp=0.35, dur=0.05):
    n = int(dur * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * 900 * t) * np.exp(-t * 60)
    nz = np.random.default_rng(3).standard_normal(n) * np.exp(-t * 90) * 0.4
    return (body + nz) * amp

def scribble(dur=0.77, amp=0.30):
    n = int(dur * SR)
    noise = np.random.default_rng(11).standard_normal(n)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    spec[(freqs < 1000) | (freqs > 6000)] = 0
    noise = np.fft.irfft(spec, n)
    noise = noise / (np.abs(noise).max() + 1e-9)
    # scrubbing envelope
    env = (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 3.3 * np.arange(n) / SR)))
    return noise * env * amp * np.sin(np.linspace(0, np.pi, n)) ** 0.5

def whoosh(dur=0.35, amp=0.5):
    n = int(dur * SR)
    noise = np.random.default_rng(5).standard_normal(n)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1 / SR)
    mask = freqs > 1800
    spec[mask] = 0
    noise = np.fft.irfft(spec, n)
    noise = noise / (np.abs(noise).max() + 1e-9)
    env = np.hanning(n) ** 1.2
    return noise * env * amp

def main():
    src = load_src()
    voice = place_voice(src)
    sfx = np.zeros_like(voice)

    def put(sig, t):
        i = int(t * SR)
        j = min(len(voice), i + len(sig))
        sfx[i:j] += sig[:j - i]

    # SFX at reference onset moments
    put(click(0.5), 2.13)                     # negative flash
    put(scribble(), 8.73)                     # marker circle
    for tw in (17.80, 18.73, 19.23, 20.20, 21.43):
        put(whoosh(), tw)                     # whip blurs
    for tp in (0.30, 0.85, 1.45, 1.70, 2.33, 2.60, 3.00, 3.30, 3.40, 4.40, 4.90, 5.13, 5.30,
               6.00, 6.40, 6.90, 7.10, 7.50, 7.63, 7.76, 7.89, 8.06, 8.23, 9.80,
               22.33, 22.40, 22.50, 22.60):
        put(click(0.22, 0.04), tp)

    mix = voice * 1.0 + sfx * 0.9
    peak = np.abs(mix).max()
    if peak > 0.98:
        mix = mix / peak * 0.98
    # tail fade
    fade = int(0.08 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    stereo = np.stack([mix, mix], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    w = wave.open(os.path.join(OUTD, "audio.wav"), "wb")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
    w.close()
    print("audio.wav written", pcm.shape, "peak", round(float(np.abs(mix).max()), 2))

if __name__ == "__main__":
    main()
