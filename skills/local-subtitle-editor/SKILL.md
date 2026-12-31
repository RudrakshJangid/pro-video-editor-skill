---
name: local-subtitle-editor
description: >-
  Local, low-token subtitle generation (GPU Faster-Whisper), hardsub masking
  (delogo/blur/box), and customizable .ass / .srt styling for CapCut/Premiere
  or FFmpeg burn-in. Use when the user wants to transcribe videos to SRT/ASS,
  mask existing hard-coded subtitles, edit subtitle styles (font, size, color,
  outline, box, position, keyword highlight), or batch-generate styled subtitles.
---

# Local Subtitle Editor (Low-Token + GPU)

Edit, style, mask, and generate subtitles locally via [subtitle_tool.py](./scripts/subtitle_tool.py) and [styles.json](./presets/styles.json).

## Low-Token Rules

1. **Always use pure-vocal tracks when available** for `transcribe` — accuracy is much higher and zero cloud/LLM tokens are spent.
2. **To locate existing hard-coded subtitles**, run `preview-bar` once to extract **1 single bottom-strip image** with 20px horizontal pixel rulers (instead of full frames).
3. **To preview ASS styles**, use `preview-style` to render **1 single still frame** in <1s before batch-exporting or burning.
4. **Always output editable `.srt` and `.ass`** so the user can import directly into CapCut (剪映) or Premiere Pro.

## Quick Reference

Script path: `~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py`

### 1. Transcribe video/audio to editable `.srt` (GPU Faster-Whisper)
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" transcribe "input.mp4" -o "output.srt" --lang zh --max-chars 18
```
(Automatically runs on CUDA GPU using `large-v3-turbo` by default, outputs Simplified Chinese.)

### 2. Convert `.srt` to styled `.ass` using a preset + overrides
List presets:
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" presets
```
Apply preset & custom overrides:
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" style "output.srt" -o "output.ass" --preset cinema_clean --font "Microsoft YaHei" --size 54 --color "#FFFFFF" --outline-color "#000000" --outline 3 --margin-v 48 --res 1920x1080
```
Highlight specific keywords inline (e.g. yellow):
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" style "output.srt" -o "output.ass" --preset bold_yellow --highlight "关键词1,关键词2" --highlight-color "#FF4444"
```

### 3. Locate existing hard-coded subtitles (1 bottom strip, 20px ruler)
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" preview-bar "input.mp4" -o "sub_bar.png" --at 15
```

### 4. Mask / remove existing hard-coded subtitles
Modes: `blur` (clean frosted blur bar, best for replacing hardsubs), `delogo` (FFmpeg interpolation), or `box` (solid/semi-transparent black bar):
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" mask-hardsub "input.mp4" -o "masked.mp4" --mode blur --y 940 --h 110
```
Optional `--x` and `--w` restrict the horizontal span (defaults to full width with 40px side margins).

### 5. Preview styled `.ass` on 1 frame (instant check)
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" preview-style "masked.mp4" "output.ass" -o "style_check.png" --at 15
```

### 6. Optional: Burn `.ass` into video
```powershell
python "~/.gemini/config/skills/local-subtitle-editor/scripts/subtitle_tool.py" burn "masked.mp4" "output.ass" -o "final_subbed.mp4"
```

## Saving New Custom Presets
To save a user's favorite style permanently, add or edit an entry in [styles.json](./presets/styles.json).
