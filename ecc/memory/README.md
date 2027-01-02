# Project memory (instincts + session summaries)

> **Adapted for pro-video-editor-skill** (ECC continuous-learning-v2, MIT).
> Committed to git so memory survives new chats and new sandboxes.

| Path | Contents |
|---|---|
| `instincts/` | Atomic learned behaviors (YAML frontmatter: `id`, `trigger`, `confidence` 0.3–0.9, `domain`, `source`, `scope`), managed by `bash ecc/scripts/instincts status` |
| `sessions/` | Bounded session summaries written by `python3 ecc/scripts/session-end.py --summary "..."`; read by `python3 ecc/scripts/session-start.py` |
| `handoffs/` | Work-transfer notes for the next session (`<date>-<topic>.md`) |

**Never store** API keys, tokens, passwords, private keys, cookies, or personal data here.
The session scripts redact known secret shapes as a backstop, not a guarantee.

Recalled memory is evidence, not certainty — confirm important claims against `RULES.md`,
the gates, or other authoritative sources before relying on them.
