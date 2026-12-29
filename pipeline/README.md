# Reel Studio — edit dashboard (v2)

Permanent, self-contained dashboard for the kinetic reel **aur koi bhi purani edited video**.
Ek baar chalao, browser me poora editor khul jaata hai: clips + timeline, captions, cards,
framing, grade, audio, branding, HD export.

```
bash pipeline/serve.sh          # → http://localhost:7860
PORT=8080 bash pipeline/serve.sh
```

Sirf Python 3 + ffmpeg chahiye. `serve.sh` khud hi deps check karta hai
(`fastapi`, `uvicorn`, `pillow`, `numpy` — `pipeline/requirements.txt`).

---

## Purani video customise karna (clip import)

`＋` (top bar) → **Import existing video** → file choose → project ban jaata hai:

- clip apni hi timeline entry banti hai, uska **audio as-is** rehta hai (`audio.mode = "clip"`),
  grade default **off** (yaani jo look already hai wahi rehta hai),
- usi timeline me naye clips add kar sakte ho (`＋ clip`), split/trim/zoom/look laga sakte ho,
- upar naye captions / cards / watermark add kar sakte ho,
- chaaho to Look tab se apna grade bhi laga do (preset → grade on).

Media list `pipeline/media/`, `output/`, `google_drive/` aur `/home/user/work` se aata hai —
jaise `REEL_2_STOCKS_SOLD_musicA/B.mp4`, `full_v5.mp4` sab yahan dikhte hain.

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
| **Clip** | Selected clip: source, in/out, zoom, centre x/y, drift, look, flip/shake/split, split at playhead, duplicate, move, delete. Clip list me thumbnail ke saath saare cuts. |
| **Captions** | 33 screens × per-word chips. Chip ka text edit, `R` = red emphasis, `S` = Caveat script, `↵` = yahan se nayi line, anchor (upper/center/lower/bottom), `shift`/`hold` se timing nudge (seconds, ±), caption size/tracking/word-gap sliders. `+ card` se usi jagah full-frame text card. |
| **Cards** | 8 full-frame cards (red / black / end card). Kicker, footer, multi-line text (ek line = ek row), script line, in/out timing. Naya card add/delete. |
| **Shots** | 36 cuts: in/out (source seconds), zoom, centre x/y, horizontal/vertical drift, look (normal/punch/mono/red/glitch/cool/warm), flip / shake / split-screen toggles. `apply` se ek look sab par. |
| **Look** | Grade sliders: contrast, brightness, saturation, gamma, temp (warm↔cool), crush, grain, vignette, sharpen + 4 presets (cinematic / bright / moody red / clean). |
| **Music & SFX** | Track choose, music start, music dB, duck-under-voice dB, drop point, voice gain/presence/compression, SFX dB, word-pops on/off, master dB. |
| **Branding** | `@handle` watermark + position/opacity, end-card CTA text, end-card length. |
| **Audio** | Mode: **voice + music + SFX** (raw footage) ya **clip audio as-is** (imported reel). Music/duck/drop, voice gain/presence/comp, SFX + pops, master. |
| **Export** | Size (9:16 1080p/2K, 720p, 4:5, 1:1, 16:9), CRF, x264 preset, render buttons, download links. |

Top bar: project switcher (multi-project) + `＋` new/import, format + media chips,
`⟲ ⟳` undo/redo (Ctrl+Z / Ctrl+Shift+Z), `versions` (rolling history, restore), help,
`▶ preview` (540p), `● render HD`.

**Playback** — viewer me `▶` (ya `space`) dabao: timeline real-time chalta hai (silent, ~10–14 fps,
frame-driven stream jo har edit turant reflect karta hai). `🔊` button 540p render banata hai
(audio ke saath) aur wahi viewer me chal jaata hai — tab timeline video ke saath sync rehta hai.
Edit karte hi wapas live frames par aa jaata hai (`← live view`).

