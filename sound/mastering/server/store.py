"""Project storage: uploads/{project_id}/ holds stems/, state.json and bounced outputs."""
import json
import os
import threading
import time

from engine import bounce as bounce_mod

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")


def project_dir(pid: str) -> str:
    return os.path.join(ROOT, pid)


def stems_dir(pid: str) -> str:
    return os.path.join(ROOT, pid, "stems")


def state_path(pid: str) -> str:
    return os.path.join(ROOT, pid, "state.json")


def load_state(pid: str) -> dict:
    with open(state_path(pid), "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(pid: str, state: dict):
    state["id"] = pid
    with open(state_path(pid), "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


# in-memory job registry (single uvicorn process)
_jobs = {}
_jobs_lock = threading.Lock()


def get_job(pid: str):
    with _jobs_lock:
        return _jobs.get(pid)


def start_bounce(pid: str, style_id: str, mp3: bool = False, reference_audio: str = None,
                 role_overrides: dict = None):
    state = load_state(pid)
    with _jobs_lock:
        job = _jobs.get(pid)
        if job and job["status"] in ("running",):
            return False, "a bounce is already running"
        _jobs[pid] = {
            "status": "running", "style_id": style_id,
            "started": time.strftime("%H:%M:%S"), "report": None, "error": None,
        }
    job = _jobs[pid]

    def worker():
        try:
            report = bounce_mod.bounce(
                state["analysis"], stems_dir(pid), style_id, project_dir(pid),
                role_overrides=role_overrides, mp3=mp3, reference_audio=reference_audio,
            )
            job["status"] = "done"
            job["report"] = report
            st = load_state(pid)
            st.setdefault("results", {})[style_id] = report
            save_state(pid, st)
        except Exception as e:  # surface to client
            job["status"] = "error"
            job["error"] = f"{type(e).__name__}: {e}"

    threading.Thread(target=worker, daemon=True).start()
    return True, "started"


def list_projects() -> list:
    if not os.path.isdir(ROOT):
        return []
    out = []
    for pid in sorted(os.listdir(ROOT)):
        sp = state_path(pid)
        if os.path.exists(sp):
            try:
                st = load_state(pid)
                out.append({"id": pid, "name": st.get("name"), "created": st.get("created"),
                            "n_stems": st.get("analysis", {}).get("n_stems")})
            except Exception:
                pass
    return out
