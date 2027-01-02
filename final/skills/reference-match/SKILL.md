# reference-match
Use only when a reference exists. Goal: same structure, own content.
1. Scan reference: `python3 workflows/reference-match/reference_match.py scan REF.mp4 --out ref.json`.
2. Plan cuts so the shot count is within ±1 and the mean shot length within ±10% of `ref.json`.
3. Keep the reference's fps and its rough duration (±3%).
4. Scan output, then gate: `python3 workflows/reference-match/reference_match.py check ref.json out.json`.
5. Never copy reference audio or SFX (HR-3).
