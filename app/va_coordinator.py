"""va_coordinator.py - workspace-scoped check-in memory for the personal coordinator.

Every completed check-in is recorded per workspace in one JSON file (DATA_DIR/coordinator_state.json):
  - the time of the last completed check-in,
  - stable item keys (email id, board row, or a problem line) with status open / cleared,
  - a fingerprint of each report, so a repeated report is not counted twice.
Open items carry forward into the next check-in. Missed scheduled slots are counted once and shown
in the next completed check-in. Items are cleared only by a completed check-in that no longer shows them.
Schedules are not changed here. Writes are atomic; a corrupt file is moved aside, never silently erased.
"""
import datetime as dt
import hashlib
import json
import os
import re

import config as cfg_mod

STATE_PATH = os.path.join(cfg_mod.DATA_DIR, "coordinator_state.json")
SLOTS = ("09:00", "12:30", "20:00")   # the existing morning, midday and evening check-in times


class CoordinatorError(Exception):
    pass


def _load(path=None):
    p = path or STATE_PATH
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("not an object")
        return data
    except (OSError, ValueError):
        os.replace(p, p + ".corrupt-" + dt.datetime.now().strftime("%Y%m%d%H%M%S"))
        return {}


def _save(data, path=None):
    p = path or STATE_PATH
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, sort_keys=True)
    os.replace(tmp, p)


def fingerprint(text):
    return hashlib.sha256(" ".join((text or "").split()).encode("utf-8")).hexdigest()[:16]


_EMAIL = re.compile(r"\[id ([^\]]+)\]\s*(?:\* )?(.*)")
_ROW = re.compile(r"\[row (\d+)\](.*)")
_PROBLEM = re.compile(r"unavailable|couldn'?t|can'?t see|cut the board off|error", re.I)


def extract_items(section_text):
    """Stable keys for the open things in one workspace's check-in section. Same input, same keys."""
    items = {}
    for line in (section_text or "").splitlines():
        s = line.strip()
        m = _EMAIL.search(s)
        if m:
            items["email:" + m.group(1).strip()] = s[:200]
            continue
        m = _ROW.search(s)
        if m:
            items["board:" + m.group(1)] = s[:200]
            continue
        if _PROBLEM.search(s) and not s.startswith("["):
            items["problem:" + fingerprint(s)] = s[:200]
    return items


def missed_slots(last_iso, now):
    """Scheduled check-in times between the last completed check-in and now (not counting now)."""
    if not last_iso:
        return 0
    last = dt.datetime.fromisoformat(last_iso)
    count, day = 0, last.date()
    while day <= now.date():
        for t in SLOTS:
            slot = dt.datetime.combine(day, dt.datetime.strptime(t, "%H:%M").time())
            if last < slot < now:
                count += 1
        day += dt.timedelta(days=1)
    return count


def record(workspace, report_text, items, now=None, path=None, complete=True):
    """Record one completed check-in for one workspace. Returns a summary dict.
    items: the keyed items for this workspace (from extract_items). complete=False (a check-in that
    could not read everything) keeps all open items and clears nothing."""
    if not workspace:
        raise CoordinatorError("a workspace is required")
    now = now or dt.datetime.now().replace(second=0, microsecond=0)
    data = _load(path)
    ws = data.setdefault(workspace, {"last_completed": None, "items": {}, "reports": []})
    fp = fingerprint(report_text)
    if fp in ws["reports"]:
        return {"duplicate": True, "missed": 0, "open": _open(ws)}
    missed = missed_slots(ws["last_completed"], now)
    for key, text in items.items():
        cur = ws["items"].get(key)
        if cur and cur["status"] == "open":
            cur["last_seen"] = now.isoformat(timespec="minutes")
            cur["text"] = text
        else:
            ws["items"][key] = {"text": text, "status": "open",
                                "first_seen": now.isoformat(timespec="minutes"),
                                "last_seen": now.isoformat(timespec="minutes")}
    if complete:
        for key, cur in ws["items"].items():
            if cur["status"] == "open" and key not in items:
                cur["status"] = "cleared"
                cur["cleared_at"] = now.isoformat(timespec="minutes")
    ws["reports"] = (ws["reports"] + [fp])[-200:]
    ws["last_completed"] = now.isoformat(timespec="minutes")
    _save(data, path)
    return {"duplicate": False, "missed": missed, "open": _open(ws)}


def _open(ws):
    return [v["text"] for k, v in sorted(ws["items"].items()) if v["status"] == "open"]


def open_items(workspace, path=None):
    ws = _load(path).get(workspace)
    return _open(ws) if ws else []


def last_completed(workspace, path=None):
    ws = _load(path).get(workspace)
    return ws["last_completed"] if ws else None


def summary_lines(result):
    lines = []
    if result.get("missed"):
        lines.append("Missed check-ins since the last one: %d (their items are included below)." % result["missed"])
    if result.get("open"):
        lines.append("Still open from earlier check-ins:")
        lines += ["  " + t for t in result["open"][:20]]
    return lines
