#!/usr/bin/env python3
"""V2 CREATIVE edit - no reference. Own style:
Cinematic teal-orange grade (media-use look params), 60fps transform/opacity
motion (60fps-animation skill), word-level karaoke pill captions
(caption-animation skill), thirds/parallax camera (shot-composition),
restrained palette white+amber on teal-tinted neutrals (color-motion),
locked motion language (motion-art-direction): easeOutQuint entrances,
easeInOut camera, blur-whip transitions, one easing family throughout.
Input : work/raw/tight60.mp4 (60fps interpolated, silence-tightened)
Output: work/out/edit2_video_only.mp4 (silent)
"""
import subprocess, math
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import mediapipe as mp

W, H, FPS = 1080, 1920, 60
SRC = "work/raw/tight60.mp4"
OUT = "work/out/edit2_video_only.mp4"
TOTAL = 17.20
F_ANTON = "work/fonts/Anton-Regular.ttf"
F_ARCH = "work/fonts/ArchivoBlack-Regular.ttf"
F_MONT = "work/fonts/Montserrat.ttf"
F_MONTI = "work/fonts/Montserrat-Italic.ttf"

YEL_TOP = (255, 216, 0); YEL_MID = (255, 170, 0); YEL_BOT = (255, 102, 0)
AMBER = (255, 176, 0); WHITE = (255, 255, 255)

def fit_size(text, path, target_w, max_size=420):
    lo, hi = 10, max_size
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if ImageFont.truetype(path, mid).getlength(text) <= target_w: lo = mid
        else: hi = mid - 1
    return lo

