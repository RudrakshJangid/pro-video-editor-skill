# 10 Effects Library — "Copy styles" reference (permanent)

User request (2026-12-31): *"is video ma boht sre effects batao hai jo tum use karo ab sa meri raw videos ma"* —
the 10 effects shown in the reference Google Drive video must be **permanently saved** and applied to the
user's raw videos from now on.

Source: Google Drive file `Copy styles` (ID `11D_oI61gGD2fR-ngK2FDsJ2i0po48PBN`, 1080x1920, 30fps, 29.03s).
Raw video kept locally at `google_drive/Copy styles` (NOT committed — out of git). Effect names confirmed
by frame-by-frame OCR of the reference's on-screen checklist.

**Every recipe below was executed and verified frame-by-frame on synthetic test footage before being saved**
(frame decode + OCR + pixel checks; see "Verification" at the bottom). All commands tested with FFmpeg 7.x
(`~/.local/bin/ffmpeg` from `scripts/bootstrap.sh`).

---

## The 10 effects

| # | Effect | What it does | Reference timing | Build |
|---|--------|--------------|------------------|-------|
| 01 | Teal Silhouette | flat teal cut-out of the subject pops into the scene | ~0.0–3.5s | `cutout_teal.py` + overlay |
| 02 | Comic Bubble | white speech bubble, thick black outline, bold comic text, pop-in bounce | ~3.5–5.0s | `make_assets.py bubble` + overlay |
| 03 | Negative Flash | 1 white frame + ~3 inverted (film-negative) frames on a hard cut | ~5.0s | single ffmpeg command |
| 04 | Tracking Box | target-style box + label locked onto face/subject | ~4.5–7.5s | `track_box.py` (sendcmd) |
| 05 | Comic Panels | tilted photo panels with black borders + big captions slide in | ~5.5–7.5s | `make_assets.py panel` + overlay |
| 06 | Newspaper | full newsprint page: masthead, headline, columns, halftone photo, Ken Burns | ~7.5–9.5s | `make_assets.py newspaper` + zoompan |
| 07 | Marker Circle | hand-drawn red marker circle draws on around a key phrase | ~9.5–13s | `make_assets.py marker` + 3-stage overlay |
| 08 | Sign Behind Her | big signage text passes BEHIND the rotoscoped subject | ~13–16s | `cutout_video` + `apply_sign_behind.sh` |
| 09 | Neon Script | glowing neon script text flickers on and stays lit | ~16–18.5s | `make_assets.py neon` + flicker overlay |
| 10 | Whip Blur | whip-pan transition: heavy horizontal smear slides A into B | ~18.5–22.5s | `apply_whip.sh` |

Watch them all in one place: **`demo_all10_effects.mp4`** (synthetic footage, 24.6s, all 10 in sequence).

Tools: [`effects_tools/`](effects_tools/) — `make_assets.py` (all PNG generators),
`cutout_teal.py` (cutout + teal fill), `track_box.py` (tracking), `apply_whip.sh`, `apply_sign_behind.sh`.
Fonts (committed, free licenses): `fonts/` — Bangers, Anton, Archivo Black, Caveat, Dancing Script,
Luckiest Guy, Permanent Marker.

---

## 01 Teal Silhouette

Bright flat teal (≈ `#2EE6C8`) silhouette of the subject, composited into any scene. Reference uses it to
"show you" in a shot without keying the real person.

