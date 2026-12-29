"""EDL + design data for the 'sold 2 stocks' kinetic reel.

Everything is authored in SOURCE time (seconds of the raw clip).
build.py maps source time -> final timeline time.
"""
import json, os

W, H, FPS = 1080, 1920, 30

# ----------------------------------------------------------------- palette
RED      = (200, 24, 20)
RED_DEEP = (150, 12, 10)
CREAM    = (242, 238, 231)
WHITE    = (255, 255, 255)
BLACK    = (8, 8, 8)
SILVER   = (198, 201, 205)
GREY     = (128, 132, 138)

FONT_DIR = "/home/user/work/fonts"
FONTS = {
    "display": os.path.join(FONT_DIR, "Anton-Regular.ttf"),
    "cond":    os.path.join(FONT_DIR, "BebasNeue-Regular.ttf"),
    "script":  os.path.join(FONT_DIR, "Caveat-VF.ttf"),
    "mono":    os.path.join(FONT_DIR, "SpaceMono-Regular.ttf"),
    "monob":   os.path.join(FONT_DIR, "SpaceMono-Bold.ttf"),
    "heavy":   os.path.join(FONT_DIR, "ArchivoBlack-Regular.ttf"),
}

PREROLL = 1.05      # cold-open title card
ENDCARD = 2.30

# ----------------------------------------------------------------- shots
# z = zoom (1.0 = full frame), cx/cy = crop centre (0..1 of source),
# look: normal | mono | red | glitch | punch ; flip mirrors the shot
SEGMENTS = [
    dict(i=0.00,  o=1.20,  z=1.02, cx=.50, cy=.46, look="normal", dx=6,  dy=-4),
    dict(i=1.20,  o=2.32,  z=1.36, cx=.55, cy=.40, look="punch",  dx=-8, dy=3),
    dict(i=2.32,  o=3.70,  z=1.95, cx=.56, cy=.35, look="normal", dx=4,  dy=-3),
    dict(i=4.24,  o=6.10,  z=1.00, cx=.50, cy=.46, look="mono",   dx=10, dy=0),
    dict(i=6.78,  o=8.70,  z=1.48, cx=.55, cy=.40, look="mono",   dx=-6, dy=2),
    dict(i=8.70,  o=9.55,  z=1.00, cx=.50, cy=.44, look="red",    dx=0,  dy=-6),
    dict(i=9.55,  o=11.40, z=1.60, cx=.54, cy=.38, look="mono",   dx=8,  dy=0),
    dict(i=11.82, o=12.95, z=1.05, cx=.50, cy=.46, look="normal", dx=-8, dy=2),
    dict(i=12.95, o=14.16, z=1.42, cx=.55, cy=.41, look="punch",  dx=5,  dy=-4),
    dict(i=14.48, o=16.08, z=1.00, cx=.50, cy=.47, look="normal", dx=9,  dy=0),
    dict(i=16.42, o=17.48, z=1.55, cx=.55, cy=.40, look="normal", dx=-6, dy=3),
    dict(i=17.48, o=19.34, z=1.00, cx=.50, cy=.45, look="normal", dx=5,  dy=-2, flip=True),
    dict(i=20.02, o=20.96, z=1.40, cx=.55, cy=.40, look="punch",  dx=4,  dy=0),
    dict(i=21.48, o=22.38, z=1.00, cx=.50, cy=.46, look="normal", dx=-8, dy=0),
    dict(i=22.74, o=23.60, z=1.62, cx=.55, cy=.39, look="mono",   dx=7,  dy=-3),
    dict(i=23.60, o=24.56, z=1.00, cx=.50, cy=.45, look="normal", dx=-6, dy=2, flip=True),
    dict(i=25.06, o=26.20, z=1.05, cx=.50, cy=.46, look="normal", dx=8,  dy=0),
    dict(i=26.20, o=27.70, z=1.50, cx=.55, cy=.40, look="punch",  dx=-5, dy=2),
    dict(i=27.70, o=29.60, z=1.00, cx=.50, cy=.46, look="normal", dx=6,  dy=-2),
    dict(i=29.60, o=31.30, z=1.52, cx=.55, cy=.40, look="normal", dx=-7, dy=1),
    dict(i=31.30, o=32.06, z=1.00, cx=.50, cy=.45, look="punch",  dx=4,  dy=0),
    dict(i=32.44, o=33.80, z=1.38, cx=.55, cy=.40, look="normal", dx=-6, dy=3),
    dict(i=33.80, o=35.20, z=1.95, cx=.56, cy=.34, look="red",    dx=3,  dy=-2),
    dict(i=35.64, o=36.64, z=1.00, cx=.50, cy=.46, look="mono",   dx=8,  dy=0),
    dict(i=36.64, o=38.72, z=1.46, cx=.55, cy=.40, look="mono",   dx=-6, dy=2),
    dict(i=38.72, o=40.40, z=1.00, cx=.50, cy=.46, look="normal", dx=7,  dy=-2),
    dict(i=40.40, o=41.00, z=1.62, cx=.56, cy=.38, look="punch",  dx=0,  dy=0),
    dict(i=41.00, o=43.30, z=1.00, cx=.50, cy=.46, look="normal", dx=-8, dy=1),
    dict(i=43.30, o=44.80, z=1.40, cx=.55, cy=.40, look="glitch", dx=5,  dy=0, shake=True),
    dict(i=44.80, o=46.48, z=1.00, cx=.50, cy=.46, look="mono",   dx=-6, dy=2),
    dict(i=46.48, o=47.56, z=1.98, cx=.56, cy=.34, look="glitch", dx=0,  dy=0, shake=True),
    dict(i=47.56, o=48.68, z=1.45, cx=.55, cy=.40, look="punch",  dx=4,  dy=-2),
    dict(i=48.68, o=49.68, z=1.00, cx=.50, cy=.45, look="red",    dx=-5, dy=0),
    dict(i=49.68, o=50.32, z=1.60, cx=.55, cy=.39, look="normal", dx=3,  dy=2),
    dict(i=50.32, o=52.12, z=1.00, cx=.50, cy=.46, look="normal", dx=-7, dy=0, flip=True),
    dict(i=52.12, o=53.36, z=1.34, cx=.55, cy=.41, look="punch",  dx=5,  dy=-3),
]

