# The 10 mandatory effects — recipes

**User rule (locked):** all ten appear in every delivered video, **whether or not the reference has
them**. The reference decides the *clock, grade and type*; these ten are added on top.

Machine-readable manifest: `effects.json` (ids, layers, default durations, SFX pairing, "never here"
notes). Gate: `reference_match.py check-effects effects-plan.json` — fails if any is missing, too
close to another, on the face, or colliding with a caption.

| # | Effect | Layer | Default | SFX (from the library) |
|---|---|---|---|---|
| 01 | Teal Silhouette | grade | 15 f | `impact-bass-1.mp3` |
| 02 | Comic Bubble | overlay (text) | 45 f | `pop.mp3` |
| 03 | Negative Flash | transition | 3 f | `glitch-1.mp3` |
| 04 | Tracking Box | overlay | 60 f | `click.mp3` |
| 05 | Comic Panels | cutaway | 40 f | `whoosh-short.mp3` |
| 06 | Newspaper | cutaway | 45 f | `whoosh-cinematic.mp3` |
| 07 | Marker Circle | overlay | 50 f | `click-soft.mp3` |
| 08 | Sign Behind Her | overlay (depth) | 75 f | `sparkle.mp3` (+2 f late) |
| 09 | Neon Script | overlay (text) | 55 f | `chime.mp3` |
| 10 | Whip Blur | transition | 6 f | `whoosh.mp3` (−1 f early) |

SFX names are from `skills/media-use/audio/assets/sfx/`; **the user's own files in `assets/sfx/` win**
(same file name = theirs is used). Never substitute a sound from the reference video.

---

## Placement — the density guard

Ten effects in a 12-second vertical clip is noise, and noise is what makes an edit look cheap. The
rule is **not** "drop some" — it is "place them so each one lands":

- **≥ 2.5 s between effects**; never two at the same frame, unless they belong to one moment and sit
  on **different layers** (`check-effects --allow-pairs`).
- **Never on the face**, and never in the caption band while a caption is up. The validator fails
  both.
- **Effect order that reads well** (not the numeric order): `10 whip-blur` on a scene snap →
  `01 teal-silhouette` as the act break → `06 newspaper` for the announcement → `02 comic-bubble`
  when a line is spoken → `07 marker-circle` on the key word → `04 tracking-box` on the proof →
  `05 comic-panels` for the 1-2-3 → `09 neon-script` for the closing line → `03 negative-flash` on
  the hardest cut → `08 sign-behind-her` on the payoff.
- **Runtime under ~25 s?** Pair, do not drop: `whip-blur + negative-flash` on one cut,
  `marker-circle + comic-bubble` on one word, `teal-silhouette + newspaper` as one act break
  (different layers → `--allow-pairs`).

Fill this during Phase 4 and keep it next to the EDL as `effects-plan.json`:

```json
{"fps": 30,
 "duration_s": 34,
 "captions": [{"in": 0.0, "out": 6.0}, {"in": 12.0, "out": 18.0}],
 "uses": [{"effect": "whip-blur", "t": 3.2, "frames": 6, "face_overlap": false}]}
```

---

## How every effect is built (the shared method)

1. **As a layer, never baked in.** Text/graphic effects render to **alpha** (WebM VP9 or ProRes 4444)
   with `skills/lower-thirds/scripts/render.mjs`, or as an HTML scene via `skills/hyperframes`
   (`npx hyperframes render`). Frame-level effects (01, 03, 10) are applied to the shot before
   compositing. That way an effect can be re-timed or removed without re-cutting the film.
2. **Over the cut, on the frame event.** Every effect is placed at a frame, not "around 3 seconds".
   That frame goes into the EDL's event list, and the SFX cue is tied to it.
3. **Face-safe by construction.** The effect's own bounding box is checked against the face boxes
   (`scripts/caption_placement.py` prints the face-free zones); if it cannot fit, change the layout
   for that shot, do not shrink it onto the face.
4. **Seekable and deterministic.** HyperFrames rule: no `Math.random()`, no JS timers, no Web Audio
   analysis — seed everything, or the render will not match frame for frame.

---

## Without a browser (the layer fallback)

Five of the ten (02, 05, 06, 07, 09) are drawn layers whose default home is HTML/CSS. A Chromium is
not always there: on a rootless box it fails with `libnspr4.so` and there is no way to install the
missing system libraries. **The effects still have to appear** — so the same layers are drawn with
Pillow and composited with `ffmpeg`:

```bash
./scripts/install-media-tools.sh --with-python     # ffmpeg + ffprobe + pillow/opencv, no root
PY=~/.local/media-tools/venv/bin/python
$PY workflows/reference-match/scripts/render_effects.py \
    --size 1080x1920 --out build/layers \
    --faces build/faces.json \                     # keeps the bubble off the face
    --band 0.646,0.745 \                            # caption band, from caption_placement.py
    --bubble-text "Wait — it works?" --neon-text "make it real" \
    --headline "She matched the whole reel in one pass"
```

It writes `02-comic-bubble.png`, `05-comic-panels.png` + `05-holes.json`, `06-newspaper.png`,
`07-marker-circle.png`, `09-neon-script.png` + `09-neon-plate.png`, and two placement sidecars
(`02-bubble-placement.json`, `09-neon-placement.json`) that the EDL records. `only=<name>` renders a
subset; `selftest` checks the geometry (including "the bubble clears the face box");

Composite them like any other layer. Every window below is verified by
`workflows/reference-match/tests/ffmpeg-recipes.sh` (which asserts the layer lands **inside** its
window and does **not** change the frame outside it):

```bash
# 02 / 06 / 07 — one overlay, timed by frame
ffmpeg -i cut.mp4 -loop 1 -i build/layers/06-newspaper.png -filter_complex \
  "[0:v][1:v]overlay=0:0:enable='between(t,12.4,13.9)'[v]" -map "[v]" out.mp4

# 09 — the plate first, the glowing line on top
ffmpeg -i cut.mp4 -loop 1 -i build/layers/09-neon-plate.png -loop 1 -i build/layers/09-neon-script.png \
  -filter_complex "[0:v][1:v]overlay=0:0:enable='between(t,8.0,9.8)'[p];\
                   [p][2:v]overlay=0:0:enable='between(t,8.0,9.8)'[v]" -map "[v]" out.mp4

# 05 — two beats of the cut go into the page's holes, then the page is laid back on top
ffmpeg -i cut.mp4 -loop 1 -i build/layers/05-comic-panels.png -filter_complex \
  "[0:v]split=3[base][s1][s2];\
   [s1]crop=iw*0.88:788:iw*0.06:0,scale=946:788,format=rgba,pad=1080:1920:67:153:color=0x00000000[c1];\
   [s2]crop=iw*0.88:788:iw*0.06:ih*0.14,setpts=PTS-STARTPTS-0.35/TB,scale=946:788,format=rgba,pad=1080:1920:67:1036:color=0x00000000[c2];\
   [base][c1]overlay=0:0:enable='between(t,4.0,5.4)'[m1];\
   [m1][c2]overlay=0:0:enable='between(t,4.0,5.4)'[m2];\
   [m2][1:v]overlay=0:0:enable='between(t,4.0,5.4)'[v]" -map "[v]" out.mp4
```

Read the hole geometry from `05-holes.json` (`x`, `y`, `w`, `h`), never hard-code it: the layout is
derived from the frame size. The second panel is time-shifted and framed lower on purpose — two
identical panels look like a mistake.

**What this path does not fix** (state it, do not hide it):

- **Fonts.** Without a browser, the script face falls back to DejaVu Serif Italic, so 09 reads
  elegant rather than handwritten. Drop a real script `.ttf` into `assets/fonts/` and add it to
  `FONT_CANDIDATES` for the intended look.
- **08 Sign Behind Her still needs a real matte.** Neither path removes the subject. Options:
  `media-use generate --type cutout` (needs the API), or `opencv` GrabCut from the venv with a
  hand-drawn seed box — usable on a still, not on a moving shot with hair.
- **04 Tracking Box** tracks with `scripts/auto_track.py` (opencv), so it works without a browser;
  the boxes are drawn by `ffmpeg drawbox`, not by HTML.
- These layers are stills. Any animation beyond a window (pop, slide, parallax) is added with
  `ffmpeg` expressions (`scale`/`x`/`y` driven by `t`), not with CSS keyframes.

---

## 01 · Teal Silhouette

**Look:** the shot goes cold teal, black-and-teal duotone, with a thin bright rim where edges face
the light. Subject reads as a silhouette against a teal haze.
**When:** a section turn, a beat drop, the moment before the payoff. Never on the hook's first 1.5 s.

