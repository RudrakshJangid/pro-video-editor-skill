# 2026-12-29 — Creative V2 (no-reference, 60fps) learnings

Task 2: same raw "Who is an entrepreneur?" clip, own creativity only (no reference help), 60fps mandatory. Delivered: `ENTREPRENEUR_CreativeV2_60fps.mp4` (1080×1920, 60fps, 17.2s, 6.7MB), Drive `1ofy-JTLVDnuEnl2bRpDFikEddsSBjXPM`, Gmail sent `1a2c20e2445025e4`.

## What worked / new techniques
- **60fps source via minterpolate**: `minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1` veryfast CRF10 on 1080p. Slow (>3min/15s) but clean. Render everything at 60fps; ease families (easeOutQuint enter, easeInOut camera, easeOutBack pops) look noticeably smoother.
- **Teal-orange-blockbuster grade from LUT params**: `skills/media-use/luts/index.json` gives params (contrast .18, sat +.16, split-tones) but .cube bodies are CDN-only in this sandbox. Re-implement: numpy LUT for contrast+S-curve, HSV saturation boost, split-tone via luma-weighted shadow/highlight tint. Pure-numpy per-frame grade = ~1s/frame (too slow) → OpenCV LUT+HSV ≈41ms/frame. Always benchmark grade speed before full render.
- **Karaoke pill captions (unique style)**: dark rounded pill, word-level highlight amber+scale. CRITICAL BUGS hit twice:
  1. Drawing pill bg with `Draw.Draw(img)` AFTER pasting words darkens text — must paste a separate pill layer FIRST, then words on top.
  2. Thin Montserrat + black stroke on dark pill = illegible. Use Archivo Black, inactive words light grey (≥170 alpha), stroke_width=1 max (or none), full-white passed words.
- **Letter-stagger spacing**: use font advance widths (`font.getlength(ch)`) for per-letter x positions, NOT padded layer widths (Anton layers have padding → letters drift off-frame, only middle letters visible).
- **Hook text over light shirt**: white small caps vanish on white shirt → add dark shadow layer behind (offset copy, blur 3, alpha ~215). Brand tag top-left needs backing shadow on light bg too.
- **Pill vs hero-overlay duplication**: when an italic hero phrase ("in my opinion,") is on screen, hide the karaoke pill or the same words show twice.
- **Film grain kills compression**: grain ±8 → 25MB file. Grain ±5 + CRF20 slow preset → 6.7MB. Tune grain amplitude against file budget.
- **Loudness**: synth bgm/sfx peaks near 0.98 + loudnorm single-pass → −17.7 LUFS / TP −0.11 (quiet + hot). Fix chain: gentle compressor (threshold −20dB ratio 3 makeup 2) → alimiter 0.89 → loudnorm I=−14 TP=−1.5 LRA=9 → limiter 0.95. Result −15.7 LUFS / TP −3.0. Measure final mux, not premix.
- **Marquee behind subject**: scrolling outline text composited BEHIND segmented subject (mediapipe mask) reads great and is cheap.
- **Dictionary outro card**: typewriter lines + synced ticks; fade out last 0.25s. Strong ending, no reference needed.
- Gmail connector: `to` must be array; attachment via `create_draft` with `input.file_path` + `body_text` (NOT attachments[] path), then `send_draft`. Direct `send_message` with attachments[{path}] fails schema.

## Render/perf notes
- Sandbox 2 CPU: 1032 frames @60fps OpenCV grade ≈ 6–8 min. Font cache (cache truetype by size) + precomputed shadows essential; per-word font loads caused recursion bug once (cache fn calling itself) — grep after patching.
- QC loop: extract frames at hook (0.7), marquee (2.6), problem (7.3), innovative (10.5), efficient (11.8), final word (14.0), outro (16.6). Check pill legibility + letter spacing specifically.