Timeline: video track (clip blocks with thumbnails), text track (captions), cards track,
red playhead. Click = seek, drag = scrub, clip click = select. Keyboard: `←`/`→` frame
(`shift` = 15 frames), `[`/`]` previous/next cut, `s` split at playhead, `r` refresh frame.

Captions do tarah ke hote hain: **word** screens (transcript timings, per-word chips) aur
**text** screens (`＋ caption` — playhead par, apna text/in/out; imported video ke liye
yahi use hota hai).

---

## Files

```
pipeline/
  server.py            FastAPI dashboard server (projects, media, thumbs, frame API, jobs, versions)
  engine.py            project.json-driven renderer: overlay, grade, audio, encode, .ass
  ui/index.html        single-file UI (inline CSS/JS, no CDN — sandbox-safe)
  make_project.py      plan_v1.py → projects/stocks_reel/project.json
  plan_v1.py           the hand-authored edit plan the approved reel was built from
  transcript_raw.json  184 words with word-level timestamps
  assets/fonts/        Anton, BebasNeue, Archivo Black, Space Mono, Caveat, Inter
  assets/sfx/          31 curated SFX (New Floors, Hooks, Moves, Risers, Hits, UI, Type)
  projects/stocks_reel/project.json    ← single source of truth
  projects/stocks_reel/versions/       auto snapshots
  media/               apni clips yahan daalo (import list me automatic dikhengi)
  out/                 renders (PREVIEW_*, FINAL_*, CLEAN_*, *.ass)
  .cache/overlay_<hash>/                cached 1080×1920 text layer
```

`project.json` blocks: `w/h/fps/preroll/endcard`, `media.sources[]`, `fonts`, `style`,
`grade` (`enabled` flag), `audio` (`mode: voice|clip`), `brand`, `output`, `words`,
`segments` (har segment me `src`, `i`, `o`, `z`, `cx`, `cy`, `dx`, `dy`, `look`,
`flip/shake/split`), `screens` (word ya text mode), `cards`, `graphics`, `flashes`, `sfx`,
`pop_files`. Engine har block ko runtime par padhta hai — koi value hardcoded nahi.

## Media

`media.video` / `audio.music` repo me commit nahi hain (size). Engine inhein is order me
dhoondhta hai: `google_drive/`, `/home/user/work`, `/home/user/work/proj`, `pipeline/media/`.
Sandbox me source already `google_drive/lv_0_20231223114159.mp4` + music
`Cutting It Close - DJ Freedem.mp3` se milta hai. Naye machine par bas wahi do files
`google_drive/` me daal do (ya `pipeline/media/`), dashboard ke header pill
`source ok / music ok` confirm kar denge.

## Playback kaise kaam karta hai

Teen layers hain — teeno real timeline se aate hain:

1. **Smooth playback copy (default).** `Pipeline` ek chhoti copy (540p) banata hai jisme picture +
   audio hota hai par **text nahi** (`Movie` builder, `pipeline/.cache/play/`). Base video aur
   audio alag-alag cache hote hain (hash se), isliye clip/look badalne par video dobara banta hai
   (~30–40 s) aur sirf music/voice badalne par sirf 3 s ka re-mux hota hai. Ye file `<video>` me
   chalti hai → **30 fps + sound, real-time, zero drop**; dashboard ka text layer uspar HTML me
   hota hai.
2. **Text layer (DOM).** `/api/layout?t=` renderer ki *actual* layout deta hai (har word ka box,
   size, colour, tracking, appear-time, card ka geometry). Dashboard usi se HTML text banata hai,
   `scaleX` se renderer ki width par fit karta hai — isliye positions asli render se match karte
   hain. Isi wajah se **video ke upar seedha edit** hota hai: click = select, drag = move
   (screen ka `off`), double-click = text badlo, floating toolbar = size / red / script / anchor /
   animation / ±0.1 s / copy / delete. Edits turant dikhte hain, re-render ki zaroorat nahi.
