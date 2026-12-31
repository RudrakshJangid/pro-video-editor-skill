#!/usr/bin/env python3
"""Build mine.mp4: reference page + 10 effects with user's raw clip (frame-by-frame, Pillow + RVM masks)."""
import os, glob, json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W2 = os.path.join(ROOT, "work")
CW, CH = 476, 906                      # clip window size (measured)
CX0, CY0, CX1, CY1 = 423, 513, 898, 1418
PAGE_BG = (243, 236, 229); DOT = (207, 200, 193)
TEAL_LIST = (18, 166, 152); TEAL = (16, 228, 212); TEAL_TXT = (18, 214, 196)
PEACH = (207, 124, 100); BLACK = (26, 24, 24); GREY_NAME = (124, 116, 113)
WHITE = (255, 255, 255)
FPS = 30

F_SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F_SERB = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
F_SER = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"

_fonts = {}
def font(path, size):
    k = (path, size)
    if k not in _fonts: _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]

def fit_font(text, path, target_w, start=100):
    lo, hi, best = 8, start*3, 8
    while lo <= hi:
        mid = (lo+hi)//2
        if font(path, mid).getlength(text) <= target_w: best = mid; lo = mid+1
        else: hi = mid-1
    return font(path, best)

def shear(img, deg=-12):
    """Italic shear a transparent text layer."""
    tan = math.tan(math.radians(-deg if deg < 0 else deg))
    w, h = img.size
    return img.transform((w + int(h*abs(tan)) + 8, h), Image.AFFINE,
                         (1, tan, -int(h*abs(tan)) if tan > 0 else 0, 0, 1, 0),
                         resample=Image.BICUBIC)

def text_layer(text, fnt, color, stroke=0, stroke_color=(20,60,58)):
    d = ImageDraw.Draw(Image.new("RGBA", (8,8)))
    bb = d.textbbox((0,0), text, font=fnt, stroke_width=stroke)
    img = Image.new("RGBA", (bb[2]-bb[0]+2*stroke+12, bb[3]-bb[1]+2*stroke+12), (0,0,0,0))
    dd = ImageDraw.Draw(img)
    dd.text((stroke+6-bb[0], stroke+6-bb[1]), text, font=fnt, fill=color+(255,),
            stroke_width=stroke, stroke_fill=stroke_color+(255,))
    return img

def paste_rot(base, layer, cx, cy, rot=0.0, scale=1.0, alpha=1.0):
    if scale != 1.0:
        nw, nh = max(1,int(layer.width*scale)), max(1,int(layer.height*scale))
        layer = layer.resize((nw, nh), Image.LANCZOS)
    if rot != 0.0:
        layer = layer.rotate(rot, expand=True, resample=Image.BICUBIC)
    if alpha < 1.0:
        a = layer.split()[3].point(lambda v: int(v*alpha)); layer.putalpha(a)
    base.alpha_composite(layer, (int(cx-layer.width/2), int(cy-layer.height/2)))

def ease_out_back(t):
    t = max(0.0, min(1.0, t)); c = 1.70158
    return 1 + (c+1)*((t-1)**3) + c*((t-1)**2)

def pop_scale(n, start, dur=5):
    if n < start: return 0.0
    return ease_out_back((n-start+1)/dur)

def draw_word(base, word, cx, cy, path, size, color, start, n, rot=0.0, stroke=7, dur=5):
    s = pop_scale(n, start, dur)
    if s <= 0: return
    layer = text_layer(word, font(path, size), color, stroke=stroke)
    paste_rot(base, layer, cx, cy, rot=rot, scale=max(0.01, s))

# ------------------------------------------------------------------ stage A: RVM alphas
def stage_alphas():
    import onnxruntime as ort
    outdir = os.path.join(W2, "alphas"); os.makedirs(outdir, exist_ok=True)
    frames = sorted(glob.glob(os.path.join(W2, "raw_frames/*.jpg")))
    have = [os.path.exists(os.path.join(outdir, f"{i:04d}.png")) for i in range(562)]
    if all(have): print("alphas cached"); return
    sess = ort.InferenceSession(os.path.join(W2, "tools/linux-broadcast/models/rvm.onnx"),
                                 providers=["CPUExecutionProvider"])
    rec = [np.zeros((1,16,1,1),dtype=np.float32), np.zeros((1,20,1,1),dtype=np.float32),
           np.zeros((1,40,1,1),dtype=np.float32), np.zeros((1,64,1,1),dtype=np.float32)]
    for i in range(562):
        img = np.asarray(Image.open(frames[i]).convert("RGB")).astype(np.float32)/255.0
        x = np.transpose(img, (2,0,1))[None]
        outs = sess.run(None, {"src": x, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3],
                               "downsample_ratio": np.array([0.25], dtype=np.float32)})
        rec = [outs[2], outs[3], outs[4], outs[5]]
        a = np.clip(outs[1][0,0], 0, 1)
        Image.fromarray((a*255).astype(np.uint8)).save(os.path.join(outdir, f"{i:04d}.png"))
        if i % 100 == 0: print("alpha", i, flush=True)
    print("alphas done")

# ------------------------------------------------------------------ stage B: base clip frames
def cover(img):
    """540x960 -> 476x906 cover (scale to h=906, centre crop)."""
    w, h = img.size
    nw = int(round(w*906/h))
    r = img.resize((nw, 906), Image.LANCZOS)
    x0 = (nw-CW)//2
    return r.crop((x0, 0, x0+CW, 906))

def stage_base():
    fgdir = os.path.join(W2, "basefg"); fldir = os.path.join(W2, "basefull")
    adir = os.path.join(W2, "alphas")
    os.makedirs(fgdir, exist_ok=True); os.makedirs(fldir, exist_ok=True)
    frames = sorted(glob.glob(os.path.join(W2, "raw_frames/*.jpg")))
    for i in range(562):
        if os.path.exists(os.path.join(fgdir, f"{i:04d}.png")): continue
        raw = Image.open(frames[i]).convert("RGB")
        full = cover(raw); full.save(os.path.join(fldir, f"{i:04d}.jpg"), quality=90)
        al = Image.open(os.path.join(adir, f"{i:04d}.png"))
        al = cover(al)
        fg = full.convert("RGBA"); fg.putalpha(al)
        fg.save(os.path.join(fgdir, f"{i:04d}.png"))
    print("base done")

