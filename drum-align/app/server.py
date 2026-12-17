"""FastAPI app: upload a drum multitrack, align it to a grid, build WAVs.

    python -m uvicorn app.server:app --port 8010

Routes
------
GET    /                                  web UI
GET    /api/health                        service check
GET    /api/meta                          roles / limits
POST   /api/projects                      multipart upload -> analysis
GET    /api/projects                      list projects
GET    /api/projects/{pid}                project state
DELETE /api/projects/{pid}                delete project
POST   /api/projects/{pid}/detect         re-estimate tempo/offset
POST   /api/projects/{pid}/align          settings -> aligned preview
POST   /api/projects/{pid}/build          render final WAVs + ZIP
GET    /api/projects/{pid}/preview/{i}    audition an aligned track
GET    /api/projects/{pid}/original/{i}   the untouched source track
GET    /api/projects/{pid}/download       ZIP of the build
"""
from __future__ import annotations

import threading
import time
from pathlib import Path

import librosa
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import __version__
from app import store
from app.audio_io import SUPPORTED_EXT, UPLOAD_EXT
from app.grid import build_grid
from app.pipeline import (
    AlignSettings,
    align_session,
    analyse_files,
    build_session,
    default_references,
    detect_grid,
)

MAX_TRACKS = 32
MAX_FILE_BYTES = 200 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


def _warm_up_librosa() -> None:
    """Pay the numba JIT cost in the background instead of on the first upload."""
    try:
        from app.transients import onset_envelope

        onset_envelope(np.zeros(22050, dtype=np.float32), 22050)
    except Exception:
        pass


threading.Thread(target=_warm_up_librosa, daemon=True).start()

app = FastAPI(
    title="DrumAlign",
    version=__version__,
    description="Align an acoustic-drum multitrack to a musical grid.",
)


class _NumpySafeJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        def clean(value):
            if isinstance(value, np.generic):
                return value.item()
            if isinstance(value, dict):
                return {k: clean(v) for k, v in value.items()}
            if isinstance(value, (list, tuple)):
                return [clean(v) for v in value]
            return value

        return super().render(clean(content))


class DetectBody(BaseModel):
    references: list[int] | None = None
    subdivision: int = Field(default=2, ge=1, le=12)
    beats_per_bar: int = Field(default=4, ge=1, le=16)
    bpm: float | None = Field(default=None, gt=0, le=400)


class AlignBody(BaseModel):
    bpm: float | None = Field(default=None, gt=0, le=400)
    offset: float | None = None
    beats_per_bar: int = Field(default=4, ge=1, le=16)
    subdivision: int = Field(default=2, ge=1, le=12)
    strength: float = Field(default=1.0, ge=0.0, le=1.0)
    tolerance: float = Field(default=0.5, ge=0.0, le=1.0)
    references: list[int] | None = None
    disabled_events: list[str] = Field(default_factory=list)


def _load_or_404(pid: str) -> dict:
    try:
        return store.load(pid)
    except FileNotFoundError:
        raise HTTPException(404, "project not found")


def _track_path(pid: str, state: dict, index: int, which: str) -> Path:
    tracks = state.get("tracks", [])
    if index < 0 or index >= len(tracks):
        raise HTTPException(404, "track not found")
    name = tracks[index]["file"]
    folder = store.originals_dir(pid) if which == "original" else store.preview_dir(pid)
    path = folder / (name if which == "original" else f"{index}.wav")
    if not path.exists():
        raise HTTPException(404, "audio not available")
    return path


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "engine": f"librosa {librosa.__version__}",
        "supported_formats": sorted(UPLOAD_EXT),
        "max_tracks": MAX_TRACKS,
        "max_file_mb": MAX_FILE_BYTES // (1024 * 1024),
    }


