"""Reel Studio — local dashboard server.

    bash pipeline/serve.sh          # or: python3 pipeline/server.py --port 7860

Projects live in pipeline/projects/<slug>/project.json.  Any existing video can be
imported as a clip-based project (see /api/projects/create).
"""
import argparse, hashlib, io, json, os, queue, shutil, subprocess, sys, threading, time, traceback
from concurrent.futures import ProcessPoolExecutor

from PIL import Image
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, Response

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import engine as E  # noqa: E402

PROJ_ROOT = os.path.join(HERE, "projects")
DEFAULT_PROJ = os.path.join(PROJ_ROOT, "stocks_reel", "project.json")
OUT_DIR = os.path.join(HERE, "out")
CACHE_DIR = os.path.join(HERE, ".cache")
MEDIA_DIR = os.path.join(HERE, "media")
for d in (PROJ_ROOT, OUT_DIR, CACHE_DIR, MEDIA_DIR):
    os.makedirs(d, exist_ok=True)

_lock = threading.Lock()
_state = {"active": DEFAULT_PROJ if os.path.isfile(DEFAULT_PROJ) else None}
JOBS = {"id": 0, "status": "idle", "mode": None, "progress": 0.0, "message": "",
        "outputs": [], "started": None}
_job_q: "queue.Queue[dict]" = queue.Queue()

app = FastAPI(title="Reel Studio")

DEFAULT_FONTS = {"display": "Anton-Regular.ttf", "cond": "BebasNeue-Regular.ttf",
                 "script": "Caveat-VF.ttf", "mono": "SpaceMono-Regular.ttf",
                 "monob": "SpaceMono-Bold.ttf", "heavy": "ArchivoBlack-Regular.ttf"}
DEFAULT_GRADE = {"enabled": True, "contrast": 1.20, "brightness": -0.038, "saturation": 1.00,
                 "gamma": 1.00, "temp": 1.0, "crush": 1.0, "grain": 4, "vignette": 4.7,
                 "sharpen": 0.55}
DEFAULT_STYLE = {"condense": 0.86, "tracking": 0.05, "word_gap": 34,
                 "caption_size": 196, "caption_offset": [0, 0]}


# ------------------------------------------------------------------ project io
def active_path():
    a = _state.get("active")
    if not a or not os.path.isfile(a):
        a = _active_fallback()
    return a


def _active_fallback():
    for d in sorted(os.listdir(PROJ_ROOT)):
        f = os.path.join(PROJ_ROOT, d, "project.json")
        if os.path.isfile(f):
            _state["active"] = f
            return f
    raise HTTPException(404, "no project found — create one first")


def proj_dir(path=None):
    return os.path.dirname(active_path() if path is None else path)


def load_project(path=None):
    with open(active_path() if path is None else path) as f:
        return json.load(f)


VER_STATE = {"ts": 0.0, "hash": ""}


def _versions_dir(path=None):
    d = os.path.join(proj_dir(path), "versions")
    os.makedirs(d, exist_ok=True)
    return d


def snapshot(p, force=False, path=None):
    vd = _versions_dir(path)
    blob = json.dumps(p, sort_keys=True)
    h = hashlib.sha1(blob.encode()).hexdigest()
    if h == VER_STATE["hash"]:
        return None
    if not force and time.time() - VER_STATE["ts"] < 20:
        return None
    name = "v%05d_%s.json" % (int(time.time()) % 100000, h[:6])
    json.dump(p, open(os.path.join(vd, name), "w"), indent=1)
    VER_STATE.update(ts=time.time(), hash=h)
    files = sorted(os.listdir(vd))
    for old in files[:-30]:
        try:
            os.remove(os.path.join(vd, old))
        except OSError:
            pass
    return name


def save_project(p, path=None):
    target = active_path() if path is None else path
    tmp = target + ".tmp"
    with open(tmp, "w") as f:
        json.dump(p, f, indent=1)
    os.replace(tmp, target)
    snapshot(p, path=target)
    return p