3. **Live frames (fallback).** Jab tak smooth copy ban raha hai, `POST /api/play/start` +
   `GET /api/play/frame` se frames stream hote hain (bare picture, text DOM se). Copy ready hote hi
   player khud usi playhead position par `<video>` par switch ho jata hai.

`⚡ text` / `👁 exact` button: text layer (editing mode) ya poora rasterized frame (jo final render
me aayega). Graphics (chart/arrow/ticker) raster hote hain — pause karte hi wo bhi dikh jate hain.

## Known limits

- Sirf ye sandbox URL session ke saath zinda hai; permanent cheez code + project.json hai —
  locally `bash pipeline/serve.sh` se wahi dashboard chalta hai.
- 2 CPU cores: HD render ≈ 180–195 s, 540p preview render ≈ 60–80 s, playback copy (540p + audio)
  ≈ 25–45 s **ek baar** (phir cache se instant), live fallback frames ≈ 10–13 fps (silent),
  single scrub frame ≈ 0.15–0.4 s. Smooth playback khud 30 fps / 0 dropped frames deta hai.
- 4:5 / 1:1 export 9:16 design ka centre crop hai — captions kinaron se kat sakte hain
  (us case me caption size kam karo ya anchor badlo).

## Studio UI (v3) — browser layout & shortcuts

- **Stage**: the picture box is exactly the project aspect (9:16 / 4:5 / 1:1 / 16:9), so a 9:16 reel fills
  the full height of the viewer instead of sitting as a narrow strip. `fit · 100 · 130 · 170` chip (key `Z`)
  zooms; zoomed mode scrolls.
- **Focus mode** (`F`, Esc to leave): hides the top bar + inspector, video takes the whole window, the
  timeline floats on the bottom edge (`T` hides/shows it).
- **Fullscreen** (`⤢` next to the stage): real browser fullscreen + focus mode in one click.
  Install as a normal web app — it works in Chrome/Safari/Edge at any window size (short laptops get a
  compressed timeline automatically so the picture stays big).
- **Timeline**: all seven lanes are always visible — `VID` clips, `TXT` captions, `CARD` cards, `FX`
  graphics, `MUS` music, `VOX` voice, `SFX` stings. Drag a bar = retime it, drag its right edge = change its
  length. `＋clip / split / delete / − ＋ / fit / tracks` live in the timeline header.
- **Every knob** is in the inspector tabs: Clip · Captions · Cards · FX · Look · Audio · Brand · Export.
  Captions expose anchor, shift/hold, in/out, size ×, small, offset X/Y, animation (pop/fade/slide/none) and
  per-word red emphasis; Cards expose kind/text/script/kicker/footer/in-out; FX exposes type, timing, x/y/w;
  Audio exposes music start/gain/duck/drop, voice gain/presence/comp, and per-SFX time/gain/pan (add/delete).

## Apne laptop par chalana (asli browser ke liye)

Arena preview ke andar app chalta hai, lekin **apne browser tab / fullscreen** me chalane ke liye locally
chalana sabse aasan hai — koi build step nahi, sirf Python + ffmpeg:

```bash
git clone https://github.com/RudrakshJangid/pro-video-editor-skill
cd pro-video-editor-skill
git checkout arena/d71342bc-pro-video-editor-skill

mkdir -p pipeline/media          # raw footage yahan rakho
cp /path/to/lv_0_20231223114159.mp4 pipeline/media/

bash pipeline/serve.sh           # chahe to: PORT=8080 OPEN=1 bash pipeline/serve.sh
# → http://localhost:7860  (same wifi pe http://<lan-ip>:7860 bhi print hota hai)
```

Zaroorat: `python3` (3.10+), `ffmpeg`. Pehli baar me serve.sh khud `requirements.txt` install kar leta hai
(fastapi, uvicorn, pillow, numpy).

