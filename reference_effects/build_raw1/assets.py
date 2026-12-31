#!/usr/bin/env python3
"""
assets.py — all PNG assets for the raw1 build ("Copy styles" 1:1 rebuild).
Measured geometry from REF.md. User's romanized Hinglish words (MAPPING.md).
Outputs to .cache/build_raw1/assets/
"""
from __future__ import annotations

import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
FONTS = os.path.join(ROOT, "reference_effects", "fonts")
OUT = os.path.join(ROOT, ".cache", "build_raw1", "assets")
os.makedirs(OUT, exist_ok=True)

INK = (10, 10, 10, 255)
PAPER = (247, 243, 234)
BEIGE = (241, 234, 227)
DOT = (219, 212, 203)
CORAL = (223, 116, 86)
TEAL_CHIP = (0, 169, 154)
TEAL_SIL = (52, 224, 201)
TEAL_SHADOW = (23, 175, 152)
MARKER = (226, 15, 26, 200)
NEON_PINK = (255, 70, 170)
NEON_CORE = (255, 241, 250)

RAW = os.path.join(ROOT, "google_drive", "raw1.mp4")


def F(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def save(img, name):
    img.save(os.path.join(OUT, name))
    print("asset", name, img.size)


# ---------- page card (beige + dots) ----------
def page_card():
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), BEIGE[:3])
    d = ImageDraw.Draw(img)
    for y in range(22, H, 44):
        for x in range(22, W, 44):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=DOT)
    save(img, "page.png")


