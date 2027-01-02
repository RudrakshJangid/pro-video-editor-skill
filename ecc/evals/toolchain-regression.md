# Regression eval: video-gates & recipes

> **Adapted for pro-video-editor-skill** (ECC eval-harness, MIT).
> Run before touching user footage in a new sandbox, and after any script change.

## Tests

| Check | Command | Expected |
|---|---|---|
| Gate self-test | `python3 workflows/reference-match/reference_match.py selftest` | PASS |
| Caption self-test | `python3 workflows/reference-match/scripts/caption_placement.py selftest` | PASS |
| Cue self-test | `python3 workflows/reference-match/scripts/cue_sync.py selftest` | PASS |
| Effect recipes | `./workflows/reference-match/tests/ffmpeg-recipes.sh` | all checks PASS |
| Secret scan | `bash ecc/scripts/security-scan.sh` | high=0, warnings=0 |
| ECC runner | `bash ecc/scripts/verify-export.sh` | FAIL=0 (SKIP = no job files supplied) |

## Result line format (append to `ecc/evals/toolchain-regression.log`)

`YYYY-MM-DD | <commit short> | PASS/FAIL | <details>`

Regression threshold: `pass^3 = 1.00` — a flaky gate blocks delivery.
