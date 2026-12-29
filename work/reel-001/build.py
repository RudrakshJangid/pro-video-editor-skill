#!/usr/bin/env python3
"""
build.py — stage engine for reel-001 (reference-style edit of the finance talking head).

Everything is derived from edl.json + the vosk word timings, so the timeline can be
re-computed and re-rendered from scratch. Stages are separate because a single
monster filtergraph is undebuggable:

  python3 build.py timeline   # print the new EDL with source->output time map
  python3 build.py shots      # per-shot reframes (+ behind-word composite, + red card)
  python3 build.py concat     # shots -> cut.mp4 (dialogue only)
  python3 build.py grade      # cut.mp4 -> base.mp4 (look, flashes, vignette, grain)
  python3 build.py type       # base.mp4 -> typed.mp4 (all kinetic type + graphic b-roll)
  python3 build.py sound      # typed.mp4 -> final.mp4 (music + SFX + -14 LUFS)
  python3 build.py verify     # measurable QA: duration, cuts, loudness, text pixels
"""
import json, os, shlex, subprocess, sys

os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/../..")  # repo root
R = "work/reel-001"
EDL = json.load(open(f"{R}/edl.json"))
WORDS = json.load(open(f"{R}/words.json"))["words"]
os.makedirs(f"{R}/shots", exist_ok=True)
os.makedirs(f"{R}/txt", exist_ok=True)
os.makedirs(f"{R}/gfx", exist_ok=True)

FF = "ffmpeg -nostdin -y -loglevel error"

KITS = {  # the creative kit travels with the skill; the Drive library is only a fallback
    "display": ("skills/pro-editor/fonts/Anton-Regular.ttf",
                "contentskills/library/_shared/element-fx/fonts/Anton-Regular.ttf"),
    "caption": ("skills/pro-editor/fonts/Inter-ExtraBold.ttf",
                "contentskills/library/_shared/signature/fonts/Inter-ExtraBold.ttf"),
    "label": ("skills/pro-editor/fonts/SpaceMono-Bold.ttf",
              "contentskills/library/_shared/element-fx/fonts/SpaceMono-Bold.ttf"),
    "script": ("skills/pro-editor/fonts/Yellowtail-Regular.ttf",
               "contentskills/library/themes/gta6/fonts/files/Yellowtail-Regular.ttf"),
    "yunet": ("skills/pro-editor/models/face_detection_yunet_2026may.onnx",
              "contentskills/library/models/yunet/face_detection_yunet_2026may.onnx"),
    "seg": ("skills/pro-editor/models/pphumanseg.onnx",
            "contentskills/library/models/pphumanseg/human_segmentation_pphumanseg_2023mar.onnx"),
}


def kit(name):
    """First existing path for a kit asset; raises with the candidates if none is there."""
    for c in KITS[name]:
        if os.path.exists(c):
            return c
    raise SystemExit(f"kit asset '{name}' not found - tried: {KITS[name]}")


FONTS = {k: kit(k) for k in ("display", "caption", "label", "script")}
SFX = next(d for d in ("skills/pro-editor/sfx", "contentskills/library/_shared/sfx")
           if os.path.isdir(d))
MUSIC = "skills/drive-library/music/mixkit-driving-ambition-32.m4a"
ACCENT = "0xE01E2B"
ACCENT_DK = "0x8E0F18"
W, H, FPS = 1080, 1920, 30


def run(cmd, quiet=False):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAILED:", cmd if quiet else cmd[:400], file=sys.stderr)
        print(r.stderr[-2500:], file=sys.stderr)
        sys.exit(1)
    if r.stdout and not quiet:
        print(r.stdout.strip())
    return r


def dur(path):
    return float(subprocess.run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{path}"',
                                shell=True, capture_output=True, text=True).stdout.strip())


# ---------------------------------------------------------------- timeline
def timeline():
    """Map each shot's source range (from word indices) onto the new clock."""
    pad_a, pad_b = 0.05, 0.07          # pre/post roll around the words (ms-safe, no clipped consonants)
    prev, t = [], 0.0
    for s in EDL["shots"]:
        a, b = s["w"]
        src_in = round(max(0.0, WORDS[a][0] - pad_a), 3)
        src_out = round(min(EDL["source"]["dur_s"], WORDS[b][1] + pad_b), 3)
        s["src_in"], s["src_out"] = src_in, src_out
        s["d"] = round(src_out - src_in, 3)
        if s.get("hold_s"):
            s["d"] = round(s["d"] + s["hold_s"], 3)      # freeze tail added in the shot render
        s["t0"] = round(t, 3)
        s["t1"] = round(t + s["d"], 3)
        t = s["t1"]
        # per-word times on the new clock
        s["wc"] = [[round(WORDS[i][0] - src_in, 3), round(WORDS[i][1] - src_in, 3), WORDS[i][2]]
                   for i in range(a, b + 1)]
        prev.append(s)
    EDL["_total"] = round(t, 3)
    return EDL["shots"]


