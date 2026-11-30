"""FastAPI app: multitrack upload -> stem identification -> style pick -> styled master bounce."""
import os
import shutil
import uuid

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine import bounce as bounce_mod  # noqa: E402
from engine import separation as separation_mod  # noqa: E402
from engine.styles import list_styles, ROLES  # noqa: E402
from engine.audio_io import SUPPORTED_EXT  # noqa: E402
from server import store  # noqa: E402

app = FastAPI(title="StyleBounce — multitrack style mastering", version="1.0")

UI_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui")


@app.get("/")
def index():
    return FileResponse(os.path.join(UI_DIR, "index.html"))


@app.get("/api/meta")
def meta():
    return {
        "roles": ROLES,
        "supported_ext": sorted(SUPPORTED_EXT) + [".mp3", ".m4a", ".mp4"],
        "separation": separation_mod.separation_available(),
    }


@app.get("/api/styles")
def styles():
    return list_styles()


@app.post("/api/projects")
async def create_project(files: list[UploadFile] = File(...), name: str = Form(None)):
    pid = uuid.uuid4().hex[:8]
    sdir = store.stems_dir(pid)
    os.makedirs(sdir, exist_ok=True)
    saved = []
    for f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in SUPPORTED_EXT and ext not in (".mp3", ".m4a", ".mp4"):
            continue
        safe = os.path.basename(f.filename).replace("\\", "_").replace("/", "_")
        dest = os.path.join(sdir, safe)
        with open(dest, "wb") as out:
            shutil.copyfileobj(f.file, out)
        saved.append(safe)
    if not saved:
        raise HTTPException(400, "no supported audio files uploaded (wav/flac/aiff/ogg/mp3/m4a)")

    try:
        if len(saved) == 1:
            analysis = bounce_mod.analyze_single_file(os.path.join(sdir, saved[0]))
        else:
            analysis = bounce_mod.analyze_folder(sdir)
    except Exception as e:
        raise HTTPException(500, f"analysis failed: {type(e).__name__}: {e}")

    state = {
        "id": pid,
        "name": name or (saved[0].rsplit(".", 1)[0] if len(saved) == 1 else pid),
        "created": analysis["created"],
        "files": saved,
        "analysis": analysis,
        "results": {},
        "status": "ready",
    }
    store.save_state(pid, state)
    return state


@app.post("/api/projects/{pid}/separate")
def separate(pid: str, engine_name: str = Form("auto")):
    """Split a single uploaded mix into stems using an installed separation model
    (audio-separator / demucs), then re-analyze. 409 if no engine is installed."""
    state = store.load_state(pid)
    sdir = store.stems_dir(pid)
    single = [f for f in state["files"] if os.path.exists(os.path.join(sdir, f))]
    if len(single) != 1:
        raise HTTPException(400, "separation only applies to single-file projects")
    out = separation_mod.separate_file(os.path.join(sdir, single[0]), sdir, engine_name)
    if not out:
        raise HTTPException(409, "no separation engine installed (pip install demucs, or audio-separator)")
    # keep only the separated stems
    for f in single:
        try:
            os.remove(os.path.join(sdir, f))
        except OSError:
            pass
    analysis = bounce_mod.analyze_folder(sdir)
    state["analysis"] = analysis
    state["files"] = sorted(os.listdir(sdir))
    store.save_state(pid, state)
    return state


@app.get("/api/projects")
def list_projects():
    return store.list_projects()


@app.get("/api/projects/{pid}")
def get_project(pid: str):
    try:
        state = store.load_state(pid)
    except FileNotFoundError:
        raise HTTPException(404, "project not found")
    job = store.get_job(pid)
    if job:
        state["job"] = {k: v for k, v in job.items() if k != "report"}
    return state


@app.post("/api/projects/{pid}/roles")
def set_roles(pid: str, overrides: dict):
    state = store.load_state(pid)
    for stem in state["analysis"]["stems"]:
        if stem["file"] in overrides:
            stem["role"] = overrides[stem["file"]]
    store.save_state(pid, state)
    return state["analysis"]["stems"]


@app.post("/api/projects/{pid}/bounce")
def bounce(pid: str, style_id: str = Form(...), mp3: bool = Form(False),
           reference_audio: UploadFile | None = File(None)):
    state = store.load_state(pid)
    overrides = {s["file"]: s["role"] for s in state["analysis"]["stems"]}
    ref_path = None
    if reference_audio is not None and reference_audio.filename:
        ref_path = os.path.join(store.project_dir(pid), "reference" + os.path.splitext(reference_audio.filename)[1].lower())
        with open(ref_path, "wb") as out:
            shutil.copyfileobj(reference_audio.file, out)
    ok, msg = store.start_bounce(pid, style_id, mp3=mp3, reference_audio=ref_path,
                                 role_overrides=overrides)
    if not ok:
        raise HTTPException(409, msg)
    return {"status": "started", "style_id": style_id}


@app.get("/api/projects/{pid}/status")
def status(pid: str):
    job = store.get_job(pid)
    if not job:
        return {"status": "idle"}
    return {"status": job["status"], "style_id": job.get("style_id"),
            "error": job.get("error"), "report": job.get("report")}


@app.get("/api/projects/{pid}/audio/{which}")
def audio(pid: str, which: str):
    state = store.load_state(pid)
    results = state.get("results", {})
    if not results:
        raise HTTPException(404, "no bounce yet")
    latest = list(results.values())[-1]
    files = latest["files"]
    if which == "drymix":
        path = files["drymix"]
    elif which == "master":
        path = files["master"]
    elif which == "mp3" and files.get("mp3"):
        path = files["mp3"]
    else:
        raise HTTPException(404, "unknown audio")
    if not os.path.exists(path):
        raise HTTPException(404, "file missing")
    return FileResponse(path, media_type="audio/wav")


@app.get("/api/projects/{pid}/download/{which}")
def download(pid: str, which: str):
    state = store.load_state(pid)
    results = state.get("results", {})
    if not results:
        raise HTTPException(404, "no bounce yet")
    latest = list(results.values())[-1]
    files = latest["files"]
    key = {"master": "master", "drymix": "drymix", "mp3": "mp3"}.get(which)
    path = files.get(key)
    if not path or not os.path.exists(path):
        raise HTTPException(404, "file missing")
    return FileResponse(path, filename=os.path.basename(path))


app.mount("/static", StaticFiles(directory=UI_DIR), name="static")


@app.exception_handler(Exception)
async def unhandled(request, exc):
    return JSONResponse(status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"})
