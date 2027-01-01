# Match report — `<reference>` → `<output>`

> Deliver this with the video. Two minutes of reading saves the person a re-edit request.
> Fill every line from a tool output or a frame you actually looked at; delete the hints in `> `.

## Numbers (machine gate)

| Check | Reference | Output | Result |
|---|---|---|---|
| duration | `<ref.duration_s>`s | `<out.duration_s>`s | PASS/FAIL |
| shot count | | | |
| mean shot length | | | |
| rhythm shape | profile | `<score>` | |
| fps / aspect | | | |
| integrated loudness | LUFS | LUFS | |

Verdict from `reference_match.py check --spec style-spec.json`: **MATCH / CLOSE / OFF**, score `n/n`.
> If it is not MATCH, say why it was accepted anyway — or do not deliver.

## The 10 mandatory effects (HR-6)

| # | Effect | At | SFX | Result |
|---|---|---|---|---|
| 01 | Teal Silhouette | `___s` | `impact-bass-1` | placed / moved / paired |
| 02 | Comic Bubble | `___s` | `pop` | |
| 03 | Negative Flash | `___s` | `glitch-1` | |
| 04 | Tracking Box | `___s` | `click` | |
| 05 | Comic Panels | `___s` | `whoosh-short` | |
| 06 | Newspaper | `___s` | `whoosh-cinematic` | |
| 07 | Marker Circle | `___s` | `click-soft` | |
| 08 | Sign Behind Her | `___s` | `sparkle` | |
| 09 | Neon Script | `___s` | `chime` | |
| 10 | Whip Blur | `___s` | `whoosh` | |

`check-effects`: **READY / NOT READY** · `cue_sync`: **IN SYNC / OUT OF SYNC** (±2 frames)

## Sound provenance (HR-3)

- SFX: `assets/sfx/` (user's own) for `<n>` cues; bundled library for `<n>`; **reference audio used: none**.
- BGM: `<track / bpm>` — not the reference's track.
- Loudness: `___ LUFS` integrated, true peak `___ dBTP`.

## Captions (HR-2)

- Caption band per shot from `caption_placement.py`: **OK** for all shots / layout changed on `<which>`.
- Face overlap: **0 frames**.

## What is exact

> e.g. cut times to the frame, shot order, the 4-frame dissolves at 3 boundaries, caption switch frames.

## What is approximate (and why)

| Thing | What I did | Consequence for the person |
|---|---|---|
| font | substituted `<family>` for `<reference family>` | letters set ~2% wider; re-check the headline |
| grade | matched by eye + signalstats, no LUT provided | shadows may sit 1 stop high |
| music | `<BPM/mood>` library track (reference track not licensed) | same tempo, different melody |
| shots n, m | raw had no equivalent; re-timed from `<x>` to `<y>` | pacing kept, content differs |

## What a human should look at before posting

1. > the hook (0–3 s): does it read without sound?
2. > any face close-up where the crop might be tight.
3. > the CTA frame, against the platform's safe area.

## Files

- deliverable: `final.mp4`
- reference scan: `ref/reference.scan.json` · output scan: `work/final.scan.json`
- style spec: `style-spec.json` · edl: `edl.json` · build script: `work/build.sh`
- side-by-side sheets: `work/compare/*.png`
