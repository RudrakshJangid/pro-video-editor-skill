# DIFF.md — reference vs my build (raw1), frame-measured comparison, worst first

Compared programmatically: every frame (871/871), zone-level pixel diffs (title/list/clip), OCR at 19
timestamps, cut timing at measured frames. Build v1 → fix round → **v2 (current)**.

## FIXED in the review round (v1 → v2)

1. **Comic panels drawn over the page title** (missing clip-y offset — panels landed on the title
   zone at y120 instead of inside the clip at y649+). Moved inside the clip, scaled to clip-local
   380px, clipped at clip bounds. Title-zone diff 97 → 32.
2. **Outro scope wrong**: reference turns the ENTIRE page dark (measured dark bbox 0,0→1079,1919),
   mine kept the beige page with a dark clip. Rebuilt as full-page dark card. Outro-zone diff
   188 → 13.6.
3. **Montage replays are FULL-PAGE in the reference** (scenes bleed behind title/list; measured at
   t18.8–21.6). Restructured: street replay in clip (17.8–18.73) → sign full-bleed (18.73–20.2) →
   newspaper full-bleed (20.2–21.4) → neon full-bleed (21.43–22.0), page text drawn on top,
   full-page whip smears at every boundary.
4. **Title typeface too wide** (Archivo vs ref's condensed) → Anton at measured width (~360px);
   accent script + subtitle resized to measured widths (ref title bbox 363–724, subtitle 342–737).
5. **Frame count 867 vs 871** (audio `-shortest` trimmed video) → audio padded; exact 871 frames
   @30fps = 29.03s, matching ref container.
6. Newspaper full-bleed crash (page shorter than canvas) → zoom ≥1.25 with center crop.
7. Black-frame scan: none (pre-outro) in v2; all cuts land on the measured ref frames
   (64/128/148/177/221/290/356/406/435/472/518/534/562/577/606/643/661).

## REMAINING differences (honest list, worst first)

1. **Clip-window content is the user's footage, not the ref's street/girl scenes** — by design
   ("my clip, my words"). Composition/timing/effects match; scene content can't (user's clip is a
   single talking-head + jump cuts).
2. **Full-bleed replay framing** (t19–21): ref's sign sits further left (visible in the list zone),
   mine is more centered; ref's newspaper masthead crop differs slightly. Zone diffs ~90–130 at
   t19/21 only; all other zones ≤42.
3. **Speech selection**: of the 54s of speech, two spans are dropped to fit 29.03s at 1:1 timing
   ("aapki following bhi aa jaati hai" and the closing "TED Talk / comment down below" audio).
   The outro card still shows the CTA as text (user's own words).
4. **Caption cadence**: ref pops 1 word per ~0.2s; mine pops 2-word chunks per ~0.3–0.4s (mapped
   to the user's Hinglish phrasing).
5. **Alley scene**: ref has in-scene Japanese neon signage; the user's dark end-shot has none —
   the neon script overlay carries the slot alone.
6. **Ref's small Instagram badge** (top-right from ~4.6s) not reproduced — original creator's
   branding; can add the user's badge/handle on request.
7. **Typefaces approximate**: Anton ≈ ref headline style, Bangers/LuckiestGuy/Archivo Black ≈ ref
   comic/caption styles — close but not glyph-identical. Accent is the user's brand "Burki*".
8. **Sound**: user's voice + synthesized SFX at the ref's onset moments (flash 2.13, scribble
   8.73–9.5, whooshes at all 5 whip cuts, pops under text moments). Ref's music bed not copied
   (copyright); add a licensed bed on request.

## Verified OK (programmatic)

- 871/871 frames, 30fps, 29.03s; no black/empty frames before outro; every cut on the measured ref frame.
- OCR confirms at the right times: title "10 effects" + "Burki*", subtitle, all 10 checklist rows +
  teal active chip per window, pill, bubbles ("INFLUENCER"), captions ("BAHUT/AASAN HAI/EK PHONE/
  CHAHIYE", "SUNA HAI", "BAHUT ZYADA…"), newspaper ("THE STORY TIMES", headline words "YE BAAT
  100% SUCH SACH HAI", circled "EK CHEEZ MISS."), sign ("PHONE SE VIRAL BHI HO" + "AAP BHI"),
  neon ("Zameen Aasmaan"), outro ("Burki BROTHERS / IF YOU WANT / MORE VIDEOS LIKE THIS, /
  COMMENT DOWN BELOW").
- Audio: user's real voice, 6 segments at the mapped offsets, SFX at ref onsets, peak 0.95, no clipping.
- Person mask (ISNet) verified: background signage disappears on green composite; user's watermark
  (part of their footage) retained.
