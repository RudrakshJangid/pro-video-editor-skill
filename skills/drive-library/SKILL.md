---
name: drive-library
description: Index of the user's Google Drive editing-asset library (two background-music libraries totalling 49 tracks, SFX, film burns, textures, ink/paper transitions, motion backgrounds, fonts) with Drive file IDs, mood tags and a copyright tier per track, plus pick.py to rank candidates and mixbed.sh to lay the bed. Use when an edit needs the user's own music or overlays, or when asked "use my drive files", "my plugins", or a new Drive folder is shared.
version: 1.0.0
---

# drive-library — the user's Drive assets, indexed

`library.json` (this folder) is the inventory: Drive file IDs, byte sizes,
mood/genre tags, and a licensing verdict per track. **It is an index, not a
copy** — read the constraint below before promising any file is "saved".

## Hard constraint: bytes cannot be cached in this sandbox

Verified on 2026-12-29:

```
curl https://drive.google.com   -> connection fails (000)
curl https://www.googleapis.com -> connection fails (000)
```

The sandbox network allowlist is GitHub, npm and PyPI only. So Drive files can
only come in through the **`google_drive` connector**, and `download_file` returns
the payload *into the conversation* (base64 ≈ 1.33× the file size). One 5 MB track
≈ 6.7 MB of context. The 30-track music folder is 142.9 MB total — caching it all
would cost more context than a session has. Consequences:

- **Do not** try to `curl` Drive URLs. It fails; don't burn turns on it.
- **Fetch one track per edit**, and only the chosen one:
  `download_file { input: { fileId: "<id from library.json>", supportsAllDrives: true } }`,
  then write the base64 to `assets/bgm/<name>.mp3` with python — never echo it.
- Prefer asking the user to **attach the track in chat**: an attachment lands in the
  workspace at zero context cost and can be committed so it survives sandboxes.
- Large files: `download_file` with `return_download_url: true` gives a short-lived
  URL, but the sandbox still cannot fetch it. It is only useful for the user's browser.
- Anything fetched this way is **not persistent**. If a track becomes a house standard,
  have the user attach it once and commit it under `assets/bgm/` (gitignored by
  default here — see "Keeping files across sessions" below).

## Two music libraries, not one