def slug(name):
    s = "".join(c if c.isalnum() or c in "-_" else "_" for c in (name or "project")).strip("_")
    return s.lower() or "project"


def project_path(name):
    return os.path.join(PROJ_ROOT, slug(name), "project.json")


# ------------------------------------------------------------------ project templates
def blank_project(name, w=1080, h=1920, fps=30):
    return {
        "name": name, "version": 2, "w": w, "h": h, "fps": fps,
        "preroll": 0.0, "endcard": 0.0,
        "media": {"sources": []},
        "fonts": dict(DEFAULT_FONTS),
        "style": dict(DEFAULT_STYLE),
        "grade": dict(DEFAULT_GRADE, enabled=False),
        "audio": {"mode": "clip", "music": "", "music_start": 0.0, "music_gain_db": -60.0,
                  "master_gain_db": 0.0, "use_drop": False, "drop_at": 0.0, "drop_src": 0.0,
                  "duck_db": 12.0, "vo_gain_db": 0.0, "presence": 2.8, "comp": 3.2,
                  "sfx_gain_db": 0.0, "pops": False},
        "brand": {"handle": "", "position": "tr", "opacity": 0.75, "cta": "FOLLOW FOR MORE"},
        "output": {"crf": 19, "preset": "veryfast", "abitrate": "192k", "size": [w, h]},
        "words": [], "segments": [], "screens": [], "cards": [], "graphics": [],
        "flashes": [], "sfx": [], "pop_files": [],
    }


def clip_segment(i, o, z=1.0, look="normal"):
    return {"src": 0, "i": round(float(i), 3), "o": round(float(o), 3), "z": z,
            "cx": 0.5, "cy": 0.5, "dx": 0, "dy": 0, "look": look}


def project_from_file(name, file, snap_to_project=True):
    """Import any existing video as a clip-based project (keeps its own audio)."""
    path = E.resolve_file(file) or (file if os.path.isfile(file) else None)
    if not path:
        raise HTTPException(404, f"file not found: {file}")
    w, h, fps, dur = E.probe(path)
    if not dur:
        raise HTTPException(400, "could not read duration (is this a video?)")
    src_w, src_h = (w or 1080), (h or 1920)
    # portrait projects stay portrait; landscape/square follow the source
    if src_h >= src_w:
        ow, oh = 1080, int(round(1080 * src_h / src_w / 2) * 2)
    else:
        ow, oh = int(round(1080 * src_w / src_h / 2) * 2), 1080
    p = blank_project(name, ow, oh, int(round(fps or 30)))
    p["media"]["sources"] = [os.path.basename(path)]
    p["segments"] = [clip_segment(0, dur)]
    p["audio"]["mode"] = "clip" if E.has_audio(path) else "clip"
    p["output"]["size"] = [ow, oh]
    p["meta"] = {"imported_from": os.path.basename(path), "source_duration": round(dur, 3)}
    return p


def create_project(name, file=None, w=1080, h=1920, fps=30):
    path = project_path(name)
    if file:
        p = project_from_file(name, file)
    else:
        p = blank_project(name, w, h, fps)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save_project(p, path=path)
    _state["active"] = path
    return p


# ------------------------------------------------------------------ overlay cache
def overlay_hash(p):
    keys = ["screens", "cards", "graphics", "flashes", "words", "style", "brand", "w", "h"]
    payload = {k: p.get(k) for k in keys}
    return hashlib.sha1(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]


def overlay_dir(p):
    key = hashlib.sha1(active_path().encode()).hexdigest()[:8]
    return os.path.join(CACHE_DIR, key, "overlay_" + overlay_hash(p))


_WORKER = {}


def _worker_init(proj_path):
    with open(proj_path) as f:
        _WORKER["p"] = json.load(f)


def _worker_render(args):
    f0, f1, out_dir = args
    p = _WORKER["p"]
    fps = p["fps"]
    for f in range(f0, f1):
        E.overlay_frame(p, f / fps).save(os.path.join(out_dir, "%05d.png" % f), compress_level=1)
    return f1 - f0