# ------------------------------------------------------------------ static page
EFFECT_NAMES = ["Teal Silhouette","Comic Bubble","Negative Flash","Tracking Box","Comic Panels",
                "Newspaper","Marker Circle","Sign Behind Her","Neon Script","Whip Blur"]
ROW_CENTERS = [597, 685, 772, 860, 947, 1035, 1122, 1210, 1297, 1385]

def static_page(active):
    img = Image.new("RGB", (1080,1920), PAGE_BG)
    d = ImageDraw.Draw(img)
    for y in range(58, 1920, 59):
        for x in range(58, 1080, 59):
            d.ellipse([x-3,y-3,x+3,y+3], fill=DOT)
    dd = ImageDraw.Draw(img)
    # title
    f = fit_font("10 effects", F_SANSB, 362)
    dd.text(((1080-f.getlength("10 effects"))/2 - 90, 300), "10 effects", font=f, fill=(30,27,28))
    # Claude script (shear serif)
    lay = shear(text_layer("Claude", font(F_SER, 108), PEACH), deg=-14)
    img.paste(lay, (372, 376), lay)
    # starburst
    cx, cy = 716, 424
    for k in range(9):
        a = k*2*math.pi/9 - math.pi/2
        r1, r2 = (16, 36) if k % 2 == 0 else (16, 27)
        dd.line([cx+math.cos(a)*r1, cy+math.sin(a)*r1, cx+math.cos(a)*r2, cy+math.sin(a)*r2],
                fill=(216,107,82), width=7)
    f2 = font(F_SANS, 35)
    tw = f2.getlength("(in one storytelling reel)")
    dd.text(((1080-tw)/2 - 40, 476), "(in one storytelling reel)", font=f2, fill=(168,160,150))
    # list
    for i, name in enumerate(EFFECT_NAMES):
        cy = ROW_CENTERS[i]
        act = (i+1 == active)
        if act:
            dd.rounded_rectangle([66, cy-28, 123, cy+28], radius=11, fill=TEAL_LIST)
            fn = font(F_SANSB, 37); txt = f"{i+1:02d}"
            dd.text(((66+123-fn.getlength(txt))/2, cy-26), txt, font=fn, fill=WHITE)
            fnn = font(F_SANSB, 34)
            dd.text((139, cy-24), name, font=fnn, fill=BLACK)
        else:
            fn = font(F_SANSB, 37); txt = f"{i+1:02d}"
            dd.text(((66+123-fn.getlength(txt))/2, cy-26), txt, font=fn, fill=(40,34,34))
            fnn = font(F_SANS, 34)
            dd.text((139, cy-24), name, font=fnn, fill=GREY_NAME)
    # pill
    pill_y0, pill_y1 = 808, 885
    if active == 0:
        pill_y0, pill_y1 = 808, 885
    else:
        pill_y0, pill_y1 = 1448, 1525
    d.rounded_rectangle([195, pill_y0+3, 885, pill_y1+3], radius=39, fill=(232,222,210))
    d.rounded_rectangle([195, pill_y0, 885, pill_y1], radius=39, fill=WHITE)
    # speech icon
    ix, iy = 228, (pill_y0+pill_y1)//2
    d.rounded_rectangle([ix, iy-15, ix+36, iy+13], radius=8, fill=PEACH)
    d.polygon([(ix+8, iy+12), (ix+20, iy+12), (ix+9, iy+24)], fill=PEACH)
    for k in range(3):
        d.ellipse([ix+7+k*11, iy-4, ix+12+k*11, iy+1], fill=WHITE)
    parts = [("Comment ", F_SANS, BLACK), ("CLAUDE", F_SANSB, PEACH), (" for the full guide", F_SANS, BLACK)]
    fp = font(F_SANS, 37); fpb = font(F_SANSB, 37)
    total = fp.getlength("Comment ") + fpb.getlength("CLAUDE") + fp.getlength(" for the full guide")
    x = (1080-total)/2 + 52
    y = (pill_y0+pill_y1)//2 - 26
    for t, pth, col in parts:
        ff = fpb if pth == F_SANSB else fp
        d.text((x, y), t, font=ff, fill=col); x += ff.getlength(t)
    return img

PAGES = {}
def page_variant(active):
    if active not in PAGES: PAGES[active] = static_page(active).convert("RGBA")
    return PAGES[active].copy()

def draw_watermark(img, n):
    """White IG glyph + @EDITA.VISUALS drifting. Anchors: top-right until f260, bottom-left from f320."""
    if n < 260:
        cx, cy = 955, 462
    elif n < 320:
        t = (n-260)/60.0; t = t*t*(3-2*t)
        cx, cy = 955 + (175-955)*t, 462 + (1345-462)*t
    elif n <= 561:
        cx, cy = 175, 1345
    else:
        return
    d = ImageDraw.Draw(img, "RGBA")
    s = 30
    d.rounded_rectangle([cx-s, cy-s, cx+s, cy+s], radius=9, outline=(255,255,255,235), width=4)
    d.ellipse([cx-13, cy-13, cx+13, cy+13], outline=(255,255,255,235), width=4)
    d.ellipse([cx+12, cy-24, cx+21, cy-15], fill=(255,255,255,235))
    f = font(F_SANSB, 27)
    # soft shadow under text
    d.text((cx-58-f.getlength("@EDITA.VISUALS")/2+2, cy+38+2), "@EDITA.VISUALS", font=f, fill=(90,80,70,120))
    d.text((cx-58-f.getlength("@EDITA.VISUALS")/2, cy+38), "@EDITA.VISUALS", font=f, fill=(255,255,255,240))

