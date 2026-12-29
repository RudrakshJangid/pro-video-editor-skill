#!/usr/bin/env python3
"""V2 audio: cinematic piano-arpeggio BGM + caption ticks, stereo whooshes,
risers, soft booms, whip at cut, typewriter ticks. All synthesized."""
import numpy as np, wave

SR = 44100; DUR = 17.20; N = int(SR*DUR)
rng = np.random.default_rng(11)

def add(dst, sig, start_s, gain=1.0, pan=0.5):
    s = int(start_s*SR); e = min(N, s+len(sig))
    if s >= N or e <= s: return
    dst[:e-s, 0] += sig[:e-s]*(gain*np.sqrt(1-pan))
    dst[:e-s, 1] += sig[:e-s]*(gain*np.sqrt(pan))

def lp(x, w=10):
    return np.convolve(x, np.ones(w)/w, mode="same")

# ---------- BGM: piano arpeggio @84bpm, Am9 Fmaj9 Cmaj9 Gadd9 ----------
bgm = np.zeros((N, 2))
bar = 60/84*4
CHORDS = [  # (arp notes, pad notes, sub root)
    ([110.00, 164.81, 196.00, 246.94], [110.00, 164.81, 196.00, 246.94], 55.00),
    ([87.31, 130.81, 164.81, 196.00], [87.31, 110.00, 164.81, 196.00], 43.65),
    ([164.81, 196.00, 246.94, 293.66], [130.81, 164.81, 196.00, 246.94], 65.41),
    ([98.00, 146.83, 196.00, 220.00], [98.00, 146.83, 196.00, 246.94], 49.00),
]
PAT = [0, 1, 2, 3, 2, 1, 2, 3]
for ci in range(7):
    start = ci*bar
    arp, pad, sub = CHORDS[ci % 4]
    # piano arpeggio 8ths
    for bi, pi in enumerate(PAT):
        f = arp[pi]
        tt = np.arange(int(0.85*SR))/SR
        sig = (np.sin(2*np.pi*f*tt) + 0.45*np.sin(2*np.pi*f*2*tt) + 0.15*np.sin(2*np.pi*f*3*tt)) * np.exp(-tt*4.2)
        vel = 0.30 if bi % 4 == 0 else 0.20
        add(bgm, sig, start+bi*(bar/8), gain=vel, pan=0.42)
    # string pad (overlap into next bar)
    seg = bar + 0.6
    tt = np.arange(int(seg*SR))/SR
    env = np.ones_like(tt); a = int(0.8*SR); r = int(0.6*SR)
    env[:a] *= np.linspace(0, 1, a); env[-r:] *= np.linspace(1, 0, r)
    sig = np.zeros_like(tt)
    for f in pad:
        for h in range(1, 6):
            sig += np.sin(2*np.pi*f*h*tt + h)*1.0/h**2
    sig = lp(sig, 14)*env/len(pad)
    add(bgm, sig, start, gain=0.30, pan=0.5)
    # sub pulse beats 1 & 3
    for bt in [0, bar/2]:
        tt = np.arange(int(0.6*SR))/SR
        sig = np.sin(2*np.pi*sub*tt)*np.exp(-tt*5)
        add(bgm, sig, start+bt, gain=0.34, pan=0.5)

# duck under speech, swell on outro, fades
duck = np.ones(N)
for s, e in [(0.0, 0.85), (1.35, 12.7), (12.55, 14.1)]:
    duck[int(s*SR):int(e*SR)] = 0.60