def render_overlay(p, out, progress=None, workers=2):
    os.makedirs(out, exist_ok=True)
    fps = p["fps"]
    n = int(round(E.total_duration(p) * fps))
    if n <= 0:
        return 0
    step = max(30, n // (workers * 3))
    chunks = [(f0, min(n, f0 + step), out) for f0 in range(0, n, step)]
    done = 0
    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init,
                             initargs=(active_path(),)) as ex:
        for _ in ex.map(_worker_render, chunks):
            done += 1
            if progress:
                progress(done / len(chunks))
    return n



# ------------------------------------------------------------------ smooth playback movie
# A small copy of the timeline *without* the text overlay (video + audio only).  The dashboard
# draws captions/cards on top in the browser, so playback is a normal 30 fps <video> with sound
# and text edits never need a re-render.  Cached by (picture key, audio key).
PLAY_DIR = os.path.join(CACHE_DIR, "play")
PLAY_W = 540


def _base_key(p):
    h = hashlib.sha1()
    h.update(json.dumps([p.get(k) for k in ("segments", "grade", "preroll", "endcard", "fps", "w", "h")],
                        sort_keys=True, default=str).encode())
    for sp in [E.src_path(p, i) for i in range(len(E.sources(p)))]:
        try:
            st = os.stat(sp)
            h.update(f"{sp}:{st.st_size}:{int(st.st_mtime)}".encode())
        except OSError:
            h.update(sp.encode())
    return h.hexdigest()[:16]


def _audio_key(p):
    q = dict(audio=p.get("audio"), sfx=p.get("sfx"), pop_files=p.get("pop_files"),
             words=[[w["s"], w["e"]] for w in p.get("words", [])],
             screens=[{k: s.get(k) for k in ("w", "emph", "t0", "t1", "shift", "hold")}
                      for s in p.get("screens", [])],
             segments=[{k: s.get(k) for k in ("i", "o", "src")} for s in p.get("segments", [])],
             cards=[{k: c.get(k) for k in ("t0", "t1", "kind", "id")} for c in p.get("cards", [])],
             brand=p.get("brand"), preroll=p.get("preroll"), endcard=p.get("endcard"))
    return hashlib.sha1(json.dumps(q, sort_keys=True, default=str).encode()).hexdigest()[:16]


