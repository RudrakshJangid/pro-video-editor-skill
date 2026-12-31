---
name: reading-time-gate
description: Check that on-screen text in a video stays up long enough to be read. Reads .ass subtitles or a JSON timeline of overlays (Remotion, HyperFrames, After Effects export) and fails on titles, lower thirds or CTAs that leave too soon, exceed the reading speed, or sit under the app UI in vertical video. Use before the final render of any short, reel, long video, lyric video or promo.
---

# Reading time gate

Pace comes from motion and cuts, never from pulling text away before it can be read. A line can slam in
fast and then hold. This measures the hold. It needs only Python, no GPU and no ffmpeg, so run it on all
the text rather than a sample.

```bash
python <skill-dir>/scripts/reading_gate.py subs.ass
python <skill-dir>/scripts/reading_gate.py timeline.json --max-cps 20
```

Exit 0 is GREEN. Exit 1 is RED and lists every failing line.

## What it checks

| Check | Limit | Applies to | Result |
|---|---|---|---|
| Settled time | 1-3 words: 0.8 s. Longer: 0.3 s per word, minimum 1.2 s | overlays | fail |
| Reading speed | 17 characters per second (`--max-cps`) | overlays | fail |
| Line length | 42 characters | everything | warning |
| Vertical safe zone | bottom 480 px, top 240 px, sides 90 px on 1080x1920 | all text, `.ass` only | fail |
| Caption flash | 0.25 s (`--flash`) | captions | warning |

Settled time is end minus start minus the entry and exit animation. `\fad(in,out)` is read from `.ass`;
JSON items carry `enter` and `exit`.

Captions follow a voice, so the reading floor does not apply to them; the safe zone does. A line counts as a caption when it
has `\k` karaoke tags, when its style is passed with `--caption-style NAME`, or when its JSON item says
`"kind": "caption"`.

```json
[{"text": "Founded in 1921", "start": 4.2, "end": 6.0, "enter": 0.3, "exit": 0.2}]
```

## When it is RED

Do not speed the text up. Extend the hold, cut words, or split the scene, in that order.

## Limits

- 17 characters per second is a strict subtitle value. Netflix has used different figures by language,
  so set `--max-cps` for yours.
- The safe zone is a conservative guess. Apps move their UI and publish no stable number. Look at one
  export on a phone and tune `--zone-bottom`.
- Fades written with anything other than `\fad`, such as `\t` or `\fade`, are not subtracted.
- For `\pos` and `\move` it checks the anchor point, not the full width or height of the text.
- It cannot see automatic line wrapping done by the renderer.
