# Subagent playbooks — ECC 72-agent delegation layer

> **Adapted for pro-video-editor-skill.** All 72 `*.md` files in this folder are copied
> from [affaan-m/ECC](https://github.com/affaan-m/ECC) `agents/` (MIT). Each is a
> self-contained role playbook with a Prompt Defense Baseline header (`name`,
> `description`, `tools`, `model`).
>
> **Arena note:** in Arena there is no separate subagent runtime — the main agent
> *adopts* the matching playbook for a phase and reports its result as if a delegate
> had returned it. In Claude Code / Codex these files work as real subagents. Either
> way the completion contract in `ecc/rules/video-editing.md` applies: one owner, one
> output file, one gate, no fire-and-forget.

## Which playbook fits which video-phase

### The 9-phase reference-match pipeline (`workflows/reference-match/README.md`)

| Phase | Primary playbook | Supporting playbooks |
|---|---|---|
| 1 Measure (reference) | `code-explorer` | `spec-miner`, `gan-planner` |
| 2 Style spec | `planner` | `architect`, `doc-updater` |
| 3 Conform footage | `code-simplifier` | `performance-optimizer` |
| 4 Plan EDL / effects / cues | `planner` | `gan-planner`, `chief-of-staff` |
| 5 Assemble | `build-error-resolver` | `e2e-runner` |
| 6 Grade / look | `gan-evaluator` | `tasteforge`-style review, `code-reviewer` |
| 7 Type & captions | `bengali-reviewer` *(language QA)* | `a11y-architect`, `code-reviewer` |
| 8 Sound | `silent-failure-hunter` | `e2e-runner` |
| 9 QC / verification | `verification-loop` skill + `code-reviewer` | `security-reviewer`, `e2e-runner`, `harness-optimizer` |

### Cross-cutting tasks

| Task | Playbook(s) |
|---|---|
| Complex task breakdown / multi-phase plan | `planner`, `architect`, `chief-of-staff` |
| Gate failure, ffmpeg error, broken recipe | `build-error-resolver` |
| Before committing scripts or hooks | `code-reviewer`, `security-reviewer`, `commit-reviewer` |
| Secret / prompt-injection check | `security-reviewer` (+ `ecc/scripts/security-scan.sh`) |
| Writing eval cases | `agent-evaluator`, `tdd-guide` |
| Session memory & instincts | `conversation-analyzer`, `harness-optimizer`, `loop-operator` |
| Documentation / report consistency | `doc-updater`, `docs-lookup` |
| Performance of render scripts | `performance-optimizer` |
| Cleaning up duplicated scripts | `refactor-cleaner`, `code-simplifier` |

> The remaining playbooks cover language/framework-specific code review and build
> resolution (Go, Rust, Java, Swift, Flutter, Django, FastAPI, Laravel, C++, etc.).
> They are kept complete (all 72) for honesty and provenance; use only the ones that
> match the work at hand.

## How to delegate one piece (Arena)

1. Read the matching `ecc/agents/<name>.md` playbook.
2. Give it a bounded task with **one output file** and **one gate command**.
3. Run the gate. If FAIL, fix it before starting the next dependent phase.
4. Report the result in the Phase summary — exact PASS/FAIL/SKIP, never a vibe.

**Example:**

> "Adopt `ecc/agents/code-reviewer.md` for `ecc/scripts/security_scan.py`.
> Output: review findings in chat only; gate: `bash ecc/scripts/security-scan.sh` → exit 0."
