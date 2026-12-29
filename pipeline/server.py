"""Reel Studio — local dashboard server.

    python3 pipeline/server.py [--port 7860]

Open http://localhost:7860 (or the Arena live preview URL).
Project file: pipeline/projects/<name>/project.json
"""
import argparse, hashlib, io, json, os, queue, shutil, subprocess, sys, threading, time, traceback
from concurrent.futures import ProcessPoolExecutor

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import engine as E  # noqa: E402

PROJ_DIR = os.path.join(HERE, "projects", "stocks_reel")
PROJ_FILE = os.path.join(PROJ_DIR, "project.json")
OUT_DIR = os.path.join(HERE, "out")
CACHE_DIR = os.path.join(HERE, ".cache")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)

_lock = threading.Lock()
JOBS = {"id": 0, "status": "idle", "mode": None, "progress": 0.0, "message": "",
        "outputs": [], "started": None}
_job_q: "queue.Queue[dict]" = queue.Queue()

app = FastAPI(title="Reel Studio")


# ------------------------------------------------------------------ project io
def load_project():
    with open(PROJ_FILE) as f:
        return json.load(f)


VER_DIR = os.path.join(PROJ_DIR, "versions")
_last_ver = {"ts": 0.0, "hash": ""}


def snapshot(p, force=False):
    """keep a rolling history of project states (max 30, throttled to 1 / 20 s)."""
    os.makedirs(VER_DIR, exist_ok=True)
    blob = json.dumps(p, sort_keys=True)
    h = hashlib.sha1(blob.encode()).hexdigest()
    if h == _last_ver["hash"]:
        return None
    if not force and time.time() - _last_ver["ts"] < 20:
        return None
    name = "v%04d_%s.json" % (int(time.time()) % 10000, h[:6])
    json.dump(p, open(os.path.join(VER_DIR, name), "w"), indent=1)
    _last_ver.update(ts=time.time(), hash=h)
    files = sorted(os.listdir(VER_DIR))
    for old in files[:-30]:
        try:
            os.remove(os.path.join(VER_DIR, old))
        except OSError:
            pass
    return name


def save_project(p):
    tmp = PROJ_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(p, f, indent=1)
    os.replace(tmp, PROJ_FILE)
    snapshot(p)
    return p


# ------------------------------------------------------------------ overlay cache
def overlay_hash(p):
    keys = ["screens", "cards", "graphics", "flashes", "words", "style", "brand", "w", "h"]
    payload = {k: p.get(k) for k in keys}
    return hashlib.sha1(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]


_WORKER_P = {}


def _worker_init(proj_path):
    with open(proj_path) as f:
        _WORKER_P["p"] = json.load(f)


def _worker_render(args):
    f0, f1, out_dir = args
    p = _WORKER_P["p"]
    fps = p["fps"]
    for f in range(f0, f1):
        E.overlay_frame(p, f / fps).save(os.path.join(out_dir, "%05d.png" % f), compress_level=1)
    return f1 - f0


def render_overlay(p, out_dir, progress=None, workers=2):
    os.makedirs(out_dir, exist_ok=True)
    fps = p["fps"]
    n = int(round(E.total_duration(p) * fps))
    chunks = []
    step = max(40, n // (workers * 3))
    for f0 in range(0, n, step):
        chunks.append((f0, min(n, f0 + step), out_dir))
    done = 0
    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init, initargs=(PROJ_FILE,)) as ex:
        for k, _ in enumerate(ex.map(_worker_render, chunks)):
            done += 1
            if progress:
                progress(done / len(chunks))
    return n


# ------------------------------------------------------------------ jobs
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
    _set(status="running", mode=mode, progress=0.0, message="preparing", outputs=[],
         started=time.time())
    p = load_project()

    if mode == "ass":
        name = f"captions_{int(time.time())}.ass"
        path = os.path.join(OUT_DIR, name)
        E.export_ass(p, path)
        _set(status="done", progress=1.0, message="subtitles ready",
             outputs=[{"name": name, "kind": "ass"}])
        return

    ow, oh = (540, 960) if mode == "preview" else tuple(p.get("output", {}).get("size", [p["w"], p["h"]]))
    crf = 28 if mode == "preview" else p.get("output", {}).get("crf", 19)
    preset = "ultrafast" if mode == "preview" else p.get("output", {}).get("preset", "veryfast")
    h = overlay_hash(p)
    ov_dir = os.path.join(CACHE_DIR, "overlay_" + h)
    stamp = time.strftime("%H%M%S")
    outs = []

    need_overlay = mode != "clean"
    if need_overlay:
        have = os.path.isdir(ov_dir) and len(os.listdir(ov_dir)) >= int(
            round(E.total_duration(p) * p["fps"])) - 2
        if not have:
            _set(message="rendering text layer", progress=0.02)
            render_overlay(p, ov_dir, progress=lambda x: _set(progress=0.02 + 0.55 * x))
        else:
            _set(message="reusing cached text layer", progress=0.57)

    _set(message="mixing audio", progress=0.60)
    wav = os.path.join(OUT_DIR, f"mix_{stamp}.wav")
    E.build_audio(p, wav)

    base = "PREVIEW" if mode == "preview" else ("CLEAN" if mode == "clean" else "FINAL")
    name = f"{base}_{stamp}.mp4"
    _set(message="encoding video", progress=0.68)
    E.build_video(p, os.path.join(OUT_DIR, name), ov_dir, wav,
                  with_overlay=need_overlay, size=(ow, oh), crf=crf, preset=preset,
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


def _baseline():
    """first run: keep the current project as a restorable baseline version."""
    try:
        if not os.path.isdir(VER_DIR) or not [f for f in os.listdir(VER_DIR) if f.endswith(".json")]:
            snapshot(load_project(), force=True)
    except Exception:
        pass


_baseline()


def start_job(mode):
    with _lock:
        if JOBS["status"] == "running":
            return False
        JOBS["id"] += 1
    _job_q.put({"mode": mode})
    return True


# ------------------------------------------------------------------ api
@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(HERE, "ui", "index.html")) as f:
        return HTMLResponse(f.read())