def make_layer(text, font_path, size=None, target_w=None, mode="white",
               color=WHITE, rotation=0, stroke=0):
    if size is None: size = fit_size(text, font_path, target_w)
    font = ImageFont.truetype(font_path, size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    bbox = tmp.textbbox((0, 0), text, font=font, stroke_width=stroke)
    tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
    pad = 70
    mask = Image.new("L", (tw+2*pad, th+2*pad), 0)
    ImageDraw.Draw(mask).text((pad-bbox[0], pad-bbox[1]), text, font=font, fill=255,
                              stroke_width=stroke, stroke_fill=255)
    if mode == "gradient":
        grad = np.zeros((th+2*pad, tw+2*pad, 3), np.uint8)
        ys = np.linspace(0, 1, th+2*pad)
        for c in range(3):
            top = np.array(YEL_TOP)[c]; bot = np.array(YEL_BOT)[c]; midv = np.array(YEL_MID)[c]
            grad[:, :, c] = np.where(ys < 0.5, top+(midv-top)*(ys*2),
                                     midv+(bot-midv)*((ys-0.5)*2)).astype(np.uint8)[:, None]
        layer = Image.fromarray(grad, "RGB").convert("RGBA")
    elif mode == "outline":
        layer = Image.new("RGBA", (tw+2*pad, th+2*pad), color + (0,))
        layer.putalpha(mask)
    else:
        layer = Image.new("RGBA", (tw+2*pad, th+2*pad), color + (255,))
    layer.putalpha(mask)
    if rotation: layer = layer.rotate(rotation, expand=True, resample=Image.BICUBIC)
    return layer

def shadow_of(layer, alpha=150, blur=5):
    sh = Image.new("RGBA", layer.size, (0, 0, 0, alpha))
    sh.putalpha(layer.split()[3].filter(ImageFilter.GaussianBlur(blur)))
    return sh

def paste_scaled(base, layer, cx, cy, scale=1.0, alpha=1.0, dy=0):
    if alpha <= 0.01: return
    if scale != 1.0:
        nw, nh = max(2, int(layer.size[0]*scale)), max(2, int(layer.size[1]*scale))
        layer = layer.resize((nw, nh), Image.LANCZOS)
    if alpha < 0.99:
        layer = layer.copy()
        layer.putalpha(layer.split()[3].point(lambda v: int(v*alpha)))
    base.paste(layer, (int(cx-layer.size[0]/2), int(cy-layer.size[1]/2+dy)), layer)

def paste_layer(base, layer, cx, cy, alpha=1.0):
    paste_scaled(base, layer, cx, cy, 1.0, alpha)

# easings (one family)
def eoq(x): x = max(0.0, min(1.0, x)); return 1-(1-x)**5
def eiq(x): x = max(0.0, min(1.0, x)); return x**5
def eio(x):
    x = max(0.0, min(1.0, x))
    return 4*x**3 if x < 0.5 else 1-((-2*x+2)**3)/2
def eob(x, c1=1.4):
    x = max(0.0, min(1.0, x)); c3 = c1+1
    return 1 + c3*(x-1)**3 + c1*(x-1)**2
def smoothstep(x): x = max(0.0, min(1.0, x)); return x*x*(3-2*x)

def pop_state(t, start, end, pop_dur=0.38, exit_dur=0.18):
    if t < start or t > end: return None
    pt = t-start
    scale = 0.6 + 0.4*eob(pt/pop_dur) if pt < pop_dur else 1.0
    alpha = min(pt/0.10, 1.0)
    drop = 0
    rem = end-t
    if rem < exit_dur:
        alpha *= rem/exit_dur; drop = (1-rem/exit_dur)*40
    return scale, alpha, drop

# ---------- pre-render static layers ----------
hook_small = make_layer("W H O   I S   A N", F_MONT, size=54, stroke=3)
hook_big = make_layer("ENTREPRENEUR", F_ANTON, target_w=845, mode="white")
hook_q = make_layer("?", F_ANTON, size=185, mode="gradient")
hook_small_sh = shadow_of(hook_small, alpha=215, blur=3)
hook_big_sh = shadow_of(hook_big)
problem_L = make_layer("PROBLEM", F_ANTON, target_w=1040, mode="white")
problem_sh = shadow_of(problem_L)
solve_L = make_layer("SOLVE", F_ANTON, target_w=700, mode="gradient")
solve_sh = shadow_of(solve_L)
eff_L = make_layer("EFFICIENT", F_ANTON, target_w=1000, mode="white")
eff_sh = shadow_of(eff_L)
way_L = make_layer("WAY.", F_ANTON, target_w=620, mode="gradient")
final_L = make_layer("ENTREPRENEUR.", F_ANTON, target_w=1050, mode="gradient")
final_sh = shadow_of(final_L, alpha=170, blur=7)
opinion_L = make_layer("in my opinion,", F_MONTI, size=62, color=AMBER, rotation=-3)
innov_letters = []
_tmpf = ImageFont.truetype(F_ANTON, fit_size("INNOVATIVE", F_ANTON, 1040))
for ch in "INNOVATIVE":
    lay = make_layer(ch, F_ANTON, size=_tmpf.size, mode="gradient")
    innov_letters.append((ch, lay, _tmpf.getlength(ch)))
# marquee tile (outline, repeated)
marq_tile = make_layer("ENTREPRENEUR / ", F_ANTON, size=168, mode="outline", color=(255, 255, 255), stroke=3)
MARQ_W = marq_tile.size[0]
# brand tag
tag_L = make_layer("DRISHTI — THE INTERVIEW", F_MONT, size=34, stroke=1)
# dictionary card
card_title = make_layer("entrepreneur", F_ANTON, size=124, mode="white")
card_title_sh = shadow_of(card_title, alpha=120, blur=6)
card_phon = make_layer("/on-truh-pruh-NUR/", F_MONT, size=46, color=(185, 194, 208))
card_l1 = make_layer("noun — solves a problem,", F_MONT, size=52, stroke=2)
card_l2 = make_layer("innovatively & efficiently.", F_MONT, size=52, stroke=2)
F52 = ImageFont.truetype(F_MONT, 52)

def vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx-W/2)/(W/2))**2 + ((yy-H/2)/(H/2))**2)
    a = np.clip((r-0.55)*0.75, 0, 0.42)*255
    img = np.zeros((H, W, 4), np.uint8); img[:, :, 3] = a.astype(np.uint8)
    return Image.fromarray(img, "RGBA")
VIG = vignette()
rng = np.random.default_rng(42)
GRAINS = [(rng.integers(-5, 6, (H, W, 1))).astype(np.int16) for _ in range(10)]

