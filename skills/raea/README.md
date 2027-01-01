# raea — Render Anything (vendored agent skill)

Upstream: **[shinyobjectz/raea](https://github.com/shinyobjectz/raea)** @ `b93fc4a0676b26431537b3cb64536d27299cd49a`
(release `v0.3.1`, 9.9k ★). Copied from upstream `skills/raea/` on 2027-01-01, byte-identical, nothing
rewritten — so `git diff` against upstream stays meaningful.

**Licence: FSL-1.1-ALv2** (Functional Source License, © 2026 Shane Murphy). Read it before you ship:
you may use, copy, modify and redistribute it, but **not** to build a competing product. It converts to
Apache 2.0 two years after each release. This repo vendors the *skill text* only, as documentation for
an engine the user installs themselves.

## What it is

`raea` draws a scene — one `.tsx` file (Solid + Three.js) — into a video, a still or a game. Every
frame comes from the frame number alone, so renders are deterministic. It also cuts footage **by its
words** (`raea help cut`), which is the interesting half for this repo: pick lines, not timecodes, and
captions follow the cut.

## Files

| File | What it covers |
|---|---|
| `SKILL.md` | the entry point: how a job goes, which page to read |
| `workflow.md` `work.md` `report.md` | the working loop and how to report it |
| `ideate.md` `research.md` `identity.md` `cast.md` | ideas, research, faces/products/places kept consistent |
| `generate.md` `apps.md` `phone.md` `mcp.md` | generation, apps, phone capture, MCP |
| `own.md` `refused.md` `undone.md` | workspace-only abilities, refusals, unfinished work |

## Install the engine

```bash
./scripts/install-raea.sh --check      # what is present
./scripts/install-raea.sh              # latest release → ~/.local/bin/raea
./scripts/install-raea.sh --from raea-0.3.1-linux-x86_64.tar.gz   # pre-downloaded
```

Linux also wants the system's sound libraries for music beds
(`sudo apt install libasound2t64 libpipewire-0.3-0`); ffmpeg comes from
`./scripts/install-media-tools.sh`.

**Known blocker, measured here:** the release tarball is served from
`release-assets.githubusercontent.com`, which a locked-down sandbox allow-list may not cover — the
download then fails with EOF, and there is no npm fallback (`registry.npmjs.org/raea` → 404). The
skill in this folder still describes every command, so planning and scene authoring work without the
binary; only the render does not.

## How it fits this repo

- Use it for **motion graphics / 3D / kinetic type** that ffmpeg cannot draw — not for cutting the
  user's talking-head footage (that stays `workflows/reference-match/`).
- It is **not** a substitute for the 10 mandatory effects: those have fixed recipes in
  `workflows/reference-match/EFFECTS.md`, four of which the browser-free path already renders.
- If a raea scene is used, it renders to a file that is then treated as any other insert: put it
  through the de-AI pass in `workflows/b-roll-match/` before it sits next to real footage.
