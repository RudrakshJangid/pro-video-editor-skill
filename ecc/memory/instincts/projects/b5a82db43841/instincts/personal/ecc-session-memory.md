---
id: ecc-session-memory
trigger: "when starting or ending a session in this workspace"
confidence: 0.8
domain: "video-editing"
source: "session-learning"
scope: project
---

# ecc-session-memory

## Action
run python3 ecc/scripts/session-start.py before work and session-end.py --summary with a bounded summary before finishing

## Evidence
- Captured from a session summary; verify against RULES.md and the gates before relying on it.
