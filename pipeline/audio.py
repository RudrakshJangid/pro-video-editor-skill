"""Builds the mixed audio bed: cut VO + ducked music (user's Drive pack) + SFX kit."""
import json, subprocess, sys, os, math
import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(__file__))
import plan as P

SR = 48000
RAW = "/home/user/pro-video-editor-skill/google_drive/lv_0_20231223114159.mp4"
MUSIC_CANDS = {
    "cutting": "/home/user/pro-video-editor-skill/google_drive/Cutting It Close - DJ Freedem.mp3",
    "itch":    "/home/user/pro-video-editor-skill/google_drive/The Itch (Instrumental) - NEFFEX.mp3",
    "twoface": "/home/user/pro-video-editor-skill/google_drive/Two Face - Causmic.mp3",
    "champ":   "/home/user/pro-video-editor-skill/google_drive/Champ - Gunnar Olsen.mp3",
}
TR = json.load(open("/home/user/work/transcript_raw.json"))
WORDS = [(w["w"].strip(), w["s"], w["e"]) for s in TR["segments"] for w in s["words"]]

# --------------------------------------------------------------- timeline map
ISEG, t = [], P.PREROLL
for s in P.SEGMENTS:
    ISEG.append((s["i"], s["o"], t)); t += s["o"] - s["i"]
SPEECH_END = t
TL_END = SPEECH_END + P.ENDCARD

def tl(src):
    if src < 0:
        return src + P.PREROLL
    for i, o, t0 in ISEG:
        if i <= src < o:
            return t0 + (src - i)
    if src >= ISEG[-1][1]:
        return SPEECH_END + (src - ISEG[-1][1])
    for i, o, t0 in ISEG:
        if src < i:
            return t0
    return SPEECH_END

def read(path, sr=SR, mono=True):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1" if mono else "2",
                          "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(out, dtype=np.float32)
    return x if mono else x.reshape(-1, 2)

# --------------------------------------------------------------- 1. cut the VO
def build_vo_cut():
    out = "/home/user/work/proj/vo_cut.wav"
    parts, filt = [], []
    for n, s in enumerate(P.SEGMENTS):
        filt.append(f"[0:a]atrim=start={s['i']:.3f}:end={s['o']:.3f},asetpts=PTS-STARTPTS[a{n}]")
    filt.append("".join(f"[a{n}]" for n in range(len(P.SEGMENTS))) +
                f"concat=n={len(P.SEGMENTS)}:v=0:a=1[out]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", RAW, "-filter_complex",
                    ";".join(filt), "-map", "[out]", "-ac", "1", "-ar", str(SR), out], check=True)
    return out

def process_vo(src):
    out = "/home/user/work/proj/vo_proc.wav"
    af = ("highpass=f=95,equalizer=f=230:t=q:w=1.1:g=-2.0,"
          "equalizer=f=1100:t=q:w=1.4:g=-1.0,"
          "equalizer=f=3300:t=q:w=1.6:g=2.8,"
          "acompressor=threshold=-19dB:ratio=3.2:attack=6:release=170,"
          "deesser=i=0.45,"
          "alimiter=limit=0.94")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", af,
                    "-ar", str(SR), "-ac", "1", out], check=True)
    return out

# --------------------------------------------------------------- 2. music
def build_music(key="cutting", start=12.0):
    path = MUSIC_CANDS[key]
    x = read(path)
    n = int(round(TL_END * SR))
    # second music section (the "drop") starts at the harshest line
    drop_t = tl(43.30) - 0.05
    drop_src = start + 74.0         # busier section of the track
    a = int(start * SR)
    seg1 = np.zeros(n, dtype=np.float32)
    take = x[a:a + n]
    seg1[:len(take)] = take
    b = int(drop_src * SR)
    take2 = x[b:b + n - int(drop_t * SR)]
    mix = seg1.copy()
    if len(take2):
        di = int(drop_t * SR)
        fade = int(0.02 * SR)
        mix[di:di + len(take2)] = take2[:n - di]
        mix[di - fade:di] *= np.linspace(1, 0, fade, dtype=np.float32) ** 0.5
    return mix

