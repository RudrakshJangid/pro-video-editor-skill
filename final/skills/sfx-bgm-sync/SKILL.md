# sfx-bgm-sync
HR-3/HR-4: sounds come from `assets/sfx/` only, and each sits within ±2 frames of a picture event.
1. List picture events (cuts, effect starts) in `events.json`: `[{"t":1.2,"name":"cut"}]`.
2. List cues in `cues.json`: `[{"t":1.2,"file":"assets/sfx/whoosh.wav","kind":"sfx"}]`.
3. Run `python3 scripts/cue_sync.py check --events events.json --cues cues.json --fps 30 --sfx-root assets/sfx`.
4. Mix: `bash scripts/render.sh sfx IN OUT cues.tsv` (tab-separated `time<TAB>file`).
