---
id: all-ten-effects
trigger: "when assembling any video, with or without a reference"
confidence: 0.9
domain: "video-editing"
source: "user-rule"
scope: project
---

# All 10 Mandatory Effects, Every Time

## Action
Include all 10 effects listed in workflows/reference-match/effects.json in every delivery.
Keep them ≥2.5 s apart, off the face, and out of the caption band while a caption is up.

## Evidence
- Locked rules HR-6 and HR-7 in RULES.md
- Gate: reference_match.py check-effects → READY
