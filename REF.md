# REF.md — reference measured from frames (1080×1920, 30 fps, 871 frames)

All numbers below were measured from the actual frames with pixel sampling
(column/row profiles, colour medians, per-frame teal-square detection in the
list column). Nothing is guessed; where a value is approximate it says so.

## Canvas & page

| Item | Measured value |
|---|---|
| Canvas | 1080 × 1920, 30 fps, 871 frames (29.03 s video) |
| Page background | RGB (243, 236, 229) = `#f3ece5`, flat cream |
| Dot grid | pitch 59 px both axes, first dot centre ≈ (58, 58), dot colour RGB ≈ (207, 200, 193), dot Ø ≈ 6–7 px |
| Title line 1 "10 effects" | bbox x 363–724, y 309–374 (cap height 66 px), colour RGB ≈ (30, 27, 28) `#1e1b1c`, heavy bold sans |
| Title line 2 "Claude✱" | bbox x 372–707, y 382–461, peach RGB (207, 124, 100) = `#cf7c64`, serif italic script; orange ✳ starburst right after the word |
| Subtitle "(in one storytelling reel)" | bbox x 294–732, y 471–511, grey (core pixels ≈ #8d847b), regular sans ≈ 30 px |
| Watermark | white Instagram glyph + "@EDITA.VISUALS", ≈ 28 px text, soft shadow. Position drifts: top-right area (≈ x 780–985, y 430–540) for effects 1–6, bottom-left over the list (≈ x 110–330, y 1300–1420) for effects 7–10. Exact path is smooth and slow; anchors measured at f24 (top-right), f90 (top-right, pink glyph), f300 (bottom-left) |

## List (left column)

- Number column centre x ≈ 94. Inactive numbers x 79–117, colour ≈ (40, 34, 34).
- Active number sits on a teal rounded square: x 66–122 (57 px wide), y centre ±27 px
  (55 px high), corner radius ≈ 10 px, teal RGB (18, 166, 152) = `#12a698`, number white bold.
- Names start at x ≈ 139. Inactive name colour RGB ≈ (124, 116, 113) `#7c7471` grey;
  active name near-black bold. Name glyph height ≈ 26 px (≈ 34 px font).
- Row centres (y): 597, 684, 772, 860, 947, 1034, 1122, 1210, 1297, 1384 — pitch 87.5 px.
- Row order: 01 Teal Silhouette · 02 Comic Bubble · 03 Negative Flash · 04 Tracking Box ·
  05 Comic Panels · 06 Newspaper · 07 Marker Circle · 08 Sign Behind Her · 09 Neon Script · 10 Whip Blur

## Clip window

| Item | Measured value |
|---|---|
| BBox | x 423–898 (w 476), y 513–1418 (h 906) |
| Aspect | 476:906 ≈ 0.525 (portrait, cover-cropped source) |
| Corner radius | ≈ 20 px (measured on clean bottom-right corner: inset 11 px at dy=0, 3 px at dy=8, 0 at dy≈18) |
| Shadow | soft drop shadow visible in column profile x 410–422 (gradient ≈ 36 → 10 over 12 px), offset down-right |

## Bottom pill

- BBox x 195–884 (w 690), y 1448–1525 (h 78), white fill, radius 39 px (full pill).
- Text bbox x 278–848, y 1473–1505 (≈ 36 px font): speech-bubble icon at x ≈ 225–263 in peach `#cf7c64`,
  then "Comment " black, "CLAUDE" peach bold, " for the full guide" black.

## Colours

| Swatch | RGB | Hex | Where |
|---|---|---|---|
| Page cream | 243,236,229 | `#f3ece5` | background |
| Dot | 207,200,193 | `#cfc8c1` | dot grid |
| Teal (list square) | 18,166,152 | `#12a698` | active number square, median of square pixels |
| Teal (clip graphics) | ≈ 20,230,215 bright core | `#14e6d7`-ish | silhouette fill / bubble / captions — sampled bright-teal pixels in clip at f0–f24; core is a saturated cyan-teal, edges glow |
| Peach | 207,124,100 | `#cf7c64` | "Claude", "CLAUDE" in pill, pill icon |
| Title black | 30,27,28 | `#1e1b1c` | "10 effects" |
| Inactive list grey | 124,116,113 | `#7c7471` | inactive names |
| Marker red | ≈ (200, 30, 45) | — | E7 ellipse stroke (sampled visually from f285) |

## Effect timings (frame-accurate, from list teal-square detection over all 871 frames)

| # | Effect | First frame | Last frame | Time (s) | Ref words spoken in window |
|---|---|---|---|---|---|
| 1 | Teal Silhouette | 0 | 39 | 0.00–1.33 | "So why do we even love" |
| 2 | Comic Bubble | 40 | 63 | 1.33–2.13 | "a story?" |
| 3 | Negative Flash | 64 | 101 | 2.13–3.40 | "Every reel you've ever" |
| 4 | Tracking Box | 102 | 127 | 3.40–4.27 | "played again" |
| 5 | Comic Panels | 128 | 220 | 4.27–7.37 | "uses the same three beats. And if you add them to your edit" |
| 6 | Newspaper | 221 | 259 | 7.37–8.67 | "you can build a strong story" (7.62–8.50) |
| 7 | Marker Circle | 260 | 305 | 8.67–10.20 | "people care about. Step inside" |
| 8 | Sign Behind Her | 306 | 413 | 10.20–13.80 | "Script School for creators. If you can shine on a camera," |
| 9 | Neon Script | 414 | 490 | 13.80–16.37 | "but not draft for one, these lessons are for you." |
| 10 | Whip Blur | 491 | 561 | 16.37–18.73 | "The first beat every good story needs, the hook." |
| — | Recap grid | 562 | ≈661 | 18.73–22.07 | (no speech; cells swap at f577, f606, f622, f639, f655) |
| — | Outro card | ≈662 | 870 | 22.07–29.03 | dark maroon card; IG logo pop ends ≈ f754, then fade |

## How each effect comes in / goes out (read from consecutive frames)

1. **Teal Silhouette** — person is normal f0–f6. Mask fill switches on hard between f6 and f9
   (≤3 frames, soft glowing edge). Captions pop staggered: "WHY" (teal, rotated ≈ −75°, left of subject)
   ≈ f9–12, small white "SO" above it, "DO WE EVEN" (WE teal) ≈ f18–21. Out: vertical wipe reveal
   bottom-up f21→f30 (head first at f21, legs last, tiny teal trail at feet f27–33), normal by f33.
2. **Comic Bubble** — "LOVE A" small white caption appears top-left of head ≈ f36–42.
   Teal speech bubble (rounded rect + tail pointing down at subject) grows/slides in from left
   f48–54 with elastic overshoot; black bold text inside ("LOVE A" over "STORY") lands ≈ f54;
   red "?" pops at bubble's top-right ≈ f58–63. Hard cut to next shot at f64 (+flash).
3. **Negative Flash** — cut at f64 to café shot, one frame of bright negative flash at f65
   (measured: f64 diff 96.6, f65 mean jumps to 192, f66 back to normal café).
   Captions then build word-by-word on the left, alternating white/teal:
   "Every" f69, "reel" (teal) f72–75, "you've" f87–90, "ever" f93, "played" (teal, rotated) f99–105.
4. **Tracking Box** — punch-in zoom on subject f102→f113 (caption stack slides off left edge).
   Teal italic word "Again" with a thin dashed tracking box locks on near the subject's hand
   at f113 and follows her movement to f127 (box size ≈ 210×55 px in clip at f115, word itself ≈ 55 px cap).
5. **Comic Panels** — hard cut f128 to panel layout: top panel = tight crop close-up, bottom panel =
   second shot, pale-green side panels, white cloud puffs at panel joints, lightning/sparkle stickers.
   Captions inside panels: "uses the same" builds f138–150, big teal "3" ≈ 61×68 px lands f150,
   "beats" white f162+. Panels slide up; ≈ f180 cut back to single café shot where captions resume
   word-by-word: "And if you add them to your edit" f180–216 (teal emphasis: add / them / edit).
6. **Newspaper** — whip-zoom blur transition f221–230 into a full-frame newspaper page inside the clip:
   serif headline "YOU CAN BUILD A STRONG STORY" (two lines, ≈ 52 px), framed B&W photo inset,
   three text columns, thin rules. Camera drifts/settles right f230–259 until headline is centred.
7. **Marker Circle** — same newspaper; a red marker ellipse draws itself (line-draw on) around the
   caption line "people care about." under the photo, f266→f278, then holds with slight
   camera drift to f≈293. Cut at f296 to street shot (tail of the effect window, tiny teal scribble near subject).
8. **Sign Behind Her** — teal sign panel wipes/typing-reveals *behind* the subject (subject occludes it):
   empty teal box f312, "SCR…" typing f321, "SCRIPT / SCHOOL" black bold on teal by f330
   (sign bbox in clip ≈ x 510–800, y 790–875 page coords), black bar below types "FOR CREATORS" f339–354.
   Cut f357 to dark shot; captions build left: "If you can shine on a camera" f366–402 (teal: shine / camera).
9. **Neon Script** — spotlight-circle shot f411+: printed words "but not" (top) and "for one." (bottom)
   in black, hand-shadow writing; neon teal script word "draft" draws on stroke-by-stroke with glow
   f418–432 (bbox in clip 276×141 px at f425). Cut f439 to street shot: small script captions appear
   on the subject: "these lessons are for you" f453–467 (lessons teal, rest white, slight rotation).
10. **Whip Blur** — ferris-wheel night shot; directional whip-blur smears transition between caption
    states: "The first beat" whip ≈ f488–494, radial zoom-blur pulses while "every good story needs"
    builds f500–524 (word "story" teal, bbox 113×44 px; whole stack occupies right-centre),
    whip f530 to café shot through one negative-flash frame (f536), then big teal "THE HOOK" pops
    word-by-word f542–560 (stack bbox 216×114 px at f550).

## Caption word sizes in clip (measured pixel heights, clip-local 476×906)

| Caption | BBox (clip px) | Approx glyph height |
|---|---|---|
| WHY (rotated) | 61 × 345 incl. rotation | ≈ 55 px cap |
| WE (teal) | — (right of subject) | ≈ 48 px |
| LOVE A STORY (bubble) | bubble ≈ 330 × 150 | STORY ≈ 44 px cap |
| Every / reel stack | left column ≈ 74 px wide lines | ≈ 38–44 px |
| Again (tracking) | 207 × 81 incl. box | word ≈ 55 px |
| big "3" | 61 × 68 | 68 px |
| beats | ≈ 120 × 44 | ≈ 42 px |
| Newspaper headline | two lines, y 579–689 page | ≈ 52 px serif bold |
| people care about. | under photo | ≈ 30 px |
| SCRIPT SCHOOL sign | sign ≈ 290 × 85 | SCHOOL ≈ 52 px |
| draft (neon) | 276 × 141 incl. glow | ≈ 90 px script |
| every good story needs | stack right-centre | story word 113 × 44 |
| THE HOOK | 216 × 114 (two lines) | ≈ 52 px/line |

Caption style overall: heavy bold condensed sans, white `#ffffff` with soft dark outline/shadow,
teal `#12e6d4`-ish for emphasis words, slight rotation (−8°…+10°) on several stacks,
words pop in on their spoken syllable (scale-bounce ≈ 3–5 frames).