# ---------- cinematic grade: media-use teal-orange-blockbuster params ----------
_LUT = None; _TINT = None
def _grade_init():
    global _LUT, _TINT
    if _LUT is not None: return
    xs = np.arange(256, dtype=np.float32)/255.0
    lut = (xs-0.5)*1.18 + 0.5 + 0.06*np.sin((xs-0.5)*np.pi)
    _LUT = np.clip(lut*255+0.5, 0, 255).astype(np.uint8)
    tint = np.zeros((256, 3), np.float32)
    sh = np.array([-0.04, 0.05, 0.09], np.float32); hi = np.array([0.10, 0.04, -0.03], np.float32)
    for lv in range(256):
        lf = lv/255.0
        sw = min(1.0, max(0.0, (0.52-lf)*2.4)); hw = min(1.0, max(0.0, (lf-0.48)*2.4))
        tint[lv] = (sw*sh + hw*hi)*(0.62*0.85)*255.0
    _TINT = tint

def grade(rgb):
    _grade_init()
    x = cv2.LUT(rgb, _LUT)
    hsv = cv2.cvtColor(x, cv2.COLOR_RGB2HSV)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1].astype(np.float32)*1.16, 0, 255).astype(np.uint8)
    x = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    lum = cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)
    x = np.clip(x.astype(np.int16) + _TINT[lum].astype(np.int16), 0, 255).astype(np.uint8)
    return x

_FONTCACHE = {}
def cap_font(sz):
    f = _FONTCACHE.get(sz)
    if f is None:
        f = ImageFont.truetype(F_CAP, sz); _FONTCACHE[sz] = f
    return f

# ---------- karaoke captions (word-level, answer offset -0.50) ----------
# (phrase, [(word, start), ...])
CHUNKS = [
    ([("sir,", 1.40), ("an", 1.80), ("entrepreneur", 1.94), ("is", 2.32), ("someone,", 2.78)], 1.40, 3.52),
    ([("in", 3.56), ("my", 3.66), ("opinion,", 3.86)], 3.56, 4.62),
    ([("who", 4.68), ("actually", 5.22), ("has", 6.38), ("a", 6.78), ("problem", 6.90), ("to", 7.36), ("solve", 7.66)], 4.68, 8.60),
    ([("and", 8.04), ("he's", 8.36), ("going", 8.70), ("to", 8.84), ("do", 9.08), ("that", 9.30)], 8.60, 9.48),
    ([("in", 9.52), ("the", 9.72), ("most", 9.84), ("innovative", 10.04)], 9.52, 10.55),
    ([("and", 10.58), ("capable", 10.82), ("way,", 11.16), ("efficient", 11.54), ("way.", 11.84)], 10.58, 12.50),
    ([("sir,", 12.58), ("in", 12.74), ("my", 12.80), ("opinion,", 12.96)], 12.58, 13.24),
    ([("that", 13.26), ("is", 13.50), ("an", 13.66), ("entrepreneur.", 13.78)], 13.26, 14.08),
]
HERO_HIDE = [(6.82, 9.28), (9.96, 11.42), (11.46, 12.56), (13.70, 14.12)]
F_CAP = "work/fonts/ArchivoBlack-Regular.ttf"

def draw_karaoke(base, shapes, t):
    hide = 0.0
    for s, e in HERO_HIDE:
        if s-0.12 <= t <= e: hide = 1.0
    if hide and not (6.82 <= t <= 9.28 or 9.96 <= t <= 11.42 or 11.46 <= t <= 12.56 or 13.70 <= t <= 14.12):
        hide = 0.0
    for words, cs, ce in CHUNKS:
        if cs <= t <= ce:
            ga = 1.0-hide
            if ga <= 0: return
            # chunk pop-in
            cin = eoq((t-cs)/0.16)
            ga *= min(cin*1.4, 1.0)
            # measure with base size 50, active word up to 62
            def wlen(w, active=False):
                f = cap_font(52 if active else 40)
                return f.getlength(w)
            total = sum(wlen(w) for w, _ in words) + 18*(len(words)-1)
            pw, ph = total+72, 108
            px, py = 540-pw/2, 1360-ph/2
            _pill = Image.new("RGBA", (int(pw), int(ph)), (0, 0, 0, 0))
            ImageDraw.Draw(_pill).rounded_rectangle([0, 0, pw-1, ph-1], radius=34,
                                fill=(8, 9, 12, int(168*ga)), outline=(255, 255, 255, int(46*ga)), width=2)
            base.paste(_pill, (int(px), int(py)), _pill)
            x = px+36; ybase = 1360
            for wi, (w, wst) in enumerate(words):
                active = (t >= wst) and (wi == len(words)-1 or t < words[wi+1][1])
                passed = t >= wst
                if active:
                    prog = min((t-wst)/0.18, 1.0)
                    sz = int(40 + 12*eob(prog))
                    col = (255, 196, 0)
                elif passed:
                    sz = 40; col = (255, 255, 255)
                else:
                    sz = 40; col = (255, 255, 255)
                f = cap_font(sz)
                alpha = int(245*ga) if (active or passed) else int(110*ga)
                # draw on temp for alpha correctness
                tmp = Image.new("RGBA", (int(f.getlength(w))+28, 84), (0, 0, 0, 0))
                ImageDraw.Draw(tmp).text((8, 4), w, font=f, fill=col+(255,), stroke_width=1, stroke_fill=(0, 0, 0, 255))
                tmp.putalpha(tmp.split()[3].point(lambda v: int(v*alpha/255)))
                base.paste(tmp, (int(x), int(ybase-40)), tmp)
                x += f.getlength(w)+18
            return