```bash
# duotone + rim light, 15 frames (0.5 s) from t=12.4
ffmpeg -i shot.mp4 -vf "\
format=gray,eq=contrast=1.3:brightness=-0.05,\
lutrgb=r='clip(6+val*0.16,0,255)':g='clip(26+val*0.80,0,255)':b='clip(48+val*1.00,0,255)',\
split[base][edge];\
[edge]edgedetect=low=0.08:high=0.26,negate,gblur=sigma=1.6[rim];\
[base][rim]blend=all_mode=screen:all_opacity=0.55" \
  -t 0.5 -c:v libx264 -crf 18 -pix_fmt yuv420p fx-teal.mp4
```

- Params: rim strength `all_opacity` 0.4–0.7; teal hue by shifting the `b`/`g` coefficients; keep the
  original's grain (do **not** add the de-AI grain twice).
- SFX: `impact-bass-1.mp3` on the first frame of the effect.
- Craft: if the raw is already cool/teal, this effect is invisible — then dip the temperature the
  other way first (`colorbalance=bs=-0.1`) and let the effect be a *release*, not a repeat.

## 02 · Comic Bubble

**Look:** hand-drawn speech/thought bubble, thick ink border, slightly rotated, tail pointing toward
the speaker but never touching the mouth.
**When:** a line that would be dull as a caption, or a thought the character does not say.

```html
<div class="bubble" id="b1">Wait — it works?</div>
<style>
.bubble{position:absolute;right:64px;top:300px;max-width:620px;padding:34px 40px;
  background:#fffdf5;border:7px solid #14110f;border-radius:42px;
  font:700 64px/1.1 "Comic Neue","Comic Sans MS",sans-serif;color:#14110f;
  box-shadow:10px 12px 0 rgba(20,17,15,.9);transform:rotate(-3deg)}
.bubble::after{content:"";position:absolute;left:80px;bottom:-46px;width:0;height:0;
  border:26px solid transparent;border-top-color:#14110f;transform:rotate(8deg)}
</style>
<script>tl.from("#b1",{scale:.6,rotate:-9,opacity:0,duration:.32,ease:"back.out(2.2)"},0)</script>
```

- Params: place it **beside** the face box (left or right), tail length ≤ 60 px, one bubble at a time,
  max 6 words. If the tail would cross the face, drop the tail (`::after` off) — a capless bubble
  still reads.
- Face-safe by construction: `render_effects.py` chooses right → left → narrower → below → above
  against the measured face boxes, and writes the decision to `02-bubble-placement.json`. Record that
  box in the EDL; `check-effects` compares it with the face boxes. A bubble that cannot clear the
  face is a **layout change**, not a smaller bubble on the cheek.
- Export alpha: `node skills/lower-thirds/scripts/render.mjs` (WebM/ProRes 4444), or render the whole
  scene with HyperFrames.
- SFX: `pop.mp3` exactly on the pop frame (1 cue, no tail).

## 03 · Negative Flash

**Look:** 2–3 frames of inverted picture with a small exposure lift. Reads as a camera flash, not a
glitch filter.
**When:** one hard cut that needs a jolt. Never twice inside 3 s, never more than 3 frames.

```bash
# burn it into the cut (frames 83-85 at 30 fps): the flash is a NEGATED COPY overlaid
ffmpeg -i cut.mp4 -filter_complex "\
[0:v]split=2[base][neg];\
[neg]negate,eq=brightness=0.04:contrast=1.12[flash];\
[base][flash]overlay=enable='between(n,83,85)'[v]" \
  -map "[v]" -c:v libx264 -crf 18 -pix_fmt yuv420p cut-flash.mp4
```

> **Do not write `negate:enable='between(...)'`.** `negate` has no timeline support, and ffmpeg
> answers "No such filter: 'negate:enable'" — verified by `tests/ffmpeg-recipes.sh`, which keeps this
> exact mistake from coming back. `overlay` does support `enable`, hence the split-and-overlay form.

- Craft: put the flash so the **cut lands inside it** (flash starts 1 frame before the cut), then the
  incoming shot appears "after the flash" — that is what makes it feel like an event.
- SFX: `glitch-1.mp3` on the first flash frame; trim the tail so it does not run into dialogue.

## 04 · Tracking Box

**Look:** four corner brackets that lock onto a detail, a small label chip, brackets breathe very
slightly. Not a full rectangle outline.
**When:** a product, a number, a hand action the viewer must find.