# ------------------------------------------------------------------ clip helpers
def load_base(i):
    full = Image.open(os.path.join(W2, f"basefull/{i:04d}.jpg")).convert("RGB")
    fg = Image.open(os.path.join(W2, f"basefg/{i:04d}.png")).convert("RGBA")
    return full, fg

def zoom_about(img, scale, cx, cy):
    """Scale >= 1 crop centred on (cx,cy), clamped inside the scaled image."""
    w, h = img.size
    if scale == 1.0: return img.copy()
    nw, nh = int(round(w*scale)), int(round(h*scale))
    big = img.resize((nw, nh), Image.LANCZOS)
    x0 = int(round(cx*scale - w/2)); y0 = int(round(cy*scale - h/2))
    x0 = max(0, min(x0, nw-w)); y0 = max(0, min(y0, nh-h))
    return big.crop((x0, y0, x0+w, y0+h))

def shift_mix(img, dxs):
    """Horizontal motion blur by averaging shifted copies."""
    acc = np.zeros((img.height, img.width, 4), dtype=np.float32)
    arr = np.asarray(img.convert("RGBA")).astype(np.float32)
    for dx in dxs:
        acc += np.roll(arr, dx, axis=1)
    acc /= len(dxs)
    return Image.fromarray(np.clip(acc,0,255).astype(np.uint8), "RGBA")

def captions_e12(n):
    """Return list of (word,cx,cy,color,start,rot,size) for E1/E2 caption words (clip-local)."""
    caps = []
    caps.append(("CONTENT", 56, 480, TEAL_TXT, 9, -74, 47))
    caps.append(("AUR", 298, 368, WHITE, 14, -4, 30))
    caps.append(("CREATOR", 308, 416, TEAL_TXT, 18, -6, 47))
    return caps

def draw_caps(base, caps, n, end=30):
    if n > end: return
    for (w, cx, cy, col, st, rot, sz) in caps:
        draw_word(base, w, cx, cy, F_SANSB, sz, col, st, n, rot=rot, stroke=7)