@app.get("/api/ui/{name}")
def ui_file(name: str):
    path = os.path.join(HERE, "ui", os.path.basename(name))
    if not os.path.isfile(path):
        raise HTTPException(404)
    return FileResponse(path)


@app.get("/api/project")
def get_project():
    return load_project()


@app.put("/api/project")
async def put_project(request: Request):
    p = await request.json()
    save_project(p)
    return {"ok": True, "duration": E.total_duration(p)}


@app.get("/api/meta")
def meta():
    p = load_project()
    vdirs = [os.path.join(ROOT, "google_drive"), "/home/user/work", "/home/user/work/proj"]
    music = []
    for d in vdirs:
        if os.path.isdir(d):
            music += [f for f in os.listdir(d) if f.lower().endswith((".mp3", ".wav", ".m4a"))]
    outputs = sorted([f for f in os.listdir(OUT_DIR) if f.endswith((".mp4", ".ass"))], reverse=True)[:40]
    return {
        "duration": E.total_duration(p),
        "source": E.media_path(p, "video"),
        "source_found": bool(E.media_path(p, "video")),
        "music_found": bool(E.media_path(p, "music")),
        "music_files": sorted(set(music)),
        "outputs": outputs,
        "job": JOBS,
    }


@app.post("/api/frame")
async def frame(request: Request):
    body = await request.json()
    p = load_project()
    t = float(body.get("t", 0))
    width = int(body.get("width", 540))
    im = E.preview_frame(p, t, width, with_overlay=bool(body.get("overlay", True)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return Response(content=buf.getvalue(), media_type="image/jpeg")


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


@app.get("/api/media-check")
def media_check():
    p = load_project()
    return {"video": E.media_path(p, "video"), "music": E.media_path(p, "music"),
            "sfx_dir": os.path.join(HERE, "assets", "sfx"),
            "fonts": os.listdir(os.path.join(HERE, "assets", "fonts"))}


@app.get("/api/versions")
def versions():
    if not os.path.isdir(VER_DIR):
        return {"versions": []}
    out = []
    for n in sorted(os.listdir(VER_DIR), reverse=True):
        if not n.endswith(".json"):
            continue
        try:
            p = json.load(open(os.path.join(VER_DIR, n)))
        except Exception:
            continue
        out.append({"name": n, "title": p.get("name", ""), "duration": E.total_duration(p),
                    "screens": len(p.get("screens", []))})
    return {"versions": out[:30]}


@app.post("/api/snapshot")
async def do_snapshot(request: Request):
    body = await request.json() if await request.body() else {}
    p = load_project()
    name = snapshot(p, force=True)
    if body.get("label"):
        name = snapshot(p, force=True)
    return {"ok": True, "name": name}


@app.post("/api/restore")
async def restore(request: Request):
    body = await request.json()
    name = os.path.basename(body.get("name", ""))
    path = os.path.join(VER_DIR, name)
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


@app.post("/api/project/duplicate")
async def duplicate(request: Request):
    body = await request.json()
    name = (body.get("name") or "copy").strip()
    p = load_project()
    p["name"] = name
    d = os.path.join(HERE, "projects", "".join(c if c.isalnum() or c in "-_" else "_" for c in name))
    os.makedirs(d, exist_ok=True)
    json.dump(p, open(os.path.join(d, "project.json"), "w"), indent=1)
    return {"ok": True, "path": d}


if __name__ == "__main__":
    import uvicorn
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 7860)))
    ap.add_argument("--host", default="0.0.0.0")
    a = ap.parse_args()
    print(f"Reel Studio → http://{a.host}:{a.port}")
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")
