"""va_approval.py - owner approvals bound to one exact action.

A request is stored with: a random id, the action kind, a fingerprint of the exact payload, an expiry time
and a state (pending / approved / denied / expired / used). Only the owner's answer (a phone tap or the
owner's own typed reply) can move it to approved. Approval is single-use: consume() succeeds once, only for
the same kind and payload, before the expiry. Replays, expired, denied and changed-payload attempts are refused.
The AI model has no tool that answers or consumes a request.
"""
import datetime as dt
import hashlib
import json
import os
import secrets
import threading

import config as cfg_mod

PATH = os.path.join(cfg_mod.DATA_DIR, "approvals.json")
_lock = threading.Lock()
YES = ("yes", "approve", "approved", "ok")


def _now():
    return dt.datetime.now()


def fingerprint(kind, payload):
    return hashlib.sha256((kind + "|" + json.dumps(payload, sort_keys=True, default=str)).encode("utf-8")).hexdigest()


def _load(path=None):
    p = path or PATH
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        os.replace(p, p + ".corrupt-" + _now().strftime("%Y%m%d%H%M%S"))
        return {}


def _save(d, path=None):
    p = path or PATH
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    os.chmod(tmp, 0o600)
    os.replace(tmp, p)


def new(kind, summary, payload, ttl_min=10, path=None):
    with _lock:
        d = _load(path)
        rid = secrets.token_urlsafe(6)
        d[rid] = {"kind": kind, "summary": summary, "fp": fingerprint(kind, payload),
                  "created": _now().isoformat(timespec="seconds"),
                  "expires": (_now() + dt.timedelta(minutes=float(ttl_min))).isoformat(timespec="seconds"),
                  "state": "pending"}
        _save(d, path)
        return rid


def _expired(rec):
    return _now() > dt.datetime.fromisoformat(rec["expires"])


def answer(rid, choice, path=None):
    """Owner's answer. Returns the resulting state. Never called by the model."""
    with _lock:
        d = _load(path)
        rec = d.get(rid)
        if not rec:
            return "unknown"
        if rec["state"] != "pending":
            return rec["state"]
        if _expired(rec):
            rec["state"] = "expired"
        else:
            rec["state"] = "approved" if str(choice).strip().lower() in YES else "denied"
        _save(d, path)
        return rec["state"]


def expire(rid, path=None):
    """Mark a still-pending request as expired (no answer in time)."""
    with _lock:
        d = _load(path)
        rec = d.get(rid)
        if rec and rec["state"] == "pending":
            rec["state"] = "expired"
            _save(d, path)
        return rec["state"] if rec else "unknown"


def consume(rid, kind, payload, path=None):
    """True exactly once: the approved request for this exact action, before it expires. Otherwise False."""
    with _lock:
        d = _load(path)
        rec = d.get(rid)
        if not rec or rec["state"] != "approved" or _expired(rec):
            if rec and rec["state"] == "approved" and _expired(rec):
                rec["state"] = "expired"
                _save(d, path)
            return False
        if rec["kind"] != kind or rec["fp"] != fingerprint(kind, payload):
            return False
        rec["state"] = "used"
        _save(d, path)
        return True