@app.get("/api/meta")
def meta() -> dict:
    return {
        "supported_formats": sorted(UPLOAD_EXT),
        "decodable_formats": sorted(SUPPORTED_EXT),
        "roles": ["kick", "snare", "snare_top", "snare_bottom", "hihat", "tom",
                  "ride", "crash", "overheads", "room", "spot", "other"],
        "max_tracks": MAX_TRACKS,
        "max_file_mb": MAX_FILE_BYTES // (1024 * 1024),
    }


@app.post("/api/projects")
async def create_project(
    files: list[UploadFile] = File(...),
    name: str | None = Form(default=None),
):
    if not files:
        raise HTTPException(400, "no files uploaded")
    if len(files) > MAX_TRACKS:
        raise HTTPException(400, f"at most {MAX_TRACKS} tracks are supported")

    pid = store.new_id()
    store.create(pid)
    originals = store.originals_dir(pid)
    saved: list[Path] = []
    used: set[str] = set()
    total = 0

    for upload in files:
        original = upload.filename or "track.wav"
        ext = Path(original).suffix.lower().lstrip(".")
        if ext not in UPLOAD_EXT and ext not in SUPPORTED_EXT:
            continue
        safe = store.safe_filename(original, used)
        dest = originals / safe
        size = 0
        with dest.open("wb") as out:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                total += len(chunk)
                if size > MAX_FILE_BYTES:
                    dest.unlink(missing_ok=True)
                    raise HTTPException(413, f"{safe} is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB")
                if total > MAX_TOTAL_BYTES:
                    dest.unlink(missing_ok=True)
                    raise HTTPException(413, "upload exceeds the 1 GB project limit")
                out.write(chunk)
        if size == 0:
            dest.unlink(missing_ok=True)
            continue
        saved.append(dest)

    if not saved:
        store.remove(pid)
        raise HTTPException(400, "no supported audio files uploaded (WAV/FLAC/AIFF/OGG)")

    try:
        analysis = await run_in_threadpool(analyse_files, saved)
    except Exception as exc:
        store.remove(pid)
        raise HTTPException(400, f"analysis failed: {type(exc).__name__}: {exc}") from exc

    grid = analysis["grid"]
    settings = AlignSettings(
        bpm=grid["bpm"],
        offset=grid["offset"],
        beats_per_bar=grid["beats_per_bar"],
        subdivision=grid["subdivision"],
        references=analysis["references"],
    )
    state = {
        "id": pid,
        "name": name or ("Drum kit" if len(saved) > 1 else saved[0].stem),
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tracks": analysis["tracks"],
        "grid": grid,
        "references": analysis["references"],
        "settings": settings.to_dict(),
        "alignment": None,
        "build": None,
        "preview_version": None,
    }
    store.save(pid, state)
    return _NumpySafeJSONResponse(state)


@app.get("/api/projects")
def list_projects() -> dict:
    return {"projects": store.list_projects()}


@app.get("/api/projects/{pid}")
def get_project(pid: str) -> _NumpySafeJSONResponse:
    return _NumpySafeJSONResponse(_load_or_404(pid))


@app.delete("/api/projects/{pid}")
def delete_project(pid: str) -> dict:
    _load_or_404(pid)
    store.remove(pid)
    return {"deleted": pid}


@app.post("/api/projects/{pid}/detect")
def detect(pid: str, body: DetectBody) -> _NumpySafeJSONResponse:
    state = _load_or_404(pid)
    tracks = state["tracks"]
    references = body.references if body.references is not None else state.get("references", [])
    if not references:
        references = default_references(tracks)
    try:
        grid = detect_grid(
            tracks,
            store.originals_dir(pid),
            references=references,
            subdivision=body.subdivision,
            beats_per_bar=body.beats_per_bar,
            bpm=body.bpm,
        )
    except Exception as exc:
        raise HTTPException(400, f"tempo detection failed: {type(exc).__name__}: {exc}") from exc

    state["grid"] = grid
    state["references"] = references
    state["settings"].update(
        {
            "bpm": grid["bpm"],
            "offset": grid["offset"],
            "subdivision": grid["subdivision"],
            "beats_per_bar": grid["beats_per_bar"],
            "references": references,
        }
    )
    store.save(pid, state)
    return {"grid": grid, "references": references, "settings": state["settings"]}