class Movie:
    """Background builder for the smooth playback copy."""

    def __init__(self):
        self.lock = threading.Lock()
        self.state = {"state": "idle", "progress": 0.0, "url": None, "key": None,
                      "message": "", "width": PLAY_W, "pkey": None, "akey": None}
        self.thread = None
        self.gen = 0

    def status(self):
        with self.lock:
            return dict(self.state)

    def ensure(self, p, width=PLAY_W):
        """Return current status; kick off a build when the cache is stale."""
        os.makedirs(PLAY_DIR, exist_ok=True)
        bk, ak = _base_key(p), _audio_key(p)
        key = f"{bk}_{ak}"
        out = os.path.join(PLAY_DIR, f"play_{key}.mp4")
        with self.lock:
            self.state["pkey"], self.state["akey"] = bk, ak
            if os.path.exists(out) and os.path.getsize(out) > 10000:
                self.state.update(state="ready", progress=1.0, url=f"/play/{os.path.basename(out)}",
                                  key=key, message="ready")
                return dict(self.state)
            if self.state.get("key") == key and self.state.get("state") in ("rendering", "queued"):
                return dict(self.state)
            self.state.update(key=key, state="queued", progress=0.0, message="queued", url=None)
            self.gen += 1
            gen = self.gen
        snap = json.loads(json.dumps(p, default=str))
        t = threading.Thread(target=self._build, args=(snap, bk, ak, key, gen, width), daemon=True)
        t.start()
        with self.lock:
            self.thread = t
            return dict(self.state)

    def _set(self, **kw):
        with self.lock:
            self.state.update(kw)

    def _build(self, p, bk, ak, key, gen, width):
        try:
            os.makedirs(PLAY_DIR, exist_ok=True)
            base = os.path.join(PLAY_DIR, f"base_{bk}_{width}.mp4")
            wav = os.path.join(PLAY_DIR, f"aud_{ak}.wav")
            out = os.path.join(PLAY_DIR, f"play_{key}.mp4")
            self._set(state="rendering", progress=0.02, message="picture")
            alive = lambda: gen == self.gen
            if not (os.path.exists(base) and os.path.getsize(base) > 10000):
                ps = E.scaled(p, width / p["w"])
                tmp = base + ".tmp.mp4"
                E.build_video(ps, tmp, None, None, with_overlay=False, size=(ps["w"], ps["h"]),
                              crf=26, preset="ultrafast", fast=True,
                              progress=lambda f: alive() and self._set(progress=0.02 + 0.68 * f))
                os.replace(tmp, base)
            if not alive():
                return
            self._set(progress=0.72, message="audio")
            if not (os.path.exists(wav) and os.path.getsize(wav) > 10000):
                tmpw = wav + ".tmp.wav"
                if (p.get("audio") or {}).get("mode") == "clip":
                    E.build_audio_clip(p, tmpw)
                else:
                    E.build_audio(p, tmpw)
                os.replace(tmpw, wav)
            if not alive():
                return
            self._set(progress=0.9, message="muxing")
            tmpm = out + ".tmp.mp4"
            gain = (p.get("audio") or {}).get("master_gain_db", 4.2)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", base, "-i", wav,
                            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                            "-af", f"volume={gain}dB,alimiter=limit=0.97",
                            "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
                            "-movflags", "+faststart", "-shortest", tmpm], check=True)
            os.replace(tmpm, out)
            # keep the cache small
            keep = {os.path.basename(out), os.path.basename(base), os.path.basename(wav)}
            for f in os.listdir(PLAY_DIR):
                fp = os.path.join(PLAY_DIR, f)
                if f not in keep and (f.startswith("play_") or f.startswith("base_") or f.startswith("aud_")):
                    try:
                        if time.time() - os.path.getmtime(fp) > 900:
                            os.remove(fp)
                    except OSError:
                        pass
            self._set(state="ready", progress=1.0, url=f"/play/{os.path.basename(out)}",
                      message="ready")
        except Exception as e:
            self._set(state="error", progress=0.0, message=str(e)[:300])
            traceback.print_exc()


MOVIE = Movie()


@app.post("/api/play/movie")
async def play_movie(request: Request):
    body = await request.json() if await request.body() else {}
    p = load_project()
    return MOVIE.ensure(p, int(body.get("width", PLAY_W)))


@app.get("/api/play/movie")
def play_movie_status():
    p = load_project()
    st = MOVIE.status()
    if st.get("pkey") is None and st.get("state") == "idle":
        st = MOVIE.ensure(p)
    return st


@app.post("/api/layout")
async def layout(request: Request):
    body = await request.json() if await request.body() else {}
    p = load_project()
    return E.layout_at(p, float(body.get("t", 0)))


@app.get("/play/{name}")
def get_play(name: str):
    path = os.path.join(PLAY_DIR, os.path.basename(name))
    if not os.path.isfile(path):
        raise HTTPException(404, "no such movie")
    return FileResponse(path, media_type="video/mp4", headers={"Cache-Control": "no-store"})


@app.get("/ovl.js")
def get_ovl():
    return FileResponse(os.path.join(HERE, "ui", "ovl.js"), media_type="application/javascript",
                        headers={"Cache-Control": "no-store"})


@app.get("/fonts/{name}")
def get_font(name: str):
    path = os.path.join(HERE, "assets", "fonts", os.path.basename(name))
    if not os.path.isfile(path):
        raise HTTPException(404, "no font")
    return FileResponse(path, media_type="font/ttf", headers={"Cache-Control": "max-age=86400"})


