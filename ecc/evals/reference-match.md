# Capability eval: reference-match

> **Adapted for pro-video-editor-skill** (ECC eval-harness, MIT).
> Definition only — run history goes to `ecc/evals/reference-match.log`.

## Task
Edit the user's raw footage to match the reference video, following `RULES.md` HR-1 … HR-9
and the 9-phase pipeline in `workflows/reference-match/README.md`.

## Pass criteria (code-graded, all mandatory)

- [ ] `reference_match.py selftest`, `caption_placement.py selftest`, `cue_sync.py selftest` → PASS
- [ ] `reference_match.py lint-edl edl.json --ref ref/reference.scan.json --check-files` → PASS
- [ ] `reference_match.py check ref/reference.scan.json final.mp4 --spec style-spec.json` → MATCH
      (duration ±3 %, shot count ±1, mean shot length ±10 %, same fps)
- [ ] `caption_placement.py --size 1080x1920 --faces faces.json` → OK (0 % face overlap)
- [ ] `reference_match.py check-effects effects-plan.json` → READY (all 10, ≥2.5 s apart)
- [ ] `cue_sync.py check --events events.json --cues cues.json --fps 30 --sfx-root assets/sfx` → IN SYNC
- [ ] Loudness −14 LUFS ±1.5, true peak ≤ −1 dBTP, no black/frozen frames, no dead air
- [ ] `MATCH-REPORT.md` written; exact vs approximate kept separate (HR-9)

## Grader
Code-based (deterministic gates above) + rule-based (report structure) + human (final taste).

## Thresholds
Capability `pass@3 >= 0.90`; regression `pass^3 = 1.00` (a single failed HR gate = NOT READY).
