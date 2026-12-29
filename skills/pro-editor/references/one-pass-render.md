# One-pass render: measure, then cut, then measure again

The difference between an edit that reads as "an editor made this" and one that reads as generated is
mostly **arithmetic the generator never does**: frame-exact timing, a fixed reading position, and
QA that survives its own grade. This file is the recipe, learned the hard way on a 28-shot finance
talking head rendered at `work/reel-001`.

## 1. Clock last, not first

Fractional shot lengths do not survive an encode. A 28-shot cut built from `-t 1.333333` lengths
drifted **+0.36 s** against its own captions — six to eight frames of word-sync error by the end,
which is exactly the tell that reads as machine-made. Nobody notices a bad transition; everybody
notices a word landing after the mouth said it.

Do it in this order:

1. Decide durations in **whole frames** (`frames = round(d * FPS)`, `d = frames / FPS`), never seconds.
2. Render each shot with **both** `-frames:v N` and `-t d` (the frame count is the picture clock;
   `-t` stops the audio stream from priming past the cut).
3. **Re-measure the timeline from the rendered files** — container durations, because AAC priming and
   muxer padding make each clip land a frame long even when everything is right. Then rebuild every
   graphic time from those measured numbers and re-render the graphics layer only.

```python
def sync():                                   # after `shots`, before `grade`/`type`
    t = 0
    for s in EDL["shots"]:
        n = int(round(dur(f"{R}/shots/{s['id']}.mp4") * FPS))
        s["frames"] = n
        s["t0"] = round(t / FPS, 4)
        t += n
        s["t1"] = round(t / FPS, 4)
    EDL["_total"] = round(t / FPS, 4)
```

Treat ±1 frame as correct and anything larger as a bug. This check costs 5 seconds and kills the
single most common "AI did this" artefact.

## 2. One reading position, bought with a head-normalised crop

A caption at a fixed y only works if the head is at a fixed y. Measure the face in the **source** of
every shot, then crop so the crown lands on the same output line each time:

- detect on all shots, take the median head top (`757 ± 21 px` here — stable enough to build on);
- anchor the crop box **at** that top, not around it. `crop=w:h:x:y` — `y` is a top edge. Writing
  `y - h//2` centres the crop on the crown and puts the chin on your captions;
- then, and only then, fix the caption line (here y 1350 of 1920 = 70 %, inside the feed's safe band).

If head tops vary by more than ~10 % across the take, fall back to per-shot caption y and keep the
*size* constant instead. Never let the caption move and the face stay: the eye hunts.

## 3. A mask belongs to the crop, not to the source

Behind-the-head type is the classic place this bites. Segment the person from the **rendered shot
file**, after reframing — a mask measured on the raw frame is offset by the crop, so the giant word
either floats in front of the forehead or eats the wall. Order: `shots → masks → behind → concat`.

## 4. Transitions that are really frames

Flash frames are punctuation, not effects. Draw them as stacked full-frame boxes over **three**
frames with decaying opacity (1.0 / 0.6 / 0.3, 1/30 s each). One frame is invisible in the feed and
invisible in QA, so you ship a "bug". Never use `fade=t=in:color=white` for this — an `in` fade
blanks every frame *before* its start and whites out the whole video.

## 5. Grade by delta, not by eye

Pull the reference's numbers and match the *change*, not the look, with `signalstats`:

| metric | raw | after grade | reference |
| --- | --- | --- | --- |
| R−B | 26.2 | 15.5 | ~15 |
| G−B | 11.9 | 9.6 | ~10 |
| luma mean | 126.3 | 107 | ~101 |
| p98 | — | 231 | ~230 |

Iterate on single frames (a full grade pass was 5.5 min; a frame is 0.4 s). A warm room needs the
*blue* lifted and the red pulled, which looks wrong on an uncalibrated laptop and right in the feed.

## 6. QA that survives its own grade

- **Scene detection lies on finished files.** `select=gt(scene,0.35)` returned **0 cuts** on the
  graded, flashed, 28-shot reel — the grade smears the detector. Replace it with a boundary check:
  sample a small frame at `t0-0.07` and `t0+0.05`, compare mean absolute difference; a real edit must
  show a change at every declared boundary (`cut alignment 27/27`).
- **Probe a window, not a timestamp.** A flash sits ~1 frame before the cut it announces, so
  `luma(t0)` says MISSING. Take the peak over `t0-0.03 … t0+0.09`.
- Always measure the **final container**, after the mix: duration, integrated loudness, and one
  visual sheet of every shot. Numbers you cannot print are opinions.
- Read the sheet. Not the file size, not the encode log — the sheet. Text collisions and a caption
  over a mouth are only visible as pixels.

## 7. Mezzanine vs delivery

Never hand the client the file you composited. The render chain above is intentionally near-lossless
(crf 11 → 479 MB for 42 s). The deliverable is a separate encode:

```
-c:v libx264 -preset medium -b:v 12M -maxrate 15M -bufsize 25M -pix_fmt yuv420p \
-profile:v high -level 4.2 -movflags +faststart -c:a aac -b:a 192k -ar 48000
```

479 MB → 62 MB, no visible loss at 1080×1920/30, and it actually uploads. Re-measure loudness on the
delivered file — an audio re-encode after `loudnorm` can move you a tenth of a LUFS and a platform
transcode can move you more.

## 8. Nothing on screen that the footage did not say

Word timings come from ASR (`skills/edit-first-draft/scripts/audio_scan_vosk.py`, no network, no
invention). When a reference device needs data the raw doesn't contain — a win rate, a price, a date —
do not synthesise it: substitute a **non-numeric** device that carries the same function
(a WINNER/loss feed row instead of a percentage, a dashed "YOUR PRICE" level instead of a chart with
an axis). A graphic that states a number nobody said is the fastest way to lose a client's trust,
and it is the tell a viewer cannot name but always feels.

## Checklist before saying "one pass, done"

- [ ] durations whole frames; timeline re-measured from rendered shots
- [ ] caption line constant, head-normalised; nothing over the mouth or in the UI band
- [ ] masks measured post-reframe (if any behind-the-head type)
- [ ] flashes 3 frames, verified by peak luma over a window
- [ ] grade justified by measured deltas against the reference
- [ ] `cut alignment N/N` on boundaries; loudness on the final container; contact sheet read
- [ ] every on-screen word traceable to the transcript
- [ ] a bitrate-capped faststart delivery encoded separately, then re-verified
