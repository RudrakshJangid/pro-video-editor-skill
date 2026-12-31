#!/usr/bin/env python3
"""
build.py — frame-by-frame 1:1 rebuild of the "Copy styles" edit with the user's raw clip + words.
Output: .cache/build_raw1/silent.mp4 (h264, 30fps, 871 frames).
Geometry/audio/text per REF.md + MAPPING.md (measured). Pure code — no After Effects.
"""
from __future__ import annotations

import json
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
A = os.path.join(ROOT, ".cache", "build_raw1", "assets")
OUTD = os.path.join(ROOT, ".cache", "build_raw1")
RAW = os.path.join(ROOT, "google_drive", "raw1.mp4")
FONTS = os.path.join(ROOT, "reference_effects", "fonts")

W, H, FPS, N = 1080, 1920, 30, 871
CX, CY, CW, CH = 270, 529, 624, 999
CR = 24

TEAL_BGR = (154, 169, 0)
CORAL_BGR = (74, 120, 223)

page = cv2.imread(os.path.join(A, "page.png"))

ASSETS = {}
def asset(name):
    if name not in ASSETS:
        p = os.path.join(A, name)
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        assert im is not None, p
        ASSETS[name] = im
    return ASSETS[name]

cap = cv2.VideoCapture(RAW)
RAW_N = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
_cache_raw = {}

def raw_frame(t):
    i = int(round(t * FPS))
    i = max(0, min(RAW_N - 1, i))
    if i not in _cache_raw:
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, fr = cap.read()
        _cache_raw.clear()  # keep memory bounded
        _cache_raw[i] = fr if ok else np.zeros((1920, 1080, 3), np.uint8)
    return _cache_raw[i]

def to_clip(fr):
    r = cv2.resize(fr, (624, 1109), interpolation=cv2.INTER_AREA)
    y0 = (1109 - 999) // 2
    return r[y0:y0 + 999, :].copy()

corner_mask = np.zeros((CH, CW), np.uint8)
cv2.rectangle(corner_mask, (CR, 0), (CW - CR - 1, CH), 255, -1)
cv2.rectangle(corner_mask, (0, CR), (CW, CH - CR - 1), 255, -1)
for cx, cy in ((CR, CR), (CW - CR - 1, CR), (CR, CH - CR - 1), (CW - CR - 1, CH - CR - 1)):
    cv2.circle(corner_mask, (cx, cy), CR, 255, -1)
mask3 = cv2.merge([corner_mask] * 3)

def paste_clip(base, clip_img):
    if clip_img.shape[:2] != (CH, CW):
        clip_img = cv2.resize(clip_img, (CW, CH))
    roi = base[CY:CY + CH, CX:CX + CW]
    if clip_img.shape[2] == 4:
        a = clip_img[:, :, 3:4].astype(np.float32) / 255.0
        roi = (clip_img[:, :, :3].astype(np.float32) * a + roi * (1 - a)).astype(np.uint8)
    else:
        roi = np.where(mask3 > 0, clip_img, roi)
    base[CY:CY + CH, CX:CX + CW] = roi
    return base

def overlay(base, png, x, y, alpha=1.0):
    if png is None or alpha <= 0:
        return base
    oh, ow = png.shape[:2]
    x0, y0 = int(x), int(y)
    x1, y1 = x0 + ow, y0 + oh
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return base
    sub = png[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
    a = sub[:, :, 3:4].astype(np.float32) / 255.0 * alpha
    roi = base[y0:y1, x0:x1].astype(np.float32)
    base[y0:y1, x0:x1] = (sub[:, :, :3].astype(np.float32) * a + roi * (1 - a)).astype(np.uint8)
    return base

def pop_alpha(f, f0, frames=2):
    return min(1.0, (f - f0 + 1) / frames)

def text_img(text, font_name, size, fill=(10, 10, 10, 255), stroke=0, stroke_fill=None):
    font = ImageFont.truetype(os.path.join(FONTS, font_name), size)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    w = int(d.textbbox((0, 0), text, font=font)[2]) + stroke * 2 + 10
    h = int(size * 1.3) + stroke * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((stroke + 5, stroke + 2), text, font=font, fill=fill, stroke_width=stroke,
           stroke_fill=stroke_fill or fill)
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGBA2BGRA)