Steps:
```bash
# 1. cut the subject out of a still (one-time; needs: pip install rembg onnxruntime)
python3 effects_tools/cutout_teal.py cutout SUBJECT_FRAME.png cutout.png
# 2. fill with flat teal (+ offset darker shadow)
python3 effects_tools/cutout_teal.py teal cutout.png teal.png --color "#2EE6C8" --offset 14
# 3. pop-in overlay at T over the raw video
ffmpeg -y -i raw.mp4 -loop 1 -t 6 -i teal.png -filter_complex \
  "[1:v]format=rgba,fade=t=in:st=T:d=0.15:alpha=1[ov];[0:v][ov]overlay=0:0:enable='gte(t,T)':format=auto,format=yuv420p" \
  -an out.mp4
```
Params: teal `#2EE6C8`, shadow `#17AF98`, fade-in 0.15s. For a full-frame cutout (same geometry as the
video) use `overlay=0:0`; for a resized silhouette, scale the PNG and position with `(W-w)/2` etc.
QA: silhouette must not cover the face of the real subject; colors start/end identical.

## 02 Comic Bubble

White rounded speech bubble, ~7px black outline, bold comic font (Bangers), tail bottom-left, drops in
with a damped bounce.

```bash
python3 effects_tools/make_assets.py bubble "YOUR TEXT HERE" bubble.png
ffmpeg -y -i raw.mp4 -loop 1 -t 6 -i bubble.png -filter_complex \
  "[1:v]scale=1000:-1,format=rgba[ov];[0:v][ov]\
overlay=x='(W-w)/2':y='H-h-180+90*exp(-7*(t-T))*cos(9*(t-T))':enable='gte(t,T)':format=auto,format=yuv420p" \
  -an out.mp4
```
Params: scale 1000px wide (1080x1920), bounce amplitude 90px decay 7 freq 9, enable from T.
Stack 2–3 bubbles at different y for the reference look. QA: bubble never touches edges (keep ≥60px margin).

## 03 Negative Flash

Camera-flash at a hard cut: one white frame, then ~3 film-negative frames, then back to normal.

```bash
ffmpeg -y -i raw.mp4 -vf \
 "lutyuv=y=255:u=128:v=128:enable='between(t,T-0.034,T-0.001)',negate=enable='between(t,T,T+0.10)',format=yuv420p" \
 -an out.mp4
```
IMPORTANT: white window must END at `T-0.001` — if it overlaps the negate start, that frame becomes black.
Optionally add a flash SFX at T in the edit. QA: exactly 1 white frame, exactly 3 negative frames (30fps).

## 04 Tracking Box

Target-style box (teal 5px) + solid label chip that follows the subject's face with a slight UI lag.

```bash
python3 effects_tools/track_box.py raw.mp4 --t0 2 --dur 3 --label AGAIN --color teal --render boxed.mp4
```
Writes `cmds.txt` (ffmpeg sendcmd) and renders the clip from `t0-0.2` to `t0+dur+0.2` with the box
enabled `[0.2, 0.2+dur]`. No face in frame? It falls back to the largest bright blob, or pass a fixed
`--box x,y,w,h`. Label chip color = box color; black text. QA: box must fully contain the face every
frame (check cut frames); label never clipped at frame edge.

## 05 Comic Panels

Tilted photo panels (white matting + thick black border + huge caption word) slide in one by one.

```bash
python3 effects_tools/make_assets.py panel FRAME1.png panel.png --caption "3" --rot 2 --width 640
python3 effects_tools/make_assets.py panel FRAME2.png panel2.png --caption "beats" --rot -3 --width 520
ffmpeg -y -i raw.mp4 -i panel.png -i panel2.png -filter_complex \
 "[1:v]scale=620:-1,format=rgba[p1];[2:v]scale=520:-1,format=rgba[p2];\
  [0:v][p1]overlay=x='W-w+1200*(1-min(1,(t-T1)/0.14))':y=240:enable='gte(t,T1)':format=auto[m1];\
  [m1][p2]overlay=x='W-w-40+1400*(1-min(1,(t-T2)/0.16))':y=820:enable='gte(t,T2)':format=auto,format=yuv420p" \
 -an out.mp4
```
Params: slide-in 0.14–0.16s from off-screen right, 2° tilt, LuckiestGuy captions. 3rd panel: repeat with
T3 and y≈1400. QA: panels don't cover the caption text of the previous panel; nothing cut at edges.

