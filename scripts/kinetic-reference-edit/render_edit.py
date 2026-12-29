#!/usr/bin/env python3
"""Reference-style (HyperVisuals) kinetic edit renderer.
Vertical 9:16, per-shot reframe, punch zooms, giant gradient text BEHIND subject
(MediaPipe selfie segmentation), glowing front kinetic words, outro card.
Input : work/raw/tight.mp4 (silence-tightened + graded, answer offset -0.50s)
Output: pipe -> work/out/edit_video_only.mp4 (silent, audio muxed later)
"""
import subprocess, os, sys, math
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import mediapipe as mp

W, H, FPS = 1080, 1920, 30
SRC = "work/raw/tight.mp4"
OUT = "work/out/edit_video_only.mp4"
F_ANTON = "work/fonts/Anton-Regular.ttf"
F_ARCH = "work/fonts/ArchivoBlack-Regular.ttf"
F_MONT = "work/fonts/Montserrat.ttf"

YEL_TOP = (255, 216, 0); YEL_MID = (255, 170, 0); YEL_BOT = (255, 102, 0)
WHITE = (255, 255, 255); YELLOW = (255, 183, 0)

def fit_size(text, path, target_w, max_size=400):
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
    d = ImageDraw.Draw(mask)
    d.text((pad-bbox[0], pad-bbox[1]), text, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
    if mode == "gradient":
        grad = np.zeros((th+2*pad, tw+2*pad, 3), np.uint8)
        ys = np.linspace(0, 1, th+2*pad)
        for c in range(3):
            top = np.array(YEL_TOP)[c]; bot = np.array(YEL_BOT)[c]; midv = np.array(YEL_MID)[c]
            ch = np.where(ys < 0.5, top + (midv-top)*(ys*2), midv + (bot-midv)*((ys-0.5)*2)).astype(np.uint8)
            grad[:, :, c] = ch[:, None]
        layer = Image.fromarray(grad, "RGB").convert("RGBA")
    else:
        layer = Image.new("RGBA", (tw+2*pad, th+2*pad), color + (255,))
    layer.putalpha(mask)
    if rotation:
        layer = layer.rotate(rotation, expand=True, resample=Image.BICUBIC)
    glow = layer.filter(ImageFilter.GaussianBlur(9))
    return layer, glow, size

def shadow_of(layer):
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 150))
    sh.putalpha(layer.split()[3].filter(ImageFilter.GaussianBlur(5)))
    return sh

ELEMENTS = []
def el(text, kind, x, y, start, end, font=F_ANTON, size=None, target_w=None,
       mode="white", color=WHITE, rot=0, stroke=0, underline=False, hero=False):
    layer, glow, sz = make_layer(text, font, size, target_w, mode, color, rot, stroke)
    e = dict(text=text, kind=kind, x=x, y=y, start=start, end=end, layer=layer, glow=glow,
             shadow=shadow_of(layer) if kind == "front" else None,
             w=layer.size[0], h=layer.size[1], underline=underline, hero=hero)
    ELEMENTS.append(e); return e

# ---- front elements ----
el("WHO IS AN", "front", 540, 168, 0.02, 1.06, font=F_MONT, size=58, stroke=3)
el("ENTREPRENEUR?", "front", 540, 1505, 0.38, 1.06, target_w=990, mode="gradient", rot=-2, hero=True)
el("sir,", "front", 150, 1425, 1.40, 2.30, font=F_MONT, size=56, stroke=3)
el("is someone,", "front", 235, 1580, 2.76, 3.48, font=F_MONT, size=56, stroke=3)
el("in my opinion,", "front", 325, 1475, 3.56, 4.95, font=F_ARCH, size=64, color=YELLOW, rot=-2, underline=True)
el("who actually has a", "front", 310, 1605, 5.00, 6.80, font=F_MONT, size=54, stroke=3)
el("PROBLEM", "front", 540, 1310, 6.90, 9.30, target_w=1030, mode="gradient", rot=-1, hero=True)
el("TO SOLVE", "front", 540, 1585, 7.66, 9.30, target_w=930, mode="white", rot=-1, hero=True)
el("in the most", "front", 215, 1640, 9.52, 10.02, font=F_MONT, size=54, stroke=3)
el("EFFICIENT", "front", 540, 1325, 11.54, 12.52, target_w=980, mode="gradient", rot=-1, hero=True)
el("WAY.", "front", 540, 1700, 11.84, 12.52, target_w=640, mode="white", rot=-1)
el("sir, in my opinion", "front", 335, 1500, 12.58, 13.68, font=F_ARCH, size=60, color=YELLOW, rot=-2, underline=True)
el("that's an", "front", 195, 1645, 13.28, 13.92, font=F_MONT, size=56, stroke=3)
# ---- back elements (behind subject) ----
el("ENTREPRENEUR", "back", 530, 162, 1.94, 3.42, target_w=1120, mode="gradient", rot=4)
el("INNOVATIVE", "back", 530, 160, 10.04, 11.42, target_w=1100, mode="gradient", rot=4, hero=True)
el("ENTREPRENEUR", "back", 530, 162, 13.78, 14.50, target_w=1120, mode="gradient", rot=4)

