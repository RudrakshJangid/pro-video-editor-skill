# REF.md — measured reference spec ("Copy styles", Google Drive ID 11D_oI61gGD2fR-ngK2FDsJ2i0po48PBN)

All numbers below are MEASURED from frames (not guessed). Source probe: 1080x1920, 30.000 fps,
871 frames, 29.176 s (video) / 29.176 s (audio), HEVC + AAC 44.1 kHz stereo.
Coordinates are full-frame pixels (1080x1920) unless marked "clip-local" (inside the clip rect).

## 1. Page (the stage behind the clip)

| Element | Measured |
|---|---|
| Background | beige `#F1EAE3`, dot grid: dots `#DBD4CB`, pitch ≈ 44 px (measured `make_assets.py bgcard` equivalent; dot sample `#F3ECE5` between dots) |
| Title "10 effects" | bbox x363–724, y309–359 → height ≈ 50 px (cap height), ink near-black `#080A0A`, bold sans, centered on page (center x ≈ 543) |
| Accent script word ("Claude*") | bbox x372–707, y382–429 → height ≈ 47 px, coral `#DF7456`, script/italic font, sits directly under title |
| Subtitle "(in one storytelling reel)" | bbox x342–737, y512–544 → height ≈ 32 px, warm gray `#837468` |
| Checklist (10 rows) | numbers in chips at x ≈ 60–105; labels at x ≈ 135; first row y ≈ 586, row pitch ≈ 87.3 px (rows y 586, 672, 758, 846, 934, 1021, 1109, 1195, 1282, 1370); ink near-black `#0F0501`; active row number sits on a **teal chip `#00A99A`** (rounded), label of active row also teal-tinted |
| Bottom pill ("Comment … for the full guide") | white pill bbox x ≈ 200–885, y ≈ 1448–1527 (measured white blob 685x79 at y1448); coral `#D8784A` accent chip at left (the "COMMENT" button), ink dark; teal border hint at left edge |
| Watermark ("EDITA.VISUALS") | inside clip top-right, clip-local ≈ (506,18)→(618,55), light gray-white, persists page-wide (also seen at x775 y547 full-res) |
| Page→outro transition | frame 661 (t 22.033): title, checklist and bottom pill all disappear at once (hard swap), page = beige + clip only |

## 2. Clip (the phone-style video window on the page)

| Element | Measured |
|---|---|
| Clip rect | x 270–894, y 529–1528 → 624 x 999 px (percentile-measured across street scene frames) |
| Corner radius | ≈ 24 px (top-left scan dy1–2 offset 23–24; refine in DIFF pass) |
| Static white band | full clip width, clip-local y 918–998 (80 px tall), constant every frame → part of the mock (bottom bezel/caption band), draw it |
| Inner scene changes (hard cuts) | frames 64–66 (t2.13–2.20, includes flash), 128–130 (4.27), 148–156 (4.93–5.20), 177–179 (5.90–5.97), 221–223 (7.37–7.43), 290–294 (9.67–9.80), 356 (11.87), 406 (13.53), 472 (15.73), 518 (17.27), 534–535, 562, 577, 606, 643, 664–667 (outro swap 22.13–22.27), 754 (25.13) |

## 3. The ten effect slots (chip-highlight timeline — frame-exact)

Chip = teal `#00A99A` rounded square behind the row number; measured y-centroid per frame.

| # | Effect | Chip window (frame → frame) | t start → t end | Visual entrance measured |
|---|--------|------------------------------|-----------------|--------------------------|
| 01 | Teal Silhouette | 0 → 39 | 0.000 → 1.333 | teal silhouette visible f5–63 (t0.17–2.10); fade/pop-in ≈ 0.15 s; walks across street scene |
| 02 | Comic Bubble | 40 → 63 | 1.333 → 2.133 | bubble pops ≈ f44 (t1.45); white fill + black outline, upper clip area; text types word-by-word 2.33→3.67 |
| 03 | Negative Flash | 64 → 101 | 2.133 → 3.400 | flash exactly at cut f64–66: 1 white frame + inverted frames (measured means 255 then inverted), scene street→girl |
| 04 | Tracking Box | 102 → 127 | 3.400 → 4.267 | teal box f104–127 (t3.47–4.23) + label chip "AGAIN" t3.83; second box f154–176 (t5.13–5.87) on next shot |
| 05 | Comic Panels | 128 → 220 | 4.267 → 7.367 | 3 tilted panels slide in from right ≈ f132/f147/f159, each slide ≈ 0.14–0.16 s; captions continue the sentence: "uses same"(4.5–5.0), "3"(5.17), "beats"(5.5–5.9) |
| 06 | Newspaper | 221 → 259 | 7.367 → 8.633 | newspaper page hard-in at cut f221; headline types 7.50→8.33; body columns 9.0–9.9 |
| 07 | Marker Circle | 260 → 305 | 8.667 → 10.167 | red `#E20F1A` circle draws on 8.73→9.5 around phrase "people care about" (3 progressive stages) |
| 08 | Sign Behind Her | 306 → 413 | 10.200 → 13.767 | street scene; teal `#00FFE4` sign chip "STEP INSIDE / SCRIPT / SCHOOL" + white text passes BEHIND walking person, drifts down ≈ 70 px/s (sign y215→284 over 9.83→11.0); 2nd sign "FOR CREATORS" 11.17–11.67 |
| 09 | Neon Script | 414 → 490 | 13.800 → 16.333 | dark alley scene (neon Japanese signage is scene content); neon script "The first beat" big white-core script ≈ 15.9–16.37, flicker-on |
| 10 | Whip Blur | 491 → 660 | 16.367 → 22.000 | rapid whip montage: hard smeared cuts at t 17.80, 18.73, 19.23, 20.20, 21.43 (~every 0.7–0.9 s) replaying street/girl/panels/newspaper/sign/neon |
| — | Outro card | 661 → 871 | 22.033 → 29.033 | page = beige + clip only; clip = dark maroon card (clip mean `#501C1D`); "edita club" white script t22.33; lines pop one-by-one 22.33–22.67: "IF YOU WANT" / "ALL MY PROMPTS," / "JOIN EDITA CLUB" / "LINK IN BIO" (white `#FFFFFF`) |