# ----------------------------------------------------------------- captions
# w = [first, last] ASR word index (inclusive).  anchor: upper|center|lower|bottom
# lines = optional explicit line splits, else auto even split
# emph = word indices shown in red, script = word indices shown in the marker script
SCREENS = [
    dict(w=[0, 4],  anchor="lower",  lines=[[0, 2], [3, 4]], emph=[4], big=[3]),
    dict(w=[5, 8],  anchor="center", lines=[[5, 6], [7, 8]], emph=[7, 8]),
    dict(w=[9, 14], anchor="center", lines=[[9, 11], [12, 14]], script=[11]),
    dict(w=[15, 19], anchor="upper", lines=[[15, 17], [18, 19]], emph=[18, 19]),
    dict(w=[20, 28], anchor="center", lines=[[20, 24], [25, 28]], emph=[28]),
    dict(w=[29, 34], anchor="lower", lines=[[29, 33], [34, 34]], emph=[33, 34]),
    dict(w=[35, 38], anchor="center", lines=[[35, 37], [38, 38]]),
    dict(w=[39, 43], anchor="upper", lines=[[39, 43]], small=True),
    dict(w=[44, 49], anchor="center", lines=[[44, 46], [47, 49]], script=[49]),
    dict(w=[50, 58], anchor="center", lines=[[50, 55], [56, 58]], emph=[56, 57, 58]),
    dict(w=[59, 64], anchor="center", lines=[[59, 62], [63, 64]], emph=[63, 64]),
    dict(w=[65, 68], anchor="center", lines=[[65, 66], [67, 68]]),
    dict(w=[69, 75], anchor="lower", lines=[[69, 73], [74, 75]], emph=[74, 75]),
    dict(w=[76, 81], anchor="center", lines=[[76, 78], [79, 80], [81, 81]], emph=[79]),
    dict(w=[82, 85], anchor="center", lines=[[82, 83], [84, 85]], emph=[84]),
    dict(w=[86, 90], anchor="lower", lines=[[86, 88], [89, 90]], emph=[89, 90]),
    dict(w=[91, 94], anchor="center", lines=[[91, 93], [94, 94]]),
    dict(w=[100, 103], anchor="center", lines=[[100, 102], [103, 103]]),
    dict(w=[104, 107], anchor="lower", lines=[[104, 105], [106, 107]], emph=[107]),
    dict(w=[108, 111], anchor="center", lines=[[108, 110], [111, 111]], emph=[111]),
    dict(w=[112, 116], anchor="center", lines=[[112, 115], [116, 116]]),
    dict(w=[117, 120], anchor="center", lines=[[117, 118], [119, 120]], emph=[119, 120]),
    dict(w=[121, 124], anchor="center", lines=[[121, 123], [124, 124]]),
    dict(w=[125, 131], anchor="center", lines=[[125, 129], [130, 131]], emph=[130, 131]),
    dict(w=[132, 138], anchor="lower", lines=[[132, 135], [136, 138]]),
    dict(w=[139, 148], anchor="center", lines=[[139, 142], [143, 145], [146, 148]]),
    dict(w=[149, 151], anchor="center", lines=[[149, 150], [151, 151]], emph=[149, 150, 151], big=[151]),
    dict(w=[152, 158], anchor="lower", lines=[[152, 154], [155, 158]]),
    dict(w=[159, 162], anchor="center", lines=[[159, 161], [162, 162]], emph=[159, 160, 161, 162]),
    dict(w=[167, 169], anchor="center", lines=[[167, 168], [169, 169]], emph=[169]),
    dict(w=[170, 172], anchor="center", lines=[[170, 171], [172, 172]], emph=[172]),
    dict(w=[173, 177], anchor="lower", lines=[[173, 174], [175, 177]], emph=[175, 176, 177]),
    dict(w=[178, 183], anchor="center", lines=[[178, 180], [181, 183]]),
]

