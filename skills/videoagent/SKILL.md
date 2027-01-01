---
name: videoagent
description: HKUDS/VideoAgent — agentic video understanding, shot detection, timestamped transcripts and semantic clip search, plus a non-destructive FFmpeg timeline. Use its `scenes` command to get shot boundaries of the reference without any API key, and its transcript/semantic index when footage has to be found by words or meaning.
---

# VideoAgent (HKUDS) — understanding side of the job

VideoAgent is a **second pair of eyes on footage**, not a replacement for this repo's pipeline.
Anthropic-style "one prompt → an edit" agent on top of ffmpeg: it measures shot boundaries,
transcribes speech with timestamps, describes shots with a vision model, builds a semantic index you
can search in natural language, and holds a non-destructive timeline that it previews and exports.

It supplies **measurements and description**. The cut, the rules and every gate still come from
`workflows/reference-match/` — see "What it never decides" below.

Upstream: [HKUDS/VideoAgent](https://github.com/HKUDS/VideoAgent) · MIT · clone commit
`f60081226ed7ddb12f15160fcb21aa4e77280a1c` (2027-01-01). Install notes and the verified/unverified
split live in [`README.md`](README.md) — read that before promising a capability.

## The one command that works with no key, no GPU, no model

```bash
export PATH="$HOME/.local/bin:$PATH"
VideoAgent/.venv/bin/videoagent scenes reference.mp4            # shot list, source seconds
VideoAgent/.venv/bin/videoagent scenes reference.mp4 --threshold 10 --min-duration 1 --limit 100
```

It prints `shot · start · end · scene id` from ffmpeg's `scdet` filter, and caches the result in
`.videoagent/memory/index.sqlite` in the current directory, keyed by the file's fingerprint and the
detection settings. **This is a cross-check for Phase 1 of the reference-match pipeline**: run it
next to `reference_match.py scan` and reconcile the two shot lists before you write the EDL. A shot
boundary both tools agree on is a boundary worth trusting; one only `scdet` sees is usually a fast
camera move or a flash, not a cut.

Do **not** adopt its numbers as the reference's truth by itself — `reference_match.py check` (HR-1)
is the gate, and it reads the scan file, not VideoAgent's table.

## The rest of its surface

| Command | Needs | What you get |
|---|---|---|
| `scenes <video>` | ffmpeg + ffprobe only | shot boundaries, paged, cached |
| `index <video> --mode transcript` | `OPENROUTER_API_KEY` (or a local OpenAI-compatible server) | timestamped speech, resumable per part |
| `index <video> --mode visual` / `all` | same | shot descriptions from sampled frames |
| `search-transcript "line of dialogue"` | a finished transcript index; **runs offline** | source time ranges of matching speech |
| `search-video "waves on a rocky shore"` | embeddings model | ranked moments by meaning |
| `similar-shots <video> <scene-id>` | embeddings and/or local frames | other shots that look like it |
| `run --mode light` | `OPENROUTER_API_KEY`, Node 22, `videoagent setup-pi` | Pi agent: plans an edit against a timeline, previews and exports with ffmpeg |
| `run --mode workflow` | 8 GB GPU + model weights (CosyVoice, fish-speech, seed-vc, DiffSinger, Whisper, ImageBind) | the paper's multi-agent graph: TTS/SVC, commentary, meme and music-video remakes |

Where each maps into this repo's 9-phase pipeline:

- **Phase 1 measure** — `scenes` cross-checks the shot list.
- **Phase 2 read it** — `index --mode visual` + `search-video` are a fast way to find what the
  reference is actually doing when the frames are hard to read; write findings into `style-spec.json`
  yourself, do not paste its prose into the spec.
- **Phase 3 conform** — `search-transcript` finds the exact span by dialogue. Still produce
  `work/transcript.json` in this repo's format (word timestamps) before Phase 4, because
  `cue_sync.py` and caption placement read ours.
- **Phase 4 / 7** — its Light-mode timeline (`insert`, preview, export) is a **scratch pad** for
  trying a sequence. Nothing is delivered from it: the delivery is built from `edl.json` by
  `ffmpeg-master` recipes and gated.

## What it never decides

VideoAgent knows nothing about this user's locked rules, and its defaults contradict some of them.

| Rule | What VideoAgent would do by default | What this repo requires |
|---|---|---|
| HR-2 captions never on the face | burns/burns-in captions where the timeline says | `caption_placement.py` → `OK`, layout changes if no band clears the face |
| HR-3 never copy the reference's audio | can copy audio from any source it is given | `assets/sfx/` + `skills/media-use` only |
| HR-4 SFX/BGM within ±2 frames | its own timeline placement | `cue_sync.py check` → `IN SYNC` |
| HR-6 all 10 effects always | no such concept | `check-effects` → `READY` |
| HR-8 loudness −14 LUFS ±1.5 | normalizes to its own target | delivery spec in `video-delivery-specs` |

So: **use it to look and to measure, never as the gate.** If its suggestion is good, it enters the
job as a line in `edl.json` / `effects-plan.json` / `cues.json` and passes the same gates as
everything else. A render straight out of VideoAgent is not a delivery.

## Rules of engagement

1. **Never run it inside the repo root as a workspace.** `videoagent run`, `index` and `scenes`
   write `.videoagent/memory/` and session state into the current directory. Do that work in
   `work/va/` (gitignored with the rest of `work/`) — not in `$REPO_DIR`.
2. **Media leaves the machine** in Light mode: frames and prompts go to OpenRouter. Only pass
   footage the user has cleared for that, and say it out loud before the first `--allow-media` run.
   `scenes` and `search-transcript` send nothing.
3. **Do not install model weights** for Workflow Mode without the user asking. They are GBs, several
   hosts are blocked here, and every capability they add is already covered by
   `workflows/reference-match/` + `skills/`.
4. Report VideoAgent-derived numbers as **estimates** unless they came out of this repo's gates —
   HR-9 forbids blurring measured and approximate.

## Related

- `workflows/reference-match/README.md` — the pipeline this feeds (and the gates that outrank it).
- `reverse-any-video`, `reverse-engineer`, `rea-video` — the existing ingest skills; VideoAgent adds
  shot-level search and dialogue lookup they do not have, so it complements rather than replaces.
- `whisper` — local transcription with word timestamps; prefer it when the footage cannot leave the
  machine.