k = int(0.15*SR); duck = np.convolve(np.pad(duck, (k//2, k//2), mode="edge"), np.ones(k)/k, mode="valid")[:N]
env = np.ones(N)
env[:int(0.5*SR)] *= np.linspace(0.3, 1.0, int(0.5*SR))
sw = np.linspace(1.0, 1.35, int(1.6*SR)); env[int(13.9*SR):int(15.5*SR)] *= sw
lo = int(16.3*SR); env[lo:] *= np.linspace(1.35, 0.0, N-lo)
bgm *= (duck*env*0.62)[:, None]
bgm = np.clip(bgm, -0.98, 0.98)

# ---------- SFX ----------
sfx = np.zeros((N, 2))
WORD_STARTS = [0.00, 0.06, 0.20, 0.38, 1.40, 1.80, 1.94, 2.32, 2.78, 3.56, 3.66, 3.86,
               4.68, 5.22, 6.38, 6.78, 6.90, 7.36, 7.66, 8.04, 8.36, 8.70, 8.84, 9.08, 9.30,
               9.52, 9.72, 9.84, 10.04, 10.58, 10.82, 11.16, 11.54, 11.84,
               12.58, 12.74, 12.80, 12.96, 13.26, 13.50, 13.66, 13.78]
for at in WORD_STARTS:  # caption tick
    tt = np.arange(int(0.035*SR))/SR
    nz = rng.standard_normal(len(tt)); nz = np.diff(np.concatenate([[0], nz]))
    tick = nz*np.exp(-tt*140)*0.5 + np.sin(2*np.pi*1500*tt)*np.exp(-tt*160)*0.35
    add(sfx, tick, at, gain=0.10, pan=0.5)

def whoosh(at, pan, gain=0.22, dur=0.28):
    tt = np.arange(int(dur*SR))/SR
    nz = rng.standard_normal(len(tt))
    sig = lp(np.diff(np.concatenate([[0], nz])), 3) * np.sin(np.pi*np.clip(tt/dur, 0, 1))**1.3
    add(sfx, sig, at, gain=gain, pan=pan)

def boom(at, gain=0.42):
    tt = np.arange(int(0.32*SR))/SR
    f = 36 + 52*np.exp(-tt*16)
    add(sfx, np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*9), at, gain=gain, pan=0.5)

def riser(at, dur=0.35):
    tt = np.arange(int(dur*SR))/SR
    nz = rng.standard_normal(len(tt))
    sig = nz*np.linspace(0.05, 1.0, len(tt))**2
    sig = lp(sig, 5)
    f = 180 + 760*(tt/dur)**2
    sig += np.sin(2*np.pi*np.cumsum(f)/SR)*np.linspace(0.02, 0.30, len(tt))
    add(sfx, sig, at, gain=0.30, pan=0.5)

whoosh(0.38, 0.30, 0.20)
whoosh(1.10, 0.15, 0.34, 0.20); whoosh(1.13, 0.85, 0.30, 0.20)   # whip at cut
whoosh(1.94, 0.70, 0.16); whoosh(3.56, 0.30, 0.14)
riser(6.55); whoosh(6.90, 0.25, 0.26); boom(6.90)
whoosh(7.66, 0.75, 0.24); boom(7.66, 0.36)
whoosh(10.04, 0.40, 0.20); boom(10.04, 0.34)                      # stagger start
whoosh(11.54, 0.20, 0.30, 0.36); boom(11.54, 0.40)                # speed slide
whoosh(11.84, 0.80, 0.22)
whoosh(12.58, 0.35, 0.14)
riser(13.43); whoosh(13.78, 0.5, 0.30, 0.34); boom(13.78, 0.5)
# typewriter ticks on card
tt2 = 15.08
while tt2 < 16.05:
    tt = np.arange(int(0.03*SR))/SR
    nz = rng.standard_normal(len(tt)); nz = np.diff(np.concatenate([[0], nz]))
    add(sfx, nz*np.exp(-tt*180), tt2, gain=0.08, pan=0.5)
    tt2 += 0.066
sfx = np.clip(sfx, -0.98, 0.98)

def write_wav(path, x):
    x16 = (np.clip(x, -1, 1)*32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(x16.tobytes())
    print("wrote", path)

write_wav("work/audio/bgm2.wav", bgm)
write_wav("work/audio/sfx2.wav", sfx)
print("peaks", float(np.abs(bgm).max()), float(np.abs(sfx).max()))