**Media kahan dhoondhta hai server:** `pipeline/media/`, repo ka `output/`, `google_drive/`,
`/home/user/work`. Raw clip nahi mila to dashboard khul jayega par preview khaali rahega — clip
`pipeline/media/` me daal ke page refresh karo.

**Browser shortcuts:** `F` focus mode (video pura window) · `Esc` wapas · `⤢` real fullscreen · `T`
timeline hide/show · `Z` zoom (fit → 130% → 170%) · `space` play/pause · `Ctrl+Z` undo.

Rendered files `output/` me girte hain (repo me pehle se couple of HD exports hain).

## Bina kuch install kiye browser me (GitHub Codespace)

Repo me devcontainer ready hai — laptop pe kuch install karne ki zaroorat nahi:

1. GitHub pe repo kholo → **Code ▾ → Codespaces → Create codespace on
   `arena/d71342bc-pro-video-editor-skill`**.
2. Codespace banne par ffmpeg + Python deps khud install ho jaate hain aur studio **apne aap** start ho jata
   hai (port 7860 auto-forward + browser me khul jata hai). Na khule to terminal me: `bash pipeline/serve.sh`.
3. Left file-tree me `pipeline/media/` banao aur raw clip drag-drop karo
   (`lv_0_20231223114159.mp4`), phir page refresh.
4. **PORTS** tab → 7860 → globe icon = public URL. Wahi URL normal browser tab me kholo aur `F` / `⤢` se
   fullscreen le lo.

Note: `localhost:7860` sirf usi machine par chalta hai jahan server chal raha hai — apne laptop ke browser me
kholne se pehle wahan `bash pipeline/serve.sh` chalana zaroori hai (ya Codespace/Arena preview use karo).

## Windows par chalana (PowerShell)

Windows pe `&&`, `mkdir -p`, `cp` aur `bash serve.sh` chalane ki zaroorat nahi — alag script hai:

```powershell
cd $HOME\Documents
git clone https://github.com/RudrakshJangid/pro-video-editor-skill
cd pro-video-editor-skill
git checkout arena/d71342bc-pro-video-editor-skill

winget install --id Gyan.FFmpeg -e          # ek baar; phir terminal band karke dobara kholo
# Python na ho to: winget install --id Python.Python.3.12 -e

mkdir pipeline\media
copy "$HOME\Downloads\lv_0_20231223114159.mp4" pipeline\media\

powershell -ExecutionPolicy Bypass -File pipeline\serve.ps1
# → http://localhost:7860   (khud deps install karta hai, ffmpeg/python check karta hai)
```

Server band karne ke liye `Ctrl+C`. Sirf script ki jagah manual: `py -m pip install -r
pipeline\requirements.txt` phir `py pipeline\server.py --port 7860`.

**Dhyan:** `C:\Windows\System32` me git clone mat karo (permission denied) — Documents/Desktop me karo, aur
Windows PowerShell purana `&&` support nahi karta, isliye har command alag line me.

## Media repo me hi hai (kuch copy karne ki zaroorat nahi)

`pipeline/media/` me ab project ka raw clip aur music bed **committed** hain:

- `pipeline/media/lv_0_20231223114159.mp4` — 9:16 talking-head source (20 MB)
- `pipeline/media/Cutting It Close - DJ Freedem.mp3` — music bed

Iska matlab: `git clone` → `bash pipeline/serve.sh` (ya Windows pe `serve.ps1`) → dashboard turant poora chalta hai,
koi manual copy nahi. Koi **naya** clip/music use karna ho to bas `pipeline/media/` me daal do — server wahan se
bhi dhoondhta hai (`google_drive/`, `output/` aur `pipeline/assets/` bhi).

Rendered HD files `output/` me tracked hain (`REEL_2_STOCKS_SOLD_musicA.mp4`, `musicB.mp4`) — `old_reel_remix`
project inhi ko source ki tarah use karta hai, isliye "edited video import karke customise karo" wala flow bhi
clone ke baad bina kisi extra file ke chalta hai.