PUNCHES = [(6.90, 0.05), (10.04, 0.06), (11.54, 0.04), (13.78, 0.08)]
def zoom_at(t):
    if t < 1.10: return 1.0 + 0.04*eio(t/1.10)
    z = 1.02 + 0.07*eio((t-1.10)/12.5)
    for s, peak in PUNCHES:
        if t >= s+0.25: z += peak*(1-smoothstep((t-(s+0.55))/0.6)) if t > s+0.55 else peak
        elif t >= s: z += peak*smoothstep((t-s)/0.25)
    return z

def main():
    cap = cv2.VideoCapture(SRC)
    total = int(TOTAL*FPS)
    print(f"v2 rendering {total} frames @60fps", flush=True)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
    shapes = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    last = None
    for i in range(total):
        t = i/FPS
        ok, frame = cap.read()
        if ok: last = frame
        if last is None: frame = np.zeros((1080, 1920, 3), np.uint8)
        else: frame = last
        shot1 = t < 1.10
        cx = 700 if shot1 else 1065 - 10*smoothstep((t-1.10)/12.0)
        cy = 520 if shot1 else 515
        z = zoom_at(t)
        w2, h2 = 607/z, 1080/z
        x0 = int(max(0, min(cx-w2/2, 1920-w2))); y0 = int(max(0, min(cy-h2/2, 1080-h2)))
        x1, y1 = int(x0+w2), int(y0+h2)
        vert = cv2.resize(frame[y0:y1, x0:x1], (W, H), interpolation=cv2.INTER_LANCZOS4)
        rgb = grade(cv2.cvtColor(vert, cv2.COLOR_BGR2RGB))
        # whip-blur transition at cut
        if 1.02 <= t <= 1.22:
            prog = (t-1.02)/0.20
            mixf = math.sin(prog*math.pi)*0.8
            blurred = cv2.GaussianBlur(rgb, (31, 7), 0)
            rgb = cv2.addWeighted(rgb, 1-mixf, blurred, mixf, 0)
        # film grain
        rgb = np.clip(rgb.astype(np.int16) + GRAINS[i % 10], 0, 255).astype(np.uint8)
        base = Image.fromarray(rgb).convert("RGBA")
        ImageDraw.Draw(shapes).rectangle([0, 0, W, H], fill=(0, 0, 0, 0))
        d = ImageDraw.Draw(shapes)

        # ---- back marquee (segmentation) ----
        if 1.94 <= t <= 5.10 and not shot1:
            small = cv2.resize(frame, (960, 540))
            res = seg.process(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
            m = cv2.resize(res.segmentation_mask, (1920, 1080))
            m8 = cv2.erode((m > 0.5).astype(np.uint8)*255, np.ones((3, 3), np.uint8), iterations=1)
            mfull = cv2.GaussianBlur(cv2.resize(m8[y0:y1, x0:x1], (W, H),
                                    interpolation=cv2.INTER_LANCZOS4).astype(np.float32)/255.0, (0, 0), 1.6)
            back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fade = min((t-1.94)/0.25, 1.0) * (min((5.10-t)/0.35, 1.0) if t > 4.75 else 1.0)
            off = int(t*270) % MARQ_W
            for k in range(-1, 3):
                paste_layer(back, marq_tile, -off + MARQ_W/2 + k*MARQ_W, 318, alpha=0.62*fade)
            ba = np.asarray(back).astype(np.float32); ba[:, :, 3] *= (1.0-mfull)
            base = Image.alpha_composite(base, Image.fromarray(ba.astype(np.uint8), "RGBA"))
            subj = Image.fromarray(rgb).convert("RGBA")
            sa = np.asarray(subj).astype(np.float32); sa[:, :, 3] = mfull*255
            base = Image.alpha_composite(base, Image.fromarray(sa.astype(np.uint8), "RGBA"))

        # ---- hook (Q shot) ----
        if t < 1.22:
            st = pop_state(t, 0.05, 1.14, pop_dur=0.4)
            if st:
                paste_scaled(base, hook_small_sh, 540, 1142, st[0], st[1])
                paste_scaled(base, hook_small, 540, 1135, st[0], st[1])
            st = pop_state(t, 0.38, 1.14, pop_dur=0.45)
            if st:
                paste_scaled(base, hook_big_sh, 540, 1298, st[0], st[1]*0.9)
                paste_scaled(base, hook_big, 540, 1290, st[0], st[1])
                bob = math.sin(t*9)*7*max(0.0, 1-(t-0.38))
                paste_scaled(base, hook_q, 1002, 1290+bob, st[0], st[1])
                prog = smoothstep((t-0.55)/0.4)
                d.line([270, 1420, 270+540*prog, 1420], fill=(255, 122, 0, int(255*st[1])), width=9)

        # ---- opinion italic moments ----
        for s0, e0 in [(3.56, 4.95), (12.58, 13.68)]:
            st = pop_state(t, s0, e0, pop_dur=0.3)
            if st:
                paste_scaled(base, opinion_L, 305, 1015, st[0], st[1])
                prog = smoothstep((t-s0-0.08)/0.5)
                pts = []
                x_start, x_end = 120, 120+430*prog
                for xx in range(int(x_start), int(x_end), 14):
                    pts.append((xx, 1062 + 5*math.sin((xx-x_start)/16.0)))
                if len(pts) > 1:
                    d.line(pts, fill=(255, 176, 0, int(230*st[1])), width=5)

        # ---- PROBLEM -> SOLVE hero ----
        st = pop_state(t, 6.90, 9.28, pop_dur=0.42)
        if st:
            paste_scaled(base, problem_sh, 540, 1168, st[0], st[1]*0.9)
            paste_scaled(base, problem_L, 540, 1158, st[0], st[1])
            prog = smoothstep((t-7.02)/0.45)
            ax1, ax2 = 230, 230+620*prog
            af = st[1]
            d.line([ax1, 1318, ax2, 1318], fill=(255, 176, 0, int(255*af)), width=11)
            if prog > 0.05:
                d.polygon([(ax2, 1288), (ax2, 1348), (ax2+38, 1318)], fill=(255, 176, 0, int(255*af)))
        st = pop_state(t, 7.66, 9.28, pop_dur=0.42)
        if st:
            paste_scaled(base, solve_sh, 540, 1478, st[0], st[1]*0.9)
            paste_scaled(base, solve_L, 540, 1468, st[0], st[1])

        # ---- INNOVATIVE letter stagger ----
        if 10.04 <= t <= 11.42:
            total_w = sum(w for _, _, w in innov_letters)
            x = 540-total_w/2
            for li, (ch, lay, lw) in enumerate(innov_letters):
                ls = 10.04 + li*0.055
                if t < ls: x += lw; continue
                pt = t-ls
                p = eob(min(pt/0.38, 1.0), c1=1.9)
                yoff = (1-p)*-300 if pt < 0.38 else 0
                a = min(pt/0.08, 1.0)
                rem = 11.42-t
                if rem < 0.18: a *= rem/0.18
                paste_scaled(base, lay, x+lw/2, 1215+yoff, 1.0, a)
                x += lw

        # ---- EFFICIENT slide-in + streaks, WAY pop ----
        st = pop_state(t, 11.54, 12.56, pop_dur=0.3, exit_dur=0.16)
        if st and t < 12.56:
            prog = eoq((t-11.54)/0.34)
            xo = (1-prog)*-560
            for gi, ga in [(-52, 0.22), (-26, 0.45)]:
                paste_scaled(base, eff_L, 540+xo+gi, 1158, 1.0, st[1]*ga*(1-prog*0.4))
            paste_scaled(base, eff_sh, 540+xo, 1170, 1.0, st[1]*0.9)
            paste_scaled(base, eff_L, 540+xo, 1158, 1.0, st[1])
            for si in range(6):
                sx = ((t*1500 + si*430) % 1450) - 260
                sy = 1010 + si*44
                d.rectangle([sx, sy, sx+190, sy+5], fill=(255, 255, 255, int(80*st[1])))
        st = pop_state(t, 11.84, 12.56, pop_dur=0.4, exit_dur=0.16)
        if st:
            paste_scaled(base, way_L, 540, 1405, st[0], st[1])

        # ---- final ENTREPRENEUR. ----
        st = pop_state(t, 13.78, 14.45, pop_dur=0.5, exit_dur=0.4)
        if st:
            paste_scaled(base, final_sh, 540, 1252, st[0], st[1]*0.9)
            paste_scaled(base, final_L, 540, 1240, st[0], st[1])

        # ---- karaoke pill ----
        draw_karaoke(base, shapes, t)

        # ---- brand tag + progress ----
        tag_a = smoothstep((t-0.35)/0.35) * (1-smoothstep((t-13.9)/0.4) if t > 13.9 else 1.0)
        if tag_a > 0:
            paste_layer(base, tag_L, 62+tag_L.size[0]/2, 74, alpha=0.92*tag_a)
            d.rectangle([38, 60, 52, 74], fill=(255, 150, 0, int(255*tag_a)))
        d.rectangle([0, 0, W, 6], fill=(255, 255, 255, 60))
        d.rectangle([0, 0, int(W*t/TOTAL), 6], fill=(255, 150, 0, 225))

        base = Image.alpha_composite(base, shapes)
        base = Image.alpha_composite(base, VIG)

        # ---- outro: dictionary definition card (typewriter) ----
        if t > 14.02:
            fa = smoothstep((t-14.02)/0.45)
            black = Image.new("RGBA", (W, H), (0, 0, 0, int(255*fa)))
            base = Image.alpha_composite(base, black)
            if t > 14.42:
                d2 = ImageDraw.Draw(base)
                pt = t-14.48
                s = 0.65+0.35*eob(min(pt/0.4, 1.0)) if pt < 0.4 else 1.0
                paste_scaled(base, card_title_sh, 118+card_title.size[0]//2, 792, s, 0.9)
                paste_scaled(base, card_title, 118+card_title.size[0]//2, 782, s, 1.0)
                if t > 14.72:
                    paste_layer(base, card_phon, 120+card_phon.size[0]//2, 902, alpha=min((t-14.72)/0.25, 1.0))
                prog = smoothstep((t-14.92)/0.45)
                d2.rectangle([120, 962, 120+int(560*prog), 973], fill=(255, 150, 0, 255))
                for lay, yy, ts, txt in [(card_l1, 1062, 15.08, "noun — solves a problem,"),
                                         (card_l2, 1142, 15.24, "innovatively & efficiently.")]:
                    if t > ts:
                        nch = int((t-ts)*30)
                        shown = txt[:nch]
                        cw = F52.getlength(shown) if shown else 0
                        # crop layer: pad=70 baked in make_layer
                        crop_w = int(70 + cw + 14)
                        crop = lay.crop((0, 0, min(crop_w, lay.size[0]), lay.size[1]))
                        paste_layer(base, crop, 120+crop.size[0]/2, yy)
                        if nch < len(txt) and int(t*60) % 38 < 22:
                            d2.rectangle([118+crop.size[0]-70+4, yy-26, 118+crop.size[0]-70+18, yy+26],
                                         fill=(255, 150, 0, 255))
            if t > 16.95:
                fa2 = smoothstep((t-16.95)/0.25)
                black = Image.new("RGBA", (W, H), (0, 0, 0, int(255*fa2)))
                base = Image.alpha_composite(base, black)

        enc.stdin.write(np.asarray(base.convert("RGB")).tobytes())
        if i % 120 == 0: print(f"frame {i}/{total} t={t:.1f}s", flush=True)
    cap.release(); seg.close()
    enc.stdin.close(); enc.wait()
    print("DONE", OUT, flush=True)

if __name__ == "__main__":
    main()
