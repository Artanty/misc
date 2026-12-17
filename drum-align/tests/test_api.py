"""FastAPI entry point: upload -> detect -> align -> build -> download."""
from __future__ import annotations

import io
import zipfile

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from app import server, store
from tests.synth import make_session


@pytest.fixture(scope="module")
def client():
    return TestClient(server.app)


def _wav_bytes(data: np.ndarray, sr: int) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, data, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def _session_files(**kwargs):
    kwargs.setdefault("bars", 1)
    signals, truth = make_session(**kwargs)
    files = [
        ("files", (name, _wav_bytes(data, truth["sr"]), "audio/wav"))
        for name, data in signals.items()
    ]
    return files, truth


def _isolated_store(monkeypatch, tmp_path):
    monkeypatch.setattr(store, "ROOT", tmp_path / "projects")


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert "wav" in data["supported_formats"]


def test_meta(client):
    data = client.get("/api/meta").json()
    assert "kick" in data["roles"]
    assert data["max_tracks"] >= 8


def test_full_flow(client, monkeypatch, tmp_path):
    _isolated_store(monkeypatch, tmp_path)
    files, truth = _session_files(bpm=120, offset=0.04, jitter=0.01)

    res = client.post("/api/projects", files=files, data={"name": "Test Kit"})
    assert res.status_code == 200, res.text
    project = res.json()
    pid = project["id"]
    assert project["name"] == "Test Kit"
    assert len(project["tracks"]) == len(files)
    assert project["grid"]["bpm"] > 0
    assert project["tracks"][0]["peaks"]["max"]

    # re-detect the grid from the reference tracks
    detect = client.post(
        f"/api/projects/{pid}/detect",
        json={"references": project["references"], "subdivision": 2, "beats_per_bar": 4},
    )
    assert detect.status_code == 200, detect.text
    grid = detect.json()["grid"]
    assert abs(grid["bpm"] - truth["bpm"]) / truth["bpm"] < 0.05

    # align
    align = client.post(
        f"/api/projects/{pid}/align",
        json={
            "bpm": grid["bpm"],
            "offset": grid["offset"],
            "subdivision": 2,
            "beats_per_bar": 4,
            "strength": 1.0,
            "tolerance": 0.5,
            "references": project["references"],
            "disabled_events": [],
        },
    )
    assert align.status_code == 200, align.text
    result = align.json()
    assert result["summary"]["moved"] > 0
    assert "0" in result["tracks"]

    preview = client.get(result["preview"]["0"])
    assert preview.status_code == 200
    assert preview.content[:4] == b"RIFF"

    original = client.get(f"/api/projects/{pid}/original/0")
    assert original.status_code == 200

    # build and download
    build = client.post(f"/api/projects/{pid}/build")
    assert build.status_code == 200, build.text
    built = build.json()
    assert built["outputs"]
    download = client.get(built["download"])
    assert download.status_code == 200
    with zipfile.ZipFile(io.BytesIO(download.content)) as zf:
        assert "mix.wav" in zf.namelist()

    # delete
    assert client.delete(f"/api/projects/{pid}").status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_build_before_align_is_rejected(client, monkeypatch, tmp_path):
    _isolated_store(monkeypatch, tmp_path)
    files, _ = _session_files()
    pid = client.post("/api/projects", files=files).json()["id"]
    res = client.post(f"/api/projects/{pid}/build")
    assert res.status_code == 409


def test_garbage_upload_is_rejected(client, monkeypatch, tmp_path):
    _isolated_store(monkeypatch, tmp_path)
    files = [("files", ("bad.wav", b"not audio" * 1000, "audio/wav"))]
    res = client.post("/api/projects", files=files)
    assert res.status_code == 400


def test_missing_project(client):
    assert client.get("/api/projects/nope").status_code == 404


def test_index_served(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "DrumAlign" in res.text
