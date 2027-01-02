# captions-face-safe
HR-2: captions never cover a face.
1. Write `faces.json` as a list of `{"t":[start,end],"box":[x,y,w,h]}` (pixels or 0–1 fractions).
2. Run `python3 scripts/caption_placement.py --size 1080x1920 --faces faces.json`.
3. OK → burn captions with `bash scripts/render.sh captions IN OUT subs.ass`, using only the band it reports.
4. FAIL → reframe or split the shot. Do not shrink the rule.