# ---------- word chips: white fill + black stroke ----------
def word_chip(text, size, name, maxw=700):
    font = F("ArchivoBlack-Regular.ttf", size)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    w = int(d.textbbox((0, 0), text, font=font)[2]) + 24
    h = int(size * 1.25) + 24
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((12, 10), text, font=font, fill=(255, 255, 255, 255), stroke_width=max(6, size // 9),
           stroke_fill=(0, 0, 0, 255))
    save(img, name)


# ---------- comic bubble ----------
def bubble(text, name, scale=2):
    font = F("Bangers-Regular.ttf", 84)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    lines = wrap(d, text.upper(), font, 380)
    w = max(int(d.textbbox((0, 0), ln, font=font)[2]) for ln in lines) + 90
    h = len(lines) * int(84 * 1.05) + 90 + 70
    img = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bw = 8 * scale
    bx0, by0 = 4, 4
    bw2 = bw // 2
    box = (bx0, by0, w * scale - 4, (h - 70) * scale - 4)
    d.rounded_rectangle(box, radius=int((box[3] - box[1]) * 0.40), fill=(255, 255, 255, 255),
                        outline=(0, 0, 0), width=bw)
    tx = int(w * scale * 0.30)
    d.polygon([(tx, box[3] - bw2), (tx - 40 * scale // 2, box[3] + 70 * scale), (tx + 90 * scale // 2, box[3] - bw2)],
              fill=(255, 255, 255, 255), outline=(0, 0, 0), width=bw)
    d.rectangle([tx - 30, box[3] - bw2, tx + 70, box[3]], fill=(255, 255, 255, 255))
    y = by0 + 40
    for ln in lines:
        lw = d.textbbox((0, 0), ln, font=font)[2]
        d.text(((w * scale - lw) / 2, y), ln, font=font, fill=(12, 12, 12, 255))
        y += int(84 * 1.05)
    img = img.resize((w, h), Image.LANCZOS)
    img = img.rotate(-1.5, expand=True, resample=Image.BICUBIC)
    save(img, name)


# ---------- neon script ----------
def neon(text, name):
    font = F("Caveat[wght].ttf", 190)
    if hasattr(font, "set_variation_by_axes"):
        try:
            font.set_variation_by_axes([700])
        except Exception:
            pass
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    w = int(d.textbbox((0, 0), text, font=font)[2]) + 160
    h = int(190 * 1.35) + 160
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.text(((w - d.textbbox((0, 0), text, font=font)[2]) / 2, 60), text, font=font, fill=NEON_PINK + (255,))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for radius, alpha in ((34, 90), (16, 130), (7, 180)):
        layer = glow.filter(ImageFilter.GaussianBlur(radius))
        arr = np.array(layer)
        arr[:, :, 3] = np.clip(arr[:, :, 3].astype(int) * alpha // 255, 0, alpha)
        out = Image.alpha_composite(out, Image.fromarray(arr))
    core = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core)
    cd.text(((w - d.textbbox((0, 0), text, font=font)[2]) / 2, 60), text, font=font, fill=NEON_CORE + (255,))
    out = Image.alpha_composite(out, core)
    save(out, name)


# ---------- marker circle stages ----------
def marker_stages(name_prefix):
    import math
    import random
    rng = random.Random(11)
    W, H = 560, 260
    spans = [0.62, 0.90, 1.12]
    for si, frac in enumerate(spans, 1):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cx, cy, rx, ry = W / 2, H / 2, W * 0.47, H * 0.42
        start = math.radians(-150)
        span = math.radians(360 * frac)
        steps = int(90 * frac) + 12
        for off in ((0, 0), (3, 2)):
            pts = []
            for i in range(steps + 1):
                t = i / steps
                ang = start + span * t
                wob = 1 + 0.02 * math.sin(9 * t + si) + rng.uniform(-0.008, 0.008)
                pts.append((cx + rx * wob * math.cos(ang) + off[0], cy + ry * wob * math.sin(ang) + off[1]))
            d.line(pts, fill=MARKER, width=13, joint="curve")
        save(img, f"{name_prefix}_stage{si}.png")


# ---------- newspaper page ----------
def newspaper():
    W, H = 1080, 1560
    page = Image.new("RGB", (W, H), PAPER[:3])
    d = ImageDraw.Draw(page)
    import random
    rng = random.Random(7)
    for _ in range(2600):
        x, y = rng.random() * W, rng.random() * H
        g = rng.randint(190, 225)
        d.point((x, y), fill=(g, g, g))
    head_font = F("Anton-Regular.ttf", 150)
    body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 30)
    small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    m = int(W * 0.06)
    y = m
    d.text(((W - d.textbbox((0, 0), "THE STORY TIMES", font=head_font)[2]) / 2, y), "THE STORY TIMES",
           font=head_font, fill=INK[:3])
    y += 150 * 1.15
    dl = "CREATOR EDITION · FREE"
    d.text(((W - d.textbbox((0, 0), dl, font=small_font)[2]) / 2, y), dl, font=small_font, fill=(90, 88, 82))
    y += 30 * 1.4
    y = int(y)
    d.rectangle([m, y, W - m, y + 10], fill=INK[:3])
    y += 34
    # headline: LEFT BLANK (typed word-by-word in build via chips)
    headline = "YE BAAT 100% SUCH SACH HAI"
    hsize = 150
    head_font = F("Anton-Regular.ttf", hsize)
    lines = ["YE BAAT 100%", "SUCH SACH HAI"]
    while max(d.textbbox((0, 0), ln, font=head_font)[2] for ln in lines) > W - 2 * m:
        hsize = int(hsize * 0.92)
        head_font = F("Anton-Regular.ttf", hsize)
    # word chips for typing animation (page-local coords saved)
    hx, hw = [], []
    yy = y
    hmeta = dict(size=hsize, lines=[], y0=int(y))
    for li, ln in enumerate(lines):
        lw = d.textbbox((0, 0), ln, font=head_font)[2]
        x0 = (W - lw) / 2
        xx = x0
        for wtok in ln.split():
            tw = d.textbbox((0, 0), wtok + " ", font=head_font)[2]
            hmeta["lines"].append(dict(word=wtok, x=int(xx), y=int(yy)))
            xx += tw
        yy += hsize * 1.06
    import json as _json
    _json.dump(hmeta, open(os.path.join(OUT, "headline_meta.json"), "w"))
    # save each headline word as chip
    hf = head_font
    for ent in hmeta["lines"]:
        wimg = Image.new("RGBA", (int(d.textbbox((0, 0), ent["word"], font=hf)[2]) + 12, int(hsize * 1.1) + 12),
                         (0, 0, 0, 0))
        wd = ImageDraw.Draw(wimg)
        wd.text((6, 6), ent["word"], font=hf, fill=INK[:3])
        save(wimg, f"hword_{ent['word'].replace('%','pc')}.png")
    y = int(yy + 16)
    d.rectangle([m, y, W - m, y + 4], fill=INK[:3])
    y += 26
    # halftone photo (user's frame) + caption "EK CHEEZ MISS." (circle target)
    cap = cv2.VideoCapture(RAW)
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(8.0 * 30)); ok, fr = cap.read()
    cap.release()
    ph = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
    ph = Image.fromarray(ph)
    ph = ImageOps.autocontrast(ImageOps.grayscale(ph))
    col_w = (W - 2 * m - 60) // 2
    ph = ph.resize((col_w, int(col_w * 0.9)), Image.LANCZOS)
    ph = ph.convert("1", dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")
    page.paste(ph, (m, y))
    d.rectangle([m - 2, y - 2, m + col_w + 2, y + int(col_w * 0.9) + 2], outline=INK[:3], width=3)
    cap_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 44)
    cy = y + int(col_w * 0.9) + 14
    caption_y = cy  # remember for marker placement
    d.text((m, cy), "EK CHEEZ MISS.", font=cap_font, fill=INK[:3])
    ph_h = int(col_w * 0.9) + 14 + 60
    # body = user's speech words
    body = ("Content creator banna aur influencer banna bahut aasan hai. Aapko ek phone chahiye. "
            "Ye cheez to aapne bahut zyada suni hogi. Aur log mujhe bhi yahi advice karte the. "
            "But is mein ek cheez hamesha log miss kar jaate hain. Ke phone se aap viral bhi ho jaate ho. "
            "Lekin viral hone mein aur sustainable income banane mein zameen aasmaan ka farak hai. "
            "Jab aapka content professionally use hota hai, paid campaigns milte hain, "
            "tab aapki quality matters karti hai. ")
    x0, x1 = m, m + col_w + 60
    d.rectangle([x1 - 34, y, x1 - 32, H - m], fill=(210, 205, 196))
    words = body.split()
    half = len(words) // 2
    for (cx, txt, skip) in ((x0, " ".join(words[:half]), ph_h), (x1, " ".join(words[half:]), 0)):
        cy = y + skip
        for ln in wrap(d, txt, body_font, col_w):
            if cy > H - m - 30:
                break
            d.text((cx, cy), ln, font=body_font, fill=INK[:3])
            cy += int(30 * 1.3)
    save(page, "page_news.png")
    # marker placement data (page-local -> clip scale computed in build)
    import json
    json.dump(dict(caption_y=caption_y, caption_x=m, page_w=W, page_h=H),
              open(os.path.join(OUT, "news_meta.json"), "w"))


# ---------- sign chips (dark chip + white caps) ----------
def sign_chip(lines, name, width=420):
    font = F("ArchivoBlack-Regular.ttf", 64)
    pad = 36
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    lh = int(64 * 1.28)
    w = max(int(d.textbbox((0, 0), ln, font=font)[2]) for ln in lines) + pad * 2
    h = lh * len(lines) + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=(16, 16, 22, 235))
    y = pad
    for ln in lines:
        lw = d.textbbox((0, 0), ln, font=font)[2]
        d.text(((w - lw) / 2, y), ln, font=font, fill=(255, 255, 255, 255))
        y += lh
    save(img, name)