# ----------------------------------------------------------------- full-frame cards
CARDS = [
    dict(id="open",  t0=-PREROLL, t1=0.0, kind="red",
         lines=[["TWO", "STOCKS"], ["SOLD"]], emph=["SOLD"],
         kick="COLD OPEN", footer="A MASSIVE LOSS"),
    dict(id="social", t0=4.42, t1=5.55, kind="red",
         lines=[["SOCIAL"], ["MEDIA"]], emph=["MEDIA"],
         kick="CHAPTER 01", footer="THE HIGHLIGHT REEL", reveal="stack"),
    dict(id="rain",  t0=13.02, t1=14.10, kind="black",
         lines=[["NO", "SUNSHINE"], ["NO", "RAINBOWS"]], script=["RAINBOWS"],
         kick="THE TRUTH", footer="MARKETS ARE NOT A MONTAGE", reveal="stack"),
    dict(id="fine",  t0=18.05, t1=19.20, kind="red",
         lines=[["PERFECTLY"], ["FINE."]], script=["FINE."],
         kick="SAID IT", footer="LOSING IS PART OF THE PROCESS", reveal="stack"),
    dict(id="weak",  t0=26.95, t1=27.95, kind="black",
         lines=[["FUNDAMENTAL"], ["WEAKNESS"]], emph=["WEAKNESS"],
         kick="THE FILTER", footer="THE ONLY REASON TO SELL", reveal="stack"),
    dict(id="even",  t0=36.70, t1=37.90, kind="red",
         lines=[["GET"], ["EVEN?"]], emph=["EVEN?"],
         kick="THE TRAP", footer="THE MOST EXPENSIVE WORDS IN INVESTING", reveal="stack"),
    dict(id="gone",  t0=47.62, t1=48.62, kind="black",
         lines=[["THE", "MONEY"], ["IS", "GONE"]], emph=["GONE"],
         kick="NO REFUNDS", footer="THE MARKET KEEPS NO RECEIPTS", reveal="stack"),
    dict(id="end",   t0=53.36, t1=53.36 + ENDCARD, kind="end",
         lines=[["MOVE", "ON."]], script=["with your life."],
         kick="THAT'S THE WHOLE GAME", footer="FOLLOW  •  SAVE  •  SHARE"),
]