def deoverlap():
    """Two shots that are adjacent in the SOURCE would play the same 100 ms of speech
    twice - audible as a stutter. Split the seam at the word boundary instead."""
    for i in range(len(EDL["shots"]) - 1):
        a, b = EDL["shots"][i], EDL["shots"][i + 1]
        if b["w"][0] != a["w"][1] + 1:
            continue                                  # not adjacent in the source
        seam = round((WORDS[a["w"][1]][1] + WORDS[b["w"][0]][0]) / 2, 3)
        if a["src_out"] > b["src_in"]:
            a["src_out"] = max(a["src_in"] + 0.10, seam)
            b["src_in"] = min(b["src_out"] - 0.10, seam)


def retime():
    """build ranges, remove source overlaps, then re-lay the new clock.
    Durations are snapped to WHOLE FRAMES and every downstream stage uses those same
    numbers: a 28-shot concat of fractional-length clips drifted 0.24 s against the
    captions, which is exactly the 6-8 frame word-sync error that reads as 'AI did this'."""
    timeline(); deoverlap()
    fr = 0
    for s in EDL["shots"]:
        raw = s["src_out"] - s["src_in"] + (s.get("hold_s") or 0)
        s["frames"] = max(3, int(round(raw * FPS)))
        s["d"] = round(s["frames"] / FPS, 4)
        s["t0"] = round(fr / FPS, 4)
        fr += s["frames"]
        s["t1"] = round(fr / FPS, 4)
        a, b = s["w"]
        s["wc"] = [[round(WORDS[i][0] - s["src_in"], 3), round(WORDS[i][1] - s["src_in"], 3), WORDS[i][2]]
                   for i in range(a, b + 1)]
    EDL["_total"] = round(fr / FPS, 4)
    return EDL["shots"]


def measure_faces():
    """yunet face box per shot, measured on the rendered shot file (no timeline drift).
    Type is then anchored by the FACE, not by a fixed y: on 1.4x punch-ins a caption at
    1300 lands on the chin - the detector said so on 15 of 28 shots."""
    import cv2, numpy as np
    det = cv2.FaceDetectorYN.create(kit("yunet"),
                                    "", (W, H), 0.6, 0.3, 5000)
    for s in EDL["shots"]:
        mid = round(max(0.05, (len(s["wc"]) / 2) * 0.0 + (s["wc"][0][0] + s["wc"][-1][1]) / 2))
        out = f"{R}/gfx/face_{s['id']}.png"
        subprocess.run(f'{FF} -i {R}/shots/{s["id"]}.mp4 -ss {min(mid, s["d"] - 0.06):.3f} '
                       f'-frames:v 1 {out}', shell=True, capture_output=True)
        img = cv2.imread(out)
        if img is None:
            continue
        det.setInputSize((W, H))
        _, faces = det.detect(cv2.resize(img, (W, H)))
        if faces is None:
            print("  ", s["id"], "no face"); continue
        x, y, fw, fh = faces[0][:4]
        s["face_top"], s["chin"] = int(y), int(y + fh * 0.98)
        s["cap_y"] = (min(s["chin"] + 100, 1440) if s["chin"] + 100 <= 1500
                      else max(s["face_top"] - 170, 190))
        print(f"  {s['id']} face {s['face_top']}-{s['chin']} -> caption y {s['cap_y']}")
    json.dump(EDL, open(f"{R}/edl.json", "w"), indent=1, ensure_ascii=False)


def sync():
    """Re-derive the timeline from the RENDERED shot files. -frames:v and AAC priming make
    each shot land a frame long; left alone, 28 shots accumulate ~0.36 s of drift, which is
    exactly the 'captions arrive late' tell. Measure the frames, then rebuild the clock."""
    t = 0
    for s in EDL["shots"]:
        # use the CONTAINER duration: that is what the concat demuxer advances by
        n = int(round(dur(f"{R}/shots/{s['id']}.mp4") * FPS))
        s["frames"] = n
        s["t0"] = round(t / FPS, 4)
        t += n
        s["t1"] = round(t / FPS, 4)
    EDL["_total"] = round(t / FPS, 4)
    return EDL["shots"]


def textfile(name, text):
    p = f"{R}/txt/{name}.txt"
    open(p, "w").write(text)
    return p


# ---------------------------------------------------------------- stage: shots
FT = 757   # source face top, measured with yunet on all 28 shots: 757 +/- 21 px


