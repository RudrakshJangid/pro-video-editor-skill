"""Reel engine — project.json driven renderer (overlay + video + audio + subtitles).

Every function takes `p` (the project dict) so the dashboard can change anything
and re-render.  No globals are edited at runtime except small image caches.
"""
import hashlib, io, json, math, os, random, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
ROOT = os.path.dirname(HERE)

# ------------------------------------------------------------------ media paths
def _find(name, extra=()):
    cands = [name]
    for base in (ROOT, os.path.join(ROOT, "google_drive"), os.path.join(ROOT, "output"),
                 os.path.join(HERE, "media"), "/home/user/work",
                 "/home/user/work/proj", "/home/user/work/sfx/SFX-Creator-Kit/WAV",
                 ASSETS, os.path.join(ASSETS, "sfx"), *extra):
        cands.append(os.path.join(base, name))
        cands.append(os.path.join(base, os.path.basename(name)))
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None

def resolve_file(name):
    """resolve any project media reference (basename or absolute) to a real path."""
    if not name:
        return None
    if os.path.isfile(name):
        return name
    return _find(name)


def sources(p):
    """all video sources used by this project (media.sources list, else media.video)."""
    m = p.get("media", {})
    lst = m.get("sources") or ([m["video"]] if m.get("video") else [])
    return lst


def src_path(p, idx=0):
    lst = sources(p)
    if not lst:
        return None
    return resolve_file(lst[min(idx, len(lst) - 1)])


def media_path(p, kind):
    m = p.get("media", {})
    if kind == "video":
        return _find(m.get("video", "lv_0_20231223114159.mp4"))
    if kind == "music":
        return _find(p.get("audio", {}).get("music", ""))
    return None

def sfx_path(name):
    for base in (os.path.join(ASSETS, "sfx"), "/home/user/work/sfx/SFX-Creator-Kit/WAV"):
        c = os.path.join(base, name)
        if os.path.isfile(c):
            return c
    return _find(name)

def font_path(p, kind):
    return os.path.join(ASSETS, "fonts", p.get("fonts", {}).get(kind, "Anton-Regular.ttf"))

PALETTE = {
    "red": (200, 24, 20), "red_deep": (110, 9, 7), "cream": (242, 238, 231),
    "white": (255, 255, 255), "black": (8, 8, 8), "silver": (198, 201, 205),
}

# ------------------------------------------------------------------ timeline
def tl_map(p):
    iseg, t = [], p.get("preroll", 1.05)
    for s in p["segments"]:
        iseg.append((s["i"], s["o"], t)); t += s["o"] - s["i"]
    return iseg, t

def tl(p, src, iseg=None, speech_end=None):
    if iseg is None:
        iseg, speech_end = tl_map(p)
    if src < 0:
        return src + p.get("preroll", 1.05)
    for i, o, t0 in iseg:
        if i <= src < o:
            return t0 + (src - i)
    if iseg and src >= iseg[-1][1]:
        return speech_end + (src - iseg[-1][1])
    for i, o, t0 in iseg:
        if src < i:
            return t0
    return speech_end

def seg_windows(p):
    """[(t0, t1, segment), ...] in timeline space"""
    iseg, _ = tl_map(p)
    out = []
    for (i, o, t0), s in zip(iseg, p["segments"]):
        out.append((t0, t0 + (o - i), s))
    return out


def total_duration(p):
    _, speech_end = tl_map(p)
    return speech_end + p.get("endcard", 2.3)

def segment_at(p, t):
    """timeline time -> (segment, source time) or (None, None)"""
    iseg, speech_end = tl_map(p)
    pre = p.get("preroll", 1.05)
    if t < pre:
        return None, None
    for (i, o, t0), s in zip(iseg, p["segments"]):
        if t0 <= t < t0 + (o - i):
            return s, i + (t - t0)
    return None, None