# ----------------------------------------------------------------- graphics (charts / stamps)
GRAPHICS = [
    dict(type="chart_down", t0=14.55, t1=16.00, x=.5, y=.86, w=.80),
    dict(type="stamp_cut",  t0=79.0, t1=79.0),      # placeholder, unused
    dict(type="chart_swap", t0=29.70, t1=32.00),
    dict(type="arrow_down", t0=22.80, t1=24.50),
    dict(type="ticker",     t0=44.85, t1=46.42),
    dict(type="chart_entry", t0=41.05, t1=43.28),
    dict(type="divider",    t0=43.30, t1=44.80),
]

FLASHES = [
    dict(t=1.20, dur=0.10, color=WHITE, a=210),
    dict(t=2.32, dur=0.07, color=WHITE, a=150),
    dict(t=13.00, dur=0.10, color=RED,   a=190),
    dict(t=18.05, dur=0.08, color=WHITE, a=160),
    dict(t=22.74, dur=0.09, color=WHITE, a=170),
    dict(t=33.80, dur=0.10, color=RED,   a=200),
    dict(t=36.70, dur=0.09, color=WHITE, a=180),
    dict(t=43.30, dur=0.12, color=WHITE, a=230),
    dict(t=46.48, dur=0.12, color=WHITE, a=230),
    dict(t=47.56, dur=0.08, color=RED,   a=200),
]