# ------------------------------------------------------------------ player (live preview)
class Player:
    """Continuous silent playback of the timeline (real-time, drops frames when busy)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.proc = None
        self.rd = None
        self.key = None
        self.t_next = 0.0
        self.fps = 12

    def start(self, p, t, width, fps):
        with self.lock:
            self.stop_locked()
            cmd, h = E.stream_cmd(p, t, width, fps)
            if not cmd:
                return False
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0,
                                         stderr=subprocess.DEVNULL)
            self.rd = E.JpegReader(self.proc.stdout)
            self.key = (round(t, 3), int(width), int(fps), active_path())
            self.t_next = round(t, 3)
            self.fps = max(1, int(fps))
            return True

    def frame(self, p, t, width, fps):
        with self.lock:
            if self.rd is None:
                return None, None
            step = 1.0 / self.fps
            # let the stream catch up / drop what the client already passed
            guard = 0
            while self.t_next < t - 0.75 * step and guard < 48:
                if not self.rd.next(timeout=3.0):
                    self.stop_locked()
                    return None, None
                self.t_next += step
                guard += 1
            data = self.rd.next()
            if not data:
                self.stop_locked()
                return None, None
            at = self.t_next
            self.t_next += step
        try:
            im = Image.open(io.BytesIO(data)).convert("RGB")
        except Exception:
            return None, None
        if E.has_overlay(p):
            pc = dict(p); pc["_cheap"] = True       # playback: skip the 2 px keyline (invisible at 480 p)
            ov = E.overlay_frame(pc, at)
            if ov.getbbox():
                im = im.convert("RGBA")
                im.alpha_composite(ov.resize(im.size, Image.BILINEAR))
                im = im.convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=78)
        return buf.getvalue(), at

    def stop_locked(self):
        if self.proc:
            try:
                self.proc.kill()
                self.proc.wait(timeout=2)
            except Exception:
                pass
        self.proc = self.rd = self.key = None

    def stop(self):
        with self.lock:
            self.stop_locked()


PLAYER = Player()


# ------------------------------------------------------------------ jobs
def clamp_f(v, a, b):
    return a if v < a else (b if v > b else v)


def _set(**kw):
    with _lock:
        JOBS.update(kw)


def worker_loop():
    while True:
        job = _job_q.get()
        try:
            run_job(job)
        except Exception as e:
            traceback.print_exc()
            _set(status="error", message=str(e)[:400], progress=0.0)


def run_job(job):
    mode = job["mode"]
    _set(status="running", mode=mode, progress=0.0, message="preparing",
         outputs=[], started=time.time())
    p = load_project()
    stamp = time.strftime("%H%M%S")

    if mode == "ass":
        name = f"captions_{stamp}.ass"
        E.export_ass(p, os.path.join(OUT_DIR, name))
        _set(status="done", progress=1.0, message="subtitles ready",
             outputs=[{"name": name, "kind": "ass"}])
        return

    ow, oh = (540, int(round(540 * p["h"] / p["w"] / 2) * 2)) if mode == "preview" else \
        tuple(p.get("output", {}).get("size", [p["w"], p["h"]]))
    crf = 28 if mode == "preview" else p.get("output", {}).get("crf", 19)
    preset = "ultrafast" if mode == "preview" else p.get("output", {}).get("preset", "veryfast")
    outs = []

    ov = overlay_dir(p)
    need_overlay = mode != "clean" and (p.get("screens") or p.get("cards") or
                                        p.get("graphics") or p.get("flashes") or
                                        p.get("brand", {}).get("handle"))
    if need_overlay:
        n = int(round(E.total_duration(p) * p["fps"]))
        have = os.path.isdir(ov) and len(os.listdir(ov)) >= n - 2
        if not have:
            _set(message="rendering text layer", progress=0.02)
            render_overlay(p, ov, progress=lambda x: _set(progress=0.02 + 0.55 * x))
        else:
            _set(message="reusing cached text layer", progress=0.57)

    _set(message="mixing audio", progress=0.60)
    wav = os.path.join(OUT_DIR, f"mix_{stamp}.wav")
    E.build_audio(p, wav)

    base = "PREVIEW" if mode == "preview" else ("CLEAN" if mode == "clean" else "FINAL")
    name = f"{base}_{stamp}.mp4"
    _set(message="encoding video", progress=0.68)
    E.build_video(p, os.path.join(OUT_DIR, name), ov, wav,
                  with_overlay=bool(need_overlay), size=(ow, oh), crf=crf, preset=preset,
                  fast=(mode == "preview"),
                  progress=lambda x: _set(progress=0.68 + 0.32 * x))
    outs.append({"name": name, "kind": "video"})

    if mode == "clean":
        an = f"captions_{stamp}.ass"
        E.export_ass(p, os.path.join(OUT_DIR, an))
        outs.append({"name": an, "kind": "ass"})

    try:
        os.remove(wav)
    except OSError:
        pass
    _set(status="done", progress=1.0, message="done", outputs=outs)


threading.Thread(target=worker_loop, daemon=True).start()


def start_job(mode):
    with _lock:
        if JOBS["status"] == "running":
            return False
        JOBS["id"] += 1
    _job_q.put({"mode": mode})
    return True


# ------------------------------------------------------------------ api: UI
@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(HERE, "ui", "index.html")) as f:
        return HTMLResponse(f.read(), headers={"Cache-Control": "no-store"})


@app.get("/api/ui/{name}")
def ui_file(name: str):
    path = os.path.join(HERE, "ui", os.path.basename(name))
    if not os.path.isfile(path):
        raise HTTPException(404)
    return FileResponse(path)


# ------------------------------------------------------------------ api: projects
@app.get("/api/projects")
def projects():
    out = []
    for d in sorted(os.listdir(PROJ_ROOT)):
        f = os.path.join(PROJ_ROOT, d, "project.json")
        if not os.path.isfile(f):
            continue
        try:
            p = json.load(open(f))
        except Exception:
            continue
        out.append({"id": d, "name": p.get("name", d), "path": f,
                    "active": os.path.abspath(f) == os.path.abspath(active_path() or ""),
                    "modified": os.path.getmtime(f),
                    "clips": len(p.get("segments", [])), "captions": len(p.get("screens", [])),
                    "cards": len(p.get("cards", [])), "duration": round(E.total_duration(p), 2),
                    "w": p.get("w"), "h": p.get("h"), "kind": p.get("kind", "edit")})
    return {"projects": sorted(out, key=lambda x: -x["modified"])}


@app.post("/api/projects/open")
async def open_project(request: Request):
    body = await request.json()
    path = body.get("path")
    if path:
        if not os.path.isfile(path):
            raise HTTPException(404)
    else:
        path = project_path(body.get("name", ""))
        if not os.path.isfile(path):
            raise HTTPException(404)
    _state["active"] = path
    VER_STATE.update(ts=0.0, hash="")
    return {"ok": True, "project": load_project(), "path": path}


@app.post("/api/projects/create")
async def create(request: Request):
    body = await request.json()
    name = body.get("name") or "New project"
    if os.path.isfile(project_path(name)) and not body.get("overwrite"):
        raise HTTPException(409, "project name already exists")
    p = create_project(name, body.get("file"), int(body.get("w", 1080)),
                       int(body.get("h", 1920)), int(body.get("fps", 30)))
    if body.get("template") == "reel":
        src = load_project(DEFAULT_PROJ)
        src["name"] = name
        p = src
        save_project(p, path=project_path(name))
        _state["active"] = project_path(name)
    return {"ok": True, "project": load_project(), "path": active_path()}


# ------------------------------------------------------------------ api: media
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi")
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".flac")


@app.get("/api/media")
def media():
    seen, vids, auds = set(), [], []
    for d in (MEDIA_DIR, os.path.join(ROOT, "output"), os.path.join(ROOT, "google_drive"),
              "/home/user/work", "/home/user/work/proj"):
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            pth = os.path.join(d, f)
            if not os.path.isfile(pth) or pth in seen:
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext in VIDEO_EXT:
                seen.add(pth)
                w, h, fps, dur = 0, 0, 0, 0
                vids.append({"name": f, "path": pth, "dir": d, "size": os.path.getsize(pth)})
            elif ext in AUDIO_EXT:
                seen.add(pth)
                auds.append({"name": f, "path": pth, "dir": d, "size": os.path.getsize(pth)})
    return {"videos": vids, "audio": auds}


@app.post("/api/probe")
async def probe_file(request: Request):
    body = await request.json()
    path = E.resolve_file(body.get("file", "")) or body.get("file")
    if not path or not os.path.isfile(path):
        raise HTTPException(404, "not found")
    w, h, fps, dur = E.probe(path)
    return {"w": w, "h": h, "fps": fps, "duration": dur, "audio": E.has_audio(path),
            "name": os.path.basename(path), "path": path}


@app.get("/api/thumb")
def thumb(src: int = 0, t: float = 0.0, w: int = 200):
    p = load_project()
    path = E.src_path(p, src)
    if not path:
        raise HTTPException(404, "no source")
    h = int(round(w * p["h"] / p["w"] / 2) * 2)
    key = hashlib.sha1(f"{path}|{t:.2f}|{w}".encode()).hexdigest()[:16]
    cache = os.path.join(CACHE_DIR, "thumbs", key + ".jpg")
    if not os.path.isfile(cache):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", path,
                        "-frames:v", "1", "-vf", f"scale={w}:-2", "-q:v", "6", cache],
                       capture_output=True)
        if not os.path.isfile(cache):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-frames:v", "1",
                            "-vf", f"scale={w}:-2", "-q:v", "6", cache], capture_output=True)
    if not os.path.isfile(cache):
        raise HTTPException(404, "no frame")
    return FileResponse(cache, media_type="image/jpeg")


# ------------------------------------------------------------------ api: project state
@app.get("/api/project")
def get_project():
    return load_project()


@app.put("/api/project")
async def put_project(request: Request):
    p = await request.json()
    save_project(p)
    return {"ok": True, "duration": E.total_duration(p)}


_SFX_CACHE = {"v": None}


def _sfx_list():
    if _SFX_CACHE["v"] is not None:
        return _SFX_CACHE["v"]
    out = []
    base = os.path.join(HERE, "assets", "sfx")
    for root, _dirs, files in os.walk(base):
        for f in sorted(files):
            if f.lower().endswith((".wav", ".mp3", ".ogg")):
                out.append(os.path.relpath(os.path.join(root, f), base))
    _SFX_CACHE["v"] = out[:400]
    return _SFX_CACHE["v"]


@app.get("/api/meta")
def meta():
    p = load_project()
    mf = []
    for d in (MEDIA_DIR, os.path.join(ROOT, "google_drive"), "/home/user/work", "/home/user/work/proj"):
        if os.path.isdir(d):
            mf += [f for f in os.listdir(d) if f.lower().endswith(AUDIO_EXT)]
    outputs = sorted([f for f in os.listdir(OUT_DIR) if f.endswith((".mp4", ".ass"))],
                     reverse=True)[:40]
    return {
        "project": p.get("name", ""),
        "path": active_path(),
        "duration": E.total_duration(p),
        "sources": [{"name": s, "found": bool(E.resolve_file(s))} for s in E.sources(p)],
        "media": [{"name": os.path.basename(x), "path": x, "found": bool(E.resolve_file(x))}
                  for x in E.sources(p)],
        "source_found": all(bool(E.resolve_file(s)) for s in E.sources(p)) if E.sources(p) else True,
        "music_found": bool(E.resolve_file(p.get("audio", {}).get("music", ""))) or
        p.get("audio", {}).get("mode") == "clip",
        "music_files": sorted(set(mf)),
        "sfx_files": _sfx_list(),
        "outputs": outputs,
        "job": JOBS,
        "fonts": sorted(os.listdir(os.path.join(HERE, "assets", "fonts"))),
    }


@app.post("/api/frame")
async def frame(request: Request):
    body = await request.json()
    p = load_project()
    t = float(body.get("t", 0))
    width = int(body.get("width", 540))
    fast = bool(body.get("fast", True))
    kids = body.get("overlay", True)                       # False -> bare video frame
    if body.get("graphics_only"):
        im = E.overlay_graphics(p, t, width)
        buf = io.BytesIO(); im.save(buf, "PNG")
        return Response(content=buf.getvalue(), media_type="image/png")
    if fast:
        im = E.fast_frame(p, t, width, with_overlay=bool(kids))
    else:
        im = E.preview_frame(p, t, width, with_overlay=bool(body.get("overlay", True)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return Response(content=buf.getvalue(), media_type="image/jpeg")


@app.post("/api/play/start")
async def play_start(request: Request):
    body = await request.json() if await request.body() else {}
    p = load_project()
    t = clamp_f(float(body.get("t", 0)), 0, max(0.0, E.total_duration(p) - 0.05))
    width = int(body.get("width", 480))
    fps = int(body.get("fps", 12))
    ok = PLAYER.start(p, t, width, fps)
    return {"ok": ok, "t": t, "fps": fps, "width": width,
            "duration": E.total_duration(p)}


@app.get("/api/play/frame")
def play_frame(t: float = 0.0, w: int = 480, fps: int = 12):
    p = load_project()
    data, at = PLAYER.frame(p, t, w, fps)
    if data is None:
        try:
            im = E.fast_frame(p, t, w)
            buf = io.BytesIO(); im.save(buf, "JPEG", quality=78)
            data, at = buf.getvalue(), t
        except Exception:
            raise HTTPException(503, "no frame")
    return Response(content=data, media_type="image/jpeg",
                    headers={"Cache-Control": "no-store", "X-Time": f"{at:.3f}"})


@app.post("/api/play/stop")
def play_stop():
    PLAYER.stop()
    return {"ok": True}


@app.post("/api/job")
async def job(request: Request):
    body = await request.json()
    mode = body.get("mode", "preview")
    if mode not in ("preview", "final", "clean", "ass"):
        raise HTTPException(400, "bad mode")
    ok = start_job(mode)
    return {"ok": ok, "busy": not ok}


@app.get("/api/job")
def job_status():
    return JOBS


@app.post("/api/job/cancel")
def job_cancel():
    _set(status="idle", message="cancelled", progress=0.0)
    return {"ok": True}


# ------------------------------------------------------------------ api: versions
@app.get("/api/versions")
def versions():
    vd = _versions_dir()
    out = []
    for n in sorted(os.listdir(vd), reverse=True):
        if not n.endswith(".json"):
            continue
        try:
            p = json.load(open(os.path.join(vd, n)))
        except Exception:
            continue
        out.append({"name": n, "title": p.get("name", ""), "duration": E.total_duration(p),
                    "screens": len(p.get("screens", [])), "clips": len(p.get("segments", []))})
    return {"versions": out[:30]}


@app.post("/api/snapshot")
async def do_snapshot(request: Request):
    p = load_project()
    return {"ok": True, "name": snapshot(p, force=True)}


@app.post("/api/restore")
async def restore(request: Request):
    body = await request.json()
    name = os.path.basename(body.get("name", ""))
    path = os.path.join(_versions_dir(), name)
    if not os.path.isfile(path):
        raise HTTPException(404, "no such version")
    p = json.load(open(path))
    save_project(p)
    return p


@app.get("/files/{name}")
def files(name: str):
    path = os.path.join(OUT_DIR, os.path.basename(name))
    if not os.path.isfile(path):
        raise HTTPException(404)
    return FileResponse(path, filename=os.path.basename(name))


def _prewarm():
    """build 960p proxies for the active project's sources in the background"""
    try:
        p = load_project()
        for i in range(len(E.sources(p))):
            E.proxy_path(E.src_path(p, i))
    except Exception:
        pass


threading.Thread(target=_prewarm, daemon=True).start()


def _baseline():
    try:
        vd = _versions_dir()
        if not [f for f in os.listdir(vd) if f.endswith(".json")]:
            snapshot(load_project(), force=True)
    except Exception:
        pass


_baseline()

if __name__ == "__main__":
    import uvicorn
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 7860)))
    ap.add_argument("--host", default="0.0.0.0")
    a = ap.parse_args()
    print(f"Reel Studio → http://{a.host}:{a.port}")
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")
