---
id: never-deliver-fail
trigger: "before reporting any video edit as done"
confidence: 0.9
domain: "video-editing"
source: "user-rule"
scope: project
---

# Never Deliver A FAIL

## Action
Run bash ecc/scripts/verify-export.sh --all on the delivered file. Check −14 LUFS ±1.5,
true peak ≤ −1 dBTP, no black/frozen frames, no dead air. If any applicable gate fails,
fix it or say which rule cannot be met — never deliver a FAIL and never mark SKIP as PASS.

## Evidence
- Locked rule HR-8 in RULES.md, definition of done