# ----------------------------------------------------------------- sfx
SFX_DIR = "/home/user/work/sfx/SFX-Creator-Kit/WAV"
SFX = [
    # cold open
    dict(t=-PREROLL, f="Risers/c02_sharp.wav",            g=-9,  pan=0.0),
    dict(t=-0.55,    f="Hits/h08_shatter.wav",            g=-11, pan=0.0),
    dict(t=0.00,     f="Hits/c04_hit.wav",                g=-4,  pan=0.0, cut=True),
    dict(t=0.00,     f="Hits/c05_sub.wav",                g=-5,  pan=0.0),
    # cuts
    dict(t=1.20,  f="Moves/re01_a13_whoosh.wav", g=-15, pan=-0.35),
    dict(t=2.32,  f="Moves/nf18_a13_whoosh.wav", g=-14, pan=0.35),
    dict(t=4.24,  f="Moves/whoosh.wav",          g=-16, pan=-0.3),
    dict(t=4.42,  f="Hits/re01_c02_hero.wav",    g=-10, pan=0.0),
    dict(t=6.78,  f="Moves/c07_pass.wav",        g=-16, pan=0.3),
    dict(t=8.70,  f="Moves/b09_swish.wav",       g=-17, pan=-0.3),
    dict(t=9.55,  f="Moves/c07_pass.wav",        g=-17, pan=0.3),
    dict(t=11.82, f="Moves/whoosh.wav",          g=-16, pan=-0.3),
    dict(t=12.95, f="Hits/h18_fold.wav",         g=-14, pan=0.0),
    dict(t=13.02, f="Hits/c04_hit.wav",          g=-8,  pan=0.0),
    dict(t=14.48, f="Moves/whoosh.wav",          g=-16, pan=0.3),
    dict(t=16.42, f="Moves/b21_wipe.wav",        g=-15, pan=-0.3),
    dict(t=17.48, f="Moves/whoosh.wav",          g=-16, pan=0.3),
    dict(t=18.05, f="Hits/re01_c02_hero.wav",    g=-11, pan=0.0),
    dict(t=20.02, f="Moves/c07_pass.wav",        g=-16, pan=-0.3),
    dict(t=21.48, f="Moves/whoosh.wav",          g=-16, pan=0.3),
    dict(t=22.74, f="Moves/h22_tunnel.wav",      g=-10, pan=0.0),
    dict(t=23.60, f="Moves/b09_swish.wav",       g=-16, pan=-0.3),
    dict(t=25.06, f="Moves/whoosh.wav",          g=-16, pan=0.3),
    dict(t=26.20, f="Hits/h18_fold.wav",         g=-14, pan=0.0),
    dict(t=26.95, f="Hits/c04_hit.wav",          g=-9,  pan=0.0),
    dict(t=27.70, f="Moves/c07_pass.wav",        g=-16, pan=-0.3),
    dict(t=29.60, f="Moves/re01_a13_whoosh.wav", g=-14, pan=0.3),
    dict(t=31.30, f="Moves/b21_wipe.wav",        g=-15, pan=-0.3),
    dict(t=32.44, f="Moves/whoosh.wav",          g=-16, pan=0.3),
    dict(t=33.80, f="Hits/c04_hit.wav",          g=-8,  pan=0.0),
    dict(t=33.80, f="Hits/c05_sub.wav",          g=-12, pan=0.0),
    dict(t=35.64, f="Moves/whoosh.wav",          g=-16, pan=-0.3),
    dict(t=36.64, f="Moves/c07_pass.wav",        g=-16, pan=0.3),
    dict(t=36.70, f="Hits/re01_c02_hero.wav",    g=-10, pan=0.0),
    dict(t=38.72, f="Moves/whoosh.wav",          g=-16, pan=-0.3),
    dict(t=40.40, f="Hits/h12_stop.wav",         g=-13, pan=0.0),
    dict(t=41.00, f="Moves/b09_swish.wav",       g=-16, pan=0.3),
    dict(t=43.30, f="Hits/h10_blast.wav",        g=-4,  pan=0.0, cut=True),
    dict(t=43.30, f="Hits/c05_sub.wav",          g=-4,  pan=0.0),
    dict(t=44.80, f="Moves/whoosh.wav",          g=-15, pan=-0.3),
    dict(t=46.48, f="Hits/h10_blast.wav",        g=-4,  pan=0.0, cut=True),
    dict(t=46.48, f="Hits/c05_sub.wav",          g=-4,  pan=0.0),
    dict(t=47.56, f="Moves/h22_tunnel.wav",      g=-10, pan=0.0),
    dict(t=47.62, f="Hits/c04_hit.wav",          g=-8,  pan=0.0),
    dict(t=48.68, f="Moves/whoosh.wav",          g=-15, pan=0.3),
    dict(t=49.68, f="Hits/h18_fold.wav",         g=-13, pan=0.0),
    dict(t=50.32, f="Moves/re01_a13_whoosh.wav", g=-14, pan=-0.3),
    dict(t=52.12, f="Hits/re01_c02_hero.wav",    g=-11, pan=0.0),
    dict(t=53.36, f="Risers/c09_cinema.wav",     g=-9,  pan=0.0),
    dict(t=53.90, f="Hits/h06_vault.wav",        g=-8,  pan=0.0),
]

# word-level pops
POP_FILES = ["UI/b19_snap.wav", "Type/b11_snaps.wav", "Type/b01_beeps.wav",
             "New Floors/nf36_b09_cut.wav", "UI/re01_a06_toggle.wav",
             "New Floors/nf39_b09_cut.wav", "UI/re01_b03_beep.wav"]


def dump(path):
    json.dump(dict(segments=SEGMENTS, screens=SCREENS, cards=CARDS, graphics=GRAPHICS,
                   flashes=FLASHES, sfx=SFX, preroll=PREROLL, endcard=ENDCARD,
                   fps=FPS, w=W, h=H), open(path, "w"), indent=1)


if __name__ == "__main__":
    dump("/home/user/work/proj/plan.json")
    print("segments", len(SEGMENTS), "screens", len(SCREENS), "cards", len(CARDS),
          "sfx", len(SFX),
          "speech", round(sum(s["o"] - s["i"] for s in SEGMENTS), 2))
