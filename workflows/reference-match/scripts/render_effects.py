#!/usr/bin/env python3
"""Render the graphic effect layers as transparent PNGs — no browser, no paid service.

Five of the ten mandatory effects are drawn layers: comic bubble (02), comic panels (05),
newspaper (06), marker circle (07), neon script (09). Their natural home is HTML/CSS in
HyperFrames, but a sandbox without a working Chromium cannot render those. This script draws the
same layers with Pillow so the effects stay produceable anywhere; `ffmpeg` then composites them
onto the cut (recipes in EFFECTS.md §"without a browser").

  python3 render_effects.py --size 1080x1920 --out layers/            # all five
  python3 render_effects.py --size 1080x1920 --out layers/ --only bubble,marker
  python3 render_effects.py --list
  python3 render_effects.py selftest

Every layer is deterministic: same numbers in, same pixels out (seeded only where noise is wanted).
Exit codes: 0 = written, 1 = selftest failed, 2 = bad input / Pillow missing.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:  # pragma: no cover - environment guard
    print(
        "Pillow is missing.\n"
        "  install the python helpers:  ./scripts/install-media-tools.sh --with-python\n"
        "  then run this script with:   ~/.local/media-tools/venv/bin/python render_effects.py ...\n"
        "  (or draw the layer in HyperFrames if a Chromium is available)",
        file=sys.stderr,
    )
    raise SystemExit(2)

REPO = Path(__file__).resolve().parents[3]

# Fonts that ship inside this repo, then a system fallback. Deterministic picks, no downloads.
FONT_CANDIDATES = {
    "bold": [
        REPO / "skills/glass-shard-title/assets/fonts/Geist-Bold.ttf",
        REPO / "skills/frost-sequence-camera-orbit/assets/fonts/Geist-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ],
    "regular": [
        REPO / "skills/frost-sequence-camera-orbit/assets/fonts/Geist-Regular.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ],
    # a script-looking face: DejaVu Serif Italic is the honest fallback; the CSS version names
    # Great Vibes / Caveat because a browser can load them.
    "script": [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ],
}


def font(kind: str, size: int) -> "ImageFont.FreeTypeFont":
    for path in FONT_CANDIDATES.get(kind, FONT_CANDIDATES["bold"]):
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue
    return ImageFont.load_default()


def wrap(draw: "ImageDraw.ImageDraw", text: str, f, max_w: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_font(draw, text: str, kind: str, max_w: int, max_h: int, start: int,
             spacing: float = 1.15, floor: int = 12) -> "ImageFont.FreeTypeFont":
    """Largest font size at which the wrapped text fits the box — keeps copy inside its bubble."""
    size = start
    while size > floor:
        f = font(kind, size)
        lines = wrap(draw, text, f, max_w)
        height = int(len(lines) * size * spacing)
        widest = max((draw.textlength(line, font=f) for line in lines), default=0)
        if height <= max_h and widest <= max_w:
            return f
        size -= 2
    return font(kind, floor)


def free_band(size: tuple[int, int], faces: list[dict], safe_top: int = 220,
              band_top: int | None = None) -> tuple[int, int]:
    """Largest vertical gap the face boxes leave — used to park a plate effect off the face."""
    W, H = size
    band_top = band_top if band_top is not None else int(H * 0.646)
    blocked = sorted((int(f.get("y", 0)), int(f.get("y", 0)) + int(f.get("h", 0)))
                     for f in (faces or []) if int(f.get("w", 0)) > 0)
    gaps, cursor = [], safe_top
    for top, bottom in blocked:
        if top - cursor > 40:
            gaps.append((cursor, min(top, band_top)))
        cursor = max(cursor, bottom)
    if band_top - cursor > 40:
        gaps.append((cursor, band_top))
    if not gaps:
        return safe_top, band_top
    return max(gaps, key=lambda g: g[1] - g[0])


def text_block(draw, xy, text, f, fill, max_w, align="left", spacing=1.15) -> int:
    """Draw wrapped text; returns the y it ended at."""
    x, y = xy
    for line in wrap(draw, text, f, max_w):
        w = draw.textlength(line, font=f)
        lx = x if align == "left" else (x + (max_w - w) / 2 if align == "center" else x + max_w - w)
        draw.text((lx, y), line, font=f, fill=fill)
        y += int(f.size * spacing)
    return y


# --------------------------------------------------------------------- layers


def _overlap(a, b) -> int:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    dx = max(0, min(ax + aw, bx + bw) - max(ax, bx))
    dy = max(0, min(ay + ah, by + bh) - max(ay, by))
    return dx * dy


def bubble_box(size: tuple[int, int], faces: list[dict], min_frac: float = 0.34,
               safe_top: int = 220, safe_bottom: int = 450, side: int = 64,
               clearance: int = 28) -> dict:
    """Pick a bubble box that never touches a face (HR-2).

    Order of preference: beside the face at full width, beside it narrower, below it, above it.
    `in_caption_band` tells the planner to hide the caption for those frames (a bubble in the
    caption band is fine as long as they never share the screen).
    """
    W, H = size
    bw_full = int(W * 0.58)
    bh_full = int(H * 0.115)
    band_top = H * 0.646
    vmax = H - int(H * safe_bottom / 1920)

    def fits(x: int, y: int, bw: int, bh: int) -> bool:
        if x < side or x + bw > W - side or y < safe_top or y + bh > vmax:
            return False
        return not any(_overlap((x, y, bw, bh),
                                (int(f.get("x", 0)), int(f.get("y", 0)),
                                 int(f.get("w", 0)), int(f.get("h", 0)))) for f in faces)

    attempts: list[tuple[int, int, int, int, str]] = []
    for f in faces:
        fx, fy, fw, fh = (int(f.get(k, 0)) for k in ("x", "y", "w", "h"))
        attempts.append((fx + fw + clearance, max(safe_top, fy), bw_full, bh_full, "right of the face"))
        attempts.append((fx - clearance - bw_full, max(safe_top, fy), bw_full, bh_full, "left of the face"))
        narrower = max(int(W * min_frac), W - side * 2 - (fx + fw + clearance))
        attempts.append((fx + fw + clearance, max(safe_top, fy), narrower, bh_full, "right, narrower"))
        attempts.append((fx - clearance - narrower, max(safe_top, fy), narrower, bh_full, "left, narrower"))
        attempts.append(((W - bw_full) // 2, fy + fh + clearance, bw_full, bh_full, "below the face"))
        attempts.append(((W - bw_full) // 2, fy - clearance - bh_full, bw_full, bh_full, "above the face"))
    attempts.append((int(W * 0.30), safe_top, bw_full, bh_full, "default (no usable face box)"))

    for x, y, bw, bh, why in attempts:
        if fits(x, y, bw, bh):
            return {"x": x, "y": y, "w": bw, "h": bh, "why": why,
                    "in_caption_band": (y + bh) > band_top}

    x, y, bw, bh, why = attempts[-1]
    return {"x": x, "y": y, "w": bw, "h": bh, "why": why + " (forced: no clear spot)",
            "in_caption_band": True, "warning": "bubble could not clear every face box"}


def bubble(size: tuple[int, int], text: str, faces: list[dict] | None = None,
           info: dict | None = None) -> Image.Image:
    """02 — comic speech bubble with an ink border and a tail, on transparent.

    Placement is face-aware: a bubble over the subject's face is the one thing this effect must
    never do, so the box is chosen against the measured face boxes, not by taste.
    """
    W, H = size
    faces = faces or []
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    box = bubble_box(size, faces)
    bx, by, bw, bh = box["x"], box["y"], box["w"], box["h"]
    r = int(bh * 0.42)
    # shadow, then paper, then ink border
    d.rounded_rectangle([bx + 10, by + 12, bx + bw + 10, by + bh + 12], radius=r, fill=(20, 17, 15, 235))
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=r, fill=(255, 253, 245, 255),
                        outline=(20, 17, 15, 255), width=max(4, W // 240))
    # tail pointing down-left toward the speaker, kept clear of the face box
    if faces:
        fx = int(faces[0].get("x", 0)) + int(faces[0].get("w", 0)) // 2
        toward_right = fx > bx + bw // 2          # the face is to the right of the bubble
        tx = bx + (bw - int(bw * 0.16) if toward_right else int(bw * 0.16))
    else:
        tx = bx + int(bw * 0.18)
    tail = [(tx, by + bh - 6),
            (tx + (-int(bh * 0.28) if faces and tx > bx + bw // 2 else int(bh * 0.28)),
             by + bh + int(bh * 0.5)),
            (tx + int(bw * 0.10), by + bh - 6)]
    d.polygon(tail, fill=(255, 253, 245, 255), outline=(20, 17, 15, 255))
    d.line([tail[0], tail[1], tail[2]], fill=(20, 17, 15, 255), width=max(4, W // 240), joint="curve")
    if info is not None:
        info.update(box)
    pad_x, pad_y = int(bw * 0.08), int(bh * 0.22)
    f = fit_font(d, text, "bold", bw - pad_x * 2, bh - pad_y * 2, int(bh * 0.40))
    lines = wrap(d, text, f, bw - pad_x * 2)
    block_h = int(len(lines) * f.size * 1.15)
    text_block(d, (bx + pad_x, by + (bh - block_h) // 2), text, f, (20, 17, 15, 255),
               bw - pad_x * 2, align="left")
    return layer


def marker(size: tuple[int, int], band: tuple[float, float]) -> Image.Image:
    """07 — hand-drawn double-stroke ellipse, transparent, sized to the caption band."""
    W, H = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y_top, y_bot = int(H * band[0]), int(H * band[1])
    box = [int(W * 0.06), y_top - int((y_bot - y_top) * 0.22),
           int(W * 0.94), y_bot + int((y_bot - y_top) * 0.22)]
    width = max(6, W // 150)
    # two passes with a small offset = the double-stroke marker look
    for dx, dy, alpha in ((0, 0, 255), (3, -2, 140)):
        d.arc([box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy],
              start=196, end=344, fill=(255, 212, 0, alpha), width=width)
        d.arc([box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy],
              start=16, end=164, fill=(255, 212, 0, alpha), width=width)
    return layer.filter(ImageFilter.GaussianBlur(0.6))


def newspaper(size: tuple[int, int], headline: str, body: str) -> Image.Image:
    """06 — printed front page: masthead, rules, serif headline, two columns, paper grain."""
    W, H = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    m = int(W * 0.055)
    page = [m, int(H * 0.06), W - m, int(H * 0.60)]
    d.rectangle(page, fill=(244, 241, 232, 255), outline=(23, 20, 15, 60), width=2)
    x0, y0, x1, y1 = page
    inner = int(W * 0.035)
    f_head = font("bold", int(W * 0.022))
    d.text(((x0 + x1) / 2, y0 + inner * 0.7), "THE DAILY CUT", font=f_head,
           fill=(23, 20, 15, 255), anchor="ma")
    rule_y = y0 + inner * 0.7 + int(W * 0.036)
    d.line([x0 + inner, rule_y, x1 - inner, rule_y], fill=(23, 20, 15, 255), width=3)
    d.line([x0 + inner, rule_y + 4, x1 - inner, rule_y + 4], fill=(23, 20, 15, 255), width=1)
    f_title = font("bold", int(W * 0.058))
    y = text_block(d, (x0 + inner, rule_y + int(W * 0.03)), headline, f_title,
                   (23, 20, 15, 255), x1 - x0 - inner * 2)
    d.line([x0 + inner, y + 6, x1 - inner, y + 6], fill=(23, 20, 15, 120), width=1)
    # two columns of body copy
    col_w = (x1 - x0 - inner * 3) // 2
    f_body = font("regular", int(W * 0.021))
    for i in range(2):
        cx = x0 + inner + i * (col_w + inner)
        text_block(d, (cx, y + int(W * 0.022)), body, f_body, (23, 20, 15, 235), col_w, spacing=1.42)
    # paper grain + halftone-ish texture: deterministic
    rnd = random.Random(7)
    px = layer.load()
    for _ in range(int(W * H * 0.0007)):
        gx = rnd.randrange(x0, x1)
        gy = rnd.randrange(y0, y1)
        r, g, b, a = px[gx, gy]
        if a > 0:
            px[gx, gy] = (max(0, r - 18), max(0, g - 18), max(0, b - 18), a)
    return layer


def neon_y(size: tuple[int, int], faces: list[dict] | None) -> float:
    """Vertical centre for the neon line: the biggest gap the faces leave, never over the eyes."""
    if not faces:
        return 0.36
    top, bottom = free_band(size, faces)
    return ((top + bottom) / 2) / size[1]


def neon_plate(size: tuple[int, int], y_frac: float = 0.36) -> Image.Image:
    """The dark plate a neon line needs to read. Composite this under the glow, over the footage."""
    W, H = size
    plate = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(plate)
    cy = int(H * y_frac)
    ry = int(H * 0.115)
    steps = 26
    for i in range(steps, 0, -1):
        frac = i / steps
        rx = int(W * 0.72 * frac)
        ryy = int(ry * frac)
        alpha = int(205 * (1 - frac) ** 1.5)
        d.ellipse([W // 2 - rx, cy - ryy, W // 2 + rx, cy + ryy], fill=(0, 0, 0, alpha))
    return plate.filter(ImageFilter.GaussianBlur(W * 0.02))


def neon(size: tuple[int, int], text: str, y_frac: float = 0.36) -> Image.Image:
    """09 — neon script: text plus three blurred glow passes in the tube colour."""
    W, H = size
    _tmp = ImageDraw.Draw(Image.new("L", (W, H), 0))
    f = fit_font(_tmp, text, "script", int(W * 0.86), int(H * 0.1), int(W * 0.105))
    # measure
    tmp = Image.new("L", (W, H), 0)
    td = ImageDraw.Draw(tmp)
    bb = td.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pos = ((W - tw) / 2 - bb[0], H * y_frac - bb[1])

    core = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(core).text(pos, text, font=f, fill=(255, 255, 255, 255))

    out = Image.new("RGBA", size, (0, 0, 0, 0))
    for blur, alpha, colour in ((W * 0.010, 255, (200, 255, 255)), (W * 0.022, 230, (122, 249, 255)),
                                (W * 0.045, 200, (42, 212, 255)), (W * 0.085, 150, (10, 166, 224))):
        glow = Image.new("RGBA", size, (0, 0, 0, 0))
        mask = core.split()[3].filter(ImageFilter.GaussianBlur(blur))
        glow.paste(Image.new("RGBA", size, colour + (alpha,)), (0, 0), mask)
        out = Image.alpha_composite(out, glow)
    return Image.alpha_composite(out, core)


def panels(size: tuple[int, int], halftone: bool = True) -> tuple[Image.Image, list[dict]]:
    """05 — comic page: title strip, ink gutters, two transparent holes for the footage.

    The holes are punched transparent on purpose: `ffmpeg` puts a crop of the cut into each one and
    then lays this page back on top, so the borders and dots survive the composite.
    """
    W, H = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    gut = max(24, W // 16)
    top = max(gut + 8, int(H * 0.045))
    d.rectangle([0, 0, W, H], fill=(247, 244, 236, 255))

    # title strip across the top gutter
    d.text((W // 2, top // 2), "THE DAILY CUT", font=font("bold", max(14, int(W * 0.022))),
           fill=(20, 17, 15, 255), anchor="mm")
    d.line([gut, top - 3, W - gut, top - 3], fill=(20, 17, 15, 255), width=max(2, W // 400))

    holes = []
    label_h = int(W * 0.026)
    hh = (H - top - gut * 3 - label_h * 2) // 2
    for i in range(2):
        y = top + gut + i * (hh + label_h + gut)
        hole = [gut, y, W - gut, y + hh]
        d.rectangle(hole, fill=(0, 0, 0, 0))          # transparent = the footage shows through
        d.rectangle(hole, outline=(20, 17, 15, 255), width=max(6, W // 190))
        d.text((gut, y - label_h - int(gut * 0.15)),
               f"STEP {i + 1}", font=font("bold", label_h), fill=(20, 17, 15, 255))
        holes.append({"x": hole[0], "y": hole[1], "w": hole[2] - hole[0], "h": hole[3] - hole[1],
                      "label": f"STEP {i + 1}"})

    if halftone:
        dots = Image.new("RGBA", size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(dots)
        step = max(3, W // 240)
        alpha = 54
        for y in range(0, H, step):
            for x in range(0, W, step):
                if layer.getpixel((x, y))[3] > 0:
                    dd.ellipse([x, y, x + max(1, step // 2), y + max(1, step // 2)], fill=(0, 0, 0, alpha))
        layer = Image.alpha_composite(layer, dots)
    return layer, holes


def halftone_overlay(size: tuple[int, int], alpha: int = 40, step: int = 4) -> Image.Image:
    """A tiling halftone texture for footage inside panels (multiply over the video)."""
    W, H = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for y in range(0, H, step):
        for x in range(0, W, step):
            d.point((x, y), fill=(0, 0, 0, alpha))
    return layer


LAYERS = {"bubble": "02 comic bubble", "marker": "07 marker circle", "newspaper": "06 newspaper",
          "neon": "09 neon script", "panels": "05 comic panels (+ holes.json)"}


# --------------------------------------------------------------------- cli


def build(which: list[str], w: int, h: int, out: Path, band: tuple[float, float],
          headline: str, body: str, bubble_text: str, neon_text: str,
          faces: list[dict] | None = None) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    faces = faces or []
    size = (w, h)
    written: list[str] = []
    if "bubble" in which:
        info: dict = {}
        p = out / "02-comic-bubble.png"; bubble(size, bubble_text, faces, info).save(p)
        written.append(str(p))
        ip = out / "02-bubble-placement.json"; ip.write_text(json.dumps(info, indent=2) + "\n")
        written.append(str(ip))
    if "marker" in which:
        p = out / "07-marker-circle.png"; marker(size, band).save(p); written.append(str(p))
    if "newspaper" in which:
        p = out / "06-newspaper.png"; newspaper(size, headline, body).save(p); written.append(str(p))
    if "neon" in which:
        y = neon_y(size, faces)
        p = out / "09-neon-script.png"; neon(size, neon_text, y).save(p); written.append(str(p))
        pp = out / "09-neon-plate.png"; neon_plate(size, y).save(pp); written.append(str(pp))
        np_ = out / "09-neon-placement.json"
        np_.write_text(json.dumps({"y_frac": round(y, 4), "box": free_band(size, faces)}, indent=2) + "\n")
        written.append(str(np_))
    if "panels" in which:
        layer, holes = panels(size)
        p = out / "05-comic-panels.png"; layer.save(p); written.append(str(p))
        hp = out / "05-holes.json"; hp.write_text(json.dumps({"size": size, "holes": holes}, indent=2) + "\n")
        written.append(str(hp))
    return written


def selftest() -> int:
    import tempfile
    failures = 0

    def expect(name: str, cond: bool, extra: str = "") -> None:
        nonlocal failures
        print(f"  {'ok  ' if cond else 'FAIL'} {name}" + ("" if cond else f"  {extra}"))
        failures += 0 if cond else 1

    print("selftest — graphic effect layers (Pillow only)")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        written = build(list(LAYERS), 540, 960, out, (0.646, 0.745),
                        "She matched the whole reel", "Body copy for the test page. " * 12,
                        "Wait — it works?", "make it real")
        expect("all layers + sidecars written", len(written) == 9, str(written))
        place = json.loads((out / "02-bubble-placement.json").read_text())
        expect("bubble placement is reported for the plan",
               {"x", "y", "w", "h", "why", "in_caption_band"} <= set(place), str(place))

        for name, expect_size in (("02-comic-bubble.png", (540, 960)), ("07-marker-circle.png", (540, 960)),
                                  ("06-newspaper.png", (540, 960)), ("09-neon-script.png", (540, 960)),
                                  ("05-comic-panels.png", (540, 960))):
            p = out / name
            expect(f"{name} exists", p.exists())
            if p.exists():
                im = Image.open(p)
                expect(f"{name} is RGBA at the right size", im.size == expect_size and im.mode == "RGBA",
                       f"{im.size} {im.mode}")
                alpha = im.split()[3]
                expect(f"{name} is not empty", alpha.getbbox() is not None)

        holes = json.loads((out / "05-holes.json").read_text())["holes"]
        expect("panels expose two holes", len(holes) == 2, str(holes))
        expect("holes are inside the frame",
               all(0 <= h["x"] and h["x"] + h["w"] <= 540 and 0 <= h["y"] and h["y"] + h["h"] <= 960
                   for h in holes))

        # determinism: same input twice, identical bytes (no unseeded randomness)
        a = (out / "06-newspaper.png").read_bytes()
        build(["newspaper"], 540, 960, out, (0.646, 0.745), "She matched the whole reel",
              "Body copy for the test page. " * 12, "", "")
        expect("newspaper is deterministic", (out / "06-newspaper.png").read_bytes() == a)

        # the bubble must clear the face box (HR-2)
        face = [{"t": 0, "x": 285, "y": 277, "w": 563, "h": 705}]
        build(["bubble"], 540, 960, out, (0.646, 0.745), "", "", "Wait — it works?", "", 
              [{"t": 0, "x": 142, "y": 138, "w": 281, "h": 352}])
        bb = Image.open(out / "02-comic-bubble.png").split()[3].getbbox()
        fx, fy, fw, fh = 142, 138, 281, 352
        overlap_px = _overlap((bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1]), (fx, fy, fw, fh))
        expect("bubble clears the face box", overlap_px == 0, f"overlap {overlap_px}px, bbox {bb}")
        expect("bubble still inside the frame", bb[2] <= 540 and bb[3] <= 960, str(bb))

        # copy must fit inside its bubble, not spill past the border
        d0 = ImageDraw.Draw(Image.new("L", (540, 960)))
        long_text = "This is a fairly long line of shouted dialogue for a comic bubble"
        f0 = fit_font(d0, long_text, "bold", 300, 90, 60)
        lines0 = wrap(d0, long_text, f0, 300)
        expect("long bubble copy is shrunk to fit",
               int(len(lines0) * f0.size * 1.15) <= 90 and max(d0.textlength(l, font=f0) for l in lines0) <= 300,
               f"{len(lines0)} lines at {f0.size}px")

        # the neon line parks itself off the face
        gap = free_band((540, 960), [{"x": 142, "y": 138, "w": 281, "h": 352}], 110, 620)
        expect("free band is found below the face", gap[0] >= 490 and gap[1] <= 620, str(gap))

        # the marker sits over the caption band, not over the face
        mk = Image.open(out / "07-marker-circle.png").split()[3].getbbox()
        expect("marker is drawn in the caption band", mk is not None and mk[1] > 960 * 0.55, str(mk))

    print("selftest:", "PASS" if failures == 0 else f"{failures} FAILED")
    return 0 if failures == 0 else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="render_effects.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", nargs="?", default="render", choices=["render", "selftest", "list"])
    ap.add_argument("--size", default="1080x1920", help="WxH of the project (default 1080x1920)")
    ap.add_argument("--out", type=Path, default=Path("layers"))
    ap.add_argument("--only", default="", help="comma list of: " + ", ".join(LAYERS))
    ap.add_argument("--band", default="0.646,0.745",
                    help="caption band as top,bottom fractions of the height (from caption_placement.py)")
    ap.add_argument("--headline", default="She matched the whole reel in one pass")
    ap.add_argument("--body", default=(
        "The edit follows the reference frame for frame, the cuts land on the same beats, and every "
        "caption sits clear of the face. Ten effects were placed across the runtime, none over the "
        "subject, and the sound design stayed on the library the team owns rather than the "
        "reference's own track. Readers called the pacing relentless and the grade consistent."))
    ap.add_argument("--bubble-text", default="Wait — it works?")
    ap.add_argument("--neon-text", default="make it real")
    ap.add_argument("--faces", type=Path, help="JSON list of face boxes; keeps the bubble off the face")
    args = ap.parse_args(argv)

    if args.action == "list":
        for k, v in LAYERS.items():
            print(f"  {k:<10} {v}")
        return 0
    if args.action == "selftest":
        return selftest()

    try:
        w, h = (int(x) for x in args.size.lower().split("x"))
    except ValueError:
        print("error: --size must look like 1080x1920", file=sys.stderr)
        return 2
    try:
        top, bottom = (float(x) for x in args.band.split(","))
    except ValueError:
        print("error: --band must look like 0.646,0.745", file=sys.stderr)
        return 2

    which = [w_.strip() for w_ in args.only.split(",") if w_.strip()] or list(LAYERS)
    unknown = [w_ for w_ in which if w_ not in LAYERS]
    if unknown:
        print(f"error: unknown layer(s) {unknown}; known: {list(LAYERS)}", file=sys.stderr)
        return 2

    faces: list[dict] = []
    if args.faces:
        try:
            raw = json.loads(args.faces.read_text())
            faces = raw.get("faces", []) if isinstance(raw, dict) else raw
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            print(f"error: --faces {args.faces}: {exc}", file=sys.stderr)
            return 2

    for path in build(which, w, h, args.out, (top, bottom), args.headline, args.body,
                      args.bubble_text, args.neon_text, faces):
        print(f"  {path}")
    print(f"{len(which)} layer(s) → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
