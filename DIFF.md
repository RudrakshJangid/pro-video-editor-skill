# DIFF — reference.mp4 vs mine.mp4 (worst first)

Built frame-by-frame in code (`work/build.py`, PIL + ffmpeg). No After Effects.
All on-screen text rebuilt as real type in Romanized Hinglish (English alphabets only).
Frame timings measured from the reference (see `REF.md`); sentence mapping in `MAPPING.md`.

## Differences

1. **Source framing (biggest, unavoidable).** The user's raw clip is a close-up; the
   reference subject is distant/full-body. Same page, same clip window, same effect
   positions/timings — but the user fills the frame, so: E1 teal silhouette fills most
   of the clip, E8 sign sits mostly behind the head, E4 tracking label lands on the face.
   Fixing this would need reframing/cropping the user's clip inside the window, which
   would break the 1:1 page layout. Left as-is.
2. **E5 Comic Panels crops.** Panel zooms are approximated from the user's frames
   (face close-up top, wider face+shoulders bottom). REF panels show different camera
   moments; the layout, slide-in, captions and big teal word match.
3. **E6/E7 Newspaper.** Mine is upright with a slow zoom-drift; REF is tilted with a
   stronger whip-zoom. Headline/photo/columns are rebuilt type in Roman Hinglish:
   "YEH BAAT 100% SACH HAI" + user's grayscale photo + red marker ellipse on the caption.
4. **E9 Neon Script.** Word drawn on in the same window (f418–432) with glow, but set in
   a bold italic serif instead of REF's thin neon script; a dark-teal outline was added
   so "following" stays readable over bright skin. Spotlight is a vignette approximation
   of REF's soft light pool; "aur bhi / aa jaati hai." captions are white like REF.
5. **E10 Whip Blur captions overlap briefly.** "VIRAL HONE" and "SUSTAINABLE INCOME"
   are both on screen f508–534; REF swaps captions cleanly. Whip smear frames match.
6. **Fonts.** Only DejaVu family is installed, so title/list/caption letterforms differ
   slightly from REF's fonts. Sizes, positions, colours and weights are measured to match.
7. **Recap grid (f562–661).** Cell swaps every 16 frames; REF swaps at irregular points
   (~577/606/622/639/655). Grid cells reuse each effect's peak frame.
8. **Outro (f662–870).** Layout, lines, colours and top-right IG handle match REF;
   the faint blurred recap ghost behind the text and the centre IG-logo pop timing are
   approximations.
9. **Watermark drift + page details.** "@EDITA.VISUALS" drift path (top-right →
   bottom-left around f260–320) was mapped visually; the "Claude✱" starburst is drawn
   procedurally, not traced from REF.
10. **Audio.** User's voice plays 0–19.8s with a fade-out from 18.5s, then silence —
    same structure as REF (speech ends ~18.7s). Word timings follow the user's own
    Hinglish sentences (see `MAPPING.md`), so captions fire on the user's words.

## What matches

- Page: background, dot grid, title block, list rows/positions, active teal square,
  bottom pill — measured values from `REF.md`.
- Clip window x423–898, y513–1418 with soft shadow; all ten effects in REF order at
  REF frame ranges (E1 f0–39 … E10 f491–561, recap, outro).
- Teal colours: list `#12a698`, clip graphics `#14e6d7` core.
- E3 has exactly one inverted frame (f65), like REF.
- Jump check: frame-to-frame spikes only at intended transitions
  (f65 flash, f128 panels cut, f180 caption swap, f228 newspaper entry,
  f562/f578… recap swaps, f662 outro cut). No unintended jumps.
- Output: 1080×1920, 30fps, 871 frames, 29.033s — same as reference.
