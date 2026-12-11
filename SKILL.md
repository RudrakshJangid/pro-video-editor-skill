---
name: pro-mobile-video-editor
description: Lightweight mobile-friendly video editing pipeline using FFmpeg, yt-dlp, faster-whisper, HyperFrames, and Higgsfield.
---

# Mobile Pro Video Editing Skill

Whenever the user asks to set up the editing environment or edit a video on this Android device, follow these exact rules:

## 1. Environment Setup & Lightweight Installations
Check if the following tools are installed (skip any already installed):
1. **FFmpeg & yt-dlp:** Install via `pkg install ffmpeg yt-dlp -y` (or `pip install -U yt-dlp`).
2. **faster-whisper:** Install via `pip install -U faster-whisper` and strictly use the lightweight `tiny` or `base` model so the phone does not run out of RAM.
3. **HyperFrames CLI:** Install via `npm i -g hyperframes` for fast HTML/CSS motion graphic cards.
4. **Higgsfield CLI & Skills:** Install via `npm i -g @higgsfield/cli` and `npx skills add higgsfield-ai/skills`.
5. **MCP Servers:** Ensure FFmpeg MCP and Higgsfield MCP (`https://higgsfield.ai`) are configured in `~/.config/opencode/opencode.json`.

## 2. Mobile Video Editing Workflow
- **Pacing & Silence Removal:** Use `ffmpeg` to detect and trim dead air/silences longer than 150ms.
- **Auto Captions:** Transcribe audio using `faster-whisper` (`tiny` model) to generate word-level timestamps/SRT, then burn clean, bold captions with `ffmpeg`.
- **Motion Graphics & B-Roll:** Generate lightweight animated text/UI cards using `hyperframes` or generate AI B-rolls via `higgsfield` CLI when requested.
- **Mobile Optimization:** Always render final videos in `1080p (1080x1920 or 1920x1080) at 30fps` using `libx264 -preset fast` so rendering stays fast and never crashes the phone.
- 