def ease_out_back(x):
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3*(x-1)**3 + c1*(x-1)**2

def smoothstep(x):
    x = max(0.0, min(1.0, x)); return x*x*(3-2*x)

def elem_state(e, t):
    if t < e["start"] or t > e["end"]: return None
    pt = t - e["start"]
    scale = 0.55 + 0.45*ease_out_back(min(pt/0.24, 1.0)) if pt < 0.24 else 1.0
    if e["hero"] and pt < 0.24: scale = 0.5 + 0.5*ease_out_back(min(pt/0.26, 1.0))
    alpha = min(pt/0.07, 1.0)
    rem = e["end"] - t
    drop = 0
    if rem < 0.16:
        alpha *= rem/0.16; drop = (0.16-rem)/0.16 * 46
    elif e["kind"] == "back" and rem < 0.35:
        alpha *= rem/0.35
    return scale, alpha, drop

def paste_scaled(base, layer, cx, cy, scale, alpha, dy=0):
    if alpha <= 0.01: return
    if scale != 1.0:
        nw, nh = max(2, int(layer.size[0]*scale)), max(2, int(layer.size[1]*scale))
        layer = layer.resize((nw, nh), Image.LANCZOS)
    if alpha < 0.99:
        a = layer.split()[3].point(lambda v: int(v*alpha))
        layer = layer.copy(); layer.putalpha(a)
    x = int(cx - layer.size[0]/2); y = int(cy - layer.size[1]/2 + dy)
    base.paste(layer, (x, y), layer)

def draw_front(base, e, t, st):
    scale, alpha, drop = st
    paste_scaled(base, e["shadow"], e["x"], e["y"]+7, scale, alpha*0.9, dy=drop)
    paste_scaled(base, e["glow"], e["x"], e["y"], scale, alpha*0.85, dy=drop)
    paste_scaled(base, e["layer"], e["x"], e["y"], scale, alpha, dy=drop)
    if e["underline"] and t > e["start"]+0.05:
        prog = min((t-e["start"]-0.05)/0.30, 1.0)
        bw = int(e["w"]*0.62*prog*scale); bh = max(6, int(11*scale))
        uy = int(e["y"] + e["h"]*0.34*scale + drop)
        d = ImageDraw.Draw(base)
        d.rectangle([e["x"]-bw//2, uy, e["x"]+bw//2, uy+bh], fill=(255, 102, 0, int(255*alpha)))

PUNCHES = [(6.90, 0.05, 7.90, 8.50), (10.04, 0.07, 11.20, 11.90),
           (11.54, 0.07, 12.30, 12.80), (13.78, 0.09, 15.60, 15.60)]
def zoom_at(t):
    if t < 1.10: return 1.0 + 0.05*(t/1.10)
    z = 1.02 + min((t-1.10)*0.004, 0.045)
    for s, peak, hold, relax in PUNCHES:
        if t < s: continue
        if t < s+0.22: z += peak*smoothstep((t-s)/0.22)
        elif t < hold: z += peak
        elif t < relax: z += peak*(1-smoothstep((t-hold)/(relax-hold)))
    return z

def vignette():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx-W/2)/(W/2))**2 + ((yy-H/2)/(H/2))**2)
    a = np.clip((r-0.62)*0.62, 0, 0.34)*255
    img = np.zeros((H, W, 4), np.uint8); img[:, :, 3] = a.astype(np.uint8)
    return Image.fromarray(img, "RGBA")
VIG = vignette()

# outro card text layers
card_title, card_title_glow, _ = make_layer("ENTREPRENEUR", F_ANTON, target_w=950, mode="gradient")
card_l1, _, _ = make_layer("someone who solves a problem", F_MONT, size=52, stroke=2)
card_l2, _, _ = make_layer("the most innovative & efficient way.", F_MONT, size=52, stroke=2)

