---
name: drive-library
description: The user's Google Drive editing-asset library INSTALLED IN THIS WORKSPACE — two background-music libraries (49 mp3s, 260 MB) plus SFX, film burns, textures, ink/paper transitions, motion backgrounds and fonts. Every track is measured (duration, BPM, LUFS, peak) and tagged with a licensing tier; pick.py ranks candidates for a plain-language mood, locate.py resolves a name to a local path, mixbed.sh lays the bed. Use when an edit needs the user's own music or overlays, or when asked "use my drive files", "my plugins", or a new Drive folder is shared.
version: 2.0.0
---

# drive-library — the user's Drive assets, installed

`library.json` (this folder) is the inventory: Drive file IDs, byte sizes, mood/genre
tags, a licensing verdict **and measured audio facts** per track, plus the local path.
As of 2026-12-29 the audio is **in the workspace**, so an edit never waits on a fetch.

## Where the bytes live

```
skills/drive-library/music/*.m4a   17 tracks, 128k AAC, ~48 MB — COMMITTED, permanent
/music/library-a/                  30 tracks, original 320k mp3 — gitignored (regenerable)
/music/library-b/                  19 tracks, original mp3      — gitignored (regenerable)
/music/measured.json               analyze.py output           — gitignored
google_drive/                      scratch dir the connector downloads into
```

- **`skills/drive-library/music/` is the workhorse.** It holds every track in a usable
  licensing tier (`ok` + `credit`), transcoded to AAC with a limiter (`alimiter=limit=0.95`)
  because **38 of the 49 sources arrive already clipping** (peaks up to **+6.8 dBFS**).
  Being committed, it survives a new sandbox — no download, no connector call, no context cost.
- The originals in `/music/` are full quality but **gitignored**: 260 MB would blow the
  ~128 MB patchset cap. If they are missing after a sandbox reset, re-fetch with the
  connector (below) — `library.json` has every ID.
- `/music/`, `google_drive/` and `assets/` are in `.gitignore` on purpose.

### Re-fetching after a sandbox reset (works, do not believe the old note)

`curl https://drive.google.com` fails (000) — the sandbox allowlist is GitHub/npm/PyPI.
But the **`google_drive` connector's `download_file` writes straight into the workspace**
and returns metadata only (no base64 in context):

```
call_connector_tool google_drive download_file
  { input: { fileId: "<id>", returnDownloadUrl: true,
             acknowledge_abuse: true, supportsAllDrives: true } }
  -> {"file_path":"google_drive/<name>.mp3", "mime_type":"audio/mpeg", "size":N}
```

All 49 tracks were pulled this way in 6 parallel batches, no failures. The connector does
**not** accept an output path, so files land in `google_drive/` and then get moved into
`music/library-a|b` keeping the exact `library.json` filenames.
List a folder with `list_files`, `q: "'<folderId>' in parents and trashed = false"`
(there is no `list_folder` tool).

## Two music libraries, not one

