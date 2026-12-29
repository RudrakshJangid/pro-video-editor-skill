#!/usr/bin/env python3
"""Synthesize subtle corporate BGM (Am-F-C-G @100bpm) + pop/whoosh SFX.
Copyright-free: everything generated with numpy. BGM ducked under speech."""
import numpy as np

SR = 44100
DUR = 15.60
N = int(SR*DUR)
rng = np.random.default_rng(7)
t = np.arange(N)/SR

def add(dst, sig, start_s, gain=1.0, pan=0.5):
    s = int(start_s*SR); e = min(N, s+len(sig))
    if s >= N or e <= s: return
    gl = gain*np.sqrt(1-pan); gr = gain*np.sqrt(pan)
    dst[:e-s, 0] += sig[:e-s]*gl
    dst[:e-s, 1] += sig[:e-s]*gr

# ---------- BGM ----------
bgm = np.zeros((N, 2))
bar = 2.4  # 100bpm, 4 beats
# chord: (pad freqs, bass root)
CHORDS = [
    ([110.00, 130.81, 164.81], 55.00),    # Am
    ([87.31, 110.00, 130.81], 43.65),     # F
    ([130.81, 164.81, 196.00], 65.41),    # C
    ([98.00, 123.47, 146.83], 49.00),     # G
]
# pads with overlap crossfade
for ci in range(8):
    start = ci*bar
    freqs, root = CHORDS[ci % 4]
    seg_len = bar + 0.5
    tt = np.arange(int(seg_len*SR))/SR
    env = np.ones_like(tt)
    a = int(0.5*SR); r = int(0.5*SR)
    env[:a] *= np.linspace(0, 1, a); env[-r:] *= np.linspace(1, 0, r)
    sig = np.zeros_like(tt)
    for f in freqs:
        for h in range(1, 5):
            sig += np.sin(2*np.pi*f*h*tt + h*0.7) * (1.0/h**1.6)
    sig *= env/ len(freqs)
    add(bgm, sig, start, gain=0.34, pan=0.5)
    # bass 8ths: root root fifth octave pattern
    for bi in range(8):
        bf = root * [1, 1, 1.5, 2, 1, 1, 1.5, 1][bi]
        bt = np.arange(int(0.28*SR))/SR
        bs = (np.sin(2*np.pi*bf*bt) + 0.35*np.sin(2*np.pi*bf*3*bt)) * np.exp(-bt*9)
        add(bgm, bs, start+bi*0.3, gain=0.55, pan=0.5)

def kick(at):
    kt = np.arange(int(0.25*SR))/SR
    f = 42 + 68*np.exp(-kt*22)
    ph = np.cumsum(f)/SR*2*np.pi
    add(bgm, np.sin(ph)*np.exp(-kt*11), at, gain=0.85, pan=0.5)

def hat(at, gain=0.16):
    ht = np.arange(int(0.06*SR))/SR
    nz = rng.standard_normal(len(ht))
    nz = np.diff(np.concatenate([[0], nz]))  # crude highpass
    add(bgm, nz*np.exp(-ht*80), at, gain=gain, pan=0.62)

for bi in range(int(DUR/bar)+1):
    kick(bi*bar); kick(bi*bar+1.2)
    for h in range(8): hat(bi*bar + h*0.3 + 0.15)

# pluck melody, A-minor pentatonic, sparse
MEL = [(0.0, 440.00), (1.2, 523.25), (2.4, 659.25), (3.6, 587.33),
       (4.8, 523.25), (6.0, 440.00), (7.2, 783.99), (8.4, 659.25)]
for rep in range(2):
    base = rep*9.6
    for off, f in MEL:
        mt = np.arange(int(0.45*SR))/SR
        ms = (np.sin(2*np.pi*f*mt) + 0.4*np.sin(2*np.pi*f*2*mt)) * np.exp(-mt*7)
        add(bgm, ms, base+off, gain=0.20, pan=0.38)

# ducking envelope: dip while voice speaks
SPEECH = [(0.0, 0.85), (1.35, 4.35), (4.65, 12.7), (12.55, 14.1)]
duck = np.ones(N)
for s, e in SPEECH:
    duck[int(s*SR):int(e*SR)] = 0.62
# smooth
k = int(0.12*SR); ker = np.ones(k)/k
duck = np.convolve(np.pad(duck, (k//2, k//2), mode="edge"), ker, mode="valid")[:N]
fade = np.ones(N)
fade[:int(0.45*SR)] *= np.linspace(0.25, 1.0, int(0.45*SR))
lo = int(14.9*SR); fade[lo:] *= np.linspace(1.0, 0.22, N-lo)
bgm *= (duck*fade)[:, None]
bgm *= 0.55
bgm = np.clip(bgm, -0.98, 0.98)

# ---------- SFX ----------
sfx = np.zeros((N, 2))
EVENTS = [(0.38, .5), (1.40, .35), (1.94, .6), (2.76, .3), (3.56, .45), (5.00, .3),
          (6.90, 1.0), (7.66, .8), (9.52, .3), (10.04, 1.0), (11.54, 1.0),
          (11.84, .7), (12.58, .45), (13.28, .3), (13.78, 1.0), (14.30, .55)]
for at, vol in EVENTS:
    dur = 0.20
    st = np.arange(int(dur*SR))/SR
    nz = rng.standard_normal(len(st))
    hp = np.diff(np.concatenate([[0], nz]))
    lp = np.convolve(nz, np.ones(6)/6, mode="same")
    env = np.sin(np.pi*np.clip(st/dur, 0, 1))**1.5
    add(sfx, (0.6*hp + 0.4*lp)*env, at, gain=0.30*vol, pan=0.5)
    f = 480 + 520*(st/0.10)
    blip = np.sin(2*np.pi*np.cumsum(np.where(st < 0.10, f, 1000))/SR) * np.exp(-st*26)
    add(sfx, blip*0.5, at, gain=0.22*vol, pan=0.5)
    if vol >= 0.7:
        th = np.arange(int(0.26*SR))/SR
        ff = 48 + 55*np.exp(-th*18)
        thump = np.sin(2*np.pi*np.cumsum(ff)/SR) * np.exp(-th*10)
        add(sfx, thump, at, gain=0.55*vol, pan=0.5)
sfx = np.clip(sfx, -0.98, 0.98)

def write_wav(path, x):
    import wave, struct
    x16 = (np.clip(x, -1, 1)*32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(x16.tobytes())
    print("wrote", path)

write_wav("work/audio/bgm.wav", bgm)
write_wav("work/audio/sfx.wav", sfx)
print("bgm peak", float(np.abs(bgm).max()), "sfx peak", float(np.abs(sfx).max()))
