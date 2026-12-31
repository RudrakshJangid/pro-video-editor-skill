---
name: local-video-toolkit
description: >-
  Local, low-token video editing, fixed-corner watermark removal (delogo/crop),
  GPU-accelerated encoding (NVENC), and audio stem separation (Demucs/FFmpeg).
  Use when the user asks to remove corner watermarks/logos, trim/clip/mux videos,
  or separate vocals/BGM locally without uploading video frames or wasting tokens.
---

# Local Video Toolkit (Low-Token + GPU)

Process videos locally via [video_tool.py](./scripts/video_tool.py) instead of uploading video frames or writing ad-hoc multi-step FFmpeg commands.

## Low-Token Rules

1. **Never inspect multiple frames.** Use `info` (text-only `ffprobe`) first.
2. **If watermark coordinates are unknown**, either:
   - Use `--corner {tl,tr,bl,br}` with `--w`/`--h`/`--margin` if the user describes the corner, OR
   - Run `preview` once to generate **a single gridded frame** (with pixel gridlines), read that 1 image to get `x,y,w,h`, then run `delogo` / `crop`.
3. **Always prefer stream copy (`-c copy`)** for lossless trimming/muxing when re-encoding is not required.
4. **Use GPU automatically**: `video_tool.py` auto-detects `h264_nvenc` for video encoding and CUDA for `demucs`.

## Quick Reference

Script path: `~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py`

### 1. Inspect video metadata (0 vision tokens)
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" info "input.mp4"
```

### 2. Extract 1 gridded frame to locate watermark
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" preview "input.mp4" -o "preview_grid.png" --at 5
```

### 3. Remove fixed-corner watermark (`delogo`)
By exact coordinates:
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" delogo "input.mp4" -o "clean.mp4" --x 1680 --y 20 --w 220 --h 70
```
Or by corner shortcut (`tl`, `tr`, `bl`, `br`):
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" delogo "input.mp4" -o "clean.mp4" --corner tr --w 220 --h 70 --margin 20
```
Tip: add `--test 5` to render only a 5-second sample first to verify placement quickly.

### 4. Crop edges to remove watermark/letterbox
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" crop "input.mp4" -o "cropped.mp4" --top 80 --bottom 80
```

### 5. Trim / clip video
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" trim "input.mp4" -o "clip.mp4" --start 00:00:10 --end 00:01:30
```
(Uses fast lossless `-c copy` by default; add `--accurate` to re-encode for frame-exact cuts.)

### 6. Separate audio stems (Vocals / BGM) with GPU Demucs
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" stems "input.mp4" -o "stems_out" --two-stems vocals
```
Outputs `vocals.wav` and `no_vocals.wav` (or 4 stems if `--two-stems` is omitted).

### 7. Mux processed video + new/separated audio track
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" mux "clean.mp4" "stems_out\htdemucs\input\no_vocals.wav" -o "final_no_vocals.mp4"
```

### 8. Batch delogo a whole folder (same corner/box)
```powershell
python "~/.gemini/config/skills/local-video-toolkit/scripts/video_tool.py" batch-delogo "D:\videos" -o "D:\videos_clean" --corner tr --w 220 --h 70 --margin 20
```

## Dependencies & Setup

- **FFmpeg** (`ffmpeg` & `ffprobe` in PATH): `winget install -e --id Gyan.FFmpeg`
- **Demucs (GPU)** in isolated venv under this skill's `.venv/` (recommended on Python 3.14 hosts or RTX 50-series GPUs using Python 3.12 + PyTorch CUDA 12.8).
