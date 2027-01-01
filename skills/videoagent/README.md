# videoagent — install notes and what is actually verified

The clone is **not committed**: 300 MB, and its `tools/` model forks are empty directories upstream.
It is gitignored like `OpenMontage/` and `contentskills/`, cloned by `scripts/bootstrap.sh`.

Upstream: [HKUDS/VideoAgent](https://github.com/HKUDS/VideoAgent) · MIT · commit
`f60081226ed7ddb12f15160fcb21aa4e77280a1c` (2027-01-01).

## Install

```bash
./scripts/bootstrap.sh --with-videoagent     # clone + python venv + pip install -e .
# or by hand:
git clone --depth 1 https://github.com/HKUDS/VideoAgent.git VideoAgent
cd VideoAgent && python3 -m venv .venv && ./.venv/bin/pip install -e .
```

Python 3.10+ (this box: 3.11.2). The package pulls only `openai`, `pydantic`, `PyYAML`, `regex`,
`loguru` — all on PyPI, so the install works on a restricted network.

## The `scdet` trap (the one thing that breaks silently)

`videoagent scenes` shells out to ffmpeg's `scdet` filter. **The rootless ffmpeg this repo installs
from npm (`@ffmpeg-installer/ffmpeg`, the johnvansickle static build) has no `scdet`**, so the
command fails with:

```
[AVFilterGraph] No such filter: 'scdet'
Error reinitializing filters!
```

Fix: put a full build first on `PATH` for that command. `imageio-ffmpeg` ships one and is on PyPI:

```bash
python3 -m venv ~/.local/opt/iio && ~/.local/opt/iio/bin/pip install imageio-ffmpeg
mkdir -p ~/.local/full-ffmpeg
ln -sf "$(~/.local/opt/iio/bin/python -c 'import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())')" \
  ~/.local/full-ffmpeg/ffmpeg
ln -sf "$HOME/.local/bin/ffprobe" ~/.local/full-ffmpeg/ffprobe

cd work/va
PATH="$HOME/.local/full-ffmpeg:$HOME/.local/bin:$PATH" \
  ../../VideoAgent/.venv/bin/videoagent scenes ../../reference.mp4
```

`videoagent` runs whichever `ffmpeg` is first on `PATH`, so this is per-command, not permanent: the
rest of the repo keeps using the npm build it already verified.

`ffmpeg-static` from npm is **not** a workaround here: its `install.js` downloads the binary and dies
with `UNABLE_TO_VERIFY_LEAF_SIGNATURE` in this sandbox.

## Verified 2027-01-01, in this sandbox

| Step | Result |
|---|---|
| `git clone --depth 1` | ok, 300 MB |
| `pip install -e .` in a venv | ok, `videoagent 0.1.0` |
| `videoagent setup-pi` | ok, 121 npm packages (Node 22.22) |
| `videoagent scenes` on a synthetic multi-shot clip, imageio-ffmpeg first on PATH | ok — correct shot count, boundaries on the cuts, cached in `.videoagent/memory/index.sqlite` |
| `videoagent scenes` with the repo's npm ffmpeg only | **fails** — no `scdet` filter (see above) |
| cross-check on the same synthetic clip: `reference_match.py scan` vs `videoagent scenes` | **they disagree** — `scan` 3 shots (mean 2.0 s), `scenes` 2 shots, still 2 at `--threshold 4`. Exactly why `scenes` is a second opinion in phase 1 and `check` stays the gate (HR-1). |

## Not verified here, do not promise

| Capability | Why not |
|---|---|
| `index`, `search-video`, `search-transcript` (after indexing), `run --mode light` | need `OPENROUTER_API_KEY`, and `openrouter.ai` is not reachable from this sandbox. `search-transcript` itself runs offline, but only against an index that was built with a model. |
| `run --mode workflow` | 8 GB GPU plus CosyVoice / fish-speech / seed-vc / DiffSinger / Whisper / ImageBind weights from Hugging Face; `huggingface.co` is blocked here and the `tools/*` directories in the clone are empty. |
| Local models instead of OpenRouter (Ollama, vLLM, LM Studio, `faster-whisper`) | no local server, no GPU on this box |

## Workspace hygiene

Run every VideoAgent command from `work/va/`, never from `$REPO_DIR`: it creates
`.videoagent/memory/` and session state in the **current** directory. Nothing in this repo reads
those files, and `work/` is where per-job scratch already lives.
