# Raw-video editing — agent entry

Read `RULES.md` first. Every rule there applies in both modes.

## Step 0: pick a mode
- **Reference mode**: the user gave a reference video. Match its duration, shot count, pacing and fps (HR-1). Follow `skills/reference-match/SKILL.md`.
- **Reference-free mode**: no reference. Build the cut from the brief and the raw footage. Use the same gates, skip HR-1. Follow `skills/raw-footage-edit/SKILL.md`.

## Step 1: ingest
1. `python3 scripts/probe.py RAW.mp4 --out scan_raw.json` — measured duration, fps, size, cuts, loudness.
2. Note speech and faces. Build `faces.json` for HR-2.

## Step 2: edit
Use the skill for the job:
| Need | Skill |
|------|-------|
| Trim, join, speed, 9:16, subtitles, loudness | `skills/raw-footage-edit` |
| Match a reference's structure | `skills/reference-match` |
| Captions that avoid faces | `skills/captions-face-safe` |
| The 10 mandatory effects | `skills/mandatory-effects` |
| SFX/BGM on cues | `skills/sfx-bgm-sync` |
| Generated b-roll | `skills/broll-deai` |
| Full multi-stage production (heavy) | `skills/openmontage-pipelines` |

## Step 3: gate and deliver
Run every gate in `RULES.md`. A FAIL blocks delivery. Fix the edit, do not change the rule.

## Step 4: report (HR-9)
Give measured values and approximate values in separate lists. Reply to the user in Hinglish (Roman script), short and direct. Keep repo files in English.