## 06 Newspaper

Full newsprint page: masthead, fat rules, huge Anton headline, two serif columns, halftone B&W photo,
Ken-Burns push-in on the beige dotted card.

```bash
python3 effects_tools/make_assets.py newspaper page.png \
  --headline "YOUR OWN HEADLINE" --photo FRAME.png --caption "key phrase caption" \
  --masthead "THE STORY TIMES" --dateline "CREATOR EDITION · FREE"
python3 effects_tools/make_assets.py bgcard card.png
ffmpeg -y -loop 1 -framerate 30 -t 3 -i page.png -i card.png -filter_complex \
 "[0:v]scale=930:-1,zoompan=z='min(1.08,1+0.08*on/90)':x='iw/2-(iw/zoom)/2':y='ih/2-(ih/zoom)/2':d=1:s=930x1343[pg];\
  [1:v]fps=30[card];[card][pg]overlay=(W-w)/2:'(H-h)/2-40':format=auto,trim=duration=3" \
 -r 30 -fps_mode cfr -an out.mp4
```
Gotchas (tested): image inputs default to 25fps — always add `-framerate 30` on the input AND `-r 30
-fps_mode cfr` on the output, or the segment runs 25fps and breaks concat sync. Use the **user's own
headline/body** — never reuse the reference creator's words. QA: headline fits ≤3 lines, columns filled,
photo not stretched.

## 07 Marker Circle

Hand-scribbled red marker oval that draws itself on in 3 passes over a key phrase (usually on top of the
newspaper effect).

```bash
python3 effects_tools/make_assets.py marker marker.png --w 980 --h 560 --thick 16
ffmpeg -y -i in.mp4 -i marker_stage1.png -i marker_stage2.png -i marker_stage3.png -filter_complex \
 "[1:v]scale=760:-1,format=rgba[m1];[2:v]scale=760:-1,format=rgba[m2];[3:v]scale=760:-1,format=rgba[m3];\
  [0:v][m1]overlay=x=120:y=690:enable='between(t,T,T+0.15)':format=auto[f1];\
  [f1][m2]overlay=x=122:y=692:enable='between(t,T+0.15,T+0.30)':format=auto[f2];\
  [f2][m3]overlay=x=119:y=688:enable='gte(t,T+0.30)':format=auto,format=yuv420p" \
 -an out.mp4
```
Params: 3 stages (62%→90%→112% arc), red `#E81D2D` @ ~78% alpha, 2 ink passes, slight per-stage jitter
(±3px). Aim x/y so the ellipse wraps the target phrase. QA: circle fully visible around phrase, stages
aligned (jitter only), color identical across stages.

## 08 Sign Behind Her

Big signage text passes BEHIND the subject (subject rotoscoped on top) — the parallax "storefront" look.

```bash
# 1. per-frame subject cutouts (needs rembg): fps 30, from raw segment
python3 effects_tools/cutout_teal.py cutout_video raw.mp4 --t0 13 --dur 3 subj_cut
# 2. signage asset (solid chip + white caps text)
python3 effects_tools/make_assets.py textcard "STEP INSIDE SCRIPT SCHOOL" sign.png --size 170 --fill "20,20,24,255"
# 3. composite: bg push-in -> sign drifting down -> subject on top
bash effects_tools/apply_sign_behind.sh bg_clip.mp4 subj_cut sign.png out.mp4 --dur 3
```
Layers: background (zoompan 1.00→1.05) → sign (900px wide, y = H*0.18 + 40*t drift) → subject frames
(scaled to 1080x1920) → done. QA: subject edges clean every frame (rembg artifacts = fix before render);
sign never covers the subject's face.

## 09 Neon Script

Glowing script text (Caveat bold, pink or teal glow) that flickers on like a broken neon sign, then
stays lit.