# ------------------------------------------------------------------ type helpers
_fc = {}
def font(p, kind, size, wght=None):
    key = (kind, size, wght)
    if key in _fc:
        return _fc[key]
    f = ImageFont.truetype(font_path(p, kind), size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    _fc[key] = f
    return f

def tracked_size(text, f, tracking):
    if not text:
        return 0, []
    w = [f.getlength(c) for c in text]
    return sum(w) + tracking * (len(text) - 1), w

def draw_tracked(img, xy, text, f, fill, tracking):
    d = ImageDraw.Draw(img)
    x, y = xy
    for c in text:
        d.text((x, y), c, font=f, fill=fill)
        x += f.getlength(c) + tracking
    return x

_tile_cache = {}
def tile(p, text, kind, size, color, tracking=0.0, stroke=0, shadow=True, wght=None,
         condense=None):
    if condense is None:
        condense = p.get("style", {}).get("condense", 0.86) if kind == "display" else 1.0
    key = (text, kind, size, tuple(color) if isinstance(color, (list, tuple)) else color,
           round(tracking, 2), stroke, shadow, wght, condense)
    if key in _tile_cache:
        return _tile_cache[key]
    f = font(p, kind, size, wght)
    tw, _ = tracked_size(text, f, tracking)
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
                img.alpha_composite(st.transform(img.size, Image.AFFINE,
                                                 (1, 0, -dx, 0, 1, -dy), resample=Image.BILINEAR))
    draw_tracked(img, (pad, pad), text, f, color, tracking)
    if condense != 1.0:
        img = img.resize((max(1, int(img.width * condense)), img.height), Image.LANCZOS)
        pad = int(pad * condense); tw *= condense
    info = dict(img=img, w=tw, h=th, pad=pad)
    _tile_cache[key] = info
    return info

def measure(p, text, kind, size, tracking, wght=None):
    f = font(p, kind, size, wght)
    w, _ = tracked_size(text, f, tracking)
    return w * (p.get("style", {}).get("condense", 0.86) if kind == "display" else 1.0)

# ------------------------------------------------------------------ textures
_tex = {}
def noise_for(W, H, seed):
    key = ("noise", W, H, seed)
    if key not in _tex:
        r = np.random.RandomState(seed)
        a = r.normal(128, 26, (max(2, H // 2), max(2, W // 2))).clip(0, 255).astype(np.uint8)
        _tex[key] = Image.fromarray(a, "L").resize((W, H), Image.BILINEAR)
    return _tex[key]

def vignette_for(W, H):
    key = ("vig", W, H)
    if key not in _tex:
        y, x = np.mgrid[0:H, 0:W]
        r = np.sqrt(((x - W / 2) / (W * .62)) ** 2 + ((y - H / 2) / (H * .62)) ** 2)
        a = np.clip((r - .55) / .75, 0, 1) ** 1.5 * 235
        _tex[key] = Image.fromarray((255 - a).astype(np.uint8), "L")
    return _tex[key]

SCRIM_Y = {"upper": .17, "center": .47, "lower": .70, "bottom": .82}
_scrim = {}
def scrim(p, anchor, strength=132):
    W, H = p["w"], p["h"]
    key = (W, H, anchor, strength)
    if key in _scrim:
        return _scrim[key]
    yc = SCRIM_Y.get(anchor, .47) * H
    yy = np.arange(H, dtype=np.float32)
    v = np.exp(-((yy - yc) / (H * .1875)) ** 2) * strength
    arr = np.repeat(v.astype(np.uint8)[:, None], W, axis=1)
    h = Image.fromarray(arr, "L").filter(ImageFilter.GaussianBlur(max(20, W // 18)))
    black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    black.putalpha(h)
    _scrim[key] = black
    return black

# ------------------------------------------------------------------ easing
def ease_out_back(t, k=1.9):
    t = max(0.0, min(1.0, t))
    return 1 + (k + 1) * (t - 1) ** 3 + k * (t - 1) ** 2

def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3

def clamp(v, a, b):
    return a if v < a else (b if v > b else v)

# ------------------------------------------------------------------ caption layout
def clean_word(txt):
    t = txt.strip()
    body = t.strip(",.").strip()
    punct = t[len(body):] if t.startswith(body) else ""
    return body, punct

def S(p, v=1.0):
    """Scale an absolute pixel constant by the render scale of this project copy."""
    return v * p.get("_scale", 1.0)


def scaled(p, factor):
    """A cheap copy of the project rendered at `factor` resolution (used for fast proxies).

    Text sizes are absolute px, so they must shrink with the canvas; everything else in the
    overlay code is already expressed as a fraction of W/H.  `_scale` covers the leftovers.
    """
    ps = json.loads(json.dumps(p, default=str))
    ps["w"] = int(round(p["w"] * factor / 2) * 2)
    ps["h"] = int(round(p["h"] * factor / 2) * 2)
    ps["_scale"] = factor
    st = ps.setdefault("style", {})
    st["caption_size"] = max(18, int(round(p.get("style", {}).get("caption_size", 196) * factor)))
    st["word_gap"] = max(4, int(round(p.get("style", {}).get("word_gap", 34) * factor)))
    st["caption_offset"] = [int(round(v * factor)) for v in p.get("style", {}).get("caption_offset", [0, 0])]
    ps["output"] = dict(p.get("output", {}))
    return ps


def screen_tokens(p, sc):
    """words either come from the transcript (w range) or from a free-text screen."""
    if "w" in sc:
        a, b = sc["w"]
        return [{"text": p["words"][i]["text"], "i": i} for i in range(a, b + 1)]
    toks = (sc.get("text") or "").split()
    return [{"text": t, "i": k} for k, t in enumerate(toks)]


def screen_layout(p, sc):
    toks = screen_tokens(p, sc)
    base_i = sc["w"][0] if "w" in sc else 0
    n_tok = len(toks)
    if n_tok == 0:
        return []
    loc = lambda i: i - base_i            # project index -> token index
    lines_idx = sc.get("lines")
    if lines_idx:
        lines_idx = [[max(0, loc(l[0])), min(n_tok - 1, loc(l[1]))] for l in lines_idx]
        lines_idx = [l for l in lines_idx if l[0] <= l[1]]
    if not lines_idx:
        k = 1 if n_tok <= 3 else (2 if n_tok <= 6 else 3)
        per = math.ceil(n_tok / k)
        lines_idx = [[i, min(n_tok - 1, i + per - 1)] for i in range(0, n_tok, per)]
    emph = {loc(i) for i in sc.get("emph", [])}
    script = {loc(i) for i in sc.get("script", [])}
    big = {loc(i) for i in sc.get("big", [])}
    base = int(p.get("style", {}).get("caption_size", 196) * (0.86 if sc.get("small") else 1.0)
               * float(sc.get("scale", 1.0)))
    out = []
    for li in lines_idx:
        row = []
        for i in range(li[0], li[1] + 1):
            raw = toks[i]["text"]
            body, punct = clean_word(raw)
            if not body:
                continue
            if i in script:
                row.append(dict(i=base_i + i, text=body.lower(), kind="script",
                                size=int(base * .92), color=PALETTE["white"], tracking=0,
                                suffix=""))
            else:
                sz = int(base * (1.16 if i in big else 1.0))
                row.append(dict(i=base_i + i, text=body.upper(), kind="display", size=sz,
                                color=PALETTE["red"] if i in emph else PALETTE["cream"],
                                tracking=-sz * p.get("style", {}).get("tracking", .05),
                                suffix=punct))
        if row:
            out.append(row)
    return out


def layout_block(p, lines, anchor, sc=None):
    W, H = p["w"], p["h"]
    gapw = p.get("style", {}).get("word_gap", 34)
    rows = []
    for row in lines:
        items, tws = [], []
        for wd in row:
            tw = measure(p, wd["text"] + wd["suffix"], wd["kind"], wd["size"], wd["tracking"],
                         700 if wd["kind"] == "script" else None)
            items.append((wd, tw)); tws.append(tw)
        total = sum(tws) + gapw * (len(tws) - 1)
        scale = min(1.0, (W * .89) / total) if total > W * .89 else 1.0
        rows.append(dict(items=items, total=total * scale, scale=scale,
                         sizes=[t * scale for t in tws]))
    line_h = [max(it[0]["size"] for it in r["items"]) * 1.02 * r["scale"] for r in rows]
    total_h = sum(line_h)
    maxh = H * .56 if anchor != "bottom" else H * .36
    if total_h > maxh:
        k = maxh / total_h
        for r in rows:
            r["scale"] *= k; r["total"] *= k; r["sizes"] = [s * k for s in r["sizes"]]
        line_h = [l * k for l in line_h]; total_h = sum(line_h)
    y = SCRIM_Y.get(anchor, .47) * H - total_h / 2
    for r, lh in zip(rows, line_h):
        r["y"] = y + lh / 2
        r["x0"] = W / 2 - r["total"] / 2
        y += lh
    off = list(p.get("style", {}).get("caption_offset", [0, 0]))
    if sc:
        o2 = sc.get("off") or [0, 0]
        off = [off[0] + o2[0], off[1] + o2[1]]
    for r in rows:
        r["x0"] += off[0]; r["y"] += off[1]
    return rows

_scen_cache = {}


def _fingerprint(p, *keys):
    h = hashlib.sha1()
    for k in keys:
        h.update(json.dumps(p.get(k), sort_keys=True, default=str).encode())
    return h.hexdigest()


def screen_timing(p):
    fp = _fingerprint(p, "screens", "words", "style", "segments", "preroll")
    hit = _scen_cache.get(fp)
    if hit is not None:
        return hit
    iseg, speech_end = tl_map(p)
    words = p["words"]
    out = []
    nxt_start = None
    for si, sc in enumerate(p["screens"]):
        shift = sc.get("shift", 0) or 0
        if "w" in sc:
            a, b = sc["w"]
            t0 = tl(p, words[a]["s"], iseg, speech_end) - 0.04 + shift
            t1 = tl(p, words[b]["e"], iseg, speech_end) + 0.34 + (sc.get("hold", 0) or 0) + shift
            appears = {}
            for k in range(a, b + 1):
                appears[k] = tl(p, words[k]["s"], iseg, speech_end) - 0.04 + shift
        else:
            t0 = float(sc.get("t0", 0.0)) + shift
            t1 = float(sc.get("t1", t0 + 2.0)) + (sc.get("hold", 0) or 0) + shift
            toks = (sc.get("text") or "").split()
            span = max(0.01, t1 - t0)
            appears = {k: t0 + span * 0.12 * k / max(1, len(toks) - 1) * 3 if len(toks) > 1 else t0
                       for k in range(len(toks))}
        # never overlap the next transcript-driven caption
        for nxt in p["screens"][si + 1:]:
            if "w" in nxt:
                t1 = min(t1, tl(p, words[nxt["w"][0]]["s"], iseg, speech_end) - 0.06)
                break
        t1 = max(t1, t0 + 0.42)
        rows = layout_block(p, screen_layout(p, sc), sc.get("anchor", "center"), sc)
        for r in rows:
            for wd, tw in r["items"]:
                wd["_appear"] = appears.get(wd["i"], t0)
        out.append((t0, t1, sc, rows))
    _scen_cache.clear()
    _scen_cache[fp] = out
    return out

# ------------------------------------------------------------------ cards
_card_bg_cache = {}


def card_bg(p, kind):
    key = (kind, p["w"], p["h"])
    if key not in _card_bg_cache:
        _card_bg_cache[key] = _card_bg_build(p, kind)
        if len(_card_bg_cache) > 8:
            _card_bg_cache.pop(next(iter(_card_bg_cache)))
    return _card_bg_cache[key]


def _card_bg_build(p, kind):
    W, H = p["w"], p["h"]
    red = PALETTE["red"]
    if kind == "red":
        top = np.array([188, 27, 20], dtype=np.float32)
        bot = np.array([110, 9, 7], dtype=np.float32)
        g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        arr = np.repeat((top * (1 - g) + bot * g), W, axis=1).astype(np.uint8)
        base = Image.fromarray(arr, "RGB").convert("RGBA")
        vg = vignette_for(W, H).point(lambda v: int(255 - (255 - v) * .55))
        dark = Image.new("RGBA", (W, H), (60, 4, 3, 255))
        dark.putalpha(vg.point(lambda v: 255 - v))
        base.alpha_composite(dark)
    elif kind == "end":
        base = Image.new("RGBA", (W, H), (7, 7, 8, 255))
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse([W * .1, H * .18, W * .9, H * .62], fill=70)
        glow = glow.filter(ImageFilter.GaussianBlur(W // 7)).point(lambda v: int(v * 1.6))
        rr = Image.new("RGBA", (W, H), (132, 12, 9, 255)); rr.putalpha(glow)
        base.alpha_composite(rr)
    else:
        base = Image.new("RGBA", (W, H), (10, 10, 11, 255))
        glow = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glow).ellipse([-W * .1, H * .55, W * 1.1, H * 1.05], fill=48)
        glow = glow.filter(ImageFilter.GaussianBlur(W // 6))
        rr = Image.new("RGBA", (W, H), (120, 18, 14, 255)); rr.putalpha(glow)
        base.alpha_composite(rr)
    n = noise_for(W, H, 1).point(lambda v: int(v * .5))
    grain = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    grain.putalpha(n.point(lambda v: int(abs(v - 128) * .55)))
    base.alpha_composite(grain)
    return base

def render_card(p, cd, t, t0, t1):
    W, H = p["w"], p["h"]
    k = p.get("_scale", 1.0)
    kind = cd.get("kind", "red")
    dur = max(0.1, t1 - t0)
    prog = clamp((t - t0) / dur, 0, 1)
    img = card_bg(p, kind).copy()
    if prog < .10:
        a = prog / .10
    elif prog > .92:
        a = (1 - prog) / .08
    else:
        a = 1.0
    a = ease_out_cubic(a)
    slide = int(-60 * k * (1 - ease_out_cubic(min(1, prog / .18))))
    d = ImageDraw.Draw(img)
    if cd.get("kick"):
        kt = tile(p, cd["kick"], "mono", max(8, int(30 * k)), (255, 255, 255, 235), tracking=7.5 * k, shadow=False)
        img.alpha_composite(kt["img"], (int(W / 2 - kt["img"].width / 2),
                                        int(H * .125) + slide + int(-30 * k * (1 - ease_out_cubic(min(1, prog / .25))))))
    lines = cd.get("lines") or []
    script = set(cd.get("script", []))
    sizes = int((250 if len(lines) <= 2 else 210) * k)
    ycur = H * .5 - (len(lines) * sizes * 1.02) / 2
    for li, ln in enumerate(lines):
        items, tws = [], []
        for word in ln:
            is_s = (word in script) or (" ".join(ln) in script) or (kind == "end" and li > 0)
            txt = word.lower() if is_s else word.upper()
            kf = "script" if is_s else "display"
            sz = int(sizes * (.62 if is_s else 1.0))
            it = tile(p, txt, kf, sz, PALETTE["cream"] if not is_s else PALETTE["white"],
                      tracking=0 if is_s else -sz * .05, stroke=0, wght=700 if is_s else None)
            items.append(it); tws.append(it["img"].width)
        gap = max(2, int(14 * k))
        total = sum(tws) + gap * (len(items) - 1)
        sc_ = min(1.0, (W * .88) / total)
        x = W / 2 - total * sc_ / 2
        lp = clamp((prog - .04 - li * .07) / .12, 0, 1)
        for it in items:
            im = it["img"]
            if sc_ < 1:
                im = im.resize((max(1, int(im.width * sc_)), max(1, int(im.height * sc_))), Image.LANCZOS)
            al = int(255 * a * (0.25 + 0.75 * ease_out_cubic(lp)))
            if al > 2:
                if al < 250:
                    au = im.split()[3].point(lambda v: int(v * al / 255))
                    im = im.copy(); im.putalpha(au)
                oy = int((1 - ease_out_cubic(lp)) * 34 * k)
                img.alpha_composite(im, (int(x - it["pad"] * sc_), int(ycur + oy)))
            x += it["img"].width * sc_ + gap * sc_
        ycur += sizes * 1.02
    if cd.get("footer"):
        ft = tile(p, cd["footer"], "mono", max(7, int(25 * k)), (255, 255, 255, 170), tracking=5.0 * k, shadow=False)
        img.alpha_composite(ft["img"], (int(W / 2 - ft["img"].width / 2), int(H * .845)))
    lw = int(150 * k * ease_out_cubic(min(1, prog / .3)))
    lwd = max(1, int(2 * k)); ins = int(40 * k)
    if lw > 4:
        d.line([W / 2 - lw, H * .80, W / 2 - ins, H * .80], fill=(255, 255, 255, 120), width=lwd)
        d.line([W / 2 + ins, H * .80, W / 2 + lw, H * .80], fill=(255, 255, 255, 120), width=lwd)
    m = int(56 * k); cr = int(9 * k)
    for (mx, my) in ((m, m), (W - m, m), (m, H - m), (W - m, H - m)):
        d.line([mx - cr, my, mx + cr, my], fill=(255, 255, 255, 110), width=lwd)
        d.line([mx, my - cr, mx, my + cr], fill=(255, 255, 255, 110), width=lwd)
    if kind == "end":
        for s_i, s_txt in enumerate(cd.get("script", [])):
            sp = clamp((prog - 0.30 - s_i * .08) / .18, 0, 1)
            if sp > 0:
                st = tile(p, s_txt, "script", int(W * .10), PALETTE["white"], tracking=0, wght=700)
                im = st["img"].rotate(-2.5, expand=True, resample=Image.BICUBIC)
                au = im.split()[3].point(lambda v: int(v * sp))
                im = im.copy(); im.putalpha(au)
                img.alpha_composite(im, (int(W / 2 - im.width / 2), int(H * .585)))
        cta = p.get("brand", {}).get("cta", "FOLLOW FOR MORE")
        if cta:
            ct = tile(p, cta, "cond", int(W * .05), PALETTE["red"], tracking=6, shadow=False)
            img.alpha_composite(ct["img"], (int(W / 2 - ct["img"].width / 2), int(H * .70)))
    if a < .995:
        img.putalpha(img.split()[3].point(lambda v: int(v * a)))
    return img

# ------------------------------------------------------------------ graphics
def gfx_chart_down(p, t, dur):
    W, H = p["w"], p["h"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x0, x1 = int(W * .10), int(W * .90)
    y0, y1 = int(H * .78), int(H * .93)
    prog = clamp(t / max(dur, .01), 0, 1)
    rnd = random.Random(7); pts = []
    n = 46
    for i in range(n + 1):
        u = i / n
        pts.append((x0 + (x1 - x0) * u,
                    y0 + (y1 - y0) * (u ** 1.15) + math.sin(u * 17 + 1.2) * 10 + rnd.uniform(-7, 7) * (1 - u)))
    cut = int(len(pts) * prog)
    if cut > 1:
        d.line(pts[:cut], fill=(255, 60, 50, 210), width=max(1, int(7 * p.get("_scale", 1.0))), joint="curve")
        d.ellipse([pts[cut - 1][0] - S(p, 9), pts[cut - 1][1] - S(p, 9), pts[cut - 1][0] + S(p, 9), pts[cut - 1][1] + S(p, 9)],
                  fill=(255, 240, 235, 240))
    for xx in range(x0, x1, max(4, int(26 * p.get("_scale", 1.0)))):
        d.line([xx, y0 - S(p, 26), xx + S(p, 12), y0 - S(p, 26)], fill=(255, 255, 255, 60),
               width=max(1, int(2 * p.get("_scale", 1.0))))
    return layer

def gfx_chart_swap(p, t, dur):
    W, H = p["w"], p["h"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x0, x1 = int(W * .12), int(W * .88)
    ya, yb = int(H * .60), int(H * .84)
    prog = clamp(t / max(dur, .01), 0, 1)
    n = 40
    pts = [(x0 + (x1 - x0) * i / n, ya + (yb - ya) * (i / n) ** 1.1) for i in range(n + 1)]
    cut = max(2, int(len(pts) * clamp(prog / .55, 0, 1)))
    d.line(pts[:cut], fill=(235, 50, 42, 225), width=9, joint="curve")
    if prog > .45:
        q = clamp((prog - .45) / .55, 0, 1)
        pts2 = [(x0 + (x1 - x0) * i / n, yb - (yb - ya) * .55 * (i / n) ** .85) for i in range(n + 1)]
        cut2 = max(2, int(len(pts2) * q))
        d.line(pts2[:cut2], fill=(238, 235, 228, 235), width=9, joint="curve")
        if cut2 > 3:
            l1 = tile(p, "WEAK", "mono", 30, (235, 50, 42, 235), tracking=6, shadow=False)
            l2 = tile(p, "STRONG", "mono", 30, (238, 235, 228, 235), tracking=6, shadow=False)
            layer.alpha_composite(l1["img"], (int(pts[cut - 1][0]) - 150, int(pts[cut - 1][1]) - 20))
            layer.alpha_composite(l2["img"], (int(pts2[cut2 - 1][0]) - 150, int(pts2[cut2 - 1][1]) - 40))
    return layer

def gfx_arrow_down(p, t, dur):
    W, H = p["w"], p["h"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    prog = clamp(t / max(dur, .01), 0, 1)
    cx, y0, y1 = int(W * .82), int(H * .60), int(H * .92)
    y = y0 + (y1 - y0) * ease_out_cubic(min(1, prog * 1.3))
    d.line([cx, y0 - 120, cx, y], fill=(255, 255, 255, 190), width=8)
    d.polygon([(cx - 34, y - 6), (cx + 34, y - 6), (cx, y + 42)], fill=(255, 60, 50, 230))
    return layer

def gfx_ticker(p, t, dur):
    W, H = p["w"], p["h"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    prog = clamp(t / max(dur, .01), 0, 1)
    alpha = int(255 * min(1, (1 - prog) * 6) * min(1, prog * 6))
    y = int(H * .115)
    d.rectangle([0, y, W, y + 74], fill=(190, 20, 16, int(alpha * .92)))
    txt = "MARKET DOESN'T CARE    *    MARKET DOESN'T CARE    *    "
    tt = tile(p, txt, "mono", 34, (255, 248, 242, 245), tracking=3, shadow=False)
    off = int((t * 260) % tt["img"].width)
    x = -off
    while x < W:
        if alpha > 4:
            im = tt["img"].copy()
            im.putalpha(im.split()[3].point(lambda v: int(v * alpha / 255)))
            layer.alpha_composite(im, (x, y + 12))
        x += tt["img"].width
    return layer

def gfx_chart_entry(p, t, dur):
    W, H = p["w"], p["h"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x0, x1 = int(W * .10), int(W * .90)
    ye = int(H * .60)
    prog = clamp(t / max(dur, .01), 0, 1)
    for xx in range(x0, x1, 24):
        d.line([xx, ye, xx + 13, ye], fill=(240, 236, 228, 190), width=3)
    lab = tile(p, "YOU BOUGHT HERE", "mono", 26, (240, 236, 228, 225), tracking=4, shadow=False)
    layer.alpha_composite(lab["img"], (int(W / 2 - lab["img"].width / 2), ye - 52))
    n = 40; pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((x0 + (x1 - x0) * u, ye + 70 + 190 * u ** 1.3 + math.sin(u * 12) * 12))
    cut = max(2, int(len(pts) * clamp(prog * 1.15, 0, 1)))
    d.line(pts[:cut], fill=(255, 58, 46, 235), width=7, joint="curve")
    if cut > 3:
        d.ellipse([pts[cut - 1][0] - 10, pts[cut - 1][1] - 10,
                   pts[cut - 1][0] + 10, pts[cut - 1][1] + 10], fill=(255, 245, 240, 240))
    return layer

def gfx_divider(p, t, dur):
    W, H = p["w"], p["h"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    prog = clamp(t / max(dur, .01), 0, 1)
    a = int(230 * min(1, prog * 5) * min(1, (1 - prog) * 5))
    d.rectangle([W // 2 - 3, 0, W // 2 + 3, H], fill=(238, 234, 226, a))
    d.rectangle([W // 2 - 3, 0, W // 2 + 3, 260], fill=(200, 24, 20, a))
    d.rectangle([W // 2 - 3, H - 260, W // 2 + 3, H], fill=(200, 24, 20, a))
    return layer

GFX = {"chart_down": gfx_chart_down, "chart_swap": gfx_chart_swap, "arrow_down": gfx_arrow_down,
       "ticker": gfx_ticker, "chart_entry": gfx_chart_entry, "divider": gfx_divider}

# ------------------------------------------------------------------ overlay frame
def overlay_frame(p, t, with_brand=True):
    W, H = p["w"], p["h"]
    iseg, speech_end = tl_map(p)
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    for g in p.get("graphics", []):
        g0, g1 = tl(p, g["t0"], iseg, speech_end), tl(p, g["t1"], iseg, speech_end)
        if g0 <= t < g1 and g.get("type") in GFX:
            frame.alpha_composite(GFX[g["type"]](p, t - g0, g1 - g0))

    scen = screen_timing(p)
    words = p["words"]
    cards = [(tl(p, c["t0"], iseg, speech_end), tl(p, c["t1"], iseg, speech_end), c)
             for c in p.get("cards", [])]
    card_on = any(c0 <= t < c1 for c0, c1, _ in cards)

    if not card_on:
        for (t0, t1, sc, rows) in scen:
            if not (t0 <= t < t1):
                continue
            frame.alpha_composite(scrim(p, sc.get("anchor", "center")))
            gapw = p.get("style", {}).get("word_gap", 34)
            for r in rows:
                x = r["x0"]
                for wd, tw in r["items"]:
                    appear = wd.get("_appear", t0)
                    age = t - appear
                    adv = (tw + gapw) * r["scale"]
                    if age < -0.001:
                        x += adv
                        continue
                    it = tile(p, wd["text"] + wd["suffix"], wd["kind"], wd["size"], wd["color"],
                              wd["tracking"],
                              stroke=2 if (wd["kind"] == "display" and not p.get("_cheap")) else 0,
                              wght=700 if wd["kind"] == "script" else None)
                    img = it["img"]
                    anim = sc.get("anim", "pop")
                    if anim == "none":
                        s = 1.0
                    elif anim == "fade":
                        s = 1.0
                    elif anim == "slide":
                        s = 1.0
                    else:
                        s = 0.86 + 0.14 * ease_out_back(age / 0.17)
                    s *= r["scale"]
                    al = clamp(age / (0.22 if anim == "fade" else 0.07), 0, 1) * clamp((t1 - t) / 0.12, 0, 1)
                    if al <= 0.01:
                        x += adv
                        continue
                    if abs(s - 1) > .004:
                        img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))),
                                         Image.BICUBIC)
                    if al < .995:
                        img = img.copy()
                        img.putalpha(img.split()[3].point(lambda v: int(v * al)))
                    drift = -8 * clamp(age / 0.9, 0, 1) + (34 * (1 - ease_out_cubic(clamp(age / 0.28, 0, 1)))
                                                           if sc.get("anim") == "slide" else 0)
                    frame.alpha_composite(img, (int(x + (tw - img.width) / 2),
                                                int(r["y"] - img.height / 2 + drift)))
                    x += adv

    for (c0, c1, cd) in cards:
        if c0 <= t < c1:
            frame.alpha_composite(render_card(p, cd, t, c0, c1))

    for fl in p.get("flashes", []):
        ft = tl(p, fl["t"], iseg, speech_end)
        if ft <= t < ft + fl.get("dur", .08):
            a = int(fl.get("a", 190) * ((1 - (t - ft) / fl["dur"]) ** .7))
            frame.alpha_composite(Image.new("RGBA", (W, H), tuple(fl.get("color", [255, 255, 255])) + (a,)))

    if with_brand:
        b = p.get("brand", {})
        if b.get("handle"):
            tx = tile(p, b["handle"], "mono", int(W * .026), (255, 255, 255, int(255 * b.get("opacity", .75))),
                      tracking=4, shadow=True)
            pos = b.get("position", "tr")
            x = W - tx["img"].width - 40 if "r" in pos else 40
            y = 46 if "t" in pos else H - tx["img"].height - 46
            frame.alpha_composite(tx["img"], (int(x), int(y)))
    return frame

# ------------------------------------------------------------------ video
LOOKS = {
    "normal": "",
    "punch": ",eq=contrast=1.10:saturation=1.10",
    "mono": ",hue=s=0,eq=contrast=1.16:brightness=-0.012",
    "red": ",hue=s=0,curves=r='0/0.06 0.5/0.72 1/1':g='0/0 0.5/0.29 1/0.62':b='0/0 0.5/0.24 1/0.55',eq=contrast=1.16:brightness=-0.02",
    "glitch": ",rgbashift=rh=7:bh=-7:rv=2:bv=-2,eq=contrast=1.16:saturation=1.05",
    "cool": ",colorbalance=rs=-.06:bs=.10:rh=-.03:bh=.06,eq=contrast=1.10:saturation=1.05",
    "warm": ",colorbalance=rs=.06:rh=.05:bh=-.05,eq=contrast=1.08:saturation=1.12",
}

def grade_chain(p):
    g = p.get("grade", {})
    if g.get("enabled") is False:
        return "null"
    c = g.get("contrast", 1.20); b = g.get("brightness", -0.038)
    s = g.get("saturation", 1.00); gm = g.get("gamma", 1.00)
    temp = g.get("temp", 1.0)
    grain = g.get("grain", 4); vig = g.get("vignette", 4.7)
    sharp = g.get("sharpen", 0.55); crush = g.get("crush", 1.0)
    rs = -0.035 * temp; bs = 0.055 * temp; rh = 0.080 * temp; bh = -0.070 * temp
    lo = 0.10 * crush
    return (f"eq=contrast={c:.3f}:brightness={b:.3f}:saturation={s:.3f}:gamma={gm:.3f},"
            f"colorbalance=rs={rs:.3f}:gs=0.010:bs={bs:.3f}:rm=0.045:gm=-0.015:bm=-0.045:"
            f"rh={rh:.3f}:gh=0.010:bh={bh:.3f},"
            f"curves=all='0/0 0.20/{lo:.3f} 0.50/0.46 0.80/0.82 1/0.96',"
            f"curves=r='0/0.02 0.5/0.53 1/0.99',"
            f"unsharp=5:5:{sharp:.2f}:5:5:0.0,"
            f"vignette=PI/{vig:.2f},"
            f"noise=alls={int(grain)}:allf=t")

def seg_filter(p, s, W, H, fps, numeric=False):
    """crop/zoom/look chain for one segment; numeric=True for single-frame use"""
    z = s.get("z", 1.0)
    W2 = int(round(W * z / 2) * 2); H2 = int(round(H * z / 2) * 2)
    d = max(0.01, s["o"] - s["i"])
    x0 = min(max(s.get("cx", .5) * W2 - W / 2, 0), W2 - W)
    y0 = min(max(s.get("cy", .46) * H2 - H / 2, 0), H2 - H)
    if numeric:
        tt = s.get("_tt", 0.0)
        xe = min(max(x0 + s.get("dx", 0) * tt / d, 0), W2 - W)
        ye = min(max(y0 + s.get("dy", 0) * tt / d, 0), H2 - H)
    else:
        xe = f"floor(clip({x0:.2f}+{s.get('dx',0):.2f}*t/{d:.4f},0,{W2-W}))"
        ye = f"floor(clip({y0:.2f}+{s.get('dy',0):.2f}*t/{d:.4f},0,{H2-H}))"
    flip = ",hflip" if s.get("flip") else ""
    return (f"scale={W2}:{H2}:flags=lanczos{flip},crop={W}:{H}:x='{xe}':y='{ye}',setsar=1"
            + LOOKS.get(s.get("look", "normal"), "")), W2, H2

_proxy_lock = __import__("threading").Lock()
PROXY_H = 960


def proxy_path(path, force=False):
    """960p h264 proxy (no audio) so scrubbing/playback does not decode 4K sources."""
    if not path or not os.path.isfile(path):
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    key = hashlib.sha1(f"{path}|{st.st_mtime_ns}|{st.st_size}|{PROXY_H}".encode()).hexdigest()[:16]
    out = os.path.join(HERE, ".cache", "proxy", key + ".mp4")
    if os.path.isfile(out) and not force:
        return out
    with _proxy_lock:
        if os.path.isfile(out):
            return out
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = out + ".tmp.mp4"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-an",
                            "-vf", f"scale=-2:{PROXY_H}", "-c:v", "libx264", "-preset", "ultrafast",
                            "-crf", "26", "-g", "8", "-keyint_min", "8", "-sc_threshold", "0", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", tmp], capture_output=True)
        if r.returncode != 0 or not os.path.isfile(tmp):
            return path          # fall back to the original file
        os.replace(tmp, out)
        return out


def write_wav(path, bus, sr=48000):
    """write a float32 numpy bus to WAV through ffmpeg (no soundfile dependency)."""
    x = np.ascontiguousarray(bus, dtype=np.float32)
    ch = 2 if (x.ndim == 2 and x.shape[1] == 2) else 1
    raw = x.tobytes()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", str(ch),
                    "-i", "pipe:0", "-c:a", "pcm_s16le", path], input=raw, check=True)
    return path


def probe(path):
    """(width, height, fps, duration) for a media file (0s when unknown)."""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height,r_frame_rate:format=duration",
                              "-of", "json", path], capture_output=True, text=True).stdout
        d = json.loads(out or "{}")
        st = (d.get("streams") or [{}])[0]
        num, _, den = (st.get("r_frame_rate") or "30/1").partition("/")
        fps = float(num) / float(den or 1) if num else 30.0
        return int(st.get("width") or 0), int(st.get("height") or 0), round(fps, 3), \
            float(d.get("format", {}).get("duration") or 0.0)
    except Exception:
        return 0, 0, 30.0, 0.0


def has_audio(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0",
                              "-show_entries", "stream=index", "-of", "csv=p=0", path],
                             capture_output=True, text=True).stdout.strip()
        return bool(out)
    except Exception:
        return False


def ffprobe_dur(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", path], capture_output=True, text=True).stdout
        return float(out.strip())
    except Exception:
        return 0.0

# ------------------------------------------------------------------ base frame (preview)
def base_frame(p, t, size):
    W, H = p["w"], p["h"]
    seg, src = segment_at(p, t)
    if seg is None:
        return Image.new("RGB", size, (0, 0, 0))
    s = dict(seg); s["_tt"] = src - seg["i"]
    chain, W2, H2 = seg_filter(p, s, W, H, p["fps"], numeric=True)
    vf = f"{chain},{grade_chain(p)},scale={size[0]}:{size[1]}:flags=bicubic"
    src_v = src_path(p, seg.get("src", 0))
    if not src_v:
        return Image.new("RGB", size, (0, 0, 0))
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0,src):.3f}", "-i", src_v, "-frames:v", "1",
           "-vf", vf, "-f", "image2pipe", "-vcodec", "png", "-"]
    out = subprocess.run(cmd, capture_output=True).stdout
    import io
    if not out:
        return Image.new("RGB", size, (0, 0, 0))
    return Image.open(io.BytesIO(out)).convert("RGB")

def fast_frame(p, t, width=540, with_overlay=True, quality=82):
    """JPEG-ready frame for the dashboard: proxy decode + grade at output size."""
    W, H = p["w"], p["h"]
    width = int(width or 540)
    height = int(round(width * H / W / 2) * 2)
    seg, src_t = segment_at(p, t)
    if seg is None:
        im = Image.new("RGB", (width, height), (0, 0, 0))
    else:
        src = proxy_path(src_path(p, seg.get("src", 0)))
        if not src:
            im = Image.new("RGB", (width, height), (0, 0, 0))
        else:
            s = dict(seg); s["_tt"] = src_t - seg["i"]
            chain, _, _ = seg_filter(p, s, width, height, p["fps"], numeric=True)
            cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0, src_t):.3f}", "-i", src,
                   "-frames:v", "1", "-vf", f"{chain},{grade_chain(p)}",
                   "-f", "image2pipe", "-vcodec", "png", "-"]
            out = subprocess.run(cmd, capture_output=True).stdout
            if out:
                im = Image.open(io.BytesIO(out)).convert("RGB")
                if im.size != (width, height):
                    im = im.resize((width, height), Image.BILINEAR)
            else:
                im = Image.new("RGB", (width, height), (0, 0, 0))
    if with_overlay and has_overlay(p):
        ov = overlay_frame(p, t)
        if ov.getbbox():
            im = im.convert("RGBA")
            im.alpha_composite(ov.resize((width, height), Image.BILINEAR))
            im = im.convert("RGB")
    return im


def has_overlay(p):
    return bool(p.get("screens") or p.get("cards") or p.get("graphics") or p.get("flashes")
                or (p.get("brand", {}) or {}).get("handle"))


def preview_frame(p, t, width=None, with_overlay=True):
    W, H = p["w"], p["h"]
    width = width or 540
    height = int(round(width * H / W))
    im = base_frame(p, t, (width, height))
    if with_overlay:
        ov = overlay_frame(p, t).resize((width, height), Image.LANCZOS)
        im = im.convert("RGBA"); im.alpha_composite(ov); im = im.convert("RGB")
    return im

# ------------------------------------------------------------------ audio
def build_audio_clip(p, out_path, progress=None):
    """Clip mode: keep the audio of the source clips as it is (imported / already-mixed reels)."""
    SR = 48000
    a = p.get("audio", {})
    dur = total_duration(p)
    n = int(round(dur * SR)) + 2
    bus = np.zeros((n, 2), dtype=np.float32)
    iseg, _ = tl_map(p)
    for (i, o, t0), s in zip(iseg, p["segments"]):
        path = src_path(p, s.get("src", 0))
        d = o - i
        if not path or d <= 0:
            continue
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{i:.3f}", "-t", f"{d:.3f}",
                              "-i", path, "-vn", "-ac", "2", "-ar", str(SR),
                              "-f", "f32le", "-"],
                             capture_output=True).stdout
        if not raw:
            continue
        x = np.frombuffer(raw, dtype=np.float32)
        if x.size % 2:
            x = x[:-1]
        x = x.reshape(-1, 2)
        k = int(round(t0 * SR)); m = min(len(x), n - k)
        if m > 0:
            bus[k:k + m] += x[:m]
        if progress:
            progress(0.3)
    # optional extra music bed on top of the baked audio
    if a.get("music") and float(a.get("music_gain_db", -60)) > -59:
        mp = resolve_file(a["music"])
        if mp:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a.get('music_start', 0):.3f}",
                                  "-i", mp, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True).stdout
            if raw:
                mx = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
                pk = float(np.abs(mx).max()) or 1.0
                mx = mx / pk * 0.9 * (10 ** (float(a.get("music_gain_db", -13.5)) / 20))
                m = min(len(mx), n)
                bus[:m] += mx[:m]
    g = 10 ** (float(a.get("master_gain_db", 0.0)) / 20)
    bus *= g
    pk = float(np.abs(bus).max()) or 1.0
    if pk > 1.0:
        bus = np.tanh(bus / pk * 1.1) * 0.97
    write_wav(out_path, bus, SR)
    if progress:
        progress(1.0)
    return out_path


def build_audio(p, out_path, progress=None):
    if p.get("audio", {}).get("mode") == "clip":
        return build_audio_clip(p, out_path, progress)
    SR = 48000
    dur = total_duration(p)
    n = int(round(dur * SR))
    iseg, speech_end = tl_map(p)

    def read(path, sr=SR, mono=True):
        o = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1" if mono else "2",
                            "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
        x = np.frombuffer(o, dtype=np.float32)
        return x if mono else x.reshape(-1, 2)

    # cut voiceover
    filt = [f"[0:a]atrim=start={s['i']:.3f}:end={s['o']:.3f},asetpts=PTS-STARTPTS[a{k}]"
            for k, s in enumerate(p["segments"])]
    filt.append("".join(f"[a{k}]" for k in range(len(p["segments"]))) +
                f"concat=n={len(p['segments'])}:v=0:a=1[o]")
    tmp_vo = os.path.join(os.path.dirname(out_path), "_vo_cut.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", media_path(p, "video"),
                    "-filter_complex", ";".join(filt), "-map", "[o]", "-ac", "1", "-ar", str(SR),
                    tmp_vo], check=True)
    vo_proc = os.path.join(os.path.dirname(out_path), "_vo_proc.wav")
    a = p.get("audio", {})
    af = (f"highpass=f=95,equalizer=f=230:t=q:w=1.1:g=-2.0,equalizer=f=1100:t=q:w=1.4:g=-1.0,"
          f"equalizer=f=3300:t=q:w=1.6:g={a.get('presence', 2.8):.1f},"
          f"acompressor=threshold=-19dB:ratio={a.get('comp', 3.2):.1f}:attack=6:release=170,"
          f"deesser=i=0.45,alimiter=limit=0.94")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp_vo, "-af", af, "-ar", str(SR),
                    "-ac", "1", vo_proc], check=True)
    if progress: progress(0.25)

    v = read(vo_proc)
    vo_track = np.zeros(n, dtype=np.float32)
    off = int(p.get("preroll", 1.05) * SR)
    L = min(len(v), n - off)
    vo_track[off:off + L] = v[:L]
    sp = vo_track[vo_track != 0]
    if len(sp):
        rms = float(np.sqrt((sp ** 2).mean()))
        vo_track *= np.clip(10 ** ((20 * np.log10(0.115 / (rms + 1e-9))) / 20) *
                            (a.get("vo_gain_db", 0) and 10 ** (a.get("vo_gain_db", 0) / 20) or 1.0), 0.3, 6.0)

    # music
    mus = np.zeros(n, dtype=np.float32)
    mpath = media_path(p, "music")
    if mpath:
        x = read(mpath)
        start = a.get("music_start", 12.0)
        take = x[int(start * SR):int(start * SR) + n]
        mus[:len(take)] = take
        drop_t = tl(p, a.get("drop_at", 43.30), iseg, speech_end)
        drop_src = a.get("drop_src", 86.0)
        if a.get("use_drop", True):
            t2 = x[int(drop_src * SR):int(drop_src * SR) + (n - int(drop_t * SR))]
            di = int(drop_t * SR)
            if len(t2):
                fade = int(0.02 * SR)
                mus[di:di + len(t2)] = t2[:n - di]
                mus[max(0, di - fade):di] *= np.linspace(1, 0, fade, dtype=np.float32) ** .5
        peak = np.abs(mus).max()
        if peak > 0:
            mus = mus / peak * 0.9

    # ducking
    hop = int(0.025 * SR); win = int(0.08 * SR)
    env = np.zeros(n)
    pad = np.pad(vo_track, (0, max(0, n - len(vo_track))))
    for i in range(0, n, hop):
        seg = pad[i:i + win]
        env[i:i + hop] = np.sqrt((seg ** 2).mean()) if len(seg) else 0.0
    k = int(0.12 * SR); ker = np.hanning(max(2, k)); ker /= ker.sum()
    env = np.convolve(env, ker, "same")
    db = 20 * np.log10(env + 1e-7)
    active = np.clip((db + 45) / 22, 0, 1)
    target = -abs(a.get("duck_db", 13.0)) * active
    gain = np.empty_like(target); cur = target[0]
    rel = np.exp(-1 / (0.32 * SR))
    for i in range(len(target)):
        cur = target[i] if target[i] < cur else cur * rel + target[i] * (1 - rel)
        gain[i] = cur
    t_arr = np.arange(n) / SR
    fade = np.clip(t_arr / 0.6, 0, 1) * np.clip((dur - t_arr) / 1.6, 0, 1)
    mg = 10 ** (a.get("music_gain_db", -13.5) / 20)
    mus = mus * mg * (10 ** (gain / 20)) * fade
    if progress: progress(0.55)

    bus = np.zeros((n, 2), dtype=np.float32)
    bus[:, 0] += mus; bus[:, 1] += mus
    sfx_gain = 10 ** (a.get("sfx_gain_db", 0) / 20)

    def add_sfx(path, t, gdb, pan):
        if not path:
            return
        x = read(path)
        i = int(t * SR)
        if i < 0:
            x = x[-i:]; i = 0
        m = min(len(x), n - i)
        if m <= 0:
            return
        g = 10 ** (gdb / 20) * sfx_gain
        gl = math.cos((max(-1, min(1, pan)) + 1) * math.pi / 4)
        gr = math.sin((max(-1, min(1, pan)) + 1) * math.pi / 4)
        bus[i:i + m, 0] += x[:m] * g * gl
        bus[i:i + m, 1] += x[:m] * g * gr

    for s in p.get("sfx", []):
        add_sfx(sfx_path(s["f"]), tl(p, s["t"], iseg, speech_end), s.get("g", -14), s.get("pan", 0.0))
    if a.get("pops", True) and p.get("pop_files"):
        rnd = np.random.RandomState(3); k = 0
        for sc in p.get("screens", []):
            if "w" not in sc:
                continue
            a0 = sc["w"][0]
            for i in list(sc.get("emph", []))[:2] + [a0]:
                if 0 <= i < len(p["words"]):
                    f = p["pop_files"][k % len(p["pop_files"])]; k += 1
                    add_sfx(sfx_path(f), tl(p, p["words"][i]["s"], iseg, speech_end),
                            -25 + rnd.uniform(-2, 2), rnd.uniform(-.35, .35))
    for cd in p.get("cards", []):
        if cd.get("kind") != "end" and cd.get("id") not in ("open",):
            add_sfx(sfx_path("UI/b18_ping.wav"), tl(p, cd["t0"], iseg, speech_end) + .02, -22, .2)

    bus[:, 0] += vo_track; bus[:, 1] += vo_track
    peak = float(np.abs(bus).max()) or 1.0
    bus = bus / peak * 1.25
    bus = np.tanh(bus * 1.1) * 0.86
    write_wav(out_path, bus, SR)
    if progress: progress(1.0)
    for _t in (tmp_vo, vo_proc):
        try:
            os.remove(_t)
        except OSError:
            pass
    return out_path

# ------------------------------------------------------------------ overlay sequence

def render_overlay_range(p, out_dir, lo, hi, progress=None):
    os.makedirs(out_dir, exist_ok=True)
    fps = p["fps"]; n = int(round(total_duration(p) * fps))
    f0 = max(0, int(round(lo * fps))); f1 = min(n, int(round(hi * fps)))
    for f in range(f0, f1):
        overlay_frame(p, f / fps).save(os.path.join(out_dir, "%05d.png" % f), compress_level=1)
        if progress and f % 50 == 0:
            progress((f - f0) / max(1, f1 - f0))
    return n

def overlay_graphics(p, t, width=None):
    """Only the motion graphics / flashes of a frame, transparent elsewhere.

    The dashboard draws captions as DOM text; graphics stay raster, so it overlays this
    PNG while paused to show charts, arrows and the ticker exactly as they render.
    """
    W, H = p["w"], p["h"]
    iseg, speech_end = tl_map(p)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for g in p.get("graphics", []):
        g0, g1 = tl(p, g["t0"], iseg, speech_end), tl(p, g["t1"], iseg, speech_end)
        if g0 <= t < g1 and g.get("type") in GFX:
            layer.alpha_composite(GFX[g["type"]](p, t - g0, g1 - g0))
    for fl in p.get("flashes", []):
        ft = tl(p, fl["t"], iseg, speech_end)
        if ft <= t < ft + fl.get("dur", .08):
            a = int(fl.get("a", 190) * ((1 - (t - ft) / fl["dur"]) ** .7))
            layer.alpha_composite(Image.new("RGBA", (W, H), tuple(fl.get("color", [255, 255, 255])) + (a,)))
    if width and width < W:
        layer = layer.resize((int(width), int(round(width * H / W))), Image.BILINEAR)
    return layer


def card_boxes(p, cd):
    """Line boxes of a card, normalised — mirrors the maths in render_card()."""
    W, H = p["w"], p["h"]
    lines = cd.get("lines") or []
    script = set(cd.get("script", []))
    kind = cd.get("kind", "red")
    sizes = 250 if len(lines) <= 2 else 210
    ycur = H * .5 - (len(lines) * sizes * 1.02) / 2
    out = []
    for li, ln in enumerate(lines):
        tws = []
        for word in ln:
            is_s = (word in script) or (" ".join(ln) in script) or (kind == "end" and li > 0)
            txt = word.lower() if is_s else word.upper()
            sz = int(sizes * (.62 if is_s else 1.0))
            f = font(p, "script" if is_s else "display", sz, 700 if is_s else None)
            tws.append(f.getlength(txt))
        gap = 14
        total = sum(tws) + gap * (len(tws) - 1)
        scale = min(1.0, (W * .88) / total)
        out.append(dict(line=li, x=(W / 2 - total * scale / 2) / W, y=ycur / H,
                        w=total * scale / W, h=sizes * 1.02 / H, scale=scale))
        ycur += sizes * 1.02
    return out


def layout_at(p, t):
    """What is on screen at time t: caption word boxes, card, brand, graphics."""
    W, H = p["w"], p["h"]
    iseg, speech_end = tl_map(p)
    res = {"t": t, "w": W, "h": H, "duration": total_duration(p),
           "screen": None, "card": None, "brand": None, "graphics": []}
    for g in p.get("graphics", []):
        g0, g1 = tl(p, g["t0"], iseg, speech_end), tl(p, g["t1"], iseg, speech_end)
        res["graphics"].append(dict(type=g.get("type"), t0=g0, t1=g1, on=(g0 <= t < g1)))
    cards = [(tl(p, c["t0"], iseg, speech_end), tl(p, c["t1"], iseg, speech_end), c)
             for c in p.get("cards", [])]
    card_on = None
    for (c0, c1, cd) in cards:
        if c0 <= t < c1:
            card_on = (c0, c1, cd)
    if card_on:
        c0, c1, cd = card_on
        res["card"] = dict(idx=p.get("cards", []).index(cd), t0=c0, t1=c1, cfg=cd,
                           boxes=card_boxes(p, cd))
    else:
        for si, (t0, t1, sc, rows) in enumerate(screen_timing(p)):
            if not (t0 <= t < t1):
                continue
            gapw = p.get("style", {}).get("word_gap", 34)
            words = []
            for ri, r in enumerate(rows):
                x = r["x0"]
                for wd, tw in r["items"]:
                    adv = (tw + gapw) * r["scale"]
                    words.append(dict(i=wd["i"], text=wd["text"], suffix=wd.get("suffix", ""),
                                      kind=wd["kind"], size=wd["size"], color=list(wd["color"]),
                                      tracking=wd["tracking"], appear=wd.get("_appear", t0),
                                      x=x / W, y=r["y"] / H, w=tw * r["scale"] / W,
                                      adv=adv / W, h=wd["size"] * r["scale"] / H, line=ri))
                    x += adv
            res["screen"] = dict(idx=si, t0=t0, t1=t1, rows=len(rows), words=words,
                                 cfg={k: v for k, v in sc.items() if k in
                                      ("anchor", "scale", "small", "anim", "off", "emph", "script",
                                       "big", "lines", "w", "text", "t0", "t1", "hold", "shift")})
            break
    b = p.get("brand", {})
    if b.get("handle"):
        res["brand"] = dict(text=b["handle"], position=b.get("position", "tr"),
                            opacity=b.get("opacity", .75))
    return res


# ------------------------------------------------------------------ parallel overlay render
_OV = {}


def _ov_init(path):
    with open(path) as f:
        _OV["p"] = json.load(f)


def _ov_chunk(args):
    f0, f1, out_dir = args
    p = _OV["p"]; fps = p["fps"]
    for f in range(f0, f1):
        overlay_frame(p, f / fps).save(os.path.join(out_dir, "%05d.png" % f), compress_level=1)
    return f1 - f0


def render_overlay_par(p, out, progress=None, workers=2):
    from concurrent.futures import ProcessPoolExecutor
    os.makedirs(out, exist_ok=True)
    fps = p["fps"]
    n = int(round(total_duration(p) * fps))
    if n <= 0:
        return 0
    step = max(24, n // (workers * 4))
    chunks = [(f0, min(n, f0 + step), out) for f0 in range(0, n, step)]
    tmp = os.path.join(out, "_project.json")
    with open(tmp, "w") as f:
        json.dump(p, f, default=str)
    done = 0
    with ProcessPoolExecutor(max_workers=workers, initializer=_ov_init, initargs=(tmp,)) as ex:
        for _ in ex.map(_ov_chunk, chunks):
            done += 1
            if progress:
                progress(done / len(chunks))
    return n


def build_playback(p, out_path, width=480, progress=None, workers=2):
    """Render a small, fast, *with audio* copy of the timeline for smooth playback.

    Renders the overlay at playback resolution (no 1080 intermediate), mixes the full audio
    bed, and encodes with ultrafast/CRF24 — the result plays at full frame rate in the browser.
    """
    import tempfile, shutil
    factor = float(width) / p["w"]
    ps = scaled(p, factor)
    ovdir = tempfile.mkdtemp(prefix="playov_")
    try:
        render_overlay_par(ps, ovdir, progress=(lambda f: progress and progress(0.06 + .52 * f)),
                           workers=workers)
        wav = os.path.join(ovdir, "mix.wav")
        if (p.get("audio") or {}).get("mode") == "clip":
            build_audio_clip(p, wav)
        else:
            build_audio(p, wav)
        if progress:
            progress(.62)
        build_video(ps, out_path, ovdir, wav, with_overlay=True,
                    size=(ps["w"], ps["h"]), crf=24, preset="ultrafast", fast=True,
                    progress=(lambda f: progress and progress(.63 + .37 * f)))
    finally:
        shutil.rmtree(ovdir, ignore_errors=True)
    return out_path


# ------------------------------------------------------------------ final video
def build_video(p, out_path, overlay_dir, audio_path=None, with_overlay=True,
                size=None, crf=None, preset=None, progress=None, end_t=None, fast=False):
    """Compose the reel from one or more source clips. fast=True works at output size."""
    W, H = p["w"], p["h"]
    ow, oh = size or (W, H)
    wW, wH = (ow, oh) if fast else (W, H)
    fps = p["fps"]
    segs = p["segments"]
    srcs = [src_path(p, k) for k in range(len(sources(p)))] or []
    fc = []
    inputs = []
    for sp in srcs:
        inputs += ["-i", sp]
    n = len(segs)
    # split each source only as many times as it is used
    use = {}
    for si, sg in enumerate(segs):
        use.setdefault(int(sg.get("src", 0)), []).append(si)
    labels = {}
    for k, idxs in use.items():
        if len(idxs) > 1:
            fc.append(f"[{k}:v]split={len(idxs)}" + "".join(f"[s{si}]" for si in idxs))
            for si in idxs:
                labels[si] = f"[s{si}]"
        else:
            labels[idxs[0]] = f"[{k}:v]"
    pre = p.get("preroll", 1.05)
    names = []
    if pre > 0.001:
        fc.append(f"color=c=black:s={wW}x{wH}:r={fps}:d={pre},setsar=1,format=yuv420p[pre]")
        names.append("[pre]")
    for i, s in enumerate(segs):
        lbl = labels.get(i, "[0:v]")
        if s.get("split"):
            sw, sh = wW // 2, wH
            W2 = int(round(wW * 2.35 / 2) * 2); H2 = int(round(wH * 2.35 / 2) * 2)
            W3 = int(round(wW * 1.02 / 2) * 2); H3 = int(round(wH * 1.02 / 2) * 2)
            fc.append(f"{lbl}trim=start={s['i']:.3f}:end={s['o']:.3f},setpts=PTS-STARTPTS,fps={fps},"
                      f"split=2[pa{i}][pb{i}]")
            ax = min(max(s.get("cx", .55) * W2 - sw / 2, 0), W2 - sw)
            ay = min(max(.34 * H2 - sh / 2, 0), H2 - sh)
            bx = min(max(s.get("cx", .55) * W3 - sw / 2, 0), W3 - sw)
            by = min(max(.46 * H3 - sh / 2, 0), H3 - sh)
            fc.append(f"[pa{i}]scale={W2}:{H2}:flags=lanczos,crop={sw}:{sh}:x='{ax}':y='{ay}',"
                      f"setsar=1[pa{i}o]")
            fc.append(f"[pb{i}]scale={W3}:{H3}:flags=lanczos,crop={sw}:{sh}:x='{bx}':y='{by}',"
                      f"setsar=1[pb{i}o]")
            fc.append(f"[pa{i}o][pb{i}o]hstack=inputs=2,format=yuv420p[v{i}]")
        else:
            chain, _, _ = seg_filter(p, s, wW, wH, fps)
            fc.append(f"{lbl}trim=start={s['i']:.3f}:end={s['o']:.3f},setpts=PTS-STARTPTS,"
                      f"fps={fps},{chain},format=yuv420p[v{i}]")
        names.append(f"[v{i}]")
    ec = p.get("endcard", 2.3)
    if ec > 0.001:
        fc.append(f"color=c=black:s={wW}x{wH}:r={fps}:d={ec},setsar=1,format=yuv420p[post]")
        names.append("[post]")
    fc.append("".join(names) + f"concat=n={len(names)}:v=1:a=0[cat]")
    gc = grade_chain(p)
    fc.append(f"[cat]{gc}[g]")
    idx = len(srcs)
    last = "[g]"
    if with_overlay:
        inputs += ["-framerate", str(fps), "-start_number", "0", "-i",
                   os.path.join(overlay_dir, "%05d.png")]
        if (wW, wH) != (W, H):
            fc.append(f"[{idx}:v]scale={wW}:{wH}:flags=bicubic[ov]")
            fc.append(f"[g][ov]overlay=0:0:format=auto:eof_action=pass[k]")
        else:
            fc.append(f"[g][{idx}:v]overlay=0:0:format=auto:eof_action=pass[k]")
        idx += 1
        last = "[k]"
    if (ow, oh) != (wW, wH):
        fc.append(f"{last}scale={ow}:{oh}:flags=lanczos,crop={ow}:{oh},format=yuv420p[vout]")
    else:
        fc.append(f"{last}format=yuv420p[vout]")
    ai = None
    if audio_path and os.path.exists(audio_path):
        inputs += ["-i", audio_path]
        ai = idx
    cmd = ["ffmpeg", "-y", "-v", "error", "-progress", "pipe:1", "-nostats"] + inputs
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]"]
    if ai is not None:
        cmd += ["-map", f"{ai}:a", "-af",
                f"volume={p.get('audio',{}).get('master_gain_db',4.2)}dB,alimiter=limit=0.97",
                "-c:a", "aac", "-b:a", str(p.get("output", {}).get("abitrate", "192k")), "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", preset or p.get("output", {}).get("preset", "veryfast"),
            "-crf", str(crf or p.get("output", {}).get("crf", 19)), "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-g", "60", "-movflags", "+faststart",
            "-x264-params", "threads=2:ref=3:bframes=3"]
    if end_t:
        cmd += ["-t", f"{end_t:.3f}"]
    cmd += [out_path]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    total = total_duration(p)
    for line in proc.stdout:
        if line.startswith("out_time_ms=") and progress:
            try:
                progress(clamp(int(line.strip().split("=")[1]) / 1e6 / total, 0, 1))
            except Exception:
                pass
    err = proc.stderr.read()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed: " + err[-900:])
    return out_path

# ------------------------------------------------------------------ subtitles / clean plate
def stream_cmd(p, t_start, width=540, fps=12):
    """ffmpeg command that emits consecutive JPEG frames of the timeline from t_start.

    Frames arrive in timeline order (frame k = t_start + k/fps), so the dashboard can
    play the real edit without rendering a file first.
    """
    W, H = p["w"], p["h"]
    width = int(width or 540)
    height = int(round(width * H / W / 2) * 2)
    wins = [(w0, w1, s) for (w0, w1, s) in seg_windows(p) if w1 > t_start + 1e-4]
    if not wins:
        return None, height
    # trim the first segment so playback starts exactly at t_start
    srcs = sources(p)
    used = {}
    segs = []
    for k, (w0, w1, s) in enumerate(wins):
        si = int(s.get("src", 0))
        i = float(s["i"]) + (max(0.0, t_start - w0) if k == 0 else 0.0)
        o = float(s["o"])
        if o - i < 0.02:
            continue
        used.setdefault(si, []).append(i)
        segs.append((si, i, o, s))
    if not segs:
        return None, height
    offs = {si: max(0.0, min(v) - 0.02) for si, v in used.items()}
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    order = sorted(offs)
    for si in order:
        path = proxy_path(src_path(p, si))
        if not path:
            return None, height
        cmd += ["-ss", f"{offs[si]:.3f}", "-i", path]
    fc, names = [], []
    for n, (si, i, o, s) in enumerate(segs):
        ch, _, _ = seg_filter(p, s, width, height, fps)
        fc.append(f"[{order.index(si)}:v]trim=start={max(0, i-offs[si]):.3f}:"
                  f"end={max(0.05, o-offs[si]):.3f},setpts=PTS-STARTPTS,"
                  f"fps={fps},{ch},format=yuv420p[v{n}]")
        names.append(f"[v{n}]")
    fc.append("".join(names) + f"concat=n={len(names)}:v=1:a=0[cat]")
    fc.append(f"[cat]{grade_chain(p)}[g]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[g]", "-an",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-q:v", "6", "-"]
    return cmd, height


class JpegReader:
    """incremental MJPEG reader over an ffmpeg stdout pipe"""

    def __init__(self, stream):
        self.s = stream
        self.buf = b""
        self.eof = False

    def next(self, timeout=6.0):
        import time as _t
        deadline = _t.time() + timeout
        while True:
            a = self.buf.find(b"\xff\xd8")
            if a >= 0:
                b = self.buf.find(b"\xff\xd9", a + 2)
                if b >= 0:
                    data = self.buf[a:b + 2]
                    self.buf = self.buf[b + 2:]
                    return data
            if self.eof:
                return None
            if _t.time() > deadline:
                return None
            chunk = self.s.read(65536)
            if not chunk:
                self.eof = True
                return None
            self.buf += chunk


def export_ass(p, out_path):
    """CapCut / Premiere friendly subtitles: one event per caption screen, line breaks kept,
    red emphasis + Caveat script words preserved with inline overrides."""
    def ts(x):
        h = int(x // 3600); m = int(x % 3600 // 60); sec = x % 60
        return f"{h}:{m:02d}:{sec:05.2f}"

    def ass_color(rgb):
        r, g, b = rgb[:3]
        return f"{b:02X}{g:02X}{r:02X}"

    red_c = "&H00" + ass_color(PALETTE["red"])
    cream_c = "&H00" + ass_color(PALETTE["cream"])
    fs = int(p.get("style", {}).get("caption_size", 196) * .62)
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {p['w']}", f"PlayResY: {p['h']}", "",
             "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Italic, "
             "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
             f"Style: Display,Anton,{fs},&H00{ass_color(PALETTE['cream'])},&H00140014,&H00000000,"
             "-1,0,1,3,4,5,60,60,300,1", "",
             "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for (t0, t1, sc, rows) in screen_timing(p):
        parts = []
        for ri, r in enumerate(rows):
            if ri:
                parts.append("\\N")
            for wd, _ in r["items"]:
                txt = wd["text"] + wd.get("suffix", "")
                if wd["kind"] == "script":
                    parts.append("{\\fnCaveat\\fs%d}%s{\\r}" % (int(wd["size"] * .62), txt))
                elif tuple(wd["color"][:3]) == tuple(PALETTE["red"][:3]):
                    parts.append("{\\c%s}%s{\\c%s}" % (red_c, txt, cream_c))
                else:
                    parts.append(txt)
                parts.append(" ")
            while parts and parts[-1] == " ":
                parts.pop()
        lines.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},Display,,0,0,0,,{''.join(parts)}")
    with open(out_path, "w") as f:
        f.write("\n".join(lines))
    return out_path
