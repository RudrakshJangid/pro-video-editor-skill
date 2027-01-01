# AGENTS.md — read this first

This repo is a working video-editing kit. It exists for one job, described in `RULES.md`:
**copy a reference edit onto the user's raw footage, every time, the same way.**

If you are an agent starting a session here, do these four things before answering anything about
editing, rendering or effects:

1. `RULES.md` — the user's locked rules (HR-1 … HR-9), the gates, and the definition of done.
2. `SKILL.md` — what every file, script and skill in this repo does.
3. `workflows/reference-match/README.md` — the 9-phase pipeline. Do not reorder it.
4. `workflows/reference-match/EFFECTS.md` — the 10 mandatory effects and their recipes.

Chat language with the user: Hinglish. Everything written into this repo: English.

## The rules you must not re-litigate

Lifted from `RULES.md`, which is the authority if this list ever drifts:

- **HR-1** the output matches the reference: duration, shot count, pacing, fps.
- **HR-2** captions are **never** on the main character's face. Not 3 % overlap. Change the shot's
  layout instead. Gate: `workflows/reference-match/scripts/caption_placement.py` → `OK`.
- **HR-3** never copy the reference's SFX or music. The user's library (`assets/sfx/`) wins over the
  bundled one.
- **HR-4** every SFX/BGM cue lands within ±2 frames. Gate: `workflows/reference-match/scripts/cue_sync.py`.
- **HR-5** the best b-roll is added, and generated inserts must not look AI-made (de-AI pass in
  `workflows/b-roll-match/`).
- **HR-6** all 10 effects appear in every video, whether the reference has them or not. Gate:
  `reference_match.py check-effects` → `READY`.
- **HR-7** effects stay ≥ 2.5 s apart and out of the caption band while a caption is up.
- **HR-8** never deliver a FAIL: −14 LUFS ±1.5, true peak ≤ −1 dBTP.
- **HR-9** report measured numbers and estimates separately; never blur the two.

## Tools before work

```bash
export PATH="$HOME/.local/bin:$PATH"
./scripts/bootstrap.sh --check                    # what is present
./scripts/install-media-tools.sh --with-python    # ffmpeg, ffprobe, pillow, opencv — no root
./scripts/install-raea.sh --check                 # optional: Render Anything engine
./scripts/bootstrap.sh --with-videoagent          # optional: shot list + transcript search (VideoAgent)
```

`ffmpeg`, `ffprobe`, Chromium and the Python venv do **not** survive between sandboxes. Re-run the
two installers in every new session.

## What the tools genuinely cannot do — say so, do not fake it

- **No Chromium** on a rootless box (it needs `libnspr4`/`libnss3`). Then HTML/CSS scenes will not
  render: effects 02/05/06/07/09 come from `workflows/reference-match/scripts/render_effects.py` (Pillow layers, face-aware
  placement) composited by `ffmpeg` — see `workflows/reference-match/EFFECTS.md` §"Without a browser".
- **08 Sign Behind Her needs a real matte.** `media-use generate --type cutout`, or opencv GrabCut on
  a stiller moment. A crawling matte looks worse than no effect.
- **VideoAgent cannot see a video here.** Its `scenes` command (shot boundaries, ffmpeg `scdet`) works
  offline; transcription, semantic search and both of its agent modes need an OpenRouter key or an
  8 GB GPU with Hugging Face weights, so do not offer them — see `skills/videoagent/README.md`.
- **The raea binary may not download** (its release host is often blocked; there is no npm package).
  The vendored skill at `skills/raea/` still documents every command.

## Prove the toolchain still works

```bash
./workflows/reference-match/tests/ffmpeg-recipes.sh        # 26 checks, every effect recipe
```

If that suite fails, fix it before touching the user's footage: it is the tripwire for a broken
sandbox, and the same recipes are what the delivery depends on.

## The user's short prompt

`PROMPT.txt` is the paste-in kickoff they keep. It is a convenience, not the source of truth — this
file plus `RULES.md` carry the same rules for a session where nothing was pasted.
