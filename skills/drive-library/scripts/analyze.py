#!/usr/bin/env python3
"""analyze.py — measure the local music library instead of guessing from filenames.

For every audio file under the given folders it reports: duration, sample rate,
peak dBFS, integrated loudness (EBU R128), a tempo estimate (onset-envelope
autocorrelation, 60-180 BPM) and intro/section energy so a bed can be cut in at a
quiet bar. Writes JSON to stdout or --out.

  python3 skills/drive-library/scripts/analyze.py music/library-a music/library-b --out music/measured.json

Needs numpy + ffmpeg/ffprobe only (both come from ./scripts/bootstrap.sh).
"""
import argparse, json, os, re, subprocess, sys
import numpy as np

SR = 22050


def decode(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True)
    if p.returncode != 0 or not p.stdout:
        return None
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)


def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    # anchor on the Summary block: ebur128 also prints per-second progress lines
    # whose I: starts at the -70.0 silence baseline, which is what a naive match hits
    summ = r.stderr.split("Summary:")[-1] if "Summary:" in r.stderr else r.stderr
    m = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", summ)
    p = re.search(r"Peak:\s+(-?[\d.]+)\s+dBFS", summ)
    lra = re.search(r"LRA:\s+(-?[\d.]+)\s+LU", summ)
    return (float(m.group(1)) if m else None, float(p.group(1)) if p else None,
            float(lra.group(1)) if lra else None)


def onset_env(x):
    """Half-wave rectified spectral flux on a 1024-pt STFT, hop 512 -> ~43 Hz grid."""
    nfft, hop = 1024, 512
    win = np.hanning(nfft)
    frames = 1 + max(0, (len(x) - nfft) // hop)
    if frames < 8:
        return np.zeros(1), SR / hop
    prev = None
    flux = np.zeros(frames)
    for i in range(frames):
        seg = x[i * hop: i * hop + nfft] * win
        mag = np.abs(np.fft.rfft(seg, n=nfft))
        if prev is not None:
            flux[i] = np.sum(np.maximum(mag - prev, 0))
        prev = mag
    flux /= (flux.max() + 1e-9)
    return flux, SR / hop


def tempo(x, hop_hz):
    """Autocorrelation of the onset envelope over 60-180 BPM; returns (bpm, strength)."""
    f = onset_env(x)[0]
    f = f - f.mean()
    ac = np.correlate(f, f, "full")[len(f) - 1:]
    lo = int(hop_hz * 60 / 180)          # 180 BPM
    hi = int(hop_hz * 60 / 60)           # 60 BPM
    if hi >= len(ac):
        hi = len(ac) - 1
    if lo >= hi:
        return None, 0.0
    seg = ac[lo:hi] / (ac[0] + 1e-9)
    i = int(np.argmax(seg))
    bpm = 60 * hop_hz / (lo + i)
    # fold octave ambiguity into 80-160 where possible
    if bpm > 160:
        bpm /= 2
    if 60 <= bpm < 80:
        bpm *= 2
    return round(float(bpm), 1), round(float(seg[i]), 3)


def energy_profile(x, secs=3.0):
    w = int(SR * secs)
    n = len(x) // w
    if n == 0:
        return []
    rms = [float(np.sqrt(np.mean(x[i * w:(i + 1) * w] ** 2)) + 1e-12) for i in range(n)]
    peak = max(rms)
    return [round(20 * np.log10(r / peak), 1) for r in rms]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args()
    out = {}
    for folder in a.folders:
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if not name.lower().endswith((".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg")):
                continue
            path = os.path.join(folder, name)
            x = decode(path)
            if x is None or len(x) < SR:
                print(f"!! unreadable: {path}", file=sys.stderr)
                continue
            L, pk, lra = lufs(path)
            hop_hz = SR / 524.883
            bpm, conf = tempo(x, hop_hz)
            prof = energy_profile(x)
            out[name] = {
                "local_path": path,
                "duration_s": round(len(x) / SR, 2),
                "loudness_i_lufs": L, "peak_dbfs": pk, "lra_lu": lra,
                "bpm_est": bpm, "bpm_conf": conf,
                "intro_db_below_peak": prof[0] if prof else None,
                "first_quiet_bar_s": (round(3.0 * next((i for i, v in enumerate(prof) if v > -18), 0), 1)
                                      if prof else None),
            }
            print(f"  {name[:58]:<58} {out[name]['duration_s']:>7.1f}s  "
                  f"{str(bpm):>6} bpm  I={L} LUFS  pk={pk} dB", file=sys.stderr)
    js = json.dumps(out, indent=2, ensure_ascii=False)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        open(a.out, "w", encoding="utf-8").write(js + "\n")
        print(f"{len(out)} tracks measured -> {a.out}", file=sys.stderr)
    else:
        print(js)


if __name__ == "__main__":
    main()
