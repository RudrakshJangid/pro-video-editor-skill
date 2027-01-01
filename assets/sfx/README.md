# assets/sfx — the user's own sound library

**Rule HR-3/HR-4 (`RULES.md`): the reference video's SFX and music are never copied.** Every cue comes
from here first; only what is missing falls back to the bundled library.

## Search order (always this order)

1. `assets/sfx/` — **the user's own files** (this folder). Wins on any name collision.
2. `skills/media-use/audio/assets/sfx/` — the bundled library
   (`whoosh`, `whoosh-short`, `whoosh-cinematic`, `pop`, `click`, `click-soft`, `chime`, `sparkle`,
   `glitch-1..3`, `impact-bass-1..2`, `riser`, `error`, `ping`, `notification`, `typing`,
   `key-press` + `manifest.json` with durations and descriptions).

Drop a file here and it is used immediately — no index to rebuild, no config to edit. Keep the file
name lowercase-with-dashes (`whoosh-short.mp3`) so the effect manifest's mapping still reads.

## Naming that keeps the mapping obvious

| Name it | So it is picked for |
|---|---|
| `whoosh.mp3`, `whoosh-short.mp3`, `whoosh-cinematic.mp3` | whip blur, comic panels, newspaper |
| `pop.mp3`, `bubble.mp3` | comic bubble |
| `glitch-1.mp3`, `flash.mp3` | negative flash |
| `click.mp3`, `click-soft.mp3` | tracking box lock-on, marker circle |
| `impact-bass-1.mp3`, `hit.mp3` | teal silhouette |
| `chime.mp3`, `sparkle.mp3` | neon script, sign behind her |
| `riser.mp3` | act breaks, pre-payoff |
| `music-*.mp3` | BGM beds (never the reference's track) |

## BGM

Put beds in `assets/music/` (or anywhere and pass the path). Record its tempo once in `bgm.json` so
the beat gate can check cuts against it:

```json
{"file": "assets/music/bed.mp3", "bpm": 92, "first_beat": 0.32, "target_lufs": -14}
```

```bash
python3 workflows/reference-match/scripts/cue_sync.py check \
        --events events.json --cues cues.json --fps 30 --music bgm.json --sfx-root assets/sfx
```

## Rules for the sound pass

- **One cue per picture event**, within ±2 frames. Two cues on one event only if one is a whoosh
  (motion) and one is an impact (hit).
- **No cue without an event** — a sound with nothing on screen is noise, and the sync tool fails it.
- **Loudness:** −14 LUFS integrated, true peak ≤ −1 dBTP, music bed ducked 4–6 dB under voice.
- **Never reuse the reference's audio file**, even as a reference for timing. Match the *idea*
  (a whoosh at the cut), not the recording.
- Fine print: check the licence of anything you drop in here yourself; the bundled library's credits
  are in `skills/media-use/audio/assets/sfx/CREDITS.md`.