```html
<div class="track" id="tk">SPF 50</div>
<style>
.track{position:absolute;left:0;top:0;width:0;height:0;
  border:6px solid #37f5c1;border-radius:14px;
  box-shadow:0 0 0 2px rgba(0,0,0,.35) inset,0 0 22px rgba(55,245,193,.45);
  clip-path:polygon(0 0,34% 0,34% 6px,6px 6px,6px 34%,0 34%,0 100%,34% 100%,34% calc(100% - 6px),
  6px calc(100% - 6px),6px 66%,0 66%,100% 100%,100% 66%,calc(100% - 6px) 66%,calc(100% - 6px) calc(100% - 6px),
  66% calc(100% - 6px),66% 100%,100% 100%,100% 0,66% 0,66% 6px,calc(100% - 6px) 6px,calc(100% - 6px) 34%,100% 34%)}
</style>
<script>
// keyframes from tracking.json: [{t,x,y,w,h}, ...] measured per shot (or from a tracker)
tl.set("#tk",{x:412,y:980,width:250,height:190},0)
  .to("#tk",{x:430,y:1010,width:262,height:198,duration:.4,ease:"power2.out"},0.6);
</script>
```

- Source of the numbers: **measure them, do not type them.** `scripts/auto_track.py` follows the
  detail with opencv and emits both the keyframes and a ready `drawbox` chain:

  ```bash
  PY=~/.local/media-tools/venv/bin/python
  $PY workflows/reference-match/scripts/auto_track.py --video shot.mp4 \
      --box 380,330,320,320 --min-score 0.55 -o work/track.json --emit-drawbox work/track.filter
  ffmpeg -i shot.mp4 -vf "$(cat work/track.filter)" -c:v libx264 -crf 18 shot-04.mp4
  ```

  It reports `held_frames`: frames where the match score fell, which it leaves undrawn rather than
  inventing a position — check that number before you trust the box. Where the subject barely moves,
  a single static `drawbox` with `enable='between(t,a,b)'` is enough and costs nothing.
- **Never** box the head. Box the detail; if the detail is on the face (eyes, lips), circle it with
  **07 marker-circle** instead — a box on a face reads as surveillance.
- SFX: `click.mp3` once at lock-on (not on the label).

## 05 · Comic Panels

Layer file: `05-comic-panels.png` + `05-holes.json` (the transparent holes and where the footage
goes). Composite command: §"Without a browser".

**Look:** the frame becomes a comic page: 2–3 panels with white gutters, halftone, a caption plate
under each panel.
**When:** a sequence (before/after, step 1-2-3), three reactions, or compressing three shots into one
beat. Hide captions for its frames — the layout owns the frame.

```html
<div class="page">
  <div class="panel p1"><video src="s1.mp4" muted playsinline></video><i>STEP 1</i></div>
  <div class="panel p2"><video src="s2.mp4" muted playsinline></video><i>STEP 2</i></div>
</div>
<style>
.page{position:absolute;inset:0;background:#f7f4ec;display:grid;grid-template-columns:1fr 1fr;
  gap:18px;padding:18px}
.panel{position:relative;overflow:hidden;border:8px solid #14110f;background:#000}
.panel video{width:100%;height:100%;object-fit:cover;filter:grayscale(.15) contrast(1.08)}
.panel::after{content:"";position:absolute;inset:0;pointer-events:none;
  background-image:radial-gradient(circle,#000 0.9px,transparent 1.1px);background-size:4px 4px;
  opacity:.18;mix-blend-mode:multiply}
.panel i{position:absolute;left:0;right:0;bottom:0;padding:10px 14px;background:#f7f4ec;
  font:800 30px/1.1 "Anton",Impact,sans-serif;letter-spacing:.06em}
</style>
```

- ffmpeg fallback (no HyperFrames): crop each source to the panel aspect, `scale`, `pad` with white,
  then `hstack`/`vstack`, and add a 8 px black inner border with `drawbox`.
- SFX: `whoosh-short.mp3` as the panels land (one hit, not per panel).

## 06 · Newspaper

Layer file: `06-newspaper.png` (masthead, rules, headline, two body columns, paper grain).

**Look:** a printed front page — off-white paper, masthead, serif headline, rules, 2-column body,
halftone photo. Slight paper texture, a 1 px ink-bleed.
**When:** news, a launch, a big number, a "the press said" moment. Good as a hook frame.

