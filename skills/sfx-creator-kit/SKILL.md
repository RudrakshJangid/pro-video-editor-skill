---
name: sfx-creator-kit
description: User's personal 188-sound studio SFX Creator Kit (stereo 48 kHz 24-bit WAVs with exact sync_ms frame-alignment markers and stdlib stem builder make_track.py). Use whenever adding whooshes, impacts, risers, hook stacks, kinetic-type taps, UI pops, or Foley (camera shutters, cash, flashes, ticks) to any video edit.
---

# SFX Creator Kit (Personal 188-SFX Library)

This skill connects video edits directly to the user's personal **188-sound stereo 48 kHz 24-bit WAV** library (`kit/WAV/`), complete with frame-accurate `sync_ms` markers (`kit/Catalog.json`) and a zero-dependency stem renderer (`kit/make_track.py`).

## Categories (188 stereo 48 kHz / 24-bit WAVs)

| Category | Count | Best used for |
|---|---|---|
| `Hooks` | 8 | Layered 2–3 s opening sequences (use standalone on an opening hook) |
| `Hits` | 36 | Hard landings, sub drops, snaps, flashes, shatters, logo stings |
| `Moves` | 24 | Camera speed peaks, whip pans, swooshes, whooshes, wipes, zooms |
| `Risers` | 15 | Anticipation swells, charges, scans, cinema risers, tension drones |
| `Type` | 44 | Kinetic typography bursts, key clicks, emphasis taps, headline accents |
| `UI` | 42 | Card pops, badge pings, glints, toggles, flicks, bells, confirms |
| `Foley` | 19 | Camera shutters, camera flash, cash/jackpot, ticking, crackles, switches |

## Step 0 — Verify (or Restore in a Fresh Sandbox)

The audio assets live in `skills/sfx-creator-kit/kit/` (gitignored so personal third-party audio is not redistributed in a public Git repository).

Check if the local kit is ready:

```bash
python3 skills/sfx-creator-kit/scripts/sfx_lookup.py --stats
```

If `kit/` is missing in a fresh sandbox, restore it in one step from the user's Google Drive:

1. Download Drive file ID **`1ZdIFu-DanxP7xWODvMaRGAgk2J1iXuYp`** (`Sfx file`, 40.6 MB zip) using `google_drive.download_file`.
2. Extract and verify all 188 SHA-256 checksums:

```bash
python3 skills/sfx-creator-kit/scripts/sfx_lookup.py --restore-zip "google_drive/Sfx file"
rm -f "google_drive/Sfx file"
```

## Step 1 — Search Cues by Category / Keyword / Duration

```bash
python3 skills/sfx-creator-kit/scripts/sfx_lookup.py --category Hits --max-ms 1200
python3 skills/sfx-creator-kit/scripts/sfx_lookup.py --category Moves --query whoosh
python3 skills/sfx-creator-kit/scripts/sfx_lookup.py --category Foley --query camera
python3 skills/sfx-creator-kit/scripts/sfx_lookup.py --category Type --limit 15
```

Every result gives the exact `id`, `duration_ms`, `sync_ms` (lead time from file start to peak transient), and placement notes.

## Step 2 — Write `Cues.csv` & Render a Sync-Aligned 48 kHz Stem

Create a chronological UTF-8 CSV with exact header:

```csv
event_s,id,rate,gain_db,pan,note
1.500,c05_sub,1.0,-9.0,0.0,Hook hard cut to massive loss
9.850,h15_rev,1.0,-10.0,0.0,Glitch transition whip
24.450,c01_camera,1.0,-11.0,0.0,Triptych portrait snap
```

- `event_s`: exact picture event time in seconds (`make_track.py` automatically subtracts `sync_ms / (1000 * rate)` so rises/whooshes peak ON the exact cut frame).
- `rate`: `1.0` normal (`0.9`–`1.1` for subtle pitch variation on repeated taps).
- `gain_db`: start around `-14` dB for subtle type/UI taps and `-9` to `-11` dB for main cut hits/whooshes, then verify against voiceover & `-14 LUFS` master target.
- `pan`: `-1.0` left, `0.0` center, `+1.0` right.

Render the stereo 48 kHz 24-bit SFX stem (must pass an unused `.wav` output path):

```bash
python3 skills/sfx-creator-kit/kit/make_track.py path/to/Cues.csv <VIDEO_DURATION_S> path/to/sfx_stem.wav
```

## Step 3 — Mix & Verify

Mix `sfx_stem.wav` at timeline `0.000 s` underneath the voiceover (voice stays dominant; never bury consonants or fill pauses/filler words), duck music cleanly, and verify integrated loudness (`~-14 LUFS`, true peak `<= -1.0 dBTP`) on the final exported MP4 via `ffmpeg -af ebur128=peak=true`.
