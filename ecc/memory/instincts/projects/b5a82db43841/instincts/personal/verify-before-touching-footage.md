---
id: verify-before-touching-footage
trigger: "when starting a session in a fresh sandbox or changing a render script"
confidence: 0.85
domain: "video-editing"
source: "workspace-practice"
scope: project
---

# Run The Toolchain Tripwire First

## Action
ffmpeg, ffprobe, Chromium and the Python venv do not survive between sandboxes. Run
scripts/install-media-tools.sh --with-python and
./workflows/reference-match/tests/ffmpeg-recipes.sh before touching user footage.
If the tripwire fails, fix the sandbox, not the user's footage.

## Evidence
- AGENTS.md "Tools before work" and "Prove the toolchain still works"