```html
<section class="paper">
  <header>THE DAILY CUT</header>
  <h1 id="nh">She edited the whole reel in one prompt</h1>
  <div class="cols"><p>…</p><p>…</p></div>
</section>
<style>
.paper{position:absolute;inset:40px;background:#f4f1e8;color:#17140f;padding:38px 44px;
  box-shadow:0 24px 60px rgba(0,0,0,.45);
  background-image:repeating-linear-gradient(0deg,rgba(0,0,0,.035) 0 1px,transparent 1px 3px)}
.paper header{font:900 26px/1 Georgia,serif;letter-spacing:.34em;text-align:center;
  border-bottom:3px double #17140f;padding-bottom:12px}
.paper h1{font:900 62px/1.02 "Playfair Display",Georgia,serif;margin:18px 0 12px}
.paper .cols{columns:2;column-gap:26px;column-rule:1px solid #17140f55;font:400 19px/1.35 Georgia,serif}
</style>
<script>tl.from(".paper",{yPercent:6,opacity:0,filter:"blur(6px)",duration:.34,ease:"power3.out"},0)
        .from("#nh",{y:24,opacity:0,duration:.3},0.16)</script>
```

- Craft: the headline must be **the line the video actually says** — a newspaper with filler text is
  the fastest way to look fake. Two lines max; let the paper be off-white (`#f4f1e8`), not `#fff`.
- Never a real brand masthead or a real person's name without approval.
- SFX: `whoosh-cinematic.mp3` as the page lands.

## 07 · Marker Circle

Layer file: `07-marker-circle.png`, drawn from the caption band so it circles the words, never the
face.

**Look:** a hand-drawn ellipse drawn around a word or a detail, in marker yellow or red, slightly
imperfect, drawn on over ~0.35 s.
**When:** the one word that carries the sentence. Also the face-safe replacement when the detail you want to track is *on* the
face.

```html
<svg class="marker" viewBox="0 0 400 160" preserveAspectRatio="none">
  <ellipse id="mk" cx="200" cy="80" rx="188" ry="72" fill="none"
           stroke="#ffd400" stroke-width="9" stroke-linecap="round"
           stroke-dasharray="900" stroke-dashoffset="900"
           transform="rotate(-2 200 80)"/>
</svg>
<script>tl.to("#mk",{strokeDashoffset:0,duration:.36,ease:"power1.inOut"},0.1)</script>
```

- This is the "Circle" mode from `skills/hyperframes/references/features.md` §Marker-Style
  Highlighting — same recipe family as highlight / burst / scribble / sketchout. Use those siblings
  when the reference uses them instead of a circle.
- Params: stroke 8–10 px, `rx/ry` 5–8 % larger than the ink box of the text, rotation −3…+3°.
  Redraw a second, offset pass at 40 % opacity for the double-stroke hand look.
- SFX: `click-soft.mp3` at draw start (a marker squeak is not in the library — do not fake one).

## 08 · Sign Behind Her

**Look:** a sign, name, price or logo that sits **behind** the subject in depth — the subject's
shoulder/hair occludes it, and it parallaxes slightly when the camera moves.
**When:** a claim or a name that should feel like it is in the room. The most "expensive" looking of
the ten when the matte is clean.

```bash
# 1. real matte of the subject (never hand-drawn)
npx hyperframes media-use generate --type cutout --video shot.mp4 --out shot-cutout.webm
```

```html
<div class="depth">
  <div class="plate"></div>                 <!-- background, plate/blur/brand colour -->
  <div class="sign" id="sg">₹1,299</div>     <!-- sits between plate and subject -->
  <video class="subject" src="shot-cutout.webm" muted playsinline></video>
</div>
<style>
.depth{position:absolute;inset:0;overflow:hidden}
.plate{position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 30%,#1b2b45,#070b12)}
.sign{position:absolute;right:90px;top:38%;font:900 96px/1 "Bebas Neue",Impact,sans-serif;
  color:#f4d06f;letter-spacing:.04em;text-shadow:0 10px 34px rgba(0,0,0,.6);z-index:2}
.subject{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:3}
</style>
<script>// parallax: the sign moves opposite the camera push, the cutout stays
tl.fromTo("#sg",{x:26,scale:1.04},{x:-14,scale:1,duration:2.4,ease:"none"},0)</script>
```