def shot_filter(s):
    """Head-normalised punch-in.

    The camera never moved, so every source frame has the face at y=757. Instead of
    scaling around the centre (which makes the head jump up as the zoom grows and the
    captions start covering the mouth), crop so the head LANDS at the same y in every
    shot: face_top_out ~= 560, chin 1066-1259. That reads as a second camera, and the
    caption band at 1350 stays clear of the face on all 28 shots."""
    z = s.get("zoom") or 1.0
    cw = int(W / z / 2) * 2
    ch = int(H / z / 2) * 2
    top = int(FT - 560.0 * ch / H)               # put the source face_top at 560 on screen
    cy = int(max(0, min(H - ch, top)))
    cx = W // 2
    if z >= 1.30:                                # big punches get a slight off-centre reframe
        cx = int(cx + (34 if int(s["id"][1:]) % 2 else -34))
        cx = max(cw // 2, min(W - cw // 2, cx))
    return cw, ch, cx, cy


def render_shots():
    for s in EDL["shots"]:
        cw, ch, cx, cy = shot_filter(s)
        d = s["d"]
        vf = (f"fps={FPS},setsar=1,crop={cw}:{ch}:{cx - cw // 2}:{cy},"
              f"scale={W}:{H}:flags=lanczos")
        inp = f'-ss {s["src_in"]} -t {round(s["src_out"] - s["src_in"], 3)} -i {EDL["source"]["raw"]}'
        extra = ""
        if s.get("hold_s"):                       # freeze the last frame: tpad from the tail
            vf += f",tpad=stop_mode=clone:stop_duration={s['hold_s']}"
            d = round(d, 3)
        pre, post = "", ""
        chain = f"[0:v]{vf},format=yuv420p[v]"
        if s.get("card"):                       # full-bleed brand-red thesis card
            chain = ""                            # no video input at all: the card is its own layer
            tf1 = textfile(f"{s['id']}_c1", s["card"][0])
            tf2 = textfile(f"{s['id']}_c2", s["card"][1])
            post = (
                f";color=c=0xB5121F:s={W}x{H}:r={FPS}:d={d}[bg]"
                f";[bg]drawtext=fontfile={FONTS['display']}:textfile={tf1}:fontsize=170:"
                f"fontcolor=0x7A0A14:x='(w-text_w)/2':y=690:alpha='t/0.12'"
                f"[c1];[c1]drawtext=fontfile={FONTS['display']}:textfile={tf2}:fontsize=196:"
                f"fontcolor=white:x='(w-text_w)/2':y=870:"
                f"alpha='(t-0.10)*10',"
                f"drawbox=x=140:y=1150:w='min(800,800*max(0,(t-0.22)/0.25))':h=6:"
                f"color=white@0.9:t=fill,format=yuv420p[v]"
            ).lstrip(";")
        else:
            post = ""
        af = (f"[0:a]aresample=44100,apad=whole_dur={d},"
              f"afade=t=in:d=0.01,afade=t=out:st={round(d - 0.03, 3)}:d=0.03[a]")
        fc = (chain + post) + ";" + af
        cmd = (f"{FF} {inp} {pre}-filter_complex {shlex.quote(fc)} "
               f"-map \"[v]\" -map \"[a]\" -frames:v {s.get('frames', int(d * FPS))} -c:v libx264 -preset veryfast -crf 11 "
               f"-c:a aac -b:a 192k {R}/shots/{s['id']}.mp4")
        run(cmd)
        got = dur(f"{R}/shots/{s['id']}.mp4")
        print(f"  {s['id']} src {s['src_in']:6.2f}-{s['src_out']:6.2f} -> {s['t0']:6.2f}-{s['t1']:6.2f} "
              f"(z {s.get('zoom')}) {got:.2f}s")


def behind_pass():
    """Draw the huge Anton word, then put the masked subject back over it: the word goes
    BEHIND the head (the reference's premium device). Mask comes from pphumanseg run on the
    already-reframed shot file, so it lines up with the crop exactly."""
    for s in EDL["shots"]:
        if not s.get("behind"):
            continue
        mp = f"{R}/gfx/mask_{s['id']}.png"
        if not os.path.exists(mp):
            print("  missing mask", mp); continue
        tf = textfile(f"{s['id']}_behind", s["behind"])
        size = 224 if len(s["behind"]) <= 11 else 166
        f = (f"[0:v]format=rgba,split=2[b1][b2];"
             f"[b1]drawtext=fontfile={FONTS['display']}:textfile={tf}:fontsize={size}:"
             f"fontcolor={ACCENT}@0.97:x='(w-text_w)/2':y='566+30*exp(-9*(t-0.06)*(t-0.06))':"
             f"alpha='(t-0.04)*14'[wd];"
             f"[b2][1:v]alphamerge[fg];[wd][fg]overlay=0:0,format=yuv420p[v]")
        run(f'{FF} -i {R}/shots/{s["id"]}.mp4 -loop 1 -t {s["d"]} -i {mp} -filter_complex '
            f'{shlex.quote(f)} -map "[v]" -map 0:a -c:v libx264 -preset veryfast -crf 11 '
            f'-c:a copy {R}/shots/{s["id"]}_b.mp4')
        os.replace(f"{R}/shots/{s['id']}_b.mp4", f"{R}/shots/{s['id']}.mp4")
        print("  behind-word composited:", s["id"], s["behind"])


def make_masks():
    """pphumanseg gives a 192x192 alpha of the subject; paste it back to full-frame space."""
    import numpy as np
    import onnxruntime as ort
    sess = ort.InferenceSession(kit("seg"),
                               providers=["CPUExecutionProvider"])
    name = sess.get_inputs()[0].name
    for s in EDL["shots"]:
        if not s.get("behind"):
            continue
        mid = round(min((len(s["wc"]) and (s["wc"][0][0] + s["wc"][-1][1]) / 2) or 0.2, s["d"] - 0.06), 3)
        raw = subprocess.run(f'ffmpeg -nostdin -y -loglevel error -ss {mid} '
                             f'-i {R}/shots/{s["id"]}.mp4 -frames:v 1 '
                             f'-vf "scale=192:192" -f rawvideo -pix_fmt rgb24 -',
                             shell=True, capture_output=True).stdout
        a = np.frombuffer(raw, dtype=np.uint8).reshape(192, 192, 3).astype(np.float32) / 255.0
        o = sess.run(None, {name: a.transpose(2, 0, 1)[None]})[0][0]
        mx = o.max()
        fg = np.exp(o[1] - mx) / (np.exp(o[0] - mx) + np.exp(o[1] - mx))
        m = np.clip(fg * 255, 0, 255).astype(np.uint8)
        full = np.zeros((H, W), dtype=np.uint8)
        import cv2
        full = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        png = f"{R}/gfx/mask_{s['id']}.png"
        open(f"{png[:-4]}.raw", "wb").write(full.tobytes())
        run(f'ffmpeg -nostdin -y -loglevel error -f rawvideo -pix_fmt gray -s {W}x{H} -i '
            f'{png[:-4]}.raw "{png}"')
        print("  mask", s["id"], "@", mid, "fg", round(float((full > 127).mean()), 3))


# ---------------------------------------------------------------- stage: concat
def concat():
    lst = f"{R}/list.txt"
    open(lst, "w").write("".join(f"file 'shots/{s['id']}.mp4'\n" for s in EDL["shots"]))
    run(f'{FF} -f concat -safe 0 -i {lst} -c copy {R}/cut.mp4')
    print("cut.mp4", dur(f"{R}/cut.mp4"), "s")


# ---------------------------------------------------------------- stage: grade
GLOW = 0.15


def grade_graph(flashes):
    """Reference look: warm mid, red-forward, bloomed highlights, vignette, fine grain.
    Built from the measured source (I=-20 LUFS, flat grey room, black shirt)."""
    # NOTE: never chain fade=t=in:color=white for flashes - every fade=in also blanks
    # (here: whites) ALL frames before its start, so the last one floods the whole video.
    # Stacked enable-gated drawboxes give a local, decaying light-flash instead.
    # 3 frames: full white, then 0.6, then 0.3 - the reference's flash bursts read as a
    # light popping in the room, not a glitch. (The offsets must be ADDED to the start:
    # a single-frame flash at 1/30 s is invisible in a sampled check and in the feed too.)
    fseq = "".join(
        f",drawbox=x=0:y=0:w=iw:h=ih:color=white@{a}:t=fill:"
        f"enable='between(t,{round(x + off, 4)},{round(x + off + dl, 4)})'"
        for x in flashes for a, off, dl in ((1.0, 0.0, 0.0334), (0.6, 0.0334, 0.0334), (0.3, 0.0668, 0.0334)))
    # Tuned by MEASUREMENT against the reference frame (see notes in REEL-NOTES.md).
    # The phone original sits at R-B 26.2 / G-B 11.9 / luma 126 - too bright and too red.
    # A first colourbalance pass overshot into magenta (G-B went NEGATIVE: blue above
    # green). Targets read off the reference: warm, green above blue, crushed blacks,
    # luma ~105. V2 below lands R-B 15-17, G-B ~10, luma 106-108, p2=0.
    # NOTE: this build has no standalone "saturation" filter - use hue=s= (or eq=saturation=).
    g = ("eq=contrast=1.13:brightness=-0.05:gamma=0.96,hue=s=1.06,"
         "colorchannelmixer=rr=0.94:gg=1.00:bb=1.02,"
         "unsharp=5:5:0.7:3:3:0.3,"
         f"split=2[bb][gg];[gg]curves=master='0/0 0.55/0.45 1/1',gblur=sigma=13[bl];"
         f"[bb][bl]blend=all_mode=screen:all_opacity={GLOW}[gl];"
         "[gl]vignette=PI/5.6,noise=alls=7:allf=t+u,format=yuv420p" + fseq + "[vout]")
    return g


def grade():
    flashes = [round(s["t0"], 3) for s in EDL["shots"] if s.get("flash")]
    g = grade_graph(flashes)
    run(f'{FF} -i {R}/cut.mp4 -filter_complex {shlex.quote(g)} -map "[vout]" -map 0:a -c:a copy '
        f'-c:v libx264 -preset medium -crf 14 {R}/base.mp4')
    print("base.mp4", dur(f"{R}/base.mp4"), "s |", len(flashes), "flashes:", flashes)





# ---------------------------------------------------------------- stage: type + graphics
def dt(font, txt, size, color, x, y, t0, t1, *, pop=0.09, rise=22, border=0,
       bcolor="black@0.80", shadow=0, track=0, maxw=None, tag=None):
    """drawtext with a pop-in (alpha ramp + decaying overshoot) and a hard in/out window.
    Every value containing , or : is single-quoted so the filtergraph parser stays sane."""
    tf = textfile(tag or f"{abs(hash(txt))%99999}", txt)
    a = f"min(1,max(0,(t-{t0})/{pop}))" if pop else "1"
    yy = f"{y}+{rise}*exp(-24*(t-{t0})*(t-{t0}))" if rise else str(y)
    parts = [f"fontfile={font}", f"textfile={tf}", f"fontsize={size}", f"fontcolor={color}",
             f"x={x}", f"y={yy}", f"alpha='{a}'", f"enable='between(t,{t0},{t1})'"]
    if border:
        parts += [f"borderw={border}", f"bordercolor={bcolor}"]
    if shadow:
        parts += [f"shadowx={shadow}", f"shadowy={shadow}", "shadowcolor=black@0.55"]
    return "drawtext=" + ":".join(parts)


def plate(x, y, w, h, color, t0, t1, grow=0.16):
    """solid colour slab that wipes in from the left (the reference's red plates)."""
    return ("drawbox=x=" + f"{x}" + ":y=" + f"{y}" + f":w='{w}*min(1,max(0,(t-{t0})/{grow}))'"
            f":h={h}:color={color}:t=fill:enable='between(t,{t0},{round(t1 + 0.25, 3)})'")


def cap_fit(txt, y):
    """Wrap to <=2 lines that actually fit 1080px, and drop the size for long lines.
    (drawtext does not auto-wrap: without this, long captions ran off both edges.)"""
    words, lines = txt.split(), []
    size = 70 if len(txt) <= 22 else (62 if len(txt) <= 34 else 54)
    per = int(1000 / size * 1.95)
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 > per and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    txt = "\n".join(lines[:2])
    return txt, size, (y - 34 if len(lines) > 1 else y)


def price_line(s):
    """the 'get back to even' trap, drawn: a dashed RED level = the price you bought at,
    a white line that wobbles under it. No numbers - nothing invented."""
    t0, t1 = round(s["t0"] + 0.10, 3), round(s["t1"], 3)
    ops = []
    ylev = 430
    ops.append(f"drawbox=x=90:y={ylev}:w='900*min(1,max(0,(t-{t0})/0.28))':h=5:"
               f"color={ACCENT}@0.95:t=fill:enable='between(t,{t0},{t1})'")
    ops.append(dt(FONTS["label"], "YOUR PRICE", 34, ACCENT, 92, ylev - 46, t0, t1,
                  pop=0.18, rise=0, tag=f"{s['id']}_pl"))
    ys = [ylev + 40, ylev + 22, ylev + 66, ylev + 52, ylev + 88, ylev + 70, ylev + 96]
    for i in range(len(ys) - 1):
        x, wdt = 96 + i * 132, 132
        ya, yb = ys[i], ys[i + 1]
        ops.append(f"drawbox=x={x}:y={min(ya, yb)}:w={wdt}:h={abs(yb - ya) + 5}:"
                   f"color=white@0.85:t=8:enable='between(t,{round(t0 + 0.18 + i * 0.09, 3)},{t1})'")
    return ops


def render_type():
    F = []
    for s in EDL["shots"]:
        t0, t1, d = s["t0"], s["t1"], s["d"]
        rel = lambda x: round(t0 + x, 3)
        cw, ch, cx, cy = shot_filter(s)
        # ---- running caption (Inter ExtraBold, one block of 2-6 words, hard white on stroke)
        if s.get("caption"):
            w0 = s["wc"][0][0] + 0.02
            w1 = s["wc"][-1][1] + 0.16
            txt, size, y = cap_fit(s["caption"], 1350)   # single reading position
            F.append(dt(FONTS["caption"], txt, size, "white",
                        "(w-text_w)/2", y, rel(w0), rel(min(w1, d)), border=7, rise=14,
                        tag=f"{s['id']}_cap"))
        # ---- display word (Anton, brand red, smeared pop-in)
        if s.get("display"):
            w = s["display"]
            size = 132 if len(w) <= 12 else 104
            ytop = s.get("dy", 366)
            t_on = rel((s["wc"][0][0] if not s.get("caption") else s["wc"][-1][0]) + 0.03)
            F.append(dt(FONTS["display"], w, size, ACCENT, "(w-text_w)/2", ytop,
                        t_on, rel(d), rise=30, shadow=3))
            # 2-frame smear echo (the reference's words arrive with a horizontal blur)
            for off, al in ((-26, 0.34), (26, 0.34)):
                F.append(dt(FONTS["display"], w, size, f"{ACCENT}@{al}",
                            f"(w-text_w)/2+{off}", ytop, t_on, round(t_on + 0.11, 3),
                            pop=0.0, rise=0, tag=f"{s['id']}_sm{off}"))
        # ---- sticker / red plate label
        if s.get("sticker"):
            w = s["sticker"]
            size = 76 if len(w) <= 22 else 58
            tw = int(len(w) * size * 0.60) + 74
            ytop = s.get("sy", 380)          # plates live in the upper zone, never on the face
            t_on = rel(s["wc"][0][0] - 0.02)
            F.append(plate((W - tw) // 2, ytop - 22, tw, int(size * 1.55), f"{ACCENT}@0.97",
                           t_on, rel(d), grow=0.13))
            F.append(dt(FONTS["display"], w, size, "white", "(w-text_w)/2", ytop,
                        t_on, rel(d), rise=18, tag=f"{s['id']}_stk"))
        # ---- kicker chip (mono, top-left, with a red bullet)
        if s.get("kicker"):
            t_on = rel(0.10)
            F.append(f"drawbox=x=76:y=300:w=22:h=22:color={ACCENT}:t=fill:"
                     f"enable='between(t,{t_on},{rel(d)})'")
            F.append(dt(FONTS["label"], s["kicker"], 40, "white@0.94", 116, 296,
                        t_on, rel(d), rise=8, tag=f"{s['id']}_kick"))
        # ---- script accent line (Yellowtail, used twice only)
        if s.get("script"):
            t_on = rel(s["wc"][-1][0] - 0.05)
            F.append(dt(FONTS["script"], s["script"], 96, "0xF6E9DA@0.96",
                        "(w-text_w)/2+140", 1205, t_on, rel(d), rise=10, tag=f"{s['id']}_scr"))
        # ---- graphic b-roll
        g = s.get("gfx")
        if g in ("candles", "candles_up"):
            F += candles(s, up=(g == "candles_up"))
        elif g == "ticker":
            F += ticker(s)
        elif g == "price":
            F += price_line(s)
        elif g == "chip":
            pass
    graph = ",".join(F)
    run(f'{FF} -i {R}/base.mp4 -filter_complex {shlex.quote(graph)} -c:a copy '
        f'-c:v libx264 -preset medium -crf 15 {R}/typed.mp4')
    print("typed.mp4", dur(f"{R}/typed.mp4"), "s |", len(F), "overlay ops")


def candles(s, up=False):
    """illustrative candlestick strip (no axis, no numbers: nothing is being claimed)."""
    ops = []
    t0 = rel = round(s["t0"] + 0.12, 3)
    t1 = round(s["t1"], 3)
    x0, ymid, n = 150, 1520, 8
    for i in range(n):
        x = x0 + i * 96
        col = ACCENT if (i % 3 == (2 if up else 1)) else "0x1FA855"
        h = 26 + (i * 11) % 44
        yc = ymid - (i * 9 if up else -i * 7) % 90
        ops.append(f"drawbox=x={x}:y={yc - h // 2}:w=40:h={h}:color={col}@0.95:t=fill:"
                   f"enable='between(t,{round(t0 + i * 0.045, 3)},{t1})'")
        ops.append(f"drawbox=x={x + 18}:y={yc - h // 2 - 12}:w=4:h={h + 24}:color={col}@0.75:t=fill:"
                   f"enable='between(t,{round(t0 + i * 0.045, 3)},{t1})'")
    return ops


def ticker(s):
    """a feed row of the word everyone posts - 'WINNER' x5 + one dim 'loss' (his line, drawn)."""
    t0, t1 = round(s["t0"] + 0.10, 3), round(s["t1"], 3)
    ops = [f"drawbox=x=0:y=296:w=iw:h=112:color=black@0.58:t=fill:enable='between(t,{t0},{t1})'"]
    items = [("WINNER", "0x35C56A"), ("WINNER", "0x35C56A"), ("WINNER", "0x35C56A"),
             ("loss", "0x8A8A8A")]
    for i, (txt, col) in enumerate(items):
        ops.append(dt(FONTS["label"], txt, 58, col, f"{92 + i * 252}", 320, t0, t1,
                      pop=0.0, rise=0, tag=f"{s['id']}_tk{i}"))
    return ops


# ---------------------------------------------------------------- stage: sound
def sfx_events():
    """(time, file, gain) - one effect per beat that earns it, never a machine-gun."""
    ev = []
    for sh_ in EDL["shots"]:
        emph = round(sh_["t0"] + (sh_["wc"][-1][0] if sh_.get("wc") else 0.1), 3)
        for name in sh_.get("sfx", []):
            g = {"impact": 0.85, "sub_drop": 0.8, "trailer_hit": 0.95, "riser": 0.5,
                 "stamp": 0.7, "pop": 0.5, "glitch": 0.45, "blip_up": 0.4, "tick": 0.32,
                 "whoosh_fast": 0.5}.get(name, 0.5)
            at = sh_["t0"] if name in ("riser", "stamp", "glitch", "tick", "trailer_hit") else emph
            ev.append((round(at, 3), f"{SFX}/{name}.wav", g))
        if sh_.get("flash"):                     # the white flash gets an airy swish
            ev.append((round(sh_["t0"] - 0.04, 3), f"{SFX}/swish.wav", 0.28))
    return sorted(ev)


def sound():
    ev = sfx_events()
    ins = " ".join(f"-i {f}" for _, f, _ in ev)
    ch, labs = [], []
    for i, (t, _, g) in enumerate(ev, start=1):
        ms = int(t * 1000)
        ch.append(f"[{i}:a]aresample=44100,volume={g},adelay={ms}|{ms}[e{i}]")
        labs.append(f"[e{i}]")
    mix = "".join(labs) + f"amix=inputs={len(ev)}:normalize=0,apad[sfx]"
    run(f"{FF} -i {R}/typed.mp4 {ins} -filter_complex {shlex.quote(';'.join(ch) + ';' + mix)} "
        f'-map "[sfx]" -t {round(EDL["_total"] + 1.2, 3)} -c:a aac -b:a 200k {R}/sfxtrack.m4a')
    # dialogue polish: even out the lavalier, take the room hum out, lift presence
    dial = ("highpass=f=80,acompressor=threshold=0.09:ratio=2.6:attack=8:release=140:makeup=1.5,"
            "equalizer=f=2800:t=q:w=1:g=2.2,equalizer=f=180:t=q:w=1:g=-2.0")
    run(f"{FF} -i {R}/typed.mp4 -vn -af {shlex.quote(dial)} -c:a aac -b:a 208k {R}/dial.m4a")
    run(f"{FF} -i {R}/typed.mp4 -i {R}/dial.m4a -map 0:v -map 1:a -c:v copy -c:a copy {R}/typed2.mp4")
    # music bed under the dialogue: the verified mixbed recipe (-14 LUFS, loops, fades, duck)
    run(f"bash skills/drive-library/scripts/mixbed.sh {R}/typed2.mp4 {MUSIC} {R}/mixed.mp4 "
        f"--duck --gain 0.20 --fadein 0.6 --fadeout 1.4")
    # add the SFX layer, then re-target loudness once at the end
    flt = "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    run(f'{FF} -i {R}/mixed.mp4 -i {R}/sfxtrack.m4a -filter_complex {shlex.quote(flt)} '
        f'-map 0:v -map "[a]" -c:v copy -c:a aac -b:a 208k {R}/final.mp4')
    print("final.mp4", dur(f"{R}/final.mp4"), "s |", len(ev), "sfx events")


