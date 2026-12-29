# Reverse — how the reference is edited, and what reel-001 took from it

Reference: `work/reel-001/ref.mp4` — 30.94 s, 478×850, 30 fps.
Everything below is measured off the file, not assumed from watching it once.

## Measured anatomy

| Property | Reference | What it means |
| --- | --- | --- |
| Hard cut candidates | 31 in 30.94 s | one idea, sometimes one word, per shot |
| Cut clusters at 0.03 s | single-frame **white flashes** | the "fast" feel is partly fake cuts — full-frame white frames used as punctuation on top of real cuts |
| Average shot length | ≈1.3 s | well under the 1.5–2.5 s "retention" band most editors use |
| Loudness | **I −13.9 LUFS, LRA 3.2** | heavily compressed and bedded in music; it is a *mixed* file, not a camera file |
| Grade | warm, bloomed highlights, vignette | the wall goes creamy; skin stays neutral |
| Type | red Anton-like display words, white running captions, a script accent line, sticker badges for numbers | three type roles, never more |
| Card | full-bleed brand-red card on the thesis line | the argument gets a colour interruption, not an animation |
| Recurring device | the same face, punched in repeatedly, and one huge word behind the head | motion comes from *scale*, not from transitions |

## Taken, and how it looks here

| Reference device | reel-001 | Why it isn't a copy |
| --- | --- | --- |
| 31 cuts / ASL 1.3 s | 28 shots, ASL 1.50 s | this take has fewer ideas in it; forcing 1.3 s would cut mid-word |
| White flash frames | 6 flashes, 3 frames each (1.0 / 0.6 / 0.3 opacity) | 1-frame flashes vanished in the encode and read as a glitch in QA; 3 frames survive and still read as a light popping |
| Repeated zoom punches | every shot punched 1.10–1.52, **normalised on the crown of the head** | the reference gets away with sloppy framing because its shots vary; here the crop holds head top at a constant y so one caption line works everywhere |
| Red display words | MASSIVE LOSS / LOSSES / PORTFOLIO / WITH YOUR LIFE | same colour logic (red = loss in finance), different words; two of them sit *behind* the head, which the reference does once and this cut does four times |
| White running captions | word-timed, one fixed reading line at y 1350/1920 (70 %) | the reference's captions drift vertically; ours deliberately don't, so the eye never hunts |
| Sticker number badges | replaced by non-numeric plates | there are no numbers in the raw take — inventing one is the fastest way to look generated |
| Script accent line | Yellowtail line at y 1205 | same third-role function, used once |
| Full-bleed red thesis card | 1.2 s card: THE MARKET / DOESN'T CARE | the thesis is the most quotable line in the take, so it earns the interruption |
| Grade | R−B 15.0→ ~15.5, G−B 11.9→9.6, luma 126→107, p98 231 | matched by measured deltas, not by eye: the raw was already warm, so the correction is mostly a luminance pull-down |
| −13.9 LUFS mix | **−14.3 LUFS**, LRA ~11 target, ducked bed at 0.20 | same loudness league, with dialogue left intelligible rather than flattened |

## Deliberately **not** taken

- **Stock-market B-roll.** The reference cuts away to charts and city footage because it has that
  footage. This raw is one seated take; a faked chart clip would be the single most obviously
  generated thing in the reel. Chart language is drawn as graphics over the face instead.
- **Per-word kinetic typography on every noun.** The reference does it because its speaker is
  shouting. This speaker is calm and slightly dry; four big words plus captions is the honest dose.
- **Bloom/halation on the highlights.** The wall in this room is already flat white-ish; blooming
  it looks like a filter. Vignette + grain only.

## The tell-list (what made this pass instead of look AI-cut)

1. Captions arriving a frame late on 15 of 28 shots — a whole-shot length error, not a taste error.
2. Graphics stacked in the safe area's dead zone, or over the mouth.
3. Yellow as the "energetic" colour.
4. A statistic that does not exist in the source.
5. A flash that is one frame long and therefore looks like an artefact.