## 4. Colours (sampled)

| What | Hex |
|---|---|
| Page beige | `#F1EAE3` |
| Title / list ink | `#080A0A` / `#0F0501` |
| Accent script (title 2nd line) | `#DF7456` |
| Subtitle gray | `#837468` |
| Chip teal (checklist) | `#00A99A` |
| Silhouette teal (measured mean) | `#34E0C9` |
| Sign chip teal (bright) | `#00FFE4` |
| Marker red | `#E20F1A` |
| Newspaper paper / ink | `#FFFFFF` / `#101010` |
| Pill bg / accent | `#FFFFFF` / `#D8784A` |
| Neon core | `#FFFFFF` (pink glow halo) |
| Outro card bg | dark maroon (clip mean `#501C1D`), text `#FFFFFF` |

## 5. Type sizes inside the clip (caption words, clip-local px)

Word-by-word captions: heights 38–71 px (typical 48–60), white fill + black stroke, positioned
clip-local x ≈ 230–560 (centered), y ≈ 430–540 (mid-lower band), one word/2-word chunk at a time,
≈ 0.15–0.25 s per word, words pop in and the previous ones drop away (only 1–3 words on screen).
Panel captions (big): height 69–125 px. Newspaper headline: height ≈ 62–84 px, all-caps condensed.

## 6. Audio onsets (reference, RMS peak-picked, 10 ms hop)

0.07, 0.32, 0.54, 0.90, 1.29, **2.21** (flash), 2.45, 2.68, 3.19, **4.22**, 4.42, 5.88, 6.11, 6.35,
6.75, **7.23** (newspaper in), 7.72, **9.80** (sign scene), 10.05, 10.34, 10.58, 10.93, 11.13, 11.38,
**12.12**, 12.48, **13.50** (alley scene), 13.90, 14.69, 15.05, 15.87, 16.12, 16.34, 16.62, 16.90,
**17.29**, **17.82** (whip), 18.06, 18.31, 18.52 — then outro quiet-ish with hits at 25.62, 25.87, 26.14.
Sound syncs to scene cuts (flash 2.13→hit 2.21; newspaper 7.37→7.23; whips 17.8/18.7/19.2/20.2/21.4→onset run 17.29–18.52 etc.).

## 7. My raw clip ("raw1.mp4", Drive ID 1HdNoSyP0dhwjmck0J7stRunoELlJ6P4B)

1080x1920, 30 fps, 1616 frames = 53.87 s, AAC stereo. NO burned-in captions (OCR scan 1 fps:
only in-scene signage "MORE THINKING" + brand watermark "BURKIBROTHERS" — part of user's content, keep).
Shot cuts (histogram, 5-frame granularity): **0.0, 3.5, 16.8/17.0, 32.2/32.3, 38.3, 50.0 s** → 6 shots:
S1 0–3.5, S2 3.5–16.8, S3 17.0–32.2, S4 32.3–38.3, S5 38.3–50.0, S6 50.0–53.87.
Speech-level audio throughout (RMS bins 0.10–0.25), dip at 26–27 s and 49–53 s, loud pop at 50 s.
**Duration problem: raw 53.9 s vs reference 29.2 s → phrase selection needed (mapping table decides).**
ASR limitation: no speech model downloadable in this sandbox (network allowlist) + no burned captions →
transcript must come from the user at the mapping gate (their OK step exists for spellings anyway).

## 8. Rebuild constants

- Output: 1080x1920 @ 30 fps, 871 frames, total 29.176 s (0.4 s tail pad to match ref container).
- Build order: page card (beige+dots) → clip window (their shot cutouts composited in 624x999 r24) →
  per-slot effects with the measured windows above → captions (their Hinglish words, same pop cadence) →
  title/checklist/pill/watermark as real type → outro card → SFX at the measured onset moments.
- Everything built in code (FFmpeg filters + Python/Pillow/cv2 assets). No After Effects.
