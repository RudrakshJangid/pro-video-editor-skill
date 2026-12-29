"""Renders the full 1080x1920 RGBA overlay (kinetic type + cards + graphics)."""
import json, math, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

sys.path.insert(0, os.path.dirname(__file__))
import plan as P

W, H, FPS = P.W, P.H, P.FPS
OUT = "/home/user/work/proj/overlay"
os.makedirs(OUT, exist_ok=True)

TR = json.load(open("/home/user/work/transcript_raw.json"))
WORDS = [(w["w"].strip(), w["s"], w["e"]) for s in TR["segments"] for w in s["words"]]

# --------------------------------------------------------------- timeline map
def build_map():
    iseg, t = [], P.PREROLL
    for s in P.SEGMENTS:
        iseg.append((s["i"], s["o"], t))
        t += s["o"] - s["i"]
    return iseg, t

ISEG, SPEECH_END = build_map()
TL_END = SPEECH_END + P.ENDCARD

def tl(src):
    if src < 0:
        return src + P.PREROLL
    for i, o, t0 in ISEG:
        if i <= src < o:
            return t0 + (src - i)
    if ISEG and src >= ISEG[-1][1]:
        return SPEECH_END + (src - ISEG[-1][1])
    # in a trimmed gap -> snap to next segment start
    for i, o, t0 in ISEG:
        if src < i:
            return t0
    return SPEECH_END