| Library | Drive folder | Tracks | Size | Character |
|---|---|---|---|---|
| **Background Music** (`lib_a`) | `1HDtfwjNPqVneyK0feUIsqOb5IAFoHMCR` | 30 | 142.9 MB | mostly genuine free/royalty beds (Mixkit, NEFFEX, NCS, Incompetech, the user's own Algrow tracks) |
| **music SFX** (`lib_b`) | `1Q1fKMjxoMu0h2a0Jm5_OZZb0EFCr1f3s` | 19 | 128.1 MB | shared as "ye best background musics" but **it is a personal ripping folder**: Tame Impala / Future–The Weeknd / Amy Winehouse karaoke / Minari OST / JVKE "golden hour" instrumental / a `Y2meta.app` download / a slowed "Gone gone … but better" edit |

Tier counts across both libraries: **`ok` 13 · `credit` 4 · `unknown` 18 · `risk` 14**.
So it is *not* a drop-in upgrade of the first folder — most of `lib_b` is unlicensed
music, and a `pick.py` run against it returns nothing until `--allow-risk` is passed.
That gate is the point: a claim on a client's video is a billing problem, not a taste problem.

## What `analyze.py` measured (why it matters at mix time)

```bash
A=skills/drive-library/scripts/analyze.py     # needs numpy; scipy/aubio absent
python3 $A music/library-a music/library-b --out music/measured.json
```

Duration, `ebur128` **I / peak / LRA**, a BPM estimate (onset-envelope autocorrelation,
so it is ±2 % — treat as a tempo *hint*, tap-check before beat-matching a cut), the
energy profile and how far below peak the first bar sits (`intro_db_below_peak`).

Measured library facts: 49 tracks, **130 min** of audio, 62–477 s per track,
integrated loudness **−21.9 → −6.8 LUFS**, estimated tempo **81–158 BPM**,
38 sources clipping. Written back into `library.json` as
`measured_duration_s`, `measured_bpm`, `bpm_conf`, `measured_lufs`,
`measured_peak_dbfs`, `lra_lu`, `clipped`, `intro_db_below_peak`, `local_path`,
`local_preview`.

## Picking a track — `scripts/pick.py`

```bash
P=skills/drive-library/scripts/pick.py
python3 $P --mood "epic motivational sports gym" --video-sec 60
python3 $P --mood "lofi calm talking head explainer bed" --bpm 88
python3 $P --mood "dark trap car edit" --lib sfx --allow-risk   # you accept the claim risk
python3 $P --mood "cinematic reveal" --json                     # for scripting
python3 $P --list                                               # whole index + local status
```

Score = mood-token overlap **+ duration fit** (long enough, not 4× the cut) **+ tempo fit**
(`--bpm`, or pace words like *slow / driving / gym / hype* → a target) **+ headroom**
(a track peaking above 0 dBFS loses a point — the duck has nowhere to go) **+ quiet-intro
bonus**. `--limit`, `--ids`, `--json` supported; `risk`/`unknown` hidden unless
`--allow-risk`. The chosen line is printed with the path to use **and** a ready-to-paste
`ffmpeg` mix command.

## Laying the bed — `scripts/mixbed.sh`

Never hand-roll `amix` for this; the usual bugs (music louder than voice, bed stopping
when the voice track ends, music leaking before its in-point) are already handled and
covered by `scripts/selftest.sh`.

```bash
M=skills/drive-library/scripts/mixbed.sh
bash $M edit_cut.mp4 purple-js final.mp4                    # a NAME works, not just a path
bash $M edit_cut.mp4 "Wave Saver - Humbot" final.mp4 --duck
bash $M edit_cut.mp4 /abs/path/track.mp3 final.mp4 --start 2 --gain 0.25 --fadeout 3
bash $M edit_cut.mp4 mixkit-zay-zay final.mp4 --noloop
```

- `<music>` is resolved through **`scripts/locate.py`**: substring → local file,
  previews first, absolute path back, and it refuses to guess when several tracks match.
- Picture is **stream-copied** — run grades (`plugin-fx`) *before* this.
- Talking-head / VO edits: use `--duck`. Music-only b-roll: default gain `0.16`.
- `--gain 0.16` ≈ −16 dB, inside the 12–18 dB-under-speech window the `sound-design`
  skill asks for. Push to `0.25` for a hype reel with no speech.
- For a track whose source clips (`pick.py` prints `PEAK-CLIP +x dB`), drop the gain or
  use the committed preview — the preview is already limited.
- Verified: **−14.0 LUFS** integrated, fills 6 s of picture from a 2 s looped file,
  stays silent before `--start`, survives a voice track that ends early
  (`amix=…:normalize=0` + `apad`/`atrim`; `aloop` did not).

`selftest.sh` runs 19 checks: 9 mix-behaviour checks plus library integrity
(49 tracks, tier + id + measurements + path on all), preview count/decodability,
`locate.py` resolution and ambiguity refusal, name-based `mixbed.sh`, and
`pick.py --json` returning a real path.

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

Only `git` survives a new sandbox, and workspace patchsets are capped (~128 MB). That is
why the committed set is the **17 licence-clean tracks at 128k AAC (~48 MB)** under
`skills/drive-library/music/` and the 260 MB of originals are gitignored. If the user
wants more of the library permanent, transcode those tiers too (`analyze.py` + `ffmpeg
-c:a aac -b:a 128k -af alimiter=limit=0.95`) and keep the added total under ~60 MB;
note the choice here and in `skills/INDEX.md`. Never commit `google_drive/` or `/music/`.