def draw_card(base, t):
    # title pop at 14.30
    pt = t - 14.30
    if pt > 0:
        s = 0.7 + 0.3*ease_out_back(min(pt/0.35, 1.0)) if pt < 0.35 else 1.0
        paste_scaled(base, card_title_glow, 540, 855, s, 0.8)
        paste_scaled(base, card_title, 540, 855, s, 1.0)
    pt2 = t - 14.48
    if pt2 > 0:
        bw = int(520*smoothstep(pt2/0.4))
        d = ImageDraw.Draw(base)
        d.rectangle([540-bw//2, 1006, 540+bw//2, 1018], fill=(255, 102, 0, 255))
    for layer, yy, st in [(card_l1, 1105, 14.60), (card_l2, 1182, 14.78)]:
        if t > st:
            a = min((t-st)/0.25, 1.0)
            paste_scaled(base, layer, 540, yy, 1.0, a)

def main():
    cap = cv2.VideoCapture(SRC)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    total = int(15.60*FPS)
    print(f"source frames={n} -> rendering {total} frames", flush=True)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "fast", "-crf", "17",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
    last_src = None
    for i in range(total):
        t = i/FPS
        ok, frame = cap.read()
        if ok: last_src = frame
        if last_src is None: frame = np.zeros((1080, 1920, 3), np.uint8)
        else: frame = last_src
        shot1 = t < 1.10
        cx, cy = (700, 515) if shot1 else (1065, 515)
        z = zoom_at(t)
        w2, h2 = 607/z, 1080/z
        x0 = int(max(0, min(cx-w2/2, 1920-w2))); y0 = int(max(0, min(cy-h2/2, 1080-h2)))
        x1, y1 = int(x0+w2), int(y0+h2)
        crop = frame[y0:y1, x0:x1]
        vert = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LANCZOS4)
        base = Image.fromarray(cv2.cvtColor(vert, cv2.COLOR_BGR2RGB)).convert("RGBA")

        active_back = [e for e in ELEMENTS if e["kind"] == "back" and elem_state(e, t)]
        if active_back:
            small = cv2.resize(frame, (960, 540))
            res = seg.process(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
            m = cv2.resize(res.segmentation_mask, (1920, 1080))
            m8 = (m > 0.5).astype(np.uint8)*255
            m8 = cv2.erode(m8, np.ones((3, 3), np.uint8), iterations=1)
            mcrop = m8[y0:y1, x0:x1]
            mfull = cv2.resize(mcrop, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)/255.0
            mfull = cv2.GaussianBlur(mfull, (0, 0), 1.6)
            back_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for e in active_back:
                st = elem_state(e, t)
                paste_scaled(back_canvas, e["layer"], e["x"], e["y"], st[0], st[1])
            ba = np.asarray(back_canvas).astype(np.float32)
            ba[:, :, 3] *= (1.0-mfull)
            base = Image.alpha_composite(base, Image.fromarray(ba.astype(np.uint8), "RGBA"))
            subj = Image.fromarray(cv2.cvtColor(vert, cv2.COLOR_BGR2RGB)).convert("RGBA")
            sa = np.asarray(subj).astype(np.float32); sa[:, :, 3] = mfull*255
            base = Image.alpha_composite(base, Image.fromarray(sa.astype(np.uint8), "RGBA"))

        for e in ELEMENTS:
            if e["kind"] != "front": continue
            st = elem_state(e, t)
            if st: draw_front(base, e, t, st)

        # cut flash at 1.10
        if 1.10 <= t < 1.28:
            fa = math.sin((t-1.10)/0.18*math.pi)*0.16
            flash = Image.new("RGBA", (W, H), (255, 255, 255, int(255*fa)))
            base = Image.alpha_composite(base, flash)

        base = Image.alpha_composite(base, VIG)

        # outro fade + card
        if t > 13.95:
            fa = smoothstep((t-13.95)/0.42)
            black = Image.new("RGBA", (W, H), (0, 0, 0, int(255*fa)))
            base = Image.alpha_composite(base, black)
            if t > 14.28: draw_card(base, t)

        enc.stdin.write(np.asarray(base.convert("RGB")).tobytes())
        if i % 60 == 0: print(f"frame {i}/{total} t={t:.1f}s", flush=True)
    cap.release(); seg.close()
    enc.stdin.close(); enc.wait()
    print("DONE", OUT, flush=True)

if __name__ == "__main__":
    main()
