# raw-footage-edit
Cut raw clips into a finished video without a reference.
1. Scan: `python3 scripts/probe.py RAW.mp4 --out scan.json`.
2. Pick the best takes by speech and faces. Note start/end seconds.
3. Trim each: `bash scripts/render.sh trim IN OUT START END`.
4. Join: write `list.txt` as `file 'clip.mp4'` lines, then `bash scripts/render.sh concat OUT.mp4 list.txt`.
5. Format: `bash scripts/render.sh vertical IN OUT` for 9:16 (keep HR-2 in mind).
6. Pace: `bash scripts/render.sh speed IN OUT 0.8` for slow parts, `1.25` for fast.
7. Loudness: `bash scripts/render.sh loudnorm IN OUT` (HR-8).
8. Check: `bash scripts/render.sh freeze-check OUT.mp4`, then `scripts/probe.py OUT.mp4`.
