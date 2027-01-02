---
id: captions-never-on-face
trigger: "when placing captions on any shot"
confidence: 0.9
domain: "video-editing"
source: "user-rule"
scope: project
---

# Captions Never On The Face

## Action
Place captions only in a band with 0% overlap with the main character's face. If no band
clears the face, change the shot's layout (reframe / split / card) — never shrink the rule
and never report "mostly off" as OK.

## Evidence
- Locked rule HR-2 in RULES.md
- Gate: workflows/reference-match/scripts/caption_placement.py → OK (exit 0)
