# Rules (single source of truth)

These rules apply to every video edit in this repo, with or without a reference.
Nothing else in this repo overrides them. Old rule sets are not loaded.

| ID | Rule | Gate |
|----|------|------|
| HR-1 | Reference-match: duration within ±3%, shot count ±1, mean shot length ±10%, same pacing shape, same fps. (Only when a reference exists.) | `workflows/reference-match/reference_match.py check` |
| HR-2 | Captions NEVER cover a face. Bottom band preferred, top band fallback. | `scripts/caption_placement.py` |
| HR-3 | Never copy reference SFX or music. Use `assets/sfx/` first, then bundled audio. | `scripts/cue_sync.py check` (provenance) |
| HR-4 | SFX/BGM cues land within ±2 frames of a picture event. No cue without an event. | `scripts/cue_sync.py check` |
| HR-5 | B-roll is the best available. Generated b-roll passes the de-AI pass (`skills/broll-deai`). | manual review against brief |
| HR-6 | All 10 mandatory effects appear in every video: Teal Silhouette, Comic Bubble, Negative Flash, Tracking Box, Comic Panels, Newspaper, Marker Circle, Sign Behind Her, Neon Script, Whip Blur. | `scripts/effects_plan.py check` |
| HR-7 | Effects at least 2.5 s apart. No effect on a face or in the caption band. | `scripts/effects_plan.py check` |
| HR-8 | Never deliver a FAIL: loudness -14 LUFS ±1.5, true peak ≤ -1 dBTP, no black frames, no frozen frames, no dead air. | `scripts/render.sh freeze-check`, `scripts/probe.py` |
| HR-9 | Report measured values and approximate values separately. Never call an estimate a measurement. | report format |

## Language
- Chat replies to the user: Hinglish (Roman script), short and direct.
- Repo files, code, commit messages: English.

## Gate failures
A gate that fails stops delivery. Fix the edit. Do not weaken the rule.
