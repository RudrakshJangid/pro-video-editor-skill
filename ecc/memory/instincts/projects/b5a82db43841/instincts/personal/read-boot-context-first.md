---
id: read-boot-context-first
trigger: "at the start of every new chat, before answering or running any command"
confidence: 0.9
domain: "video-editing"
source: "session-learning"
scope: project
---

# read-boot-context-first

## Action
run python3 ecc/scripts/session-start.py once and read its entire output (permanent ledger MEMORY.md + recent sessions + instincts + handoffs), then follow AGENTS.md/RULES.md and execute the user's command

## Evidence
- Captured from a session summary; verify against RULES.md and the gates before relying on it.