TITLE = text_img("10 effects", "Anton-Regular.ttf", 76, (8, 10, 10, 255))
ACCENT = text_img("Burki*", "DancingScript[wght].ttf", 64, (223, 116, 86, 255))
SUBTITLE = text_img("(in one storytelling reel)", "ArchivoBlack-Regular.ttf", 27, (131, 116, 104, 255))
LABELS = ["Teal Silhouette", "Comic Bubble", "Negative Flash", "Tracking Box", "Comic Panels",
          "Newspaper", "Marker Circle", "Sign Behind Her", "Neon Script", "Whip Blur"]
NUMS = [text_img(f"{i+1:02d}", "ArchivoBlack-Regular.ttf", 38, (15, 5, 1, 255)) for i in range(10)]
LAB = [text_img(t, "ArchivoBlack-Regular.ttf", 34, (15, 5, 1, 255)) for t in LABELS]
LAB_A = [text_img(t, "ArchivoBlack-Regular.ttf", 34, (0, 120, 110, 255)) for t in LABELS]
PILL_TXT = text_img("BURKI for the full guide", "ArchivoBlack-Regular.ttf", 36, (10, 10, 10, 255))
COMMENT_CHIP = text_img("COMMENT", "ArchivoBlack-Regular.ttf", 30, (255, 255, 255, 255))

CHIP_WINDOW = [(0, 39, 1), (40, 63, 2), (64, 101, 3), (102, 127, 4), (128, 220, 5),
               (221, 259, 6), (260, 305, 7), (306, 413, 8), (414, 490, 9), (491, 660, 10)]

def draw_page_text(base, f):
    def cimg(x, im, y):
        overlay(base, im, int(x - im.shape[1] / 2), y)
    cimg(543, TITLE, 300)
    cimg(543, ACCENT, 366)
    cimg(543, SUBTITLE, 506)
    active = None
    for a, b, n in CHIP_WINDOW:
        if a <= f <= b:
            active = n
            break
    for i in range(10):
        y = 578 + int(87.3 * i)
        if active == i + 1:
            chip = np.zeros((58, 52, 4), np.uint8)
            chip[:, :, 0] = TEAL_BGR[0]; chip[:, :, 1] = TEAL_BGR[1]; chip[:, :, 2] = TEAL_BGR[2]
            chip[:, :, 3] = 255
            overlay(base, chip, 52, y - 6)
            overlay(base, NUMS[i], 60, y)
            overlay(base, LAB_A[i], 135, y + 2)
        else:
            overlay(base, NUMS[i], 60, y)
            overlay(base, LAB[i], 135, y + 2)
    rr = np.zeros((80, 686, 4), np.uint8)
    white = (255, 255, 255, 255)
    cv2.rectangle(rr, (40, 0), (645, 79), white, -1)
    cv2.rectangle(rr, (0, 40), (685, 39), white, -1)
    for cxx, cyy in ((40, 40), (645, 40)):
        cv2.circle(rr, (cxx, cyy), 40, white, -1)
    overlay(base, rr, 200, 1448)
    cc = np.zeros((58, 150, 4), np.uint8)
    cv2.rectangle(cc, (28, 0), (121, 57), CORAL_BGR + (255,), -1)
    for cxx in (28, 121):
        cv2.circle(cc, (cxx, 29), 29, CORAL_BGR + (255,), -1)
    overlay(base, cc, 218, 1459)
    overlay(base, COMMENT_CHIP, 244, 1469)
    overlay(base, PILL_TXT, 396, 1470)
    return base