| Library | Drive folder | Tracks | Size | Character |
|---|---|---|---|---|
| **Background Music** | `1HDtfwjNPqVneyK0feUIsqOb5IAFoHMCR` | 30 | 142.9 MB | mostly genuine free/royalty beds (Mixkit, NEFFEX, NCS, Incompetech, the user's own Algrow tracks) |
| **music SFX** | `1Q1fKMjxoMu0h2a0Jm5_OZZb0EFCr1f3s` | 19 | 128.1 MB | shared as "ye best background musics" but **it is a personal ripping folder**: Tame Impala / Future–The Weeknd / Amy Winehouse karaoke / Minari OST / JVKE "golden hour" instrumental / a `Y2meta.app` download / a slowed "Gone gone … but better" edit |

Each `library.json` track carries a tier: `ok` (free to use), `credit` (free with
attribution), `unknown` (provenance not recorded — verify before client work), `risk`
(commercial work or a rip — will get claimed). The split for **music SFX** is
**3 clean / 9 risk / 6 unknown / 1 conditional**. So it is *not* a drop-in upgrade of
the first folder — it is mostly unlicensed music, and a `pick.py` run against it
returns nothing until `--allow-risk` is passed. That gate is the point: a claim on a
client's video is a billing problem, not a taste problem.

## Pick with `scripts/pick.py`

```bash
P=skills/drive-library/scripts/pick.py
python3 $P --mood "epic motivational sports gym" --limit 3
python3 $P --mood "lofi calm talking head explainer bed"
python3 $P --mood "desi flute trap reel attitude" --lib bgm
python3 $P --mood "dark trap car edit" --lib sfx --allow-risk   # you accept the claim risk
python3 $P --mood "cinematic reveal" --ids                       # ids only, for scripting
```

Default output excludes `risk` and `unknown`. `--ids` prints Drive file IDs so a
fetch loop can consume them. Ranking is token overlap against the `mood` + `use` +
name text in `library.json`, tie-broken by smaller file (cheaper to fetch).

## Background music: how to choose (49 tracks)

Don't guess from the filename, and don't let a good filename talk you into a claim.
Work the raw video first, then run `scripts/pick.py`:

```bash
export PATH="$HOME/.local/bin:$PATH"
ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate -of default=nw=1 RAW
ffmpeg -hide_banner -i RAW -af ebur128 -f null - 2>&1 | tail -8          # is there speech? how hot?
ffmpeg -hide_banner -i RAW -vf "select=gt(scene\,0.35),showinfo" -vsync vfr -f null - 2>&1 | grep -c pts_time
```

`scene` count ÷ duration = cut density → that plus content type picks the tempo band:

| The raw video is | Pull these (from library.json) | Why |
|---|---|---|
| Talking head / explainer, speech must sit on top | `mixkit-purple-js-453`, `Algrow Background Music (ravi)`, `Mission Start` | low-contrast beds, no vocal-clashing lead line |
| Gym / sports / PR / hype reel | `The Itch (Instrumental)`, `LONDON VIEW REMIX`, `Champ`, `T-Rexed` | 140+ BPM energy, hard accents to cut on |
| Desi reel, streetwear, food, attitude | `(Algrow)Flute_Trap_Beat_`, `Cheel / Violet Vape`, `mixkit-zay-zay-309` | desi-flute/trap sits right with Hindi voiceover |
| Cinematic b-roll, travel, night drive | `Alpha Mission`, `Liquid Time`, `mixkit-we-own-the-night-roll-out-320`, `Dirtyxan - Pain` | wide, slow-building, no abrupt stabs |
| Product unboxing / gadget reveal | `Trap Unboxing`, `mixkit-lil-haiti-beat-298`, `Crazy` (audition first) | reveal-shaped, punchy transients |
| True crime / mystery / suspense | `Deep Horrors`, `Cutting It Close`, `Two Face` | drone + ticking tension |
| Trailer / competition / epic | `The Battle of 1066`, `Audio Hertz - World War Outerspace`, `Two Face`, **`Fearless Motivation - Stand Up Again`** | percussion-forward, hits for cuts |
| Aesthetic / travel / fashion b-roll | **`Wave Saver - Humbot`**, **`Eden Avery - Melting Glass`**, `Liquid Time` (licence unverified) | textured, non-intrusive, no vocal clash |
| Emotional / reflective close | `Free Me (Instrumental)`, `Forever` (licence risk), `Blue Dream` (licence risk) | lifts at the end |

Then verify before committing to it: after fetching, measure

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 TRACK.mp3
python3 -c "import librosa" 2>/dev/null || pip install --user --break-system-packages librosa  # for BPM/onsets; aubio has no wheel here
ffmpeg -hide_banner -i TRACK.mp3 -af "astats=metadata=1:reset=1,ebur128" -f null - 2>&1 | tail -6
```

Rules that come from the editing skills already in this repo (`soundtrack`,
`sound-design`, `beat-sync-editing`): cut on the beat (whole bars per scene), keep
music **12–18 dB under speech** (about 18 dB reads as "present but never in the way"),
fade in over ~1 s, don't let a sparse intro collide with a full-texture entry
(+11 dB measured jump = startling; stagger layers by a bar), and never put a loud
accent exactly on a cut.

## Laying the bed — `scripts/mixbed.sh`

Never hand-roll `amix` for this; the usual bugs (music louder than voice, bed
stopping when the voice track ends, music leaking before its in-point) are already
handled and covered by `scripts/selftest.sh`.

```bash
M=skills/drive-library/scripts/mixbed.sh
bash $M edit_cut.mp4 assets/bgm/track.mp3 final.mp4                 # loops, fades, -14 LUFS
bash $M edit_cut.mp4 assets/bgm/track.mp3 final.mp4 --duck          # side-chain under speech
bash $M edit_cut.mp4 assets/bgm/track.mp3 final.mp4 --start 2 --gain 0.25 --fadeout 3
bash $M edit_cut.mp4 assets/bgm/track.mp3 final.mp4 --noloop        # one pass of the file only
```

- Picture is **stream-copied** — run grades (`plugin-fx`) *before* this.
- Talking-head / VO edits: use `--duck`. Music-only b-roll: default gain `0.16`.
- `--gain 0.16` ≈ −16 dB, i.e. inside the 12–18 dB-under-speech window the
  `sound-design` skill asks for. Push to `0.25` for a hype reel with no speech.
- Verified: lands at exactly **−14.0 LUFS** integrated, fills 6 s of picture from a
  2 s looped file, stays silent before `--start`, and survives a voice track that
  ends early (`amix=…:normalize=0` + `apad`/`atrim` do that; `aloop` did not).

## Licensing — say this out loud before delivering monetized work

Flagged in `library.json` per track:

- **Clean**: `mixkit-*` (Mixkit licence, no attribution), NEFFEX, NCS (credit),
  Kevin MacLeod / Brian Bolger / DJ Freedem / Patrick Patrikios (Incompetech CC-BY —
  **credit required**), the two `Algrow` beds (the user's own). From **music SFX**:
  `Wave Saver - Humbot` and `Eden Avery - Melting Glass` (both titled Royalty Free),
  `Fearless Motivation - Stand Up Again` (royalty-free, attribution expected).
- **RISK**: `Forever`, `Like That`, `Blue Dream`, `Trap Unboxing`, `Liquid Time`,
  `Cheel / Violet Vape`, `Dirtyxan - Pain`, `2WEI - Toxic`. The `(MP3_320K)` /
  `(MP3_128K)` filename pattern comes from song-rip sites; those are commercial
  recordings and will trigger YouTube Content ID claims or muted audio on
  Instagram. Do not quietly drop them into client work — name the risk and offer a
  clean track instead.
- **RISK (music SFX folder)**: Tame Impala instrumental, Future/Young Metro/The Weeknd
  instrumental, Back to Black karaoke track, Emile Mosseri *Minari* cue, Flawed Mangoes
  *Dramamine*, `Y2meta.app - Death of A Bluebird`, `golden hour (piano instrumental)`,
  the `Gone gone … but better` edit, `Scheming - You Lost ｜ Lamborghini LP1000 [4K]`.
  An **instrumental, karaoke or slowed version does not help** — the underlying
  composition is still owned, and a YouTube downloader in the filename is proof of
  provenance. `[FREE] … type beat` is "free" only under the producer's terms (usually
  non-exclusive + credit + no Content-ID monetisation): read them before shipping.
- Fonts folder: same deal, licence per file, check before a commercial deliverable.

## The plugin folder (what the user called "important plugins")

Folder `16J74MtKzWIp-Ry-_ko84dr3ZAGqZ0D8P` holds cracked installers for Boris FX
Continuum + Sapphire, Red Giant Magic Bullet / Shooter / VFX, aescripts Deep Glow,
Flow, Glitchify, TWXITOR and an Element 3D pack. I am not downloading or installing
pirated software, and even setting licensing aside they are Windows/macOS AE/Resolve
binaries that cannot load in a headless Linux sandbox with no AE.

The capability those plugins sell **is** available here — see skill **`plugin-fx`**
(`skills/plugin-fx/scripts/fx.sh`), which ships 22 tested ffmpeg presets for grades,
glow, glitch and motion work, plus `overlay`/`xfade` helpers that drive the user's
own **FILM Burns**, **Textures**, **INK Transition** and **Paper Crumple** folders.
When the user says "use my Sapphire glow", run `fx.sh apply deep-glow`, and say which
preset produced the look.

## Keeping files across sessions

Only `git` survives a new sandbox. `assets/` is intentionally **not** committed for
big media: workspace patchsets are capped (~128 MB) and 143 MB of mp3s would blow the
budget. If the user wants a permanent local copy of a subset, have them attach ~10
chosen tracks in chat and commit those under `assets/bgm/` — then add that path to
`.gitignore` **or** keep the total under ~60 MB, and note the choice in `INDEX.md`.
