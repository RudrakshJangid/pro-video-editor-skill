# Final: raw-video editing kit

A small, standalone kit for editing raw videos. It works **with a reference video** (match its feel) and **without one** (edit from a brief). It keeps only the skills needed for that job.

Start here: `SKILL.md` (agent entry) and `RULES.md` (the only rule set).

## Setup
```bash
./bootstrap.sh --tools-only   # ffmpeg + ffprobe only (fast, ~5 s)
./bootstrap.sh                # also clones OpenMontage and runs its make setup
bash tests/self-test.sh       # 14 checks, no external media needed
```

## Layout
```
SKILL.md                 entry point for the agent (both modes)
RULES.md                 HR-1..HR-9 rules and their gates
bootstrap.sh             installs tools (and optionally OpenMontage)
skills/                  one folder per skill, each with SKILL.md
workflows/reference-match/   HR-1 gate + reference scan
scripts/                 probe, render recipes, face-safe captions, sfx sync, effects gate
assets/sfx/              your own SFX/BGM library (HR-3)
tests/self-test.sh       end-to-end check of tools and gates
```

## Gates at a glance
```bash
python3 scripts/probe.py clip.mp4 --out scan.json
python3 workflows/reference-match/reference_match.py check ref.json scan.json   # HR-1 (reference mode)
python3 scripts/caption_placement.py --size 1080x1920 --faces faces.json        # HR-2
python3 scripts/cue_sync.py check --events ev.json --cues cues.json --fps 30 --sfx-root assets/sfx   # HR-3/4
python3 scripts/effects_plan.py check --plan effects-plan.json                  # HR-6/7
bash scripts/render.sh freeze-check out.mp4                                     # HR-8
```

## What was removed from the old repo
- 130+ non-video skills (email, github, figma, research, news, etc.)
- ECC subagent layer, instincts, hooks and evals
- Duplicate indexes, provenance logs and old prompts
Old rule files are not loaded here, so there is one rule set only.