```bash
python3 effects_tools/make_assets.py neon "The first beat" neon.png --color pink
ffmpeg -y -i raw.mp4 -loop 1 -t 6 -i neon.png -filter_complex \
 "[1:v]format=rgba[ov];[0:v][ov]overlay=(W-w)/2:H*0.30:\
enable='between(t,T,T+0.05)+between(t,T+0.10,T+0.22)+gte(t,T+0.27)':format=auto,format=yuv420p" \
 -an out.mp4
```
Params: flicker on→off→on→steady over 0.27s, glow = 3 stacked gaussian layers (r30/r16/r7) + bright core.
Best over dark footage. QA: text readable at full brightness; glow color matches across frames.

## 10 Whip Blur

Whip-pan transition between shots: both edges smeared horizontally (dblur), sliding through each other.

```bash
bash effects_tools/apply_whip.sh A.mp4 B.mp4 whip.mp4 --dur 0.30 --angle 0 --radius 120
```
Verified recipe (inline):
```bash
ffmpeg -y -i A.mp4 -i B.mp4 -filter_complex \
 "[0:v]trim=end=0.30,setpts=PTS-STARTPTS,setsar=1,dblur=angle=0:radius=120,format=yuv420p[ao];\
  [1:v]trim=start=0:duration=0.30,setpts=PTS-STARTPTS,setsar=1,dblur=angle=0:radius=120,format=yuv420p[bo];\
  [ao][bo]xfade=transition=slideleft:duration=0.15:offset=0.15,trim=duration=0.30[v]" \
 -map "[v]" whip.mp4
```
Splice: `A_before_cut + whip + B_after_cut` (the whip consumes A's last 0.3s and B's first 0.3s — trim the
source clips accordingly). `angle=0` = horizontal smear (measured gx 0.17→0.05). Add a whoosh SFX at the
cut. QA: mid-whip frame fully smeared, no readable leftover of A or B at the midpoint.

---

## Reference styling kit (bonus)

The reference reel also uses a consistent stage look — reproduce with `make_assets.py bgcard`:
beige `#F2ECE4` background, dot grid (44px pitch, `#DBD4CB`), content card centered. Checklist sidebar:
numbered items (teal chip highlights the active effect number). End-card: big text lines
"IF YOU WANT … / ALL MY PROMPTS / JOIN … CLUB / LINK IN BIO". Reuse the *layout*, never the creator's words.

## Applying to raw videos (workflow)

1. Watch the raw video, pick beats where each effect adds meaning (hook flash, subject highlight,
   key-phrase emphasis, shot transition).
2. Generate assets with the user's own text/script — never copy the reference creator's content.
3. Apply recipes (commands above), one effect per beat, max ~1 effect per 2–3 seconds.
4. Follow `REVIEW_RULES.md`: self-review the whole render frame-by-frame (all 7 checks) before showing.
   Fixes only — no changes to the user's content, style, or script.

## Verification (2026-12-31, synthetic 720x1280 test clips)

All 10 recipes executed + frame-verified programmatically:
teal pixel check (44,229,199) inside silhouette; bubble/neon/sign/newspaper/panel/label text confirmed by
OCR; negative flash = exact white frame (mean 255) then inverted frames (mean 218); tracking box 16k teal
px locked per frame with "AGAIN" label; marker = 11k red px; sign-behind layering verified (subject pixel
over sign); neon flicker pattern verified per frame; whip smear verified (edge energy 0.17→0.05).
Concat demo `demo_all10_effects.mp4` re-checked at every cut boundary: no black/empty frames, all cuts on
time. Fixed during testing: single-image `fade` (needs `-loop 1`), sendcmd timing (relative to render
start), white/negate window overlap, zoompan 25fps input quirk, dblur direction/radius.
Limitation noted honestly: aesthetic eyeball pass (taste-level judgment) was done via OCR/pixel/motion
metrics only — a human-style visual pass should confirm look & feel on real raw footage.
