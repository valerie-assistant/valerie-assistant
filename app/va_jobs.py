"""va_jobs.py - the job ledger for specialist work and free jobs.

One JSON file (DATA_DIR/jobs.json). Each job has a stable id (job-<n>), its workspace, kind, status,
who asked (owner or assistant), a hash of the task (for duplicate detection) and, for free jobs,
the process group id (for cancellation). Rules enforced here, at the execution layer:
  - duplicate: the same workspace, kind and task still queued or running is refused;
  - one heavy job: at most one free job is running at a time;
  - cancel: a running job's process group gets SIGTERM; the record says cancelled.
Writes are atomic. A corrupt ledger is moved aside, never silently erased.
"""
import datetime as dt
import hashlib
import json
import os
import signal
import threading

import config as cfg_mod

LEDGER = os.path.join(cfg_mod.DATA_DIR, "jobs.json")
ACTIVE = ("queued", "running")
HEAVY = ("free_job",)
_lock = threading.Lock()


class JobError(Exception):
    pass


def _now():
    return dt.datetime.now().isoformat(timespec="seconds")


def _load(path=None):
    p = path or LEDGER
    if not os.path.exists(p):
        return {"next": 1, "jobs": []}
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, dict) or not isinstance(d.get("jobs"), list):
            raise ValueError("bad ledger")
        return d
    except (OSError, ValueError):
        os.replace(p, p + ".corrupt-" + dt.datetime.now().strftime("%Y%m%d%H%M%S"))
        return {"next": 1, "jobs": []}


def _save(d, path=None):
    p = path or LEDGER
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, p)


def default_workspace(cfg=None):
    """The owner's first workspace when a tool call names none (the desktop app's default)."""
    try:
        import workspaces
        ids = workspaces.all_ids(cfg or cfg_mod.load_config())
        return ids[0] if ids else "default"
    except Exception:  # noqa: BLE001
        return "default"


def reconcile(path=None):
    """Mark a free job done once its process group has ended (no pid left alive)."""
    with _lock:
        d = _load(path)
        changed = False
        for j in d["jobs"]:
            if j["status"] == "running" and j.get("pid"):
                try:
                    os.killpg(int(j["pid"]), 0)
                except (OSError, ProcessLookupError):
                    j["status"], j["updated"], changed = "done", _now(), True
        if changed:
            _save(d, path)
    return d


def task_hash(task):
    return hashlib.sha256(" ".join((task or "").split()).lower().encode("utf-8")).hexdigest()[:16]


def create(workspace, kind, task, requested_by="owner", project=None, path=None):
    """Start a job record. Raises JobError for a duplicate or a second heavy job. Returns the record."""
    if not workspace:
        raise JobError("a workspace is required")
    with _lock:
        d = _load(path)
        th = task_hash(task)
        for j in d["jobs"]:
            if j["workspace"] == workspace and j["kind"] == kind and j["task_hash"] == th and j["status"] in ACTIVE:
                raise JobError(f"The same {kind} job is already {j['status']} as {j['id']}.")
        if kind in HEAVY and any(j["kind"] in HEAVY and j["status"] == "running" for j in d["jobs"]):
            raise JobError("A free job is already running. Wait for it or cancel it first.")
        job = {"id": "job-%d" % d["next"], "workspace": workspace, "kind": kind, "status": "queued",
               "requested_by": requested_by, "project": project, "task_hash": th, "task": task[:300],
               "created": _now(), "updated": _now(), "pid": None}
        d["next"] += 1
        d["jobs"].append(job)
        d["jobs"] = d["jobs"][-500:]
        _save(d, path)
        return job


def update(job_id, path=None, **fields):
    with _lock:
        d = _load(path)
        for j in d["jobs"]:
            if j["id"] == job_id:
                j.update(fields)
                j["updated"] = _now()
                _save(d, path)
                return j
    raise JobError(f"No job {job_id}.")


def get(job_id, workspace=None, path=None):
    for j in _load(path)["jobs"]:
        if j["id"] == job_id and (workspace is None or j["workspace"] == workspace):
            return j
    return None


def list_jobs(workspace, path=None, limit=10):
    return [j for j in _load(path)["jobs"] if j["workspace"] == workspace][-limit:][::-1]


def cancel(job_id, workspace, path=None):
    j = get(job_id, workspace, path)
    if not j:
        return f"No job {job_id} in this workspace."
    if j["status"] not in ACTIVE:
        return f"{job_id} is already {j['status']}."
    if j.get("pid"):
        try:
            os.killpg(int(j["pid"]), signal.SIGTERM)
        except (OSError, ProcessLookupError):
            pass
    update(job_id, path, status="cancelled")
    return f"Cancelled {job_id}."
