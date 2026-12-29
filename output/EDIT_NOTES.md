# "2 STOCKS SOLD" — kinetic reel (BARSOL-style)

**Raw clip:** `lv_0_20231223114159.mp4` (1080x1920, 30 fps, 53.6 s, English talking head)
**Reference:** `Reference.mp4` (@BARSOLMEDIA reel — beat-cut interview, stacked kinetic type,
red/black cards, film grain grade, SFX-driven transitions)
**Output:** 1080x1920 · 30 fps · 51.4 s · H.264 CRF 19 · AAC 192 k · -13.8 LUFS · ~5.3 Mbps

| File | Music |
|---|---|
| `REEL_2_STOCKS_SOLD_musicA.mp4` | *Cutting It Close* – DJ Freedem (dark, half-time — the pick) |
| `REEL_2_STOCKS_SOLD_musicB.mp4` | *The Itch (Instrumental)* – NEFFEX (driving) |

## What was done (reference-matched)

1. **Transcript + word timings** — Whisper (small, int8) on the raw audio, 184 words,
   verified against the finished mix (median caption offset 0.02 s).
2. **Cut** — 36 shots, silence trimmed (53.6 s → 48.2 s of speech), every cut on a phrase
   boundary, cold-open title card + end card added (51.4 s total).
3. **Reframe** — per-shot punch-ins 1.0x → 1.98x, slow drift, mirror flips, 2-frame
   shake on the hammer lines, one split-screen beat ("MARKET DOESN'T CARE").
4. **Looks** — cinematic teal/warm grade (crushed blacks, vignette, grain) + per-shot
   variants: mono, red duotone, punch, RGB-glitch.
5. **Kinetic type** — Anton (condensed 0.86, tight tracking) + Caveat marker script +
   Space Mono micro-labels; word-by-word pops, 33 caption screens, 8 full-frame cards,
   hand-built ticker / falling-chart / "You bought here" / split-divider graphics.
6. **Sound** — voiceover chain (HPF, EQ, compressor, de-esser, limiter), music ducked
   -13 dB under speech with 8 ms attack / 320 ms release, music "drop" at 43.3 s,
   **your SFX kit** placed on every cut (whooshes, impacts, subs, risers, word clicks).

## Edit dashboard (permanent, full control)

```
bash pipeline/serve.sh        # → http://localhost:7860
```

Browser editor for this exact reel **and for any older edited video** (import it as a clip
project — its own audio and look are preserved). Timeline with clip blocks + thumbnails,
text track and cards track; 33 caption screens (per-word text / red emphasis / Caveat
script / line breaks / anchor / ±timing) plus free text captions at any time; 8 cards;
36 shots (trim, zoom, centre, drift, look, flip/shake/split); 9 grade sliders + presets;
audio modes (voice+music+SFX or clip audio as-is); `@handle` + end-card CTA; output
size/quality. Fast 540 p preview ≈ 60–80 s, HD render ≈ 180 s, clean plate + `.ass`.
Auto-save + undo/redo + rolling versions, multi-project switcher. The viewer **plays**:
`▶`/space streams the timeline in real time (silent, cached 960p proxies), `🔊` renders a 540p
preview with audio and plays it in sync with the timeline.

State lives in `pipeline/projects/stocks_reel/project.json` (single source of truth, read by
`pipeline/engine.py`). Full docs: `pipeline/README.md`.

## Notes

- Captions use the speaker's own words — no claims or numbers were invented.
- Handle/watermark is baked only if `brand.handle` is filled in the dashboard (empty by default).
- Older working copies (`plan.py` / `render_overlay.py` / `build.py` / `audio.py`) are kept for
  reference; `engine.py` + `project.json` reproduce the approved reel frame-for-frame
  (verified: mean |Δ| ≈ 1/255 vs the delivered MP4, same −13.8 LUFS, same 51.53 s).

## v2.1 — smooth playback + on-video editing

- Playback ka naya tareeka: 540p "playback copy" (picture + audio, bina text) background me banta
  hai aur browser ke `<video>` me chalta hai — isliye 30 fps, koi stutter nahi, sound bhi saath.
  Base/audio alag cache hote hain, to text edit karne par kuch re-render nahi hota.
- Text (captions, cards, @handle) ab DOM layer me render hota hai, boxes `/api/layout` se aate hain
  (renderer ki asli measurements). Isi layer par **video ke andar hi** edit hota hai:
  click = select, drag = move, double-click = text, toolbar = size/colour/font/anchor/animation/
  timing/copy/delete. `⚡ text` ⇄ `👁 exact` se rasterized frame bhi dekh sakte hain.
- Naya API: `/api/layout`, `/api/play/movie` (GET status / POST build), `/play/{name}`,
  `/fonts/{name}`, `/ovl.js`; `/api/frame` me `overlay:false` aur `graphics_only:true`.
- Fix: voice-mode audio ka `KeyError: 'w'` (free-text screen par pops) — text screens skip hote hain.
- Browser me verify kiya (Chromium + Playwright): 29/29 checks — 30 fps playback, audio decode,
  on-video select/drag/text/undo/anim/colour/delete, tabs, add-clip, split, project switch,
  exact mode, save-to-disk.
