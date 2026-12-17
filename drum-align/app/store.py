"""On-disk project storage.

A project lives in ``projects/<id>/``::

    originals/   the uploaded WAVs, untouched
    preview/     <track index>.wav - quickly auditionable aligned tracks
    build/       aligned/ + mix.wav + alignment.json + drum-align.zip
    state.json   tracks, detected grid, current alignment events
"""
from __future__ import annotations

import json
import os
import re
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "projects"


def new_id() -> str:
    return uuid.uuid4().hex[:10]


def project_dir(pid: str) -> Path:
    return ROOT / pid


def originals_dir(pid: str) -> Path:
    return project_dir(pid) / "originals"


def preview_dir(pid: str) -> Path:
    return project_dir(pid) / "preview"


def build_dir(pid: str) -> Path:
    return project_dir(pid) / "build"


def state_path(pid: str) -> Path:
    return project_dir(pid) / "state.json"


def create(pid: str) -> None:
    originals_dir(pid).mkdir(parents=True, exist_ok=True)


def load(pid: str) -> dict:
    path = state_path(pid)
    if not path.exists():
        raise FileNotFoundError(pid)
    return json.loads(path.read_text(encoding="utf-8"))


def save(pid: str, state: dict) -> None:
    path = state_path(pid)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def remove(pid: str) -> None:
    shutil.rmtree(project_dir(pid), ignore_errors=True)


def list_projects() -> list[dict]:
    if not ROOT.is_dir():
        return []
    out = []
    for path in sorted(ROOT.iterdir()):
        sp = path / "state.json"
        if not sp.exists():
            continue
        try:
            state = json.loads(sp.read_text(encoding="utf-8"))
        except Exception:
            continue
        out.append(
            {
                "id": state.get("id", path.name),
                "name": state.get("name"),
                "created": state.get("created"),
                "tracks": len(state.get("tracks", [])),
                "bpm": state.get("grid", {}).get("bpm"),
                "aligned": bool(state.get("alignment")),
                "built": bool(state.get("build")),
            }
        )
    return out


def safe_filename(name: str, used: set[str] | None = None) -> str:
    base = Path(name.replace("\\", "/")).name
    base = re.sub(r"[^A-Za-z0-9._ ()\-]+", "_", base).strip() or "track.wav"
    root, ext = os.path.splitext(base)
    ext = ext or ".wav"
    candidate = f"{root}{ext}"
    used = used if used is not None else set()
    counter = 2
    while candidate.lower() in used:
        candidate = f"{root}-{counter}{ext}"
        counter += 1
    used.add(candidate.lower())
    return candidate
