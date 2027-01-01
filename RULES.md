# RULES.md — this user's locked video rules

> **Read this file before any video job, in every new chat.** These are standing instructions from
> the user, not defaults. They override stylistic preference, and a skill that contradicts them loses.
> Nothing here needs to be asked again. If a rule cannot be met, say which one and why — never
> silently skip it.

Short paste-in prompt for a fresh chat: **[`PROMPT.txt`](PROMPT.txt)**.

---

## The job this repo exists for

**The user gives a reference video and their own raw footage, and wants the raw footage edited the
same way as the reference.** Reference supplies the **form** (clock, cut rhythm, framing, camera
moves, grade, type system, effect placement); the raw footage supplies the **content** (their face,
product, words). Run `workflows/reference-match/README.md`. Never copy the reference's footage,
script, music or SFX.

---

## Locked rules

| # | Rule | Gate (machine-checkable) |
|---|---|---|
| **HR-1** | **Follow the reference's edit, frame for frame:** same duration (±3 %), same shot count (±1), same mean shot length (±10 %), same pacing shape, same fps. | `reference_match.py check ref.json out.json` → `MATCH` |
| **HR-2** | **Captions NEVER on the main character's face.** Not "mostly off", not 3 % overlap — never. If no band clears the face, change the shot's layout (reframe / split / card) — do not shrink the rule. | `scripts/caption_placement.py` → `OK` (exit 0) |
| **HR-3** | **Never copy the reference's SFX or background music.** Use only the user's own library: `assets/sfx/` first, then `skills/media-use/audio/assets/sfx/`. | `scripts/cue_sync.py` keeps only library files; report lists every cue file |
| **HR-4** | **SFX and BGM are always perfectly in sync:** every cue within **±2 frames** of its picture event, no cue without an event, cuts on the beat where the reference cuts on the beat. | `scripts/cue_sync.py check` → `IN SYNC` |
| **HR-5** | **Always add the best b-roll**, in the reference's slots: real footage first, then `capture-broll` (real screen recordings), generated only as a fallback — and anything generated goes through `workflows/b-roll-match` so it does not look AI-made. | strip test in `workflows/b-roll-match` §5 |
| **HR-6** | **All 10 mandatory effects appear in every video**, reference or no reference: Teal Silhouette, Comic Bubble, Negative Flash, Tracking Box, Comic Panels, Newspaper, Marker Circle, Sign Behind Her, Neon Script, Whip Blur. | `reference_match.py check-effects` → `READY` |
| **HR-7** | **Effects and captions never fight:** no effect on the face, none in the caption band while a caption is up, ≥2.5 s apart (pairs only on different layers). | same `check-effects` (spacing / face / caption rows) |
| **HR-8** | **Never deliver a FAIL.** Loudness −14 LUFS (±1.5), true peak ≤ −1 dBTP, no black/frozen frames, no dead air, safe areas respected, captions never on the face. | `video-delivery-specs/references/qc-checklist.md` + `visual_qa` |
| **HR-9** | **Report what is exact and what is approximate** with every delivery: MATCH numbers, substituted fonts, re-timed shots, generated inserts, effect list with timestamps. | `workflows/reference-match/match-report.template.md` |

### Language
The user writes Hinglish. **Reply in Hinglish (Roman script)** — short, direct, no jargon walls.
Keep repository files, code and commit messages in English.

### Never again
Do not ask about, or re-litigate, any of these: captions on the face (never), copying reference
audio (never), whether to add the 10 effects (always), whether to add b-roll (always), which SFX to
use (the library), whether sync is "close enough" (±2 frames, always).

---

## Files that implement these rules

`AGENTS.md` is the one-screen entry point for any agent session — read order, this rule list, the
tool install and the honest limits. It points here; this file remains the authority.

| File | What it holds |
|---|---|
| `AGENTS.md` | session entry point (read order, rules summary, tools, limits) |
| `workflows/reference-match/README.md` | the 9-phase pipeline (intake → measure → read → conform → EDL → assemble → look → type/captions → sound → QC) |
| `workflows/reference-match/EFFECTS.md` | the 10 effects, recipes, placement and density guard |
| `workflows/reference-match/effects.json` | machine-readable effect manifest (ids, layers, durations, SFX, "never here") |
| `workflows/reference-match/style-spec.template.json` | analysis contract filled in phase 2 |
| `workflows/reference-match/edl.template.json` | the cut plan, linted before rendering |
| `workflows/reference-match/reference_match.py` | `scan` · `lint-edl` · `check` · `check-effects` · `selftest` |
| `workflows/reference-match/scripts/caption_placement.py` | face-free caption band (HR-2) |
| `workflows/reference-match/scripts/cue_sync.py` | SFX/BGM sync proof (HR-3, HR-4) |
| `workflows/reference-match/scripts/render_effects.py` | the 5 graphic effect layers, drawn without a browser; face-aware placement |
| `workflows/reference-match/tests/ffmpeg-recipes.sh` | proves every effect recipe still renders (22 checks) |
| `scripts/install-media-tools.sh` | rootless ffmpeg/ffprobe/pillow/opencv — the tools that make the gates runnable |
| `workflows/b-roll-match/README.md` | b-roll brief + de-AI pass + strip test (HR-5) |
| `assets/sfx/README.md` | where the user's own SFX live and how they override the library |
| `skills/INDEX.md` | every skill, its source, and the prune record |

## The order to work in (never shuffled)

```
0 setup + rights
1 measure the reference         → ref/reference.scan.json
2 read it (style spec)          → style-spec.json
3 conform raw + transcript      → work/master.mp4, work/transcript.json
4 plan: EDL + effects + b-roll slots + cue map
5 assemble the cut              → reference_match.py check (HR-1)
6 grade                         → colour-match stills
7 type, captions, 10 effects    → caption_placement.py + check-effects (HR-2, HR-6, HR-7)
8 sound: library SFX + BGM      → cue_sync.py (HR-3, HR-4)
9 QC + deliver                  → all gates + MATCH-REPORT
```

Effects are planned in **phase 4** (they cost timing), built in **phase 7**, and their SFX cues are
written into the **phase 8** cue map — never bolted on after the render.

## Definition of done

All of these, on the delivered file:

```bash
python3 workflows/reference-match/reference_match.py selftest                       # gate itself works
python3 workflows/reference-match/reference_match.py lint-edl edl.json --ref ref/reference.scan.json --check-files
python3 workflows/reference-match/reference_match.py check ref/reference.scan.json final.mp4 --spec style-spec.json
python3 workflows/reference-match/reference_match.py check-effects effects-plan.json
python3 workflows/reference-match/scripts/caption_placement.py --size 1080x1920 --faces faces.json
python3 workflows/reference-match/scripts/cue_sync.py check --events events.json --cues cues.json --fps 30 --sfx-root assets/sfx
```

plus the strip test for any generated insert, and a `MATCH-REPORT.md` listing the 10 effects with
their timestamps.
