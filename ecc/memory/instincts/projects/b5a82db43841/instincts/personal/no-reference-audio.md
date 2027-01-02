---
id: no-reference-audio
trigger: "when building the SFX or BGM layer for an edit"
confidence: 0.9
domain: "video-editing"
source: "user-rule"
scope: project
---

# Never Copy The Reference's Audio

## Action
Use only the user's library (assets/sfx/ first, then skills/media-use/audio/assets/sfx/).
Every SFX/BGM cue lands within ±2 frames of its picture event. Never extract or reuse
the reference video's SFX or music.

## Evidence
- Locked rules HR-3 and HR-4 in RULES.md
- Gate: workflows/reference-match/scripts/cue_sync.py check → IN SYNC