def duck_envelope(vo, n):
    hop = int(0.025 * SR)
    win = int(0.08 * SR)
    env = np.zeros(n)
    pad = np.pad(vo, (0, max(0, n - len(vo))))
    for i in range(0, n, hop):
        seg = pad[i:i + win]
        env[i:i + hop] = np.sqrt((seg ** 2).mean()) if len(seg) else 0.0
    # smooth
    k = int(0.12 * SR)
    ker = np.hanning(k); ker /= ker.sum()
    env = np.convolve(env, ker, "same")
    db = 20 * np.log10(env + 1e-7)
    active = np.clip((db + 45) / 22, 0, 1)          # 0 = silence, 1 = loud speech
    target = -13.0 * active                          # dB duck
    # attack 8ms / release 320ms
    g = np.empty_like(target); cur = target[0]
    atend = np.exp(-1 / (0.008 * SR)); relend = np.exp(-1 / (0.32 * SR))
    for i in range(len(target)):
        if target[i] < cur:
            cur = target[i]
        else:
            cur = cur * relend + target[i] * (1 - relend)
        g[i] = cur
    return 10 ** (g / 20)

# --------------------------------------------------------------- 3. SFX
def pan_gains(p):
    p = max(-1.0, min(1.0, p))
    return math.cos((p + 1) * math.pi / 4), math.sin((p + 1) * math.pi / 4)

def add_sfx(bus, path, t, gain_db, pan, duck_cut=True):
    x = read(path)
    i = int(t * SR)
    if i < 0:
        x = x[-i:]; i = 0
    n = min(len(x), len(bus) - i)
    if n <= 0:
        return
    g = 10 ** (gain_db / 20)
    gl, gr = pan_gains(pan)
    bus[i:i + n, 0] += x[:n] * g * gl
    bus[i:i + n, 1] += x[:n] * g * gr

# --------------------------------------------------------------- build
def main():
    key = sys.argv[1] if len(sys.argv) > 1 else "cutting"
    vo = process_vo(build_vo_cut())
    v = read(vo)
    n = int(round(TL_END * SR))
    vo_track = np.zeros(n, dtype=np.float32)
    off = int(P.PREROLL * SR)
    L = min(len(v), n - off)
    vo_track[off:off + L] = v[:L]

    # VO gain: bring speech to a consistent target
    sp = vo_track[vo_track != 0]
    rms = np.sqrt((sp ** 2).mean())
    vo_gain = 10 ** ((20 * np.log10(0.115 / (rms + 1e-9))) / 20)
    vo_track *= np.clip(vo_gain, 0.3, 6.0)

    mus = build_music(key)
    duck = duck_envelope(vo_track, n)
    mus_gain = 10 ** (-13.5 / 20)
    mus = mus / (np.abs(mus).max() + 1e-9) * 0.9
    # gentle intro fade + music level automation
    t_arr = np.arange(n) / SR
    fade = np.clip(t_arr / 0.6, 0, 1) * np.clip((TL_END - t_arr) / 1.6, 0, 1)
    mus = mus * mus_gain * duck * fade
    # duck harder during the very quiet opening card
    mus *= np.where(t_arr < P.PREROLL, 1.0, 1.0)

    bus = np.zeros((n, 2), dtype=np.float32)
    bus[:, 0] += mus
    bus[:, 1] += mus

    sfx = np.zeros((n, 2), dtype=np.float32)
    for s in P.SFX:
        add_sfx(sfx, os.path.join(P.SFX_DIR, s["f"]), tl(s["t"]), s["g"], s.get("pan", 0.0))
    # word pops on emphasised / first words of screens
    rnd = np.random.RandomState(3)
    pop_i = 0
    for sc in P.SCREENS:
        a, b = sc["w"]
        for i in list(sc.get("emph", []))[:2] + [a]:
            t = tl(WORDS[i][1])
            f = P.POP_FILES[pop_i % len(P.POP_FILES)]; pop_i += 1
            add_sfx(sfx, os.path.join(P.SFX_DIR, f), t, -25 + rnd.uniform(-2, 2),
                    rnd.uniform(-0.35, 0.35))
    for cd in P.CARDS:
        if cd["id"] in ("end",):
            continue
        add_sfx(sfx, os.path.join(P.SFX_DIR, "UI/b18_ping.wav"), tl(cd["t0"]) + 0.02, -22, 0.2)

    bus += sfx
    bus[:, 0] += vo_track
    bus[:, 1] += vo_track

    # master: soft clip + normalise
    peak = np.abs(bus).max()
    bus = bus / (peak + 1e-9) * 1.25
    bus = np.tanh(bus * 1.1) * 0.86
    sf.write("/home/user/work/proj/mix.wav", bus, SR)
    rms_db = 20 * np.log10(np.sqrt((bus ** 2).mean()) + 1e-9)
    print("mix.wav", round(TL_END, 2), "s  rms", round(rms_db, 1), "dB  peak", round(float(np.abs(bus).max()), 3))

if __name__ == "__main__":
    main()