# ---------------------------------------------------------------- stage: verify
def verify():
    import subprocess as sp
    import numpy as np

    def sh(cmd):
        return sp.run(cmd, shell=True, capture_output=True, text=True).stdout

    f = f"{R}/final.mp4"
    loud = sh(f"ffmpeg -hide_banner -nostats -i {f} -af ebur128 -f null - 2>&1 | "
              f"grep -A2 Integrated | grep LUFS | head -1")
    peak = sh(f"ffmpeg -hide_banner -nostats -i {f} -af ebur128=peak=true -f null - 2>&1 | "
              f"grep -A14 Summary | grep Peak | head -1")
    cuts = int(sh(f'ffmpeg -hide_banner -nostats -i {f} -vf "select=gt(scene\,0.35),showinfo" '
                  f"-vsync vfr -f null - 2>&1 | grep -c pts_time"))
    print(f"duration      {dur(f):.2f}s   (EDL total {EDL['_total']}s)")
    print(f"loudness      {loud.strip() or peak.strip()}")
    print(f"scene cuts    {cuts} detected ({len(EDL['shots'])} shots + 6 flashes in the EDL)")
    def small(t, w=16, h=28):
        r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t:.4f}", "-i", f,
                            "-frames:v", "1", "-vf", f"scale={w}:{h},format=gray",
                            "-f", "rawvideo", "-"], capture_output=True)
        a = np.frombuffer(r.stdout, dtype=np.uint8).astype(float)
        return a if a.size == w * h else None
    for sh_ in [x for x in EDL["shots"] if x.get("flash")]:
        t = round(sh_["t0"], 3)
        best = max((float(a.mean()) for a in (small(t + d) for d in
                   (-0.03, -0.015, 0.0, 0.015, 0.03, 0.045, 0.06, 0.075, 0.09)) if a is not None), default=0)
        print(f"  flash @{t:6.2f}s peak luma={best:5.1f} {'OK' if best > 190 else 'MISSING'}")
    # cut-alignment check: a real edit must exist at each declared boundary
    import numpy as np
    okc = miss = 0
    for sh_ in EDL["shots"][1:]:
        a, b = small(sh_["t0"] - 0.07), small(sh_["t0"] + 0.05)
        if a is None or b is None:
            miss += 1; continue
        if float(np.abs(a - b).mean()) > 2.5:
            okc += 1
    print(f"cut alignment {okc}/{len(EDL['shots']) - 1 - miss} boundaries show a real change"
          f"{'' if not miss else f' ({miss} unprobeable)'}")

    for i, sh_ in enumerate(EDL["shots"]):
        k = len(sh_["wc"]) // 2
        t = round(min(max(sh_["t0"] + sh_["wc"][k][0] + 0.30, sh_["t0"] + 0.12), sh_["t1"] - 0.10), 3)
        run(f"{FF} -ss {t} -i {f} -frames:v 1 -vf scale=250:-1 /tmp/shotfr/g_{i:02d}.png", quiet=True)
    run(f"{FF} -start_number 0 -i /tmp/shotfr/g_%02d.png -vf "
        f'"tile=4x7:padding=4:color=0x222222" -frames:v 1 {R}/look/final_shots.jpg', quiet=True)
    print("sheet         ", f"{R}/look/final_shots.jpg")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "timeline"
    if stage == "timeline":
        for s in retime():
            print(f"{s['id']} {s['t0']:6.2f}-{s['t1']:6.2f} src {s['src_in']:6.2f}-{s['src_out']:6.2f} "
                  f"z={str(s.get('zoom')):<5} {(s.get('caption') or s.get('display') or s.get('behind') or s.get('card') or s.get('sticker') or '')!s:<44}")
        print("TOTAL", EDL["_total"], "s over", len(EDL["shots"]), "shots")
    elif stage == "gradeframes":
        retime()
        g = grade_graph([])
        for t in (6.5, 20, 33):
            run(f'{FF} -ss {t} -i {R}/cut.mp4 -frames:v 1 -filter_complex {shlex.quote(g)} '
                f'-map "[vout]" {R}/look/gf_{t}.png')
        print("test frames written; flashes at",
              [round(s["t0"], 2) for s in EDL["shots"] if s.get("flash")])
    elif stage == "faces":
        retime(); measure_faces()
    elif stage == "behind":
        retime(); behind_pass()
    elif stage == "masks":
        retime(); make_masks()
    elif stage == "shots":
        retime(); render_shots()
    elif stage == "concat":
        retime(); concat()
    elif stage == "grade":
        retime(); sync(); grade()
    elif stage == "type":
        retime(); sync(); render_type()
    elif stage == "sound":
        retime(); sync(); sound()
    elif stage == "verify":
        retime(); sync(); verify()
    elif stage == "sound":
        retime(); sync(); sound()
    elif stage == "verify":
        retime(); sync(); verify()
    else:
        print("stages: timeline gradeframes masks shots concat grade type (sound, verify next)")