# ---------- comic panels ----------
def panel(frame_t, caption, name, width=480, rot=2.0):
    font = F("LuckiestGuy-Regular.ttf", 96)
    cap = cv2.VideoCapture(RAW)
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame_t * 30)); ok, fr = cap.read()
    cap.release()
    photo = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    pw, ph = width, int(width * 1.15)
    photo = ImageOps.fit(photo, (pw, ph), Image.LANCZOS, centering=(0.5, 0.35))
    mat, b = 18, 10
    W, H = pw + 2 * mat + 2 * b, ph + 2 * mat + 2 * b
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)
    d.rectangle([0, 0, W, H], fill=(255, 255, 255, 255))
    d.rectangle([0, 0, W, H], outline=INK[:3], width=b)
    panel.paste(photo, (mat + b // 2, mat + b // 2))
    tx, ty = 22, H - int(96 * 1.35) - 14
    d.text((tx - 4, ty - 4), caption.upper(), font=font, fill=(255, 255, 255, 255),
           stroke_width=8, stroke_fill=INK[:3])
    panel = panel.rotate(rot, expand=True, resample=Image.BICUBIC)
    canvas = Image.new("RGBA", (panel.width + 50, panel.height + 50), (0, 0, 0, 0))
    sd = ImageDraw.Draw(canvas)
    sd.rectangle([25, 25, panel.width + 25, panel.height + 25], fill=(0, 0, 0, 120))
    layer = canvas.filter(ImageFilter.GaussianBlur(14))
    layer.paste(panel, (25, 25), panel)
    out = layer.crop((15, 15, layer.width - 15, layer.height - 15))
    save(out, name)


# ---------- teal silhouette from user's frame ----------
def teal_silhouette():
    alpha = np.load(os.path.join(ROOT, ".cache", "mask_test", "alpha_00015.npy"))
    cap = cv2.VideoCapture(RAW)
    cap.set(cv2.CAP_PROP_POS_FRAMES, 15); ok, fr = cap.read()
    cap.release()
    H, W = fr.shape[:2]
    a = (alpha * 255).astype(np.uint8)
    # crop to subject bbox, pad
    ys, xs = np.where(a > 40)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    pad = 8
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(W, x1 + pad), min(H, y1 + pad)
    cut = fr[y0:y1, x0:x1]
    ac = a[y0:y1, x0:x1]
    # scale to silhouette height ~553 (clip-local, measured ref bbox y309-862)
    target_h = 553
    s = target_h / ac.shape[0]
    new_w = max(1, int(ac.shape[1] * s))
    acr = cv2.resize(ac, (new_w, target_h), interpolation=cv2.INTER_LINEAR)
    teal_main = np.zeros((target_h, new_w, 4), np.uint8)
    teal_main[:, :, 0] = TEAL_SIL[0]; teal_main[:, :, 1] = TEAL_SIL[1]; teal_main[:, :, 2] = TEAL_SIL[2]
    teal_main[:, :, 3] = acr
    # composite on one canvas: shadow behind (+dx,+dy), main teal on top
    dx = dy = 10
    CW, CH = new_w + dx, target_h + dy
    sh_col = np.zeros((CH, CW, 3), np.float32)
    sh_col[:, :] = TEAL_SHADOW[:3]
    sh_a = np.zeros((CH, CW), np.float32)
    sh_a[dy:, dx:] = acr.astype(np.float32) / 255.0
    mn_col = np.zeros((CH, CW, 3), np.float32)
    mn_col[:, :] = TEAL_SIL[:3]
    mn_a = np.zeros((CH, CW), np.float32)
    mn_a[:target_h, :new_w] = acr.astype(np.float32) / 255.0
    out_a = np.clip(sh_a + mn_a * (1 - sh_a), 0, 1)
    rgb = sh_col * sh_a[..., None] * (1 - mn_a[..., None]) + mn_col * mn_a[..., None]
    comp = np.zeros((CH, CW, 4), np.uint8)
    comp[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    comp[:, :, 3] = (out_a * 255).astype(np.uint8)
    img = Image.fromarray(comp, "RGBA")
    save(img, "silhouette.png")


# ---------- outro card content ----------
def outro_text():
    # script brand
    img = Image.new("RGBA", (900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = F("DancingScript[wght].ttf", 120)
    if hasattr(font, "set_variation_by_axes"):
        try:
            font.set_variation_by_axes([700])
        except Exception:
            pass
    txt = "Burki BROTHERS"
    d.text(((900 - d.textbbox((0, 0), txt, font=font)[2]) / 2, 20), txt, font=font, fill=(255, 255, 255, 255))
    save(img, "outro_brand.png")
    for i, line in enumerate(["IF YOU WANT", "MORE VIDEOS LIKE THIS,", "COMMENT DOWN BELOW"]):
        word_chip(line, 66, f"outro_line{i}.png", maxw=560)


if __name__ == "__main__":
    page_card()
    # slot 1 typing words
    word_chip("CONTENT CREATOR", 60, "type1.png")
    word_chip("INFLUENCER", 60, "type2.png")
    # slot 2 bubbles
    bubble("INFLUENCER", "bubble1.png")
    bubble("BANNA", "bubble2.png")
    # slot 3 captions
    for i, w in enumerate(["BAHUT", "AASAN HAI", "EK PHONE", "CHAHIYE"]):
        word_chip(w, 58, f"cap3_{i}.png")
    # slot 4 labels
    word_chip("PHONE", 40, "label4.png")
    word_chip("SUNA HAI", 36, "label4b.png")
    # slot 5 panels + captions
    panel(4.8, "YE CHEEZ", "panel1.png", rot=-2.5)
    panel(5.4, "AAPNE", "panel2.png", rot=2.0)
    panel(6.0, "SUNI HOGI", "panel3.png", rot=-1.5)
    for i, w in enumerate(["BAHUT ZYADA", "SUNI HOGI", "AUR LOG", "MUJHE BHI"]):
        word_chip(w, 56, f"cap5_{i}.png")
    newspaper()
    marker_stages("marker")
    sign_chip(["PHONE SE", "VIRAL", "BHI HO"], "sign1.png")
    sign_chip(["AAP BHI"], "sign2.png")
    neon("Zameen Aasmaan", "neon.png")
    teal_silhouette()
    outro_text()
    print("ALL ASSETS DONE")
