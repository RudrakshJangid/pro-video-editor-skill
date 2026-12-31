#!/usr/bin/env python3
"""
make_assets.py — PNG asset generators for the 10 "Copy styles" reference effects.

Generated assets are transparent-bg PNGs that get composited over raw video with
FFmpeg overlay commands (see reference_effects/EFFECTS_LIBRARY.md for each recipe).

Subcommands:
  bubble      TEXT OUT.png            comic speech bubble, thick black outline, pop-in style
  neon        TEXT OUT.png            glowing neon script text (flicker overlay done in ffmpeg)
  marker      OUT.png                 hand-drawn red marker circle, N progressive stages (draw-on)
  panel       PHOTO OUT.png           comic panel: photo + white matting + black border + big caption
  halftone    PHOTO OUT.png           newspaper-style B&W dithered photo
  newspaper   OUT.png                 full newsprint page (masthead, headline, columns, halftone photo)
  textcard    TEXT OUT.png            big bold uppercase text (used for "sign behind her" signage)
  bgcard      OUT.png                 beige dotted background card (the reference reel's stage)

Fonts: default fonts are looked up in reference_effects/fonts/ (committed to repo);
falls back to system DejaVu fonts. Override any font with --font PATH.

All coordinates/sizes are tuned for 1080x1920 vertical reels; scale with --scale.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS_DIR = os.path.normpath(os.path.join(HERE, "..", "fonts"))

TEAL = (46, 230, 200, 255)
MARKER_RED = (232, 29, 45, 200)
PAPER = (247, 243, 234, 255)
INK = (28, 28, 28, 255)

NEON_COLORS = {
    "pink": ((255, 70, 170), (255, 241, 250)),
    "teal": ((60, 255, 225), (235, 255, 252)),
    "gold": ((255, 196, 60), (255, 248, 235)),
}

DEJA = "/usr/share/fonts/truetype/dejavu"


def _font(preferred: str, size: int, override: str | None) -> ImageFont.FreeTypeFont:
    """Load preferred font from fonts/ dir; fall back to DejaVu."""
    path = override or os.path.join(FONTS_DIR, preferred)
    if not os.path.exists(path):
        fallbacks = {
            "bold": f"{DEJA}/DejaVuSans-Bold.ttf",
            "serif": f"{DEJA}/DejaVuSerif-Bold.ttf",
            "mono": f"{DEJA}/DejaVuSansMono-Bold.ttf",
        }
        path = fallbacks["serif"] if "Serif" in preferred else fallbacks["bold"]
    f = ImageFont.truetype(path, size)
    # variable fonts (e.g. Caveat[wght].ttf): push to bold for that neon-script look
    if hasattr(f, "set_variation_by_axes") and os.path.basename(path).startswith(("Caveat", "DancingScript")):
        try:
            f.set_variation_by_axes([700])
        except Exception:
            pass
    return f


def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _measure(draw, lines, font, leading=1.02):
    boxes = [draw.textbbox((0, 0), ln, font=font) for ln in lines]
    w = max(b[2] - b[0] for b in boxes)
    line_h = max(int(b[3] - b[1]) for b in boxes)
    return w, int(len(lines) * line_h * leading)


def cmd_bubble(a):
    """Comic speech bubble: white fill, thick black outline, tail bottom-left."""
    S = a.scale
    font = _font(a.font_name, a.size * S, a.font)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    lines = _wrap(d, a.text.upper(), font, a.maxw * S)
    w, h = _measure(d, lines, font, 1.05)
    pad_x, pad_y, tail = int(w * 0.22), int(h * 0.45), int(h * 0.75)
    W, H = int(w + 2 * pad_x + 8), int(h + 2 * pad_y + tail + 8)
    img = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bw, bx0, by0 = a.border * S * 2, 4, 4
    bw2 = bw // 2
    box = (bx0, by0, W * 2 - 4, by0 + (H - tail) * 2 - 4)
    d.rounded_rectangle(box, radius=int((box[3] - box[1]) * 0.42), fill=(255, 255, 255, 255), outline=INK[:3], width=bw)
    # tail (drawn after box, redraw cover to hide seam)
    tx = int(W * 2 * 0.30)
    d.polygon([(tx, box[3] - bw2), (tx - 60, box[3] + tail * 2), (tx + 150, box[3] - bw2)],
              fill=(255, 255, 255, 255), outline=INK[:3], width=bw)
    d.rectangle([tx - 40, box[3] - bw2, tx + 160, box[3]], fill=(255, 255, 255, 255))
    y = by0 + pad_y * 2 + bw
    for ln in lines:
        lw = d.textbbox((0, 0), ln, font=font)[2]
        d.text(((W * 2 - lw) / 2, y), ln, font=font, fill=(12, 12, 12, 255))
        y += (font.size * 1.05)
    img = img.resize((W, H), Image.LANCZOS)
    if a.rot:
        img = img.rotate(a.rot, expand=True, resample=Image.BICUBIC)
    img.save(a.out)
    print(img.size)


def cmd_neon(a):
    """Neon script text: stacked gaussian glows + bright core."""
    color, core = NEON_COLORS[a.color]
    font = _font(a.font_name, a.size, a.font)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    lines = _wrap(d, a.text, font, a.maxw)
    w, h = _measure(d, lines, font, 1.15)
    W, H = int(w * 1.5) + 120, int(h * 1.6) + 120
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    y = (H - h) // 2
    for ln in lines:
        lw = gd.textbbox((0, 0), ln, font=font)[2]
        gd.text(((W - lw) / 2, y), ln, font=font, fill=color)
        y += int((font.size * 1.15))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for radius, alpha in ((30, 70), (16, 110), (7, 160)):
        layer = glow.filter(ImageFilter.GaussianBlur(radius))
        if alpha < 255:
            layer = layer.point(lambda p: min(p, alpha) if p > 40 else p)
        out = Image.alpha_composite(out, layer)
    # bright core on top
    core_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core_img)
    y = (H - h) // 2
    for ln in lines:
        lw = cd.textbbox((0, 0), ln, font=font)[2]
        cd.text(((W - lw) / 2, y), ln, font=font, fill=core)
        y += int((font.size * 1.15))
    out = Image.alpha_composite(out, core_img)
    out.save(a.out)
    print(out.size)


def cmd_marker(a):
    """Rough hand-drawn marker ellipse; writes one PNG per stage (draw-on animation)."""
    rng = random.Random(a.seed)
    W, H = a.w, a.h
    cx, cy = W / 2, H / 2
    rx, ry = W * 0.46, H * 0.40
    spans = [0.62, 0.90, 1.12]  # fraction of full circle per stage (stage 3 overlaps)
    for si, frac in enumerate(spans[: a.stages], 1):
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        start = math.radians(-150)
        span = math.radians(360 * frac)
        steps = int(90 * frac) + 12
        for off in ((0, 0), (4, 3)):  # two passes = marker ink density
            pts = []
            for i in range(steps + 1):
                t = i / steps
                ang = start + span * t
                wob = 1 + 0.018 * math.sin(9 * t + si) + rng.uniform(-0.008, 0.008)
                x = cx + rx * wob * math.cos(ang) + off[0]
                y = cy + ry * wob * math.sin(ang) + off[1]
                pts.append((x, y))
            d.line(pts, fill=MARKER_RED, width=a.thick, joint="curve")
        img.save(f"{os.path.splitext(a.out)[0]}_stage{si}.png")
        print(f"{os.path.splitext(a.out)[0]}_stage{si}.png", img.size)


def cmd_halftone(a):
    """B&W newspaper-style dithered photo."""
    img = Image.open(a.photo).convert("RGB")
    img = ImageOps.autocontrast(ImageOps.grayscale(img))
    w = a.width or img.width
    h = int(img.height * w / img.width)
    img = img.resize((w, h), Image.LANCZOS)
    bw = img.convert("1", dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")
    bw.save(a.out)
    print(a.out, bw.size)


def cmd_panel(a):
    """Comic panel: photo, white matting, thick black border, big caption word, tilt + shadow."""
    font = _font(a.font_name, a.caption_size, a.font)
    photo = Image.open(a.photo).convert("RGB")
    pw = a.width
    ph = int(pw * 1.25)
    photo = ImageOps.fit(photo, (pw, ph), Image.LANCZOS, centering=(0.5, 0.4))
    m, b = a.matting, a.border
    W, H = pw + 2 * m + 2 * b, ph + 2 * m + 2 * b
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(panel)
    d.rectangle([0, 0, W, H], fill=(255, 255, 255, 255))
    d.rectangle([0, 0, W, H], outline=INK[:3], width=b)
    panel.paste(photo, (m + b // 2, m + b // 2))
    if a.caption:
        tw = d.textbbox((0, 0), a.caption.upper(), font=font)[2]
        tx, ty = 24, H - int(font.size * 1.5) - 18
        d.text((tx - 6, ty - 6), a.caption.upper(), font=font, fill=(255, 255, 255, 255),
               stroke_width=10, stroke_fill=INK[:3])
        d.text((tx, ty), a.caption.upper(), font=font, fill=(255, 255, 255, 255),
               stroke_width=8, stroke_fill=INK[:3])
    panel = panel.rotate(a.rot, expand=True, resample=Image.BICUBIC)
    # drop shadow sized to the rotated panel; paste panel on the same-size canvas
    canvas = Image.new("RGBA", (panel.width + 60, panel.height + 60), (0, 0, 0, 0))
    sd = ImageDraw.Draw(canvas)
    sd.rectangle([30, 30, panel.width + 30, panel.height + 30], fill=(0, 0, 0, 130))
    layer = canvas.filter(ImageFilter.GaussianBlur(18))
    layer.paste(panel, (30, 30), panel)
    out = layer.crop((18, 18, layer.width - 18, layer.height - 18))
    out.save(a.out)
    print(a.out, out.size)


def cmd_newspaper(a):
    """Newsprint page: masthead, fat black rule, huge condensed headline, columns + halftone photo."""
    W, H = a.width, a.height
    page = Image.new("RGB", (W, H), PAPER[:3])
    d = ImageDraw.Draw(page)
    rng = random.Random(7)
    for _ in range(2600):  # paper grain
        x, y = rng.random() * W, rng.random() * H
        g = rng.randint(190, 225)
        d.point((x, y), fill=(g, g, g))
    head_font = _font(a.headline_font, a.headline_size, a.font)
    body_font = ImageFont.truetype(f"{DEJA}/DejaVuSerif.ttf", a.body_size)
    small_font = ImageFont.truetype(f"{DEJA}/DejaVuSans.ttf", int(a.body_size * 0.8))
    m = int(W * 0.06)
    y = m
    if a.masthead:
        mw = d.textbbox((0, 0), a.masthead.upper(), font=head_font)[2]
        d.text(((W - mw) / 2, y), a.masthead.upper(), font=head_font, fill=INK[:3])
        y += a.headline_size * 1.15
    if a.dateline:
        dw = d.textbbox((0, 0), a.dateline.upper(), font=small_font)[2]
        d.text(((W - dw) / 2, y), a.dateline.upper(), font=small_font, fill=(90, 88, 82))
        y += a.body_size * 1.4
    d.rectangle([m, y, W - m, y + 10], fill=INK[:3])  # fat rule
    y += 34
    # headline (auto-fit, centered)
    hsize = a.headline_size
    head_font = _font(a.headline_font, hsize, a.font)
    hlines = _wrap(d, a.headline.upper(), head_font, W - 2 * m)
    while len(hlines) > 3:
        hsize = int(hsize * 0.9)
        head_font = _font(a.headline_font, hsize, a.font)
        hlines = _wrap(d, a.headline.upper(), head_font, W - 2 * m)
    for ln in hlines:
        lw = d.textbbox((0, 0), ln, font=head_font)[2]
        d.text(((W - lw) / 2, y), ln, font=head_font, fill=INK[:3])
        y += hsize * 1.08
    y += 18
    d.rectangle([m, y, W - m, y + 4], fill=INK[:3])
    y += 26
    # optional halftone photo, framed, left column
    y = int(y)
    col_w = (W - 2 * m - 60) // 2
    if a.photo:
        ph_img = Image.open(a.photo).convert("RGB")
        ph = ImageOps.autocontrast(ImageOps.grayscale(ph_img))
        ph = ph.resize((col_w, int(col_w * 0.9)), Image.LANCZOS)
        ph = ph.convert("1", dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")
        page.paste(ph, (m, y))
        d.rectangle([m - 2, y - 2, m + col_w + 2, y + int(col_w * 0.9) + 2], outline=INK[:3], width=3)
        cap = a.caption or ""
        if cap:
            cyy = y + int(col_w * 0.9) + 10
            for ln in _wrap(d, cap, small_font, col_w):
                d.text((m, cyy), ln, font=small_font, fill=(90, 88, 82))
                cyy += int(a.body_size)
        ph_h = int(col_w * 0.9) + (10 + 2 * a.body_size if cap else 0)
    else:
        ph_h = 0
    # two text columns, photo height offset only in left column
    body = a.body.strip()
    if not body:
        body = ("A great story is not about perfect words or expensive gear. "
                "It is about a person, a want, and the obstacle between the two. "
                "Show the struggle before the change. Cut every line that does not move the story forward. "
                "Keep the promise you made in the first line and pay it off at the end. ") * 3
    words, col_txt = body.split(), ["", ""]
    half = len(words) // 2
    col_txt[0], col_txt[1] = " ".join(words[:half]), " ".join(words[half:])
    x0, x1 = m, m + col_w + 60
    y_top = y if not a.photo else y
    d.rectangle([x1 - 34, y_top, x1 - 32, H - m], fill=(210, 205, 196))  # column rule
    for (cx, txt) in ((x0, col_txt[0]), (x1, col_txt[1])):
        cy = y_top + (ph_h if (cx == x0 and a.photo) else 0)
        for ln in _wrap(d, txt, body_font, col_w):
            if cy > H - m - a.body_size:
                break
            d.text((cx, cy), ln, font=body_font, fill=INK[:3])
            cy += int(a.body_size * 1.3)
    page.save(a.out)
    print(a.out, page.size)


def cmd_textcard(a):
    """Big bold uppercase text on transparent bg (signage for 'sign behind her')."""
    font = _font(a.font_name, a.size, a.font)
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    lines = _wrap(d, a.text.upper(), font, a.maxw)
    w, h = _measure(d, lines, font, 1.06)
    W, H = int(w + a.pad * 2), int(h + a.pad * 2 + a.border * 2)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if a.fill:  # solid chip background (like the reference's signage blocks)
        d.rectangle([0, 0, W, H], fill=a.fill)
    y = a.pad + a.border
    for ln in lines:
        lw = d.textbbox((0, 0), ln, font=font)[2]
        d.text(((W - lw) / 2, y), ln, font=font, fill=a.ink,
               stroke_width=a.border, stroke_fill=a.ink if a.fill else (0, 0, 0, 0))
        y += int(font.size * 1.06)
    img.save(a.out)
    print(img.size)


def cmd_bgcard(a):
    """Beige dotted stage card (reference reel background)."""
    W, H = a.width, a.height
    img = Image.new("RGB", (W, H), (242, 236, 228))
    d = ImageDraw.Draw(img)
    step = 44
    for yy in range(step // 2, H, step):
        for xx in range(step // 2, W, step):
            d.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(219, 212, 203))
    if a.vignette:
        v = Image.new("L", (W, H), 0)
        vd = ImageDraw.Draw(v)
        vd.rectangle([int(W * 0.04), int(H * 0.02), int(W * 0.96), int(H * 0.98)], outline=255, width=2)
        img = Image.composite(img, Image.new("RGB", (W, H), (228, 220, 210)), v.point(lambda p: p))
    img.save(a.out)
    print(a.out, img.size)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("bubble")
    sp.add_argument("text"); sp.add_argument("out")
    sp.add_argument("--size", type=int, default=92)
    sp.add_argument("--maxw", type=int, default=760)
    sp.add_argument("--border", type=int, default=7)
    sp.add_argument("--scale", type=int, default=2)
    sp.add_argument("--rot", type=float, default=-2.0)
    sp.add_argument("--font"); sp.add_argument("--font-name", default="Bangers-Regular.ttf")

    sp = sub.add_parser("neon")
    sp.add_argument("text"); sp.add_argument("out")
    sp.add_argument("--size", type=int, default=170)
    sp.add_argument("--maxw", type=int, default=900)
    sp.add_argument("--color", choices=list(NEON_COLORS), default="pink")
    sp.add_argument("--font"); sp.add_argument("--font-name", default="Caveat[wght].ttf")

    sp = sub.add_parser("marker")
    sp.add_argument("out")
    sp.add_argument("--w", type=int, default=980); sp.add_argument("--h", type=int, default=560)
    sp.add_argument("--thick", type=int, default=16)
    sp.add_argument("--stages", type=int, default=3, choices=(1, 2, 3))
    sp.add_argument("--seed", type=int, default=11)

    sp = sub.add_parser("halftone")
    sp.add_argument("photo"); sp.add_argument("out")
    sp.add_argument("--width", type=int, default=0)

    sp = sub.add_parser("panel")
    sp.add_argument("photo"); sp.add_argument("out")
    sp.add_argument("--caption", default="")
    sp.add_argument("--width", type=int, default=720)
    sp.add_argument("--matting", type=int, default=26)
    sp.add_argument("--border", type=int, default=14)
    sp.add_argument("--rot", type=float, default=2.0)
    sp.add_argument("--caption-size", dest="caption_size", type=int, default=150)
    sp.add_argument("--font"); sp.add_argument("--font-name", default="LuckiestGuy-Regular.ttf")

    sp = sub.add_parser("newspaper")
    sp.add_argument("out")
    sp.add_argument("--headline", required=True)
    sp.add_argument("--body", default="")
    sp.add_argument("--masthead", default="THE STORY TIMES")
    sp.add_argument("--dateline", default="CREATOR EDITION · FREE")
    sp.add_argument("--photo", default="")
    sp.add_argument("--caption", default="")
    sp.add_argument("--width", type=int, default=1080)
    sp.add_argument("--height", type=int, default=1560)
    sp.add_argument("--headline-size", dest="headline_size", type=int, default=170)
    sp.add_argument("--body-size", dest="body_size", type=int, default=30)
    sp.add_argument("--font"); sp.add_argument("--headline-font", dest="headline_font", default="Anton-Regular.ttf")

    sp = sub.add_parser("textcard")
    sp.add_argument("text"); sp.add_argument("out")
    sp.add_argument("--size", type=int, default=200)
    sp.add_argument("--maxw", type=int, default=900)
    sp.add_argument("--pad", type=int, default=60)
    sp.add_argument("--border", type=int, default=0)
    sp.add_argument("--ink", default="255,255,255,255")
    sp.add_argument("--fill", default="")
    sp.add_argument("--font"); sp.add_argument("--font-name", default="ArchivoBlack-Regular.ttf")

    sp = sub.add_parser("bgcard")
    sp.add_argument("out")
    sp.add_argument("--width", type=int, default=1080)
    sp.add_argument("--height", type=int, default=1920)
    sp.add_argument("--vignette", action="store_true")

    a = p.parse_args()
    if hasattr(a, "ink") and isinstance(a.ink, str):
        a.ink = tuple(int(v) for v in a.ink.split(","))
        if len(a.ink) == 3:
            a.ink = a.ink + (255,)
    if hasattr(a, "fill") and isinstance(a.fill, str) and a.fill:
        vals = tuple(int(v) for v in a.fill.split(","))
        a.fill = vals if len(vals) == 4 else vals + (255,)
    globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    main()