# --------------------------------------------------------------- fonts
_fc = {}
def font(kind, size, wght=None):
    key = (kind, size, wght)
    if key in _fc:
        return _fc[key]
    f = ImageFont.truetype(P.FONTS[kind], size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    _fc[key] = f
    return f

def tracked_size(text, f, tracking):
    if not text:
        return 0, 0
    widths = [f.getlength(c) for c in text]
    return sum(widths) + tracking * (len(text) - 1), widths

def draw_tracked(img, xy, text, f, fill, tracking, anchor_y="top"):
    d = ImageDraw.Draw(img)
    x, y = xy
    widths = [f.getlength(c) for c in text]
    for c, w in zip(text, widths):
        d.text((x, y), c, font=f, fill=fill)
        x += w + tracking
    return x

_tile_cache = {}
CONDENSE = 0.86

def _cond(kind):
    return CONDENSE if kind == "display" else 1.0

def tile(text, kind, size, color, tracking=0.0, stroke=0, shadow=True, wght=None):
    key = (text, kind, size, color, tracking, stroke, shadow, wght)
    if key in _tile_cache:
        return _tile_cache[key]
    f = font(kind, size, wght)
    tw, widths = tracked_size(text, f, tracking)
    asc, desc = f.getmetrics()
    th = asc + desc
    pad = max(18, size // 8)
    img = Image.new("RGBA", (int(tw) + pad * 2, th + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        for dx, dy, a in ((0, 10, 120), (0, 5, 90), (-4, 4, 60), (4, 4, 60)):
            draw_tracked(sh, (pad + dx, pad + dy), text, f, (0, 0, 0, a), tracking)
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(2, size // 26))))
    if stroke:
        st = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw_tracked(st, (pad, pad), text, f, (0, 0, 0, 210), tracking)
        for dx in (-stroke, 0, stroke):
            for dy in (-stroke, 0, stroke):
                img.alpha_composite(st.transform(img.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy),
                                                 resample=Image.BILINEAR))
    draw_tracked(img, (pad, pad), text, f, color, tracking)
    c = _cond(kind)
    if c != 1.0:
        img = img.resize((max(1, int(img.width * c)), img.height), Image.LANCZOS)
        pad = int(pad * c)
        tw *= c
    info = dict(img=img, w=tw, h=th, pad=pad)
    _tile_cache[key] = info
    return info

_bbox_cache = {}
def image_bbox_info(text, kind, size, tracking, wght=None):
    f = font(kind, size, wght)
    w, _ = tracked_size(text, f, tracking)
    return w * _cond(kind), 0

# --------------------------------------------------------------- textures
def make_noise(seed):
    r = np.random.RandomState(seed)
    a = r.normal(128, 26, (H // 2, W // 2)).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(a, "L").resize((W, H), Image.BILINEAR)
    return im

NOISE = [make_noise(s) for s in (1, 2, 3)]

def make_vignette():
    y, x = np.mgrid[0:H, 0:W]
    cx, cy = W / 2, H / 2
    r = np.sqrt(((x - cx) / (W * .62)) ** 2 + ((y - cy) / (H * .62)) ** 2)
    a = np.clip((r - .55) / .75, 0, 1) ** 1.5 * 235
    im = Image.fromarray((255 - a).astype(np.uint8), "L")
    return im
VIG = make_vignette()

SCRIM_Y = {"upper": .17, "center": .47, "lower": .70, "bottom": .82}
_scrim_cache = {}
def scrim(anchor, strength=132):
    key = (anchor, strength)
    if key in _scrim_cache:
        return _scrim_cache[key]
    yc = SCRIM_Y[anchor] * H
    yy = np.arange(H, dtype=np.float32)
    v = np.exp(-((yy - yc) / 360.0) ** 2) * strength
    arr = np.repeat(v.astype(np.uint8)[:, None], W, axis=1)
    h = Image.fromarray(arr, "L").filter(ImageFilter.GaussianBlur(60))
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    black.putalpha(h)
    _scrim_cache[key] = black
    return black

# --------------------------------------------------------------- easing
def ease_out_back(t, k=1.9):
    t = max(0.0, min(1.0, t))
    return 1 + (k + 1) * (t - 1) ** 3 + k * (t - 1) ** 2
def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3
def clamp(v, a, b):
    return a if v < a else (b if v > b else v)

# --------------------------------------------------------------- screen layout
def screen_layout(sc):
    """returns list of lines; each line = list of dicts(text,kind,size,color,tracking)"""
    a, b = sc["w"]
    lines_idx = sc.get("lines")
    if not lines_idx:
        n = b - a + 1
        k = 1 if n <= 3 else (2 if n <= 6 else 3)
        per = math.ceil(n / k)
        lines_idx = [[a + i, min(b, a + i + per - 1)] for i in range(0, n, per)]
    emph = set(sc.get("emph", []))
    script = set(sc.get("script", []))
    big = set(sc.get("big", []))
    small = sc.get("small", False)
    base = 168 if small else 196
    out = []
    for li in lines_idx:
        words = []
        for i in range(li[0], li[1] + 1):
            txt = WORDS[i][0].strip().strip(",").strip(".")
            punct = WORDS[i][0].strip()[len(txt):] if WORDS[i][0].strip().startswith(txt) else ""
            if i in script:
                words.append(dict(i=i, text=txt.lower(), kind="script", size=int(base * .92),
                                  color=P.WHITE, tracking=0, suffix=""))
            else:
                txt_up = txt.upper()
                col = P.RED if i in emph else P.CREAM
                sz = int(base * (1.16 if i in big else 1.0))
                words.append(dict(i=i, text=txt_up, kind="display", size=sz, color=col,
                                  tracking=-sz * .050, suffix=punct))
        out.append(words)
    return out

def layout_block(lines, anchor, scrim_key=None):
    """compute per-word positions (x,y) centred for anchor"""
    rows = []
    for words in lines:
        items, tws = [], []
        for wd in words:
            tw, _ = image_bbox_info(wd["text"] + wd["suffix"], wd["kind"], wd["size"], wd["tracking"],
                                    700 if wd["kind"] == "script" else None)
            items.append((wd, tw))
            tws.append(tw)
        gap = 34
        total = sum(tws) + gap * (len(tws) - 1)
        scale = min(1.0, 960.0 / total) if total > 960 else 1.0
        rows.append(dict(items=items, total=total * scale, scale=scale,
                         sizes=[t * scale for t in tws]))
    # shrink until fits height
    line_h = [max(it[0]["size"] for it in r["items"]) * 1.02 * r["scale"] for r in rows]
    total_h = sum(line_h)
    maxh = 1080 if anchor != "bottom" else 700
    if total_h > maxh:
        k = maxh / total_h
        for i, r in enumerate(rows):
            r["scale"] *= k
            r["total"] *= k
            r["sizes"] = [s * k for s in r["sizes"]]
        line_h = [l * k for l in line_h]
        total_h = sum(line_h)
    yc = SCRIM_Y[anchor] * H
    y = yc - total_h / 2
    for r, lh in zip(rows, line_h):
        r["y"] = y + lh / 2
        r["x0"] = W / 2 - r["total"] / 2
        y += lh
    return rows

# --------------------------------------------------------------- cards
def card_bg(kind):
    if kind == "red":
        top = np.array([188, 27, 20], dtype=np.float32)
        bot = np.array([110, 9, 7], dtype=np.float32)
        g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        arr = (top[None, None, :] * (1 - g) + bot[None, None, :] * g)
        arr = np.repeat(arr, W, axis=1).astype(np.uint8)
        base = Image.fromarray(arr, "RGB").convert("RGBA")
        vg = VIG.point(lambda v: int(255 - (255 - v) * .55))
        dark = Image.new("RGBA", (W, H), (60, 4, 3, 255))
        dark.putalpha(vg.point(lambda v: 255 - v))
        base.alpha_composite(dark)
    elif kind == "end":
        base = Image.new("RGBA", (W, H), (7, 7, 8, 255))
        glow = Image.new("L", (W, H), 0)
        gd = ImageDraw.Draw(glow)
        gd.ellipse([W * .1, H * .18, W * .9, H * .62], fill=70)
        glow = glow.filter(ImageFilter.GaussianBlur(160)).point(lambda v: int(v * 1.6))
        red = Image.new("RGBA", (W, H), (132, 12, 9, 255))
        red.putalpha(glow)
        base.alpha_composite(red)
    else:
        base = Image.new("RGBA", (W, H), (10, 10, 11, 255))
        glow = Image.new("L", (W, H), 0)
        gd = ImageDraw.Draw(glow)
        gd.ellipse([-W * .1, H * .55, W * 1.1, H * 1.05], fill=48)
        glow = glow.filter(ImageFilter.GaussianBlur(170))
        red = Image.new("RGBA", (W, H), (120, 18, 14, 255))
        red.putalpha(glow)
        base.alpha_composite(red)
    n = NOISE[0].point(lambda v: int(v * .5))
    grain = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    grain.putalpha(n.point(lambda v: int(abs(v - 128) * .55)))
    base.alpha_composite(grain)
    return base

def render_card(cd, t, t0, t1):
    kind = cd["kind"]
    dur = t1 - t0
    p = clamp((t - t0) / dur, 0, 1)
    img = card_bg(kind).copy()
    # entry / exit
    if p < .10:
        a = p / .10
    elif p > .92:
        a = (1 - p) / .08
    else:
        a = 1.0
    a = ease_out_cubic(a)
    # wipe-in offset
    slide = int(-60 * (1 - ease_out_cubic(min(1, p / .18))))
    d = ImageDraw.Draw(img)

    # kicker
    if cd.get("kick"):
        tl_ = tile(cd["kick"], "mono", 30, (255, 255, 255, 235), tracking=7.5, stroke=0, shadow=False)
        k = slide + int(-30 * (1 - ease_out_cubic(min(1, p / .25))))
        img.alpha_composite(tl_["img"], (int(W / 2 - tl_["img"].width / 2), int(H * .125) + k))

    # lines
    lines = cd["lines"]
    script = set(cd.get("script", []))
    emph = set(cd.get("emph", []))
    sizes = 250 if len(lines) <= 2 else 210
    ycur = H * .5 - (len(lines) * sizes * 1.02) / 2
    for li, ln in enumerate(lines):
        items, tws = [], []
        for wi, word in enumerate(ln):
            is_s = (" ".join(ln) in script) or (word in script) or (kind == "end" and li > 0)
            if kind == "end" and li > 0:
                is_s = True
            txt = word.lower() if is_s else word.upper()
            kind_f = "script" if is_s else "display"
            sz = int(sizes * (.62 if is_s else 1.0))
            tl_ = tile(txt, kind_f, sz, P.CREAM if not is_s else P.WHITE,
                       tracking=0 if is_s else -sz * .050, stroke=0,
                       wght=700 if is_s else None)
            items.append(tl_)
            tws.append(tl_["img"].width)
        gap = 14
        total = sum(tws) + gap * (len(items) - 1)
        sc_ = min(1.0, 950 / total)
        x = W / 2 - total * sc_ / 2
        # per-line reveal
        lp = clamp((p - .04 - li * .07) / .12, 0, 1)
        for it in items:
            im = it["img"]
            if sc_ < 1:
                im = im.resize((max(1, int(im.width * sc_)), max(1, int(im.height * sc_))), Image.LANCZOS)
            al = int(255 * a * (0.25 + 0.75 * ease_out_cubic(lp)))
            if al <= 2:
                x += it["img"].width * sc_ + gap * sc_
                continue
            im2 = im.copy()
            if al < 250:
                aa = im2.split()[3].point(lambda v: int(v * al / 255))
                im2.putalpha(aa)
            oy = int((1 - ease_out_cubic(lp)) * 34)
            img.alpha_composite(im2, (int(x - it["pad"] * sc_), int(ycur + oy)))
            x += it["img"].width * sc_ + gap * sc_
        ycur += sizes * 1.02

    # footer + rules
    if cd.get("footer"):
        ft = tile(cd["footer"], "mono", 25, (255, 255, 255, 170), tracking=5.0, shadow=False)
        img.alpha_composite(ft["img"], (int(W / 2 - ft["img"].width / 2), int(H * .845)))
    lw = int(150 * ease_out_cubic(min(1, p / .3)))
    if lw > 4:
        d.line([W / 2 - lw, H * .80, W / 2 - 40, H * .80], fill=(255, 255, 255, 120), width=2)
        d.line([W / 2 + 40, H * .80, W / 2 + lw, H * .80], fill=(255, 255, 255, 120), width=2)
    # corner marks
    for (mx, my) in ((56, 56), (W - 56, 56), (56, H - 56), (W - 56, H - 56)):
        d.line([mx - 9, my, mx + 9, my], fill=(255, 255, 255, 110), width=2)
        d.line([mx, my - 9, mx, my + 9], fill=(255, 255, 255, 110), width=2)

    d.rectangle([46, 46, W - 46, H - 46], outline=(255, 255, 255, 40), width=2)
    if kind == "end":
        for s_i, s_txt in enumerate(cd.get("script", [])):
            sp = clamp((p - 0.30 - s_i * .08) / .18, 0, 1)
            if sp > 0:
                st = tile(s_txt, "script", 108, P.WHITE, tracking=0, shadow=True, wght=700)
                im = st["img"]
                im = im.rotate(-2.5, expand=True, resample=Image.BICUBIC)
                aa = im.split()[3].point(lambda v: int(v * 255 * sp / 255))
                im = im.copy(); im.putalpha(aa)
                img.alpha_composite(im, (int(W / 2 - im.width / 2), int(H * .585)))
        tl_ = tile("FOLLOW FOR MORE", "cond", 54, P.RED, tracking=6, shadow=False)
        img.alpha_composite(tl_["img"], (int(W / 2 - tl_["img"].width / 2), int(H * .70)))

    if a < .995:
        al = img.split()[3].point(lambda v: int(v * a))
        img.putalpha(al)
    return img

# --------------------------------------------------------------- graphics
def render_chart_down(t, dur):
    """descending red line, bottom area"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, x1 = int(W * .10), int(W * .90)
    y0, y1 = int(H * .78), int(H * .93)
    p = clamp(t / dur, 0, 1)
    pts = []
    rnd = random.Random(7)
    n = 46
    for i in range(n + 1):
        u = i / n
        xx = x0 + (x1 - x0) * u
        base = y0 + (y1 - y0) * (u ** 1.15)
        wob = math.sin(u * 17 + 1.2) * 10 + rnd.uniform(-7, 7) * (1 - u)
        pts.append((xx, base + wob))
    cut = int(len(pts) * p)
    if cut > 1:
        d.line(pts[:cut], fill=(255, 60, 50, 210), width=7, joint="curve")
        d.ellipse([pts[cut - 1][0] - 9, pts[cut - 1][1] - 9, pts[cut - 1][0] + 9, pts[cut - 1][1] + 9],
                  fill=(255, 240, 235, 240))
    # dashed baseline
    for xx in range(x0, x1, 26):
        d.line([xx, y0 - 26, xx + 12, y0 - 26], fill=(255, 255, 255, 60), width=2)
    return layer

def render_chart_swap(t, dur):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, x1 = int(W * .12), int(W * .88)
    ya, yb = int(H * .60), int(H * .84)
    p = clamp(t / dur, 0, 1)
    # weak (red) descending
    n = 40
    pts = [(x0 + (x1 - x0) * i / n, ya + (yb - ya) * (i / n) ** 1.1) for i in range(n + 1)]
    cut = max(2, int(len(pts) * clamp(p / .55, 0, 1)))
    d.line(pts[:cut], fill=(235, 50, 42, 225), width=9, joint="curve")
    if p > .45:
        q = clamp((p - .45) / .55, 0, 1)
        pts2 = [(x0 + (x1 - x0) * i / n, yb - (yb - ya) * .55 * (i / n) ** .85) for i in range(n + 1)]
        cut2 = max(2, int(len(pts2) * q))
        d.line(pts2[:cut2], fill=(238, 235, 228, 235), width=9, joint="curve")
        if cut2 > 3:
            l1 = tile("WEAK", "mono", 30, (235, 50, 42, 235), tracking=6, shadow=False)
            l2 = tile("STRONG", "mono", 30, (238, 235, 228, 235), tracking=6, shadow=False)
            layer.alpha_composite(l1["img"], (int(pts[cut - 1][0]) - 150, int(pts[cut - 1][1]) - 20))
            layer.alpha_composite(l2["img"], (int(pts2[cut2 - 1][0]) - 150, int(pts2[cut2 - 1][1]) - 40))
    return layer

def render_arrow_down(t, dur):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    p = clamp(t / dur, 0, 1)
    cx, y0, y1 = int(W * .82), int(H * .60), int(H * .92)
    y = y0 + (y1 - y0) * ease_out_cubic(min(1, p * 1.3))
    d.line([cx, y0 - 120, cx, y], fill=(255, 255, 255, 190), width=8)
    d.polygon([(cx - 34, y - 6), (cx + 34, y - 6), (cx, y + 42)], fill=(255, 60, 50, 230))
    return layer

def render_ticker(t, dur):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    p = clamp(t / dur, 0, 1)
    alpha = int(255 * min(1, (1 - p) * 6) * min(1, p * 6))
    y = int(H * .115)
    d.rectangle([0, y, W, y + 74], fill=(190, 20, 16, int(alpha * .92)))
    txt = "MARKET DOESN'T CARE    •    MARKET DOESN'T CARE    •    "
    tt = tile(txt, "mono", 34, (255, 248, 242, 245), tracking=3, shadow=False)
    off = int((t * 260) % tt["img"].width)
    x = -off
    while x < W:
        if alpha > 4:
            im = tt["img"].copy()
            aa = im.split()[3].point(lambda v: int(v * alpha / 255))
            im.putalpha(aa)
            layer.alpha_composite(im, (x, y + 12))
        x += tt["img"].width
    return layer

def render_chart_entry(t, dur):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, x1 = int(W * .10), int(W * .90)
    ye = int(H * .60)
    p = clamp(t / dur, 0, 1)
    for xx in range(x0, x1, 24):
        d.line([xx, ye, xx + 13, ye], fill=(240, 236, 228, 190), width=3)
    lab = tile("YOU BOUGHT HERE", "mono", 26, (240, 236, 228, 225), tracking=4, shadow=False)
    layer.alpha_composite(lab["img"], (int(W / 2 - lab["img"].width / 2), ye - 52))
    n = 40
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((x0 + (x1 - x0) * u,
                    ye + 70 + 190 * u ** 1.3 + math.sin(u * 12) * 12))
    cut = max(2, int(len(pts) * clamp(p * 1.15, 0, 1)))
    d.line(pts[:cut], fill=(255, 58, 46, 235), width=7, joint="curve")
    if cut > 3:
        d.ellipse([pts[cut - 1][0] - 10, pts[cut - 1][1] - 10,
                   pts[cut - 1][0] + 10, pts[cut - 1][1] + 10], fill=(255, 245, 240, 240))
    return layer

def render_divider(t, dur):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    p = clamp(t / dur, 0, 1)
    a = int(230 * min(1, p * 5) * min(1, (1 - p) * 5))
    d.rectangle([W // 2 - 3, 0, W // 2 + 3, H], fill=(238, 234, 226, a))
    d.rectangle([W // 2 - 3, 0, W // 2 + 3, 260], fill=(200, 24, 20, a))
    d.rectangle([W // 2 - 3, H - 260, W // 2 + 3, H], fill=(200, 24, 20, a))
    return layer

GRAPH_FN = {"divider": render_divider, "chart_entry": render_chart_entry, "chart_down": render_chart_down, "chart_swap": render_chart_swap,
            "arrow_down": render_arrow_down, "ticker": render_ticker}

# --------------------------------------------------------------- main loop
def build_screen_timing():
    """assign timeline windows to screens"""
    out = []
    for si, sc in enumerate(P.SCREENS):
        a, b = sc["w"]
        t0 = tl(WORDS[a][1]) - 0.04
        t1 = tl(WORDS[b][2]) + 0.34
        if si + 1 < len(P.SCREENS):
            na = P.SCREENS[si + 1]["w"][0]
            t1 = min(t1, tl(WORDS[na][1]) - 0.05)
        t1n = t1
        t1 = max(t1, t0 + 0.42)
        if si + 1 < len(P.SCREENS):
            t1 = min(t1, tl(WORDS[P.SCREENS[si + 1]["w"][0]][1]) - 0.06)
        t1 = max(t1, t0 + 0.20)
        out.append((t0, t1, layout_block(screen_layout(sc), sc["anchor"])))
    return out

def main(lo=0.0, hi=None, frame_dir=OUT):
    scen = build_screen_timing()
    cards = []
    for cd in P.CARDS:
        cards.append((tl(cd["t0"]), tl(cd["t1"]), cd))
    n = int(round(TL_END * FPS))
    f0 = int(round((lo or 0) * FPS))
    f1 = n if hi is None else int(round(hi * FPS))
    # pre-compute word appearance schedule
    for (t0, t1, rows) in scen:
        for r in rows:
            for wd, tw in r["items"]:
                i = wd["i"]
                wd["t"] = tl(WORDS[i][1])
    print("frames", f1 - f0, "of", n)
    for f in range(f0, f1):
        t = f / FPS
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(frame)

        # graphics
        for g in P.GRAPHICS:
            g0, g1 = tl(g["t0"]), tl(g["t1"])
            if g0 <= t < g1 and g["type"] in GRAPH_FN:
                frame.alpha_composite(GRAPH_FN[g["type"]](t - g0, g1 - g0))

        # captions
        active = [s for s in scen if s[0] <= t < s[1]]
        for (t0, t1, rows) in active:
            has_card = any(c[0] <= t < c[1] for c in cards)
            if has_card:
                continue
            frame.alpha_composite(scrim(P.SCREENS[scen.index((t0, t1, rows))]["anchor"]))
            life = t1 - t0
            for r in rows:
                x = r["x0"]
                for wd, tw in r["items"]:
                    sz = wd["size"] * r["scale"]
                    appear = wd["t"]
                    age = t - appear
                    if age < -0.001:
                        x += (tw + 34) * r["scale"]
                        continue
                    tl_ = tile(wd["text"] + wd["suffix"], wd["kind"], wd["size"], wd["color"],
                               wd["tracking"], stroke=2 if wd["kind"] == "display" else 0,
                               wght=700 if wd["kind"] == "script" else None)
                    img = tl_["img"]
                    # pop animation
                    k = ease_out_back(age / 0.17)
                    s = 0.86 + 0.14 * k
                    al = clamp(age / 0.07, 0, 1) * (1 if life < 9 else 1)
                    out_a = clamp((t1 - t) / 0.12, 0, 1)
                    al *= out_a
                    if al <= 0.01:
                        x += (tw + 34) * r["scale"]
                        continue
                    sc_tot = s * r["scale"]
                    if abs(sc_tot - 1) > .004:
                        img = img.resize((max(1, int(img.width * sc_tot)),
                                          max(1, int(img.height * sc_tot))), Image.BICUBIC)
                    if al < .995:
                        aa = img.split()[3].point(lambda v: int(v * al))
                        img = img.copy(); img.putalpha(aa)
                    drift = -8 * clamp(age / 0.9, 0, 1)
                    px = x + (tw - img.width) / 2
                    py = r["y"] - img.height / 2 + drift
                    frame.alpha_composite(img, (int(px), int(py)))
                    x += (tw + 34) * r["scale"]

        # cards
        for (c0, c1, cd) in cards:
            if c0 <= t < c1:
                frame.alpha_composite(render_card(cd, t, c0, c1))

        # flashes
        for fl in P.FLASHES:
            ft = tl(fl["t"])
            if ft <= t < ft + fl["dur"]:
                k = 1 - (t - ft) / fl["dur"]
                a = int(fl["a"] * (k ** .7))
                frame.alpha_composite(Image.new("RGBA", (W, H), fl["color"] + (a,)))

        # letterbox grain-ish edge + vignette on overlay for text readability
        frame.save(os.path.join(frame_dir, "%05d.png" % f), compress_level=1)
        if f % 200 == 0:
            print("frame", f, round(t, 2), flush=True)
    print("done")

if __name__ == "__main__":
    lo = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    hi = float(sys.argv[2]) if len(sys.argv) > 2 else None
    fd = sys.argv[3] if len(sys.argv) > 3 else OUT
    os.makedirs(fd, exist_ok=True)
    main(lo, hi, fd)
