# Reel Studio — edit dashboard

Permanent, self-contained dashboard for the kinetic reel. Ek baar chalao, browser me poora
editor khul jaata hai: captions, cards, framing, grade, music, branding, HD export.

```
bash pipeline/serve.sh          # → http://localhost:7860
PORT=8080 bash pipeline/serve.sh
```

Sirf Python 3 + ffmpeg chahiye. `serve.sh` khud hi deps check karta hai
(`fastapi`, `uvicorn`, `pillow`, `numpy` — `pipeline/requirements.txt`).

---

## Workflow

1. Agent prompt se edit karta hai (ya tum khud dashboard me badalte ho).
2. Dashboard kholte ho → har change **auto-save** hota hai + preview frame ~0.8 s me update.
3. **Fast preview (540p)** ≈ 80 s — poora video dekhne ke liye.
4. **Render HD** ≈ 3 min — 1080×1920 H.264 CRF 19 + AAC 192k, −13.8 LUFS, 35 MB.
5. **Clean plate + .ass** — bina text ka video + CapCut/Premiere subtitle file.

Text layer (1555 PNG) hash se cache hota hai: agar sirf grade/music badla to render
seedha encode pe jaata hai (2–3× fast). Caption/card/graphics badla to dobara render hoga.

---

## Tabs

| Tab | Kya milta hai |
|---|---|
| **Captions** | 33 screens × per-word chips. Chip ka text edit, `R` = red emphasis, `S` = Caveat script, `↵` = yahan se nayi line, anchor (upper/center/lower/bottom), `shift`/`hold` se timing nudge (seconds, ±), caption size/tracking/word-gap sliders. `+ card` se usi jagah full-frame text card. |
| **Cards** | 8 full-frame cards (red / black / end card). Kicker, footer, multi-line text (ek line = ek row), script line, in/out timing. Naya card add/delete. |
| **Shots** | 36 cuts: in/out (source seconds), zoom, centre x/y, horizontal/vertical drift, look (normal/punch/mono/red/glitch/cool/warm), flip / shake / split-screen toggles. `apply` se ek look sab par. |
| **Look** | Grade sliders: contrast, brightness, saturation, gamma, temp (warm↔cool), crush, grain, vignette, sharpen + 4 presets (cinematic / bright / moody red / clean). |
| **Music & SFX** | Track choose, music start, music dB, duck-under-voice dB, drop point, voice gain/presence/compression, SFX dB, word-pops on/off, master dB. |
| **Branding** | `@handle` watermark + position/opacity, end-card CTA text, end-card length. |
| **Export** | Size (9:16 1080p/2K, 720p, 4:5, 1:1), CRF, x264 preset, audio bitrate, render buttons, download links. |

Header: `⟲ ⟳` undo/redo (Ctrl+Z / Ctrl+Shift+Z), `versions` = rolling history (har 20 s me
auto-snapshot, last 30; koi bhi restore), `refresh frame`, `fast preview`, `render HD`.
Preview ke neeche scrubber + `◀ ▶` (keyboard ← →), context line batata hai kaunsa shot/caption.

---

## Files

```
pipeline/
  server.py            FastAPI dashboard server (frame API, job queue, versions)
  engine.py            project.json-driven renderer: overlay, grade, audio, encode, .ass
  ui/index.html        single-file UI (inline CSS/JS, no CDN — sandbox-safe)
  make_project.py      plan_v1.py → projects/stocks_reel/project.json
  plan_v1.py           the hand-authored edit plan the approved reel was built from
  transcript_raw.json  184 words with word-level timestamps
  assets/fonts/        Anton, BebasNeue, Archivo Black, Space Mono, Caveat, Inter
  assets/sfx/          31 curated SFX (New Floors, Hooks, Moves, Risers, Hits, UI, Type)
  projects/stocks_reel/project.json    ← single source of truth
  projects/stocks_reel/versions/       auto snapshots
  out/                 renders (PREVIEW_*, FINAL_*, CLEAN_*, *.ass)
  .cache/overlay_<hash>/                cached 1080×1920 text layer
```

`project.json` blocks: `w/h/fps/preroll/endcard`, `media`, `fonts`, `style`, `grade`,
`audio`, `brand`, `output`, `words`, `segments`, `screens`, `cards`, `graphics`,
`flashes`, `sfx`, `pop_files`. Engine har block ko runtime par padhta hai — koi value
hardcoded nahi.

## Media

`media.video` / `audio.music` repo me commit nahi hain (size). Engine inhein is order me
dhoondhta hai: `google_drive/`, `/home/user/work`, `/home/user/work/proj`, `pipeline/media/`.
Sandbox me source already `google_drive/lv_0_20231223114159.mp4` + music
`Cutting It Close - DJ Freedem.mp3` se milta hai. Naye machine par bas wahi do files
`google_drive/` me daal do (ya `pipeline/media/`), dashboard ke header pill
`source ok / music ok` confirm kar denge.

## Known limits

- Sirf ye sandbox URL session ke saath zinda hai; permanent cheez code + project.json hai —
  locally `bash pipeline/serve.sh` se wahi dashboard chalta hai.
- 2 CPU cores: HD render ≈ 180 s, 540p preview ≈ 80 s, single preview frame ≈ 0.8 s.
- 4:5 / 1:1 export 9:16 design ka centre crop hai — captions kinaron se kat sakte hain
  (us case me caption size kam karo ya anchor badlo).