@app.post("/api/projects/{pid}/align")
def align(pid: str, body: AlignBody) -> _NumpySafeJSONResponse:
    state = _load_or_404(pid)
    tracks = state["tracks"]
    base = state.get("settings", {})
    bpm = body.bpm if body.bpm is not None else base.get("bpm", state["grid"]["bpm"])
    offset = body.offset if body.offset is not None else base.get("offset", state["grid"]["offset"])
    references = body.references if body.references is not None else base.get("references", [])
    if not references:
        references = default_references(tracks)

    settings = AlignSettings(
        bpm=bpm,
        offset=offset,
        beats_per_bar=body.beats_per_bar,
        subdivision=body.subdivision,
        strength=body.strength,
        tolerance=body.tolerance,
        references=references,
        disabled_events=body.disabled_events,
    )
    try:
        result = align_session(
            tracks,
            store.originals_dir(pid),
            store.preview_dir(pid),
            settings,
        )
    except Exception as exc:
        raise HTTPException(400, f"alignment failed: {type(exc).__name__}: {exc}") from exc

    state["alignment"] = result
    state["grid"] = result["grid"]
    state["settings"] = result["settings"]
    state["references"] = settings.references
    state["preview_version"] = result["version"]
    state["build"] = None
    store.save(pid, state)

    return {
        "grid": result["grid"],
        "settings": result["settings"],
        "summary": result["summary"],
        "tracks": {
            index: {
                "file": info["file"],
                "summary": info["summary"],
                "events": info["events"],
            }
            for index, info in result["tracks"].items()
        },
        "version": result["version"],
        "preview": {
            index: f"/api/projects/{pid}/preview/{index}?v={result['version']}"
            for index in result["tracks"]
        },
    }


@app.post("/api/projects/{pid}/build")
def build(pid: str) -> _NumpySafeJSONResponse:
    state = _load_or_404(pid)
    alignment = state.get("alignment")
    if not alignment:
        raise HTTPException(409, "align the kit before building")
    try:
        result = build_session(
            state["tracks"],
            store.originals_dir(pid),
            store.build_dir(pid),
            alignment,
        )
    except Exception as exc:
        raise HTTPException(400, f"build failed: {type(exc).__name__}: {exc}") from exc

    result["version"] = str(int(time.time() * 1000))
    result["download"] = f"/api/projects/{pid}/download"
    state["build"] = result
    store.save(pid, state)
    return result


@app.get("/api/projects/{pid}/preview/{index}")
def preview(pid: str, index: int) -> FileResponse:
    state = _load_or_404(pid)
    path = _track_path(pid, state, index, "preview")
    return FileResponse(
        path, media_type="audio/wav", headers={"Cache-Control": "no-store"}
    )


@app.get("/api/projects/{pid}/original/{index}")
def original(pid: str, index: int) -> FileResponse:
    state = _load_or_404(pid)
    path = _track_path(pid, state, index, "original")
    return FileResponse(path, media_type="audio/wav")


@app.get("/api/projects/{pid}/download")
def download(pid: str) -> FileResponse:
    state = _load_or_404(pid)
    build_info = state.get("build")
    if not build_info:
        raise HTTPException(404, "nothing built yet")
    path = store.build_dir(pid) / build_info.get("package", "drum-align.zip")
    if not path.exists():
        raise HTTPException(404, "package missing")
    safe_name = "".join(
        ch if ch.isalnum() or ch in "-_" else "-" for ch in (state.get("name") or "drum-align")
    ).strip("-") or "drum-align"
    return FileResponse(path, filename=f"{safe_name}-aligned.zip")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.exception_handler(Exception)
async def unhandled(request, exc):  # pragma: no cover - safety net
    return JSONResponse(
        status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"}
    )
