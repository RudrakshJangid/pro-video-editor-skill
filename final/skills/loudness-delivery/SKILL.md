# loudness-delivery
HR-8: −14 LUFS ±1.5, true peak ≤ −1 dBTP, no black or frozen frames, no dead air.
1. `bash scripts/render.sh loudnorm IN OUT`.
2. `python3 scripts/probe.py OUT --out final.json` and check `loudness_i` and `true_peak`.
3. `bash scripts/render.sh freeze-check OUT`.
Any FAIL: fix and rerun. Do not deliver.