def bubble_layer(scale):
    lay = Image.new("RGBA", (380, 210), (0,0,0,0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([4, 4, 372, 150], radius=26, fill=TEAL+(255,))
    d.polygon([(250,148),(306,148),(272,198)], fill=TEAL+(255,))
    f1 = font(F_SANSB, 38); f2 = font(F_SANSB, 62)
    d.text((26, 22), "BAHUT", font=f1, fill=(10,40,38,255))
    d.text((24, 66), "ASAN?", font=f2, fill=(10,40,38,255))
    return lay

# newspaper page (rendered once)
NEWS = None
def newspaper():
    global NEWS
    if NEWS is not None: return NEWS
    img = Image.new("RGB", (CW, CH), (232, 226, 214))
    d = ImageDraw.Draw(img)
    d.rectangle([0,0,CW,10], fill=(210,202,188))
    fh = font(F_SERB, 47)
    d.text(((CW-fh.getlength("YEH BAAT 100%"))/2, 26), "YEH BAAT 100%", font=fh, fill=(28,26,24))
    d.text(((CW-fh.getlength("SACH HAI"))/2, 84), "SACH HAI", font=fh, fill=(28,26,24))
    d.line([16,150,CW-16,150], fill=(60,56,50), width=3)
    d.line([16,158,CW-16,158], fill=(60,56,50), width=1)
    # photo inset: grayscale crop of user
    full, _fg = load_base(240)
    ph = full.crop((128, 175, 348, 505)).convert("L").convert("RGB")
    ph = ph.resize((240, 300), Image.LANCZOS)
    fr = Image.new("RGB", (264, 324), (38,34,30)); frd = ImageDraw.Draw(fr)
    fr.paste(ph, (12,12))
    frd.rectangle([4,4,259,319], outline=(170,160,140), width=3)
    img.paste(fr, ((CW-264)//2, 180))
    # caption strip under photo
    d.rectangle([((CW-264)//2), 504, ((CW-264)//2)+264, 548], fill=(22,20,18))
    fc = font(F_SANSB, 30)
    cap = "100% sach hai"
    d.text(((CW-fc.getlength(cap))/2, 510), cap, font=fc, fill=WHITE)
    # text columns (real Hinglish, tiny)
    col_text = ("Content creator aur influencer banna bahut asan hai. Aapko ek phone chahiye. "
                "Ye cheez to aapne bahut zyada suni hogi, aur log mujhe bhi yahi advice karte hain. "
                "Aur ye baat bilkul sach hai, lekin ismein ek cheez hamesha log miss kar jaate hain. "
                "Phone se viral hona aur following aa jaana asan hai, lekin sustainable income aur "
                "viral hone mein zameen aasmaan ka farq hai. Agar aapka content professionally use "
                "hota hai aur aapko paid campaigns milte hain, tab aapki quality matter karti hai.")
    fcol = font(F_SER, 15)
    import textwrap
    lines = []
    words = col_text.split()
    cur = ""
    for wd in words:
        if fcol.getlength(cur+" "+wd) < 136: cur += (" " if cur else "") + wd
        else: lines.append(cur); cur = wd
    if cur: lines.append(cur)
    y = 580
    for ci, x0 in enumerate([18, 170, 322]):
        yy = y
        col_lines = lines[ci*22:(ci+1)*22]
        for ln in col_lines:
            d.text((x0, yy), ln, font=fcol, fill=(52,48,42)); yy += 20
    d.line([16,566,CW-16,566], fill=(60,56,50), width=2)
    NEWS = img.convert("RGBA")
    return NEWS

def marker_ellipse(base, cx, cy, rx, ry, prog, color=(198,32,48)):
    d = ImageDraw.Draw(base)
    total = 90
    upto = int(total*prog)
    pts = []
    for i in range(upto+1):
        t = (i/total)*2*math.pi - math.pi/2
        wob = 1 + 0.03*math.sin(t*3.7)
        pts.append((cx+math.cos(t)*rx*wob, cy+math.sin(t)*ry*wob))
    if len(pts) > 1: d.line(pts, fill=color+(255,), width=7, joint="curve")
    for p in pts[::3]:
        d.ellipse([p[0]-3,p[1]-3,p[0]+3,p[1]+3], fill=color+(255,))

def spotlight_mask():
    yy, xx = np.mgrid[0:CH, 0:CW]
    dist = np.sqrt(((xx-CW/2)/300.0)**2 + ((yy-CH/2)/540.0)**2)
    a = np.clip((1.02-dist)/0.55, 0, 1)
    a = a*a*(3-2*a)*0.62
    return Image.fromarray((a*255).astype(np.uint8))

SPOT = None
def neon_word_layer(word, prog):
    global SPOT
    fnt = fit_font(word, F_SERB, 420, start=96)
    lay = text_layer(word, fnt, (140,255,242), stroke=2, stroke_color=(140,255,242))
    lay = shear(lay, deg=-13)
    w, h = lay.size
    if w > 388:
        s = 388.0/w
        lay = lay.resize((388, int(h*s)), Image.LANCZOS)
        w, h = lay.size
    if prog < 1.0:
        m = Image.new("L", (w,h), 0)
        md = ImageDraw.Draw(m)
        cut = int(w*prog)
        md.rectangle([0,0,cut,h], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(3))
        a = np.asarray(lay.split()[3]).astype(np.float32) * (np.asarray(m).astype(np.float32)/255.0)
        lay.putalpha(Image.fromarray(np.clip(a,0,255).astype(np.uint8)))
    glow = lay.filter(ImageFilter.GaussianBlur(7))
    out = Image.new("RGBA", (w+40, h+40), (0,0,0,0))
    # dark teal outline under core so neon stays readable over bright skin
    dil = lay.split()[3].filter(ImageFilter.MaxFilter(9))
    dark = Image.new("RGBA", (w, h), (0,64,66,255))
    dark.putalpha(dil)
    out.alpha_composite(dark, (20,20))
    out.alpha_composite(glow, (20,20)); out.alpha_composite(lay, (20,20))
    return out

def star4(d, cx, cy, r, color):
    pts = []
    for k in range(8):
        a = k*math.pi/4 - math.pi/2
        rr = r if k % 2 == 0 else r*0.32
        pts.append((cx+math.cos(a)*rr, cy+math.sin(a)*rr))
    d.polygon(pts, fill=color+(255,))

def tracking_offset(n):
    """ downloads hand-motion from alpha centroid (precomputed smooth offsets)."""
    try:
        return TRACK[n]
    except Exception:
        return (0,0)

def build_track():
    global TRACK
    TRACK = {}
    cents = []
    for i in range(102, 128):
        a = np.asarray(Image.open(os.path.join(W2, f"alphas/{i:04d}.png"))).astype(np.float32)
        region = a[430:820, 40:320]
        ys, xs = np.where(region > 128)
        if len(xs) > 50: cents.append((xs.mean(), ys.mean()+430))
        else: cents.append((180.0, 620.0))
    cents = np.array(cents)
    base_c = cents.mean(axis=0)
    sm = cents.copy()
    for k in range(len(cents)):
        lo, hi = max(0,k-2), min(len(cents),k+3)
        sm[k] = cents[lo:hi].mean(axis=0)
    for k, i in enumerate(range(102,128)):
        dx = float(np.clip((sm[k][0]-base_c[0])*0.30, -26, 26))
        dy = float(np.clip((sm[k][1]-base_c[1])*0.20, -18, 18))
        TRACK[i] = (dx, dy)
TRACK = {}

# ------------------------------------------------------------------ clip effects per frame
def clip_frame(n):
    full, fg = load_base(n)
    base = full.convert("RGBA")
    alpha_img = fg.split()[3]

    if n <= 39:  # E1 teal silhouette
        base = fg.copy()  # person only over transparent; composite over full below
        img = full.convert("RGBA")
        # glow silhouette
        al = alpha_img
        glow = Image.new("RGBA", (CW,CH), (0,0,0,0))
        gcol = Image.new("RGBA", (CW,CH), TEAL+(255,))
        gblur = al.filter(ImageFilter.GaussianBlur(7))
        glow.paste(gcol, (0,0), gblur.point(lambda v: int(v*0.55)))
        img.alpha_composite(glow)
        # fill amount
        if n < 7: fill = 0.0
        elif n <= 10: fill = (n-6)/4.0
        elif n <= 20: fill = 1.0
        elif n <= 31:
            # wipe reveal top->bottom: teal only below wipe_y
            wipe = 150 + (880-150)*(n-20)/11.0
            mask = np.asarray(al).astype(np.float32)
            yy = np.arange(CH)[:,None]
            a2 = mask * (yy > wipe)
            # feather wipe edge 24px
            a2 = mask * np.clip((yy-wipe)/24.0, 0, 1)
            al = Image.fromarray(a2.astype(np.uint8))
            fill = 1.0
        else: fill = 0.0
        if fill > 0:
            solid = Image.new("RGBA", (CW,CH), TEAL+(255,))
            solid.putalpha(al.point(lambda v: int(v*fill)))
            img.alpha_composite(solid)
        base = img
        draw_caps(base, captions_e12(n), n)
        return base

    if n <= 63:  # E2 comic bubble (captions persist)
        base = full.convert("RGBA")
        # BAHUT small white appears f37, gone once bubble pops f48
        if n < 48:
            draw_word(base, "BAHUT", 128, 300, F_SANSB, 34, WHITE, 37, n, rot=-3, stroke=6)
        # bubble grow f48-55
        if n >= 48:
            t = min(1.0, (n-47)/7.0)
            s = ease_out_back(t)
            lay = bubble_layer(s)
            paste_rot(base, lay, 192-70*(1-t), 188, rot=-2, scale=max(0.05,s))
        if n >= 58:
            s = pop_scale(n, 58, 5)
            if s > 0:
                lay = text_layer("?", font(F_SANSB, 84), (232,40,60), stroke=3, stroke_color=(120,10,20))
                paste_rot(base, lay, 398, 168, rot=8, scale=s)
        return base

    if n <= 101:  # E3 negative flash + stack
        if n == 65:
            arr = 255 - np.asarray(full).astype(int)
            base = Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).convert("RGBA")
        else:
            base = full.convert("RGBA")
        stack = [("HAI", WHITE, 78, -3), ("AAPKO", TEAL_TXT, 85, 2),
                 ("ek", WHITE, 96, -2), ("phone", TEAL_TXT, 100, -10)]
        y = 500
        for (w_, col, st, rot) in stack:
            draw_word(base, w_, 82, y, F_SANSB, 54, col, st, n, rot=rot, stroke=7, dur=4)
            y += 62
        return base

    if n <= 127:  # E4 tracking box + punch-in
        t = min(1.0, (n-102)/13.0)
        t = 1-(1-t)**2
        sc = 1.0 + 0.30*t
        base = zoom_about(full.convert("RGBA"), sc, 238, 250)
        # stack slides off left f104-112
        stack = [("HAI", WHITE, -3), ("AAPKO", TEAL_TXT, 2), ("ek", WHITE, -2), ("phone", TEAL_TXT, -10)]
        y = 520
        off = -170*min(1.0, max(0.0,(n-103)/9.0))
        for (w_, col, rot) in stack:
            lay = text_layer(w_, font(F_SANSB, 44), col, stroke=7)
            paste_rot(base, lay, 78+off, y, rot=rot)
            y += 54
        # tracking label
        if n >= 110:
            s = pop_scale(n, 110, 6)
            dx, dy = tracking_offset(n)
            lay = text_layer("Chahiye", font(F_SERB, 52), TEAL_TXT, stroke=6)
            lay = shear(lay, deg=-12)
            # dashed box around word before shear approx: draw on base layer
            cx, cy = 265+dx, 500+dy
            paste_rot(base, lay, cx, cy, rot=-4, scale=max(0.05,s))
            if s > 0.6:
                d = ImageDraw.Draw(base)
                bw, bh = 215*s, 66*s
                x0, y0, x1, y1 = cx-bw/2, cy-bh/2, cx+bw/2, cy+bh/2
                dash = 14
                for (ax, ay, bx, by) in [(x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0)]:
                    L = math.hypot(bx-ax, by-ay); steps = int(L//dash)
                    for k in range(steps):
                        t0, t1 = k/steps, min(1.0,(k+0.6)/steps)
                        d.line([ax+(bx-ax)*t0, ay+(by-ay)*t0, ax+(bx-ax)*t1, ay+(by-ay)*t1],
                               fill=TEAL_TXT+(255,), width=3)
        return base

    if n <= 179:  # E5 comic panels
        img = Image.new("RGBA", (CW, CH), (36,32,28,255))
        # panel slide-in offsets
        tin = ease_out_back(min(1.0, (n-127)/9.0)) if n < 137 else 1.0
        # top panel: face zoom crop (eyes/face centred)
        _ts = full.convert("RGBA").resize((int(CW*1.9), int(CH*1.9)), Image.LANCZOS)
        _fx, _fy = int(238*1.9), int(362*1.9)
        top = _ts.crop((_fx-CW//2, _fy-200, _fx-CW//2+CW, _fy+200))
        # bottom panel: wider crop on face+shoulders
        _bs = full.convert("RGBA").resize((int(CW*1.35), int(CH*1.35)), Image.LANCZOS)
        _bx, _by = int(238*1.35), int(432*1.35)
        bot = _bs.crop((_bx-CW//2, _by-200, _bx-CW//2+CW, _by+200))
        dy_top = int(-60*(1-tin)); dy_bot = int(60*(1-tin))
        img.paste(top, (0, dy_top))
        img.paste(bot, (0, 422+dy_bot))
        d = ImageDraw.Draw(img)
        # white borders
        d.rectangle([0,0,CW-1,405], outline=(255,255,255,255), width=6)
        d.rectangle([0,422,CW-1,821], outline=(255,255,255,255), width=6)
        # right green strip + sparkles (ref panels have pale green side panel)
        d.rectangle([CW-46, 0, CW, 906], fill=(196,228,178,255))
        for (sx, sy) in [(445,120),(452,330),(440,540),(455,760)]:
            star4(d, sx, sy, 16, WHITE)
        # lightning top-left
        d.polygon([(26,18),(52,18),(34,72),(58,72),(14,140),(26,88),(6,88)], fill=TEAL+(255,))
        # cloud puffs at joints
        for (cx_, cy_) in [(40,415),(440,415),(70,828),(410,828)]:
            for (ox, oy, r) in [(-26,4,20),(0,-6,26),(26,4,20)]:
                d.ellipse([cx_+ox-r, cy_+oy-r, cx_+ox+r, cy_+oy+r], fill=WHITE+(255,))
        # captions
        draw_word(img, "yeh", 150, 270, F_SANSB, 46, WHITE, 138, n, rot=-3, dur=4)
        draw_word(img, "cheez", 235, 335, F_SANSB, 50, TEAL_TXT, 144, n, rot=2, dur=4)
        draw_word(img, "BAHUT", 238, 615, F_SANSB, 72, TEAL_TXT, 150, n, rot=-2, dur=5)
        draw_word(img, "zyada", 238, 695, F_SANSB, 54, WHITE, 162, n, rot=1, dur=4)
        draw_word(img, "suni", 400, 92, F_SANSB, 40, TEAL_TXT, 160, n, rot=3, dur=4)
        draw_word(img, "hogi", 340, 770, F_SANSB, 44, WHITE, 168, n, rot=-2, dur=4)
        return img

    if n <= 220:  # E5 single-shot captions build
        base = zoom_about(full.convert("RGBA"), 1.18, 238, 330)
        words = [("Aur", WHITE, 184, -2), ("log", TEAL_TXT, 189, 2), ("mujhe", WHITE, 195, -1),
                 ("bhi", WHITE, 200, 3), ("yahi", WHITE, 205, -2), ("advice", TEAL_TXT, 210, -4)]
        y = 300
        for (w_, col, st, rot) in words:
            draw_word(base, w_, 92, y, F_SANSB, 44, col, st, n, rot=rot, stroke=7, dur=4)
            y += 56
        return base

    if n <= 305:  # E6 newspaper (221-259) + E7 marker (260-305)
        news = newspaper()
        if n <= 232:
            t = (n-221)/11.0
            sc = 2.3 - 1.15*(1-(1-t)**2)
            rot = -3*(1-t)
            lay = zoom_about(news, sc, 238, 320)
            # motion blur smear during entry
            if t < 0.7:
                lay = shift_mix(lay, [-14,-7,0,7,14])
            base = full.convert("RGBA")
            base.alpha_composite(lay)
            if t > 0.55:
                a = (t-0.55)/0.45
                out = Image.blend(full.convert("RGBA"), base, a)
                base = out
            return base
        # settled newspaper with slow drift
        t = (n-232)/70.0
        sc = 1.05 - 0.04*t
        lay = zoom_about(news, sc, 238+8*t, 330-4*t)
        base = lay
        if n >= 260:
            prog = min(1.0, (n-265)/16.0)
            if prog > 0:
                # ellipse around caption strip (photo caption at news y504-548, x centre CW/2)
                # map through zoom approx: place in final coords
                marker_ellipse(base, 238, 532, 150, 36, prog)
        if n >= 294:
            # whip-out to normal frame f294-300
            t2 = (n-293)/7.0
            if t2 < 1:
                plain = full.convert("RGBA")
                smear = shift_mix(plain, [-18,-9,0,9,18])
                base = Image.blend(base, smear, min(1.0, t2*1.4))
            else:
                base = full.convert("RGBA")
                if 298 <= n <= 305:
                    d = ImageDraw.Draw(base)
                    star4(d, 118, 300, 15, TEAL_TXT)
                    d.ellipse([100,282,136,318], outline=TEAL_TXT+(255,), width=3)
        return base

    if n <= 356:  # E8 sign behind her
        img = full.convert("RGBA")
        # sign layer behind person: draw sign, then person fg over
        sign = Image.new("RGBA", (CW, CH), (0,0,0,0))
        sd = ImageDraw.Draw(sign)
        x0, y0, x1, y1 = 52, 96, 430, 332
        reveal = min(1.0, (n-305)/10.0) if n >= 306 else 0
        rw = int((x1-x0)*reveal)
        if rw > 4:
            sd.rounded_rectangle([x0, y0, x0+rw, y1], radius=10, fill=TEAL+(255,))
            sd.rectangle([x0+rw-14, y0, x0+rw, y0+66], fill=TEAL+(255,))
            txt_full = "EK CHEEZ"
            nch = 0
            if n >= 318: nch = min(len(txt_full), int((n-317)/1))
            if nch > 0:
                sd.text((x0+18, y0+12), txt_full[:nch], font=font(F_SANSB, 36), fill=(8,40,36,255))
            if n >= 330:
                s = pop_scale(n, 330, 5)
                if s > 0:
                    lay = text_layer("MISS", font(F_SANSB, 76), (8,40,36))
                    paste_rot(sign, lay, (x0+x1)/2, y0+92, scale=max(0.05,s))
            if n >= 340:
                bx = x0+10; by = y1-44
                sd.rectangle([bx, by, x1-10, by+38], fill=(16,16,16,255))
                bar = "KAR JAATE HAIN"
                nch2 = min(len(bar), int((n-339)/1))
                if nch2 > 0:
                    bf = font(F_SANSB, 27)
                    disp = bar[:nch2]
                    # last word teal like ref (FOR CREATORS teal part) -> last word teal
                    sd.text((bx+10, by+5), disp, font=bf, fill=WHITE+(255,))
        sign = sign.crop((0,0,CW,CH))
        img.alpha_composite(sign)
        img.alpha_composite(fg)
        return img

    if n <= 413:  # E8 captions phase (phone se viral)
        base = full.convert("RGBA")
        vig = ImageEnhance.Brightness(base.convert("RGB")).enhance(0.82).convert("RGBA")
        base = vig
        words = [("phone", TEAL_TXT, 378, -2), ("se", WHITE, 389, 1), ("viral", TEAL_TXT, 395, -3)]
        y = 330
        for (w_, col, st, rot) in words:
            draw_word(base, w_, 88, y, F_SANSB, 46, col, st, n, rot=rot, stroke=7, dur=4)
            y += 58
        return base

    if n <= 490:  # E9 neon script
        if n <= 438:  # spotlight + neon draw-on
            global SPOT
            if SPOT is None: SPOT = spotlight_mask()
            # vignette spotlight: edges darkened, centre crisp (REF style)
            arr = np.asarray(full.convert("RGB")).astype(np.float32)
            sm = np.asarray(SPOT).astype(np.float32)/255.0
            factor = 0.28 + 0.72*np.clip(sm/0.62, 0, 1)
            arr *= factor[:, :, None]
            base = Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).convert("RGBA")
            d = ImageDraw.Draw(base)
            fpr = font(F_SANSB, 54)
            d.text(((CW-fpr.getlength("aur bhi"))/2, 268), "aur bhi", font=fpr, fill=(255,255,255,255))
            d.text(((CW-fpr.getlength("aa jaati hai."))/2, 618), "aa jaati hai.", font=fpr, fill=(255,255,255,255))
            if n >= 418:
                prog = min(1.0, (n-417)/15.0)
                lay = neon_word_layer("following", prog)
                base.alpha_composite(lay, (int((CW-lay.width)/2), 360))
            return base
        # street script captions on subject
        base = full.convert("RGBA")
        words = [("bhi", WHITE, 441, -8, 92, 515), ("aa", WHITE, 449, -5, 175, 550),
                 ("jaati", TEAL_TXT, 455, -7, 278, 525), ("hai", WHITE, 462, -4, 382, 558)]
        for (w_, col, st, rot, cx_, cy_) in words:
            s = pop_scale(n, st, 5)
            if s > 0:
                lay = text_layer(w_, font(F_SERB, 46), col, stroke=5)
                lay = shear(lay, deg=-12)
                paste_rot(base, lay, cx_, cy_, rot=rot, scale=max(0.05,s))
        return base

    # E10 whip blur 491-561
    base = full.convert("RGBA")
    # whip envelopes
    def whip_env(n, a, b):
        if n < a or n > b: return 0.0
        t = (n-a)/max(1,(b-a))
        return math.sin(min(1.0,t)*math.pi)
    w1 = whip_env(n, 491, 498)
    w2 = whip_env(n, 528, 540)
    if w1 > 0.05: base = shift_mix(base, [-16,-8,0,8,16])
    # caption state A
    draw_word(base, "VIRAL", 300, 430, F_SANSB, 52, WHITE, 494, n, rot=-3, stroke=7, dur=5)
    draw_word(base, "HONE", 300, 492, F_SANSB, 46, TEAL_TXT, 497, n, rot=2, stroke=7, dur=5)
    draw_word(base, "aur", 300, 545, F_SANSB, 40, WHITE, 500, n, rot=0, stroke=6, dur=4)
    # radial pulse while SUSTAINABLE builds
    if 504 <= n <= 527:
        base = zoom_about(base, 1.10, 300, 470).filter(ImageFilter.GaussianBlur(1.2))
    draw_word(base, "SUSTAINABLE", 298, 610, F_SANSB, 40, WHITE, 508, n, rot=-1, stroke=7, dur=5)
    if w2 > 0.05:
        base2 = shift_mix(base, [-20,-10,0,10,20])
        arr = 255 - np.asarray(base.convert("RGB")).astype(int)
        inv = Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).convert("RGBA")
        base = Image.blend(base2, inv, 0.35*w2) if n == 536 else base2
    draw_word(base, "INCOME", 310, 672, F_SANSB, 52, TEAL_TXT, 528, n, rot=2, stroke=7, dur=5)
    draw_word(base, "karne mein", 310, 730, F_SANSB, 38, WHITE, 543, n, rot=0, stroke=6, dur=4)
    if n >= 548:
        s = pop_scale(n, 548, 5)
        if s > 0:
            lay = text_layer("ZAMEEN", font(F_SANSB, 58), TEAL_TXT, stroke=7)
            paste_rot(base, lay, 215, 165, rot=-3, scale=max(0.05,s))
            lay2 = text_layer("AASMAAN", font(F_SANSB, 58), WHITE, stroke=7)
            paste_rot(base, lay2, 215, 233, rot=2, scale=max(0.05,pop_scale(n,552,5)))
    return base

# ------------------------------------------------------------------ recap + outro
PEAKS = [18, 57, 85, 115, 140, 160, 195, 245, 275, 330, 425, 455, 524, 550]

def recap_frame(n):
    img = page_variant(0).convert("RGBA")
    # remove main pill? page_variant(0) already has centre pill at y808-885 (recap position)
    d = ImageDraw.Draw(img)
    # clear list/title area by repainting bg+dots region: simpler: start from plain bg
    img = Image.new("RGBA", (1080,1920), PAGE_BG+(255,))
    dd = ImageDraw.Draw(img)
    for y in range(58, 1920, 59):
        for x in range(58, 1080, 59):
            dd.ellipse([x-3,y-3,x+3,y+3], fill=DOT+(255,))
    # pill centre
    pv = page_variant(0)
    pill = pv.crop((180, 792, 900, 900))
    img.alpha_composite(pill, (180, 792))
    cells = [(54,150),(396,150),(738,150),(54,1236),(396,1236),(738,1236)]
    swap_idx = (n-562)//16
    for ci, (cx_, cy_) in enumerate(cells):
        peak = PEAKS[(ci + swap_idx*2) % len(PEAKS)]
        # use rendered clip frame if available else base
        src = os.path.join(W2, f"clipframes/{peak:04d}.jpg")
        if os.path.exists(src):
            im = Image.open(src).convert("RGB").resize((288, 540))
        else:
            im = Image.open(os.path.join(W2, f"basefull/{peak:04d}.jpg")).convert("RGB").resize((288,540))
        mask = Image.new("L", (288,540), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0,0,287,539], radius=18, fill=255)
        img.paste(im, (cx_, cy_), mask)
    # transition f562-570: radial zoom blur from main (approx: blur whole)
    if n < 572:
        t = (n-562)/10.0
        img = img.filter(ImageFilter.GaussianBlur(6*(1-t)))
    return img

def outro_frame(n):
    img = Image.new("RGBA", (1080,1920), (71,23,23,255))
    # blurred recap ghost behind
    ghost = recap_frame(650).convert("RGB").resize((270,480)).filter(ImageFilter.GaussianBlur(18))
    ghost = ImageEnhance.Brightness(ghost).enhance(0.35)
    big = ghost.resize((1080,1920), Image.LANCZOS)
    img.paste(big, (0,0))
    dark = Image.new("RGBA", (1080,1920), (34,8,10,190))
    img.alpha_composite(dark)
    d = ImageDraw.Draw(img)
    t = n - 662
    # center block fades/pops in lines after transition (t>12)
    def line_alpha(start):
        return max(0.0, min(1.0, (t-start)/6.0))
    if t >= 10:
        a = line_alpha(10)
        # logo
        lx, ly = 348, 640
        d.rounded_rectangle([lx, ly, lx+64, ly+64], radius=12, fill=(237,28,36, int(255*a)))
        d.polygon([(lx+24,ly+18),(lx+24,ly+46),(lx+48,ly+32)], fill=WHITE+(int(255*a),))
        for k in range(4):
            d.ellipse([lx+8+k*13, ly+5, lx+15+k*13, ly+12], fill=(255,255,255,int(255*a)))
        f1 = font(F_SANSB, 52)
        d.text((lx+80, ly+8), "edita", font=f1, fill=(255,255,255,int(255*a)))
        d.text((lx+80+f1.getlength("edita ")+6, ly+8), "club", font=f1, fill=(237,28,36,int(255*a)))
        lines = [("IF YOU WANT", WHITE, 8, 54), ("ALL MY PROMPTS,", WHITE, 16, 54),
                 ("JOIN EDITA CLUB,", None, 24, 54), ("LINK IN BIO", (237,28,36), 32, 66)]
        y = 730
        for (txt, col, st, sz) in lines:
            aa = line_alpha(st)
            if aa <= 0: y += sz+22; continue
            f = font(F_SANSB, sz)
            if col is None:
                w1 = f.getlength("JOIN "); w2 = f.getlength("EDITA CLUB,")
                x0 = (1080-w1-w2)/2
                d.text((x0, y), "JOIN ", font=f, fill=(255,255,255,int(255*aa)))
                d.text((x0+w1, y), "EDITA CLUB,", font=f, fill=(237,28,36,int(255*aa)))
            else:
                d.text(((1080-f.getlength(txt))/2, y), txt, font=f, fill=col+(int(255*aa),) if len(col)==3 else col)
            y += sz+22
        # top-right IG handle (REF position)
        ah = line_alpha(4)
        if ah > 0:
            hx, hy = 968, 292
            d.rounded_rectangle([hx-26, hy-26, hx+26, hy+26], radius=8, outline=(255,255,255,int(255*ah)), width=4)
            d.ellipse([hx-11, hy-11, hx+11, hy+11], outline=(255,255,255,int(255*ah)), width=4)
            d.ellipse([hx+10, hy-20, hx+17, hy-13], fill=(255,255,255,int(255*ah)))
            fh = font(F_SANSB, 34)
            d.text((hx+30-fh.getlength("@EDITA.VISUALS"), hy+42), "@EDITA.VISUALS", font=fh, fill=(255,255,255,int(255*ah)))
    # center IG logo animation f720-754
    if 720 <= n < 780:
        tt = (n-720)/60.0
        sc = ease_out_back(min(1.0, tt*1.6))
        fade = 1.0 if n < 754 else max(0.0, 1-(n-754)/26.0)
        if sc > 0.05 and fade > 0:
            s = int(95*sc)
            cx, cy = 540, 900
            lay = Image.new("RGBA", (s*2, s*2), (0,0,0,0))
            ld = ImageDraw.Draw(lay)
            ld.rounded_rectangle([8,8,s*2-8,s*2-8], radius=int(s*0.55), outline=(255,255,255,int(255*fade)), width=max(3,int(s*0.09)))
            ld.ellipse([s*0.55, s*0.55, s*1.45, s*1.45], outline=(255,255,255,int(255*fade)), width=max(3,int(s*0.09)))
            ld.ellipse([s*1.52, s*0.32, s*1.72, s*0.52], fill=(255,255,255,int(255*fade)))
            img.alpha_composite(lay, (cx-s, cy-s))
    # final fade to dark
    if n > 800:
        a = min(1.0, (n-800)/65.0)*0.85
        img.alpha_composite(Image.new("RGBA", (1080,1920), (16,4,6,int(255*a))))
    return img

# ------------------------------------------------------------------ main render
def render():
    stage_alphas(); stage_base(); build_track()
    rdir = os.path.join(W2, "render_frames"); cdir = os.path.join(W2, "clipframes")
    os.makedirs(rdir, exist_ok=True); os.makedirs(cdir, exist_ok=True)
    page_cache = {}
    for n in range(871):
        if n <= 561:
            # active effect by frame table
            ranges = [(0,39,1),(40,63,2),(64,101,3),(102,127,4),(128,220,5),(221,259,6),
                      (260,305,7),(306,413,8),(414,490,9),(491,561,10)]
            act = next(av for (lo,hi,av) in ranges if lo <= n <= hi)
            page = page_variant(act)
            # special: E1 first frames captions BAHUT at f37 handled in clip
            clip = clip_frame(n)
            clip.convert("RGB").save(os.path.join(cdir, f"{n:04d}.jpg"), quality=90)
            # shadow (cached, static)
            global _SHADOW
            try:
                _SHADOW
            except NameError:
                _sh = Image.new("RGBA", (1080,1920), (0,0,0,0))
                ImageDraw.Draw(_sh).rounded_rectangle([CX0+8, CY0+12, CX1+8, CY1+12], radius=20, fill=(60,50,40,70))
                _SHADOW = _sh.filter(ImageFilter.GaussianBlur(10))
            page.alpha_composite(_SHADOW)
            mask = Image.new("L", (CW,CH), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0,0,CW-1,CH-1], radius=20, fill=255)
            page.paste(clip.convert("RGB"), (CX0, CY0), mask)
            draw_watermark(page, n)
            frame = page.convert("RGB")
        elif n <= 661:
            frame = recap_frame(n).convert("RGB")
        else:
            frame = outro_frame(n).convert("RGB")
        frame.save(os.path.join(rdir, f"{n:04d}.jpg"), quality=90)
        if n % 60 == 0: print("frame", n, flush=True)
    print("frames done")

def encode():
    outdir = os.path.join(W2, "out"); os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, "mine.mp4")
    # audio: raw 0-19.8s with fade out 18.5-19.6, pad silence to 29.03
    cmd = ["ffmpeg","-y",
           "-framerate","30","-start_number","0","-i", os.path.join(W2,"render_frames/%04d.jpg"),
           "-i", os.path.join(W2,"inputs/raw.mp4"),
           "-filter_complex",
           "[1:a]atrim=0:19.8,afade=t=out:st=18.5:d=1.1,apad=whole_dur=29.1[a]",
           "-map","0:v","-map","[a]","-c:v","libx264","-preset","medium","-crf","18",
           "-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout[-500:], r.stderr[-1500:])
    print("encoded", out)

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("all","alphas"): stage_alphas()
    if stage in ("all","base"): stage_base()
    if stage in ("all","render"): render()
    if stage in ("all","encode"): encode()