- Prerequisite: a clean cutout. If the matte edge crawls (hair, motion blur), do **not** ship the
  effect — a bad cutout looks worse than no effect. Fix: re-cut with a stiller moment, or use
  `--type cutout` again on the stiller take.
- Params: sign 15–30 % behind in scale, parallax 10–40 px over the shot, blur the plate 6–10 px so
  the sign reads as the sharpest thing behind the subject.
- SFX: `sparkle.mp3`, +2 frames after the sign lands (a shimmer, not a hit).

## 09 · Neon Script

Layer files: `09-neon-plate.png` (the dark plate it needs to read) then `09-neon-script.png` (the
glowing line), placed by `09-neon-placement.json` in the largest face-free band.

**Look:** cursive neon handwriting, glowing tube, flickers on in 2–3 steps, hums.
**When:** a short emotional line, a brand line, a chapter title. Reads best over a dark plate.

```html
<div class="neon-wrap"><span class="neon" id="nn">make it real</span></div>
<style>
.neon-wrap{position:absolute;inset:0;display:grid;place-items:center;
  background:radial-gradient(70% 55% at 50% 50%,rgba(0,0,0,.72),rgba(0,0,0,.35))}
.neon{font:400 104px/1.1 "Great Vibes","Segoe Script",cursive;color:#fff;
  text-shadow:0 0 4px #fff,0 0 12px #7af9ff,0 0 28px #2ad4ff,0 0 58px #0aa6e0}
</style>
<style>
@keyframes flick{0%{opacity:0}8%{opacity:.7}12%{opacity:.15}20%{opacity:1}26%{opacity:.35}34%{opacity:1}}
.neon{animation:flick .9s steps(1,end) both}
</style>
```

- Deterministic version (HyperFrames requirement): drive the same flicker with GSAP keyframes
  (`tl.to("#nn",{opacity:1,duration:.06},0).to(...,{opacity:.2,...})`) instead of CSS `animation`,
  so seeking any frame gives the same picture.
- Params: 3–4 glow layers, script font must be a **bundled** font (`assets/fonts/`) or a Google font
  dropped in; never rely on a system cursive.
- Face-safe: default to the upper third or a dark plate; if the face is in the centre, place the line
  below the chin or over the chest.
- SFX: `chime.mp3` as the tube settles (after the flicker), not on frame 1.

## 10 · Whip Blur

**Look:** a fast pan so hard the frame smears; the cut happens inside the smear.
**When:** a scene snap, a list turning over, an energy beat. Wrong on a soft emotional beat.

```html
<style>.shot{position:absolute;inset:0;will-change:transform,filter}</style>
<script>
// outgoing shot whips left, incoming arrives from the right; both blurred while fast
tl.to("#shotA",{xPercent:-118,filter:"blur(26px)",duration:.19,ease:"power2.in"},cutAt-0.19)
  .fromTo("#shotB",{xPercent:118,filter:"blur(26px)"},{xPercent:0,filter:"blur(0px)",
    duration:.19,ease:"power2.out"},cutAt)
</script>
```

- ffmpeg version, when the cut is already locked: 3 frames of `boxblur=luma_radius=22` + a horizontal
  `crop` slide on both sides of the cut, then the cut itself.
- Params: 0.16–0.22 s total, blur 20–30 px, direction matching the reference's camera move (if the
  reference pans right, whip right).
- The blur must be **directionally consistent** with the pan; a symmetric blur with no movement reads
  as a rendering error.
- SFX: `whoosh.mp3` **−1 frame** before the cut so the transient lands with the smear, not after it.

---

## QC for all ten

```bash
python3 workflows/reference-match/reference_match.py check-effects effects-plan.json   # exit 1 = fix
python3 workflows/reference-match/scripts/caption_placement.py --size 1080x1920 --faces faces.json
python3 workflows/reference-match/scripts/cue_sync.py check --events events.json --cues cues.json --fps 30 \
        --sfx-root assets/sfx
```

By eye, on the finished file:

1. Each effect is **noticed once** — if you have to look for it, it is too weak; if it plays twice in
   a row, it is too much.
2. No effect touches the face, and no effect fights a caption in the same band.
3. Every effect's SFX is on its frame (±2 frames), and there is **no SFX without an effect or a cut**
   behind it.
4. The effect's look matches the film's grade (a neon script in a warm flat film needs its own plate).
5. Effects survive a phone screen at 50 % brightness — check the harshest one there.