def draw_outro(base, f):
    # FULL-PAGE dark card (ref outro covers the entire 1080x1920 canvas)
    card = np.zeros((H, W, 3), np.float32)
    card[:, :] = (26, 24, 74)  # #4A181A BGR
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    card *= (1 - 0.30 * np.clip(d - 0.45, 0, 1))[..., None]
    base = card.astype(np.uint8)
    brand = asset("outro_brand.png")
    s = 760 / brand.shape[1]
    brand = cv2.resize(brand, (760, int(brand.shape[0] * s)), interpolation=cv2.INTER_AREA)
    if f >= 670:
        overlay(base, brand, 540 - brand.shape[1] // 2, 500, alpha=pop_alpha(f, 670))
    for i, (nm, fy) in enumerate((("outro_line0.png", 673), ("outro_line1.png", 676), ("outro_line2.png", 679))):
        if f >= fy:
            im = asset(nm)
            s2 = min(1.0, 900 / im.shape[1])
            im2 = cv2.resize(im, (int(im.shape[1] * s2), int(im.shape[0] * s2)), interpolation=cv2.INTER_AREA)
            ypos = [900, 1030, 1160][i]
            overlay(base, im2, 540 - im2.shape[1] // 2, ypos, alpha=pop_alpha(f, fy))
    return base

# ---------- cutouts ----------
import onnxruntime as ort
_sess = ort.InferenceSession("/home/user/.cache/models/models_medium.bin", providers=["CPUExecutionProvider"])

CUTOUT_DIR = os.path.join(OUTD, "cutouts")
os.makedirs(CUTOUT_DIR, exist_ok=True)

def matte_clip(t):
    fr = raw_frame(t)
    rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
    im = cv2.resize(rgb, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)
    x = ((im - 128.0) / 256.0).transpose(2, 0, 1)[None]
    alpha = _sess.run(["output"], {"input": x})[0][0, 0]
    a = (alpha * 255).astype(np.uint8)
    a = cv2.resize(a, (624, 1109), interpolation=cv2.INTER_LINEAR)
    a = a[(1109 - 999) // 2:(1109 - 999) // 2 + 999, :]
    rgba = cv2.cvtColor(to_clip(fr), cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = a
    return rgba

def cutout_frame(f):
    t = 13.90 + (f - 297) / 30.0
    idx = int(round(t * FPS))
    p = os.path.join(CUTOUT_DIR, f"c{idx:05d}.png")
    if not os.path.exists(p):
        cv2.imwrite(p, matte_clip(t))
    return cv2.imread(p, cv2.IMREAD_UNCHANGED)

def prefetch_cutouts():
    print("prefetching cutouts...", flush=True)
    for f in range(297, 406):
        cutout_frame(f)
        if f % 30 == 0:
            print("  cutout", f, flush=True)

# ---------- face boxes ----------
CASCADE = cv2.CascadeClassifier(os.path.join(ROOT, "reference_effects", "effects_tools", "data",
                                             "haarcascade_frontalface_default.xml"))
face_cache = {}
def face_box(f):
    key = f
    if key not in face_cache:
        fr = to_clip(raw_frame(f / 30.0))
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        faces = CASCADE.detectMultiScale(gray, 1.12, 5, minSize=(140, 140))
        face_cache.clear()
        face_cache[key] = max(faces, key=lambda x: x[2] * x[3]).tolist() if len(faces) else None
    return face_cache[key]

def draw_track_box(clip, f, label_img):
    b = face_box(f)
    if b is None:
        return clip
    x, y, w, h = b
    cx, cy = x + w / 2, y + h / 2
    size = max(w, h) * 1.7
    px, py = int(max(0, cx - size / 2)), int(max(0, cy - size / 2))
    ps = int(min(size, CW - px, CH - py))
    cv2.rectangle(clip, (px, py), (px + ps, py + ps), TEAL_BGR, 5)
    s = 200 / label_img.shape[1]
    li2 = cv2.resize(label_img, (200, int(label_img.shape[0] * s)), interpolation=cv2.INTER_AREA)
    ly = max(0, py - li2.shape[0] - 6)
    lx = min(px, CW - li2.shape[1])
    if ly + li2.shape[0] <= CH and lx + li2.shape[1] <= CW:
        a = li2[:, :, 3:4].astype(np.float32) / 255.0
        roi = clip[ly:ly + li2.shape[0], lx:lx + li2.shape[1]].astype(np.float32)
        clip[ly:ly + li2.shape[0], lx:lx + li2.shape[1]] = (li2[:, :, :3] * a + roi * (1 - a)).astype(np.uint8)
    return clip

# ---------- whip blend ----------
def smear(im, r):
    k = np.ones((1, 2 * r + 1), np.float32) / (2 * r + 1)
    return cv2.filter2D(im.astype(np.float32), -1, k)

def whip_frame(prev_clip, next_clip, t01):
    r = int(20 + 60 * abs(2 * t01 - 1))
    a = smear(prev_clip, r)
    b = smear(next_clip, r)
    shift = int((1 - t01) * CW)
    M = np.float32([[1, 0, shift], [0, 1, 0]])
    a = cv2.warpAffine(a, M, (CW, CH))
    out = a * (1 - t01) + b * t01
    return np.clip(out, 0, 255).astype(np.uint8)

# ---------- newspaper ----------
news = asset("page_news.png")
NEWS_S = 624 / news.shape[1]
news_scaled_base = cv2.resize(news, (624, int(news.shape[0] * NEWS_S)), interpolation=cv2.INTER_AREA)
NEWS_Y = 28
hmeta = json.load(open(os.path.join(A, "headline_meta.json")))
nmeta = json.load(open(os.path.join(A, "news_meta.json")))
HW = {}
for ent in hmeta["lines"]:
    nm = f"hword_{ent['word'].replace('%', 'pc')}.png"
    im = asset(nm)
    s = hmeta["size"] * NEWS_S / 150
    im2 = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
    HW[ent["word"]] = (im2, CX + int(ent["x"] * NEWS_S), CY + NEWS_Y + int(ent["y"] * NEWS_S))
HWORD_ORDER = [e["word"] for e in hmeta["lines"]]
MARKER_CX = CX + int((nmeta["caption_x"] + 320) * NEWS_S)
MARKER_CY = CY + NEWS_Y + int((nmeta["caption_y"] + 30) * NEWS_S)
MARKERS = []
for st in ("marker_stage1.png", "marker_stage2.png", "marker_stage3.png"):
    mk = asset(st)
    s = 330 / mk.shape[1]
    MARKERS.append(cv2.resize(mk, (330, int(mk.shape[0] * s)), interpolation=cv2.INTER_AREA))

def draw_newspaper_clip(f, zoom_max=1.06):
    z = 1.0 + (zoom_max - 1.0) * min(1.0, (f - (584 if f >= 584 else 221)) / 75.0)
    z = max(1.0, z)
    zw, zh = int(624 * z), int(news_scaled_base.shape[0] * z)
    zp = cv2.resize(news_scaled_base, (zw, zh), interpolation=cv2.INTER_LINEAR)
    x0 = (zw - 624) // 2
    y0 = max(0, min(zh - 999, (zh - 999) // 2 - 20))
    clip = zp[y0:y0 + 999, x0:x0 + 624]
    if clip.shape[0] < 999:
        pad = np.zeros((999, 624, 3), np.uint8)
        pad[:clip.shape[0]] = clip
        clip = pad
    return clip

# ---------- clip content per frame ----------
WHIP_F = (534, 562, 577, 606, 643)

def clip_content(f):
    if 0 <= f <= 63:
        return to_clip(raw_frame(f / 30.0))
    if f == 64:
        return np.full((CH, CW, 3), 255, np.uint8)
    if 65 <= f <= 67:
        return 255 - to_clip(raw_frame(f / 30.0))
    if 68 <= f <= 220:
        return to_clip(raw_frame(f / 30.0))
    if 221 <= f <= 296:
        return draw_newspaper_clip(f)
    if 297 <= f <= 405:
        return to_clip(raw_frame(13.90 + (f - 297) / 30.0))
    if 406 <= f <= 490:
        return to_clip(raw_frame(50.0 + (f - 406) / 30.0))
    if 491 <= f <= 518:
        return to_clip(raw_frame(7.37 + (f - 491) / 30.0))
    if 519 <= f <= 561:
        return to_clip(raw_frame(2.13 + (f - 519) / 30.0))
    return None  # montage full-bleed / outro

def fullbleed_scene(f):
    """montage full-page replays (ref shows scenes bleeding across the whole page)"""
    if 562 <= f <= 605:   # sign scene replay full-bleed (ref: 18.73-20.2)
        clip = to_clip(raw_frame(13.90 + (f - 562) / 30.0))
        up = cv2.resize(clip, (1080, 1729), interpolation=cv2.INTER_LINEAR)
        out = np.zeros((1920, 1080, 3), np.uint8); out[:1729] = up; out[1729:] = up[-1]
        sgn = asset("sign1.png")
        s = 380 * 1.73 / sgn.shape[1]
        sgn = cv2.resize(sgn, (int(sgn.shape[1] * s), int(sgn.shape[0] * s)), interpolation=cv2.INTER_AREA)
        overlay(out, sgn, 122 * 1.73, 180 * 1.73 + 65 * (f - 562) / 30.0 * 1.73)
        cidx = int(round((13.90 + (f - 534) / 30.0) * FPS))
        cp = os.path.join(CUTOUT_DIR, f"c{cidx:05d}.png")
        cut = cv2.imread(cp, cv2.IMREAD_UNCHANGED)
        if cut is not None:
            a = cut[:, :, 3:4].astype(np.float32) / 255.0
            cut_up = cv2.resize(cut, (1080, 1729), interpolation=cv2.INTER_LINEAR)
            a = cut_up[:, :, 3:4].astype(np.float32) / 255.0
            roi = out[:1729].astype(np.float32)
            out[:1729] = (cut_up[:, :, :3] * a + roi * (1 - a)).astype(np.uint8)
        return out
    if 643 <= f <= 660:   # neon full-bleed (ref: neon replay at the end of the montage)
        fr = raw_frame(50.0 + (f - 643) / 30.0)
        nn = asset("neon.png")
        s = 860 / nn.shape[1]
        nn = cv2.resize(nn, (860, int(nn.shape[0] * s)), interpolation=cv2.INTER_AREA)
        overlay(fr, nn, 110, 260)
        return fr
    if 606 <= f <= 642:   # newspaper full-bleed
        out = np.zeros((1920, 1080, 3), np.uint8)
        z = 1.25 + 0.05 * min(1.0, (f - 606) / 36.0)
        npage = asset("page_news.png")
        zw = int(1080 * z); zh = int(npage.shape[0] * zw / npage.shape[1])
        zp = cv2.resize(npage, (zw, zh), interpolation=cv2.INTER_LINEAR)
        y0 = max(0, min(zh - 1920, (zh - 1920) // 2 - 40))
        x0 = (zw - 1080) // 2
        out[:] = zp[y0:y0 + 1920, x0:x0 + 1080]
        if f >= 610:
            s = 570 / MARKERS[2].shape[1]
            mk = cv2.resize(MARKERS[2], (570, int(MARKERS[2].shape[0] * s)), interpolation=cv2.INTER_AREA)
            overlay(out, mk, int(nmeta["caption_x"] * 1.0) + 40, int(nmeta["caption_y"]) + 40)
        return out
    if 643 <= f <= 660:   # street replay 2
        return raw_frame(7.97 + (f - 643) / 30.0)
    return None

def whip_or_content(f):
    for fw in WHIP_F:
        for k, t01 in ((-2, 0.15), (-1, 0.4), (0, 0.7), (1, 0.95)):
            if f == fw + k:
                prev = clip_content(fw - 3)
                nxt = clip_content(fw + 2)
                if prev is None:
                    prev = np.full((CH, CW, 3), 26, np.uint8); prev[:, :, 0] = 74  # maroon-ish
                if nxt is None:
                    nxt = np.full((CH, CW, 3), 26, np.uint8); nxt[:, :, 0] = 74
                return whip_frame(prev, nxt, t01)
    return clip_content(f)

# ---------- overlays ----------
def apply_overlays(base, f):
    t = f / 30.0
    # 01 silhouette
    if 5 <= f <= 63:
        sil = asset("silhouette.png")
        s = 553 / sil.shape[0]
        sil2 = cv2.resize(sil, (int(sil.shape[1] * s), 553), interpolation=cv2.INTER_AREA)
        overlay(base, sil2, CX + 240, CY + 300, alpha=pop_alpha(f, 5, 4))
    # slot01 typing words
    if 9 <= f <= 25:
        overlay(base, asset("type1.png"), CX + 60, CY + 430, alpha=pop_alpha(f, 9))
    if 26 <= f <= 63:
        overlay(base, asset("type2.png"), CX + 60, CY + 500, alpha=pop_alpha(f, 26))
    # 02 bubbles
    if 44 <= f <= 63:
        b1 = asset("bubble1.png")
        s = 230 / b1.shape[1]
        b1 = cv2.resize(b1, (230, int(b1.shape[0] * s)), interpolation=cv2.INTER_AREA)
        dy = 90 * np.exp(-7 * (t - 44 / 30.0)) * np.cos(9 * (t - 44 / 30.0))
        overlay(base, b1, CX + 285, CY + 140 + dy, alpha=pop_alpha(f, 44))
    if 51 <= f <= 63:
        b2 = asset("bubble2.png")
        s = 150 / b2.shape[1]
        b2 = cv2.resize(b2, (150, int(b2.shape[0] * s)), interpolation=cv2.INTER_AREA)
        dy = 70 * np.exp(-7 * (t - 51 / 30.0)) * np.cos(9 * (t - 51 / 30.0))
        overlay(base, b2, CX + 420, CY + 300 + dy, alpha=pop_alpha(f, 51))
    # 03 + 05 captions
    cap_windows = [(70, 78, "cap3_0.png", 440), (78, 90, "cap3_1.png", 470), (90, 99, "cap3_2.png", 440),
                   (99, 102, "cap3_3.png", 470),
                   (180, 192, "cap5_0.png", 440), (192, 207, "cap5_1.png", 470),
                   (207, 213, "cap5_2.png", 440), (213, 221, "cap5_3.png", 470)]
    for a0, b0, nm, yloc in cap_windows:
        if a0 <= f < b0:
            wim = asset(nm)
            s = min(1.0, 460 / wim.shape[1])
            if s < 1.0:
                wim = cv2.resize(wim, (int(wim.shape[1] * s), int(wim.shape[0] * s)), interpolation=cv2.INTER_AREA)
            overlay(base, wim, CX + (CW - wim.shape[1]) // 2, CY + yloc, alpha=pop_alpha(f, a0))
    # 08 sign scene
    if 297 <= f <= 405:
        if f <= 385:
            sgn = asset("sign1.png")
            s = 380 / sgn.shape[1]
            sgn = cv2.resize(sgn, (380, int(sgn.shape[0] * s)), interpolation=cv2.INTER_AREA)
            overlay(base, sgn, CX + 122, CY + 180 + 65 * (f - 297) / 30.0)
        if 335 <= f <= 350:
            sg2 = asset("sign2.png")
            s2 = 200 / sg2.shape[1]
            sg2 = cv2.resize(sg2, (200, int(sg2.shape[0] * s2)), interpolation=cv2.INTER_AREA)
            overlay(base, sg2, CX + 150, CY + 500, alpha=pop_alpha(f, 335))
        cut = cutout_frame(f)
        if cut is not None:
            a = cut[:, :, 3:4].astype(np.float32) / 255.0
            roi = base[CY:CY + CH, CX:CX + CW].astype(np.float32)
            roi = cut[:, :, :3] * a + roi * (1 - a)
            base[CY:CY + CH, CX:CX + CW] = roi.astype(np.uint8)
    # 09 neon
    if (406 <= f <= 518):
        visible = (477 <= f <= 478) or (f >= 483)
        if visible:
            nn = asset("neon.png")
            s = 500 / nn.shape[1]
            nn = cv2.resize(nn, (500, int(nn.shape[0] * s)), interpolation=cv2.INTER_AREA)
            overlay(base, nn, CX + 62, CY + 140)
    # newspaper overlays (headline + marker) — over the already-pasted page clip
    if 221 <= f <= 296 or 606 <= f <= 642:
        replay = f >= 584
        if not replay:
            words_shown = max(0, min(6, (f - 225) // 5 + 1))
            for i in range(words_shown):
                im2, hx, hy = HW[HWORD_ORDER[i]]
                overlay(base, im2, hx, hy)
        if f >= 262:
            st = 0 if f < 268 else (1 if f < 273 else 2)
            overlay(base, MARKERS[st], MARKER_CX - 165, MARKER_CY - MARKERS[st].shape[0] // 2 - 10)
    # 04 tracking boxes
    if 102 <= f <= 127 or 154 <= f <= 176:
        roi = base[CY:CY + CH, CX:CX + CW].copy()
        li = asset("label4.png") if f <= 127 else asset("label4b.png")
        roi = draw_track_box(roi, f, li)
        base[CY:CY + CH, CX:CX + CW] = np.where(mask3 > 0, roi, base[CY:CY + CH, CX:CX + CW])
    return base

MONTAGE_FB = ((562, 605), (606, 642), (643, 660))

def overlay_clip(clip, png, x, y, alpha=1.0):
    oh, ow = png.shape[:2]
    x0, y0 = int(x), int(y)
    x1, y1 = x0 + ow, y0 + oh
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(CW, x1), min(CH, y1)
    if x1 <= x0 or y1 <= y0:
        return clip
    sub = png[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
    a = sub[:, :, 3:4].astype(np.float32) / 255.0 * alpha
    roi = clip[y0:y1, x0:x1].astype(np.float32)
    clip[y0:y1, x0:x1] = (sub[:, :, :3].astype(np.float32) * a + roi * (1 - a)).astype(np.uint8)
    return clip

def draw_panels_on_clip(clip, f):
    for pn, f0, tx, ty in (("panel1.png", 132, 30, 40), ("panel2.png", 147, 60, 340), ("panel3.png", 159, 30, 630)):
        if f >= f0:
            pim = asset(pn)
            s = 380 / pim.shape[1]
            pim = cv2.resize(pim, (380, int(pim.shape[0] * s)), interpolation=cv2.INTER_AREA)
            prog = min(1.0, (f - f0) / 4.5)
            xoff = int((CW - tx) * (1 - prog))
            overlay_clip(clip, pim, tx + xoff, ty, alpha=pop_alpha(f, f0))
    return clip

def build_frame(f):
    base = page.copy()
    if f >= 661:
        return draw_outro(base, f)
    # full-bleed montage windows
    fb = None
    for a, b in MONTAGE_FB:
        if a <= f <= b:
            fb = fullbleed_scene(f)
            break
    if fb is not None:
        base = fb.copy()
        base = draw_page_text(base, f)
        return base
    # whip at page level around all montage scene boundaries
    for fw in WHIP_F:
        for k, t01 in ((-2, 0.15), (-1, 0.4), (0, 0.7), (1, 0.95)):
            if f == fw + k:
                pa = render_under(fw - 3)
                pb = render_under(fw + 2)
                r = int(30 + 90 * abs(2 * t01 - 1))
                sm_a = cv2.filter2D(pa.astype(np.float32), -1, np.ones((1, 2 * r + 1), np.float32) / (2 * r + 1))
                sm_b = cv2.filter2D(pb.astype(np.float32), -1, np.ones((1, 2 * r + 1), np.float32) / (2 * r + 1))
                shift = int((1 - t01) * W)
                sm_a = cv2.warpAffine(sm_a, np.float32([[1, 0, shift], [0, 1, 0]]), (W, H))
                return np.clip(sm_a * (1 - t01) + sm_b * t01, 0, 255).astype(np.uint8)
    clip = whip_or_content(f)
    if clip is not None:
        if 132 <= f <= 220:
            clip = draw_panels_on_clip(clip, f)
        base = paste_clip(base, clip)
    base = apply_overlays(base, f)
    base = draw_page_text(base, f)
    return base

def render_under(f):
    """underlying full-page render without whip (for whip blends)"""
    fb = None
    for a, b in MONTAGE_FB:
        if a <= f <= b:
            fb = fullbleed_scene(f)
            break
    if fb is not None:
        return draw_page_text(fb.copy(), f)
    base = page.copy()
    clip = clip_content(f)
    if clip is not None:
        base = paste_clip(base, clip)
    base = draw_page_text(base, f)
    return base

def main():
    prefetch_cutouts()
    out_avi = os.path.join(OUTD, "silent_raw.avi")
    writer = cv2.VideoWriter(out_avi, cv2.VideoWriter_fourcc(*"MJPG"), FPS, (W, H))
    for f in range(N):
        writer.write(build_frame(f))
        if f % 100 == 0:
            print("frame", f, flush=True)
    writer.release()
    cap.release()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out_avi,
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-r", "30",
                    "-pix_fmt", "yuv420p", os.path.join(OUTD, "silent.mp4")], check=True)
    print("DONE silent.mp4")

if __name__ == "__main__":
    main()
