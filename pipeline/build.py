"""Compose: cut + grade the raw clip, overlay the rendered type layer, mux the mix."""
import json, os, subprocess, sys, argparse
sys.path.insert(0, os.path.dirname(__file__))
import plan as P

RAW = "/home/user/pro-video-editor-skill/google_drive/lv_0_20231223114159.mp4"
W, H, FPS = P.W, P.H, P.FPS

LOOKS = {
    "normal": "",
    "punch":  ",eq=contrast=1.10:saturation=1.10",
    "mono":   ",hue=s=0,eq=contrast=1.16:brightness=-0.012",
    "red":    ",hue=s=0,curves=r='0/0.06 0.5/0.72 1/1':g='0/0 0.5/0.29 1/0.62':b='0/0 0.5/0.24 1/0.55',eq=contrast=1.16:brightness=-0.02",
    "glitch": ",rgbashift=rh=7:bh=-7:rv=2:bv=-2,eq=contrast=1.16:saturation=1.05",
}

GRADE = (
    "eq=contrast=1.20:brightness=-0.038:saturation=1.00:gamma=1.00,"
    "colorbalance=rs=-0.035:gs=0.010:bs=0.055:rm=0.045:gm=-0.015:bm=-0.045:rh=0.080:gh=0.010:bh=-0.070,"
    "curves=all='0/0 0.20/0.10 0.50/0.46 0.80/0.82 1/0.96',"
    "curves=r='0/0.02 0.5/0.53 1/0.99',"
    "unsharp=5:5:0.55:5:5:0.0,"
    "vignette=PI/4.7,"
    "noise=alls=4:allf=t"
)

def build(overlay_dir, out, max_seg=None, dur=None, audio="/home/user/work/proj/mix.wav",
          audio_gain_db=4.2):
    segs = P.SEGMENTS if max_seg is None else P.SEGMENTS[:max_seg]
    inputs = ["-i", RAW]
    fc = []
    n = len(segs)
    fc.append(f"[0:v]split={n}" + "".join(f"[s{i}]" for i in range(n)))
    chains = []
    names = []
    # pre-roll black (covered by the cold-open card)
    chains.append(f"color=c=black:s={W}x{H}:r={FPS}:d={P.PREROLL},setsar=1,format=yuv420p[pre]")
    names.append("[pre]")
    for i, s in enumerate(segs):
        if s.get("split"):
            # two framings of the same beat, side by side
            K = 1.02
            sw, sh = W // 2, H
            cx = s.get("cx", .55)
            chains.append(
                f"[s{i}]trim=start={s['i']:.3f}:end={s['o']:.3f},setpts=PTS-STARTPTS,fps={FPS},"
                f"split=2[pa][pb]")
            for tag, zz, cy in (("pa", 2.35, .34), ("pb", 1.02, .46)):
                W2 = int(round(W * zz / 2) * 2); H2 = int(round(H * zz / 2) * 2)
                x0 = min(max(cx * W2 - sw / 2, 0), W2 - sw)
                y0 = min(max(cy * H2 - sh / 2, 0), H2 - sh)
                chains.append(
                    f"[{tag}]scale={W2}:{H2}:flags=lanczos,crop={sw}:{sh}:x='{x0}':y='{y0}',"
                    f"setsar=1[{tag}o]")
            chains.append(f"[pao][pbo]hstack=inputs=2,setsar=1,format=yuv420p[v{i}]")
            names.append(f"[v{i}]")
            continue
        z = s["z"]
        W2 = int(round(W * z / 2) * 2)
        H2 = int(round(H * z / 2) * 2)
        d = s["o"] - s["i"]
        x0 = min(max(s["cx"] * W2 - W / 2, 0), W2 - W)
        y0 = min(max(s["cy"] * H2 - H / 2, 0), H2 - H)
        dx, dy = s.get("dx", 0), s.get("dy", 0)
        xe = f"floor(clip({x0:.2f}+{dx:.2f}*t/{d:.4f},0,{W2-W}))"
        ye = f"floor(clip({y0:.2f}+{dy:.2f}*t/{d:.4f},0,{H2-H}))"
        if s.get("shake"):
            ye = f"floor(clip({y0:.2f}+{dy:.2f}*t/{d:.4f}+11*exp(-7*t)*sin(38*t),0,{H2-H}))"
        flip = ",hflip" if s.get("flip") else ""
        chains.append(
            f"[s{i}]trim=start={s['i']:.3f}:end={s['o']:.3f},setpts=PTS-STARTPTS,"
            f"fps={FPS},scale={W2}:{H2}:flags=lanczos{flip},"
            f"crop={W}:{H}:x='{xe}':y='{ye}',setsar=1{LOOKS.get(s['look'],'')},format=yuv420p[v{i}]"
        )
        names.append(f"[v{i}]")
    if max_seg is None:
        chains.append(f"color=c=black:s={W}x{H}:r={FPS}:d={P.ENDCARD},setsar=1,format=yuv420p[post]")
        names.append("[post]")
    fc += chains
    fc.append("".join(names) + f"concat=n={len(names)}:v=1:a=0[cat]")
    fc.append(f"[cat]{GRADE}[g]")
    full = ["-framerate", str(FPS), "-start_number", "0", "-i", os.path.join(overlay_dir, "%05d.png")]
    fc.append("[g][1:v]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[vout]")

    cmd = ["ffmpeg", "-y", "-v", "warning", "-stats"] + inputs + full
    if audio and os.path.exists(audio):
        cmd += ["-i", audio]
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]"]
    if audio and os.path.exists(audio):
        cmd += ["-map", "2:a", "-af", f"volume={audio_gain_db}dB,alimiter=limit=0.97", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-g", "60", "-movflags", "+faststart", "-shortest",
            "-x264-params", "threads=2:ref=3:bframes=3"]
    if dur:
        cmd += ["-t", str(dur)]
    cmd += [out]
    print(" ".join(cmd)[:400], "...")
    subprocess.run(cmd, check=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="/home/user/work/proj/overlay")
    ap.add_argument("-o", "--out", default="/home/user/work/proj/out.mp4")
    ap.add_argument("--max-seg", type=int, default=None)
    ap.add_argument("--dur", type=float, default=None)
    ap.add_argument("--audio", default="/home/user/work/proj/mix.wav")
    a = ap.parse_args()
    build(a.frames, a.out, a.max_seg, a.dur, a.audio)
