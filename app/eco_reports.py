"""eco_reports.py - developer-build check-in skill: read the ecosystem check-in report.

Some setups run an outside job that writes ONE file, ECOSYSTEM-CHECKIN.md, a few times a day
(it overwrites itself and is cleared at midnight). It has an "As of ..." line, then one
"## <Ecosystem>" section each with "### Email" (counts + starred/important, or SKIPPED) and
"### Worker files updated in the last 24 hours". When switched on, Check-in and "check my
email" read that file first; the normal mailbox check is the fallback.

READ ONLY: this module never writes to or deletes anything in that folder.

Off by default (not part of the open-source setup). config.json:
  "developer": {"eco_checkin": {"enabled": true,
                                "file": "~/Documents/Check-in-temp/ECOSYSTEM-CHECKIN.md",
                                "ecosystems": ["Author", "MOC", "Cairn"]}}
"""

import datetime as dt
import os
import re

DEFAULT_FILE = "~/Documents/Check-in-temp/ECOSYSTEM-CHECKIN.md"
DEFAULT_ECOS = ["Author", "MOC", "Cairn"]
NO_REPORT = "No check-in report yet today."


def _settings(cfg):
    s = ((cfg or {}).get("developer") or {}).get("eco_checkin") or {}
    return s if s.get("enabled") else None


def enabled(cfg):
    return _settings(cfg) is not None


def parse_email(text):
    """Email section -> {skipped, received, unread, important:[(sender, subject)]}."""
    r = {"skipped": None, "received": None, "unread": None, "important": []}
    m = re.search(r"^SKIPPED:\s*(.+)$", text, re.M)
    if m:
        r["skipped"] = m.group(1).strip()
        return r
    m = re.search(r"(\d+)\s+received,\s*(\d+)\s+unread", text)
    if m:
        r["received"], r["unread"] = int(m.group(1)), int(m.group(2))
    section = None
    for line in text.splitlines():
        if line.startswith("#"):
            low = line.lower()
            section = "imp" if ("important" in low or "starred" in low) else None
            continue
        if section == "imp" and line.startswith("- "):
            parts = [p.strip() for p in line[2:].split("|")]
            if len(parts) >= 3:
                sender = parts[1].split("<")[0].strip().strip('"') or parts[1]
                subject = re.sub(r"\s*\[starred/important\]\s*$", "", "|".join(parts[2:])).strip()
                r["important"].append((sender, subject))
    return r


def parse(text, ecos=DEFAULT_ECOS):
    """Whole report -> {as_of: datetime|None, as_of_text, ecos:[{label, email, files}]}."""
    m = re.search(r"^As of (.+?)\.\s", text + " ", re.M)
    as_of_text = m.group(1).strip() if m else ""
    as_of = None
    if as_of_text:
        for fmt in ("%A %B %d, %Y at %I:%M %p", "%B %d, %Y at %I:%M %p"):
            try:
                as_of = dt.datetime.strptime(as_of_text, fmt)
                break
            except ValueError:
                pass
    names = {e.lower(): e for e in ecos}
    sections, cur = [], None
    for line in text.splitlines():
        h = re.match(r"^##\s+(.+?)\s*$", line)
        if h and h.group(1).lower() in names:          # only the ecosystem names start a section
            cur = {"label": names[h.group(1).lower()], "lines": []}
            sections.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    out = []
    for s in sections:
        body = "\n".join(s["lines"])
        files_at = re.search(r"^###\s+Worker files.*$", body, re.M | re.I)
        email_txt = body[:files_at.start()] if files_at else body
        files_txt = body[files_at.end():] if files_at else ""
        files = [ln[2:].strip() for ln in files_txt.splitlines()
                 if ln.startswith("- ") and ln[2:].strip().lower() != "none"]
        out.append({"label": s["label"], "email": parse_email(email_txt), "files": files})
    return {"as_of": as_of, "as_of_text": as_of_text, "ecos": out}


def load(cfg, today=None):
    """The parsed report when it is on and from today; None when off, missing, unreadable or old.
    Use status() to tell 'off' from 'no report yet today'."""
    s = _settings(cfg)
    if not s:
        return None
    p = os.path.expanduser(s.get("file") or DEFAULT_FILE)
    try:
        with open(p, encoding="utf-8", errors="replace") as f:   # read only
            text = f.read()
    except OSError:
        return None
    r = parse(text, s.get("ecosystems") or DEFAULT_ECOS)
    today = today or dt.date.today()
    if not r["ecos"] or r["as_of"] is None or r["as_of"].date() != today:
        return None
    return r


def status(cfg, today=None):
    """('off', None) | ('none', None) | ('ok', report)."""
    if not enabled(cfg):
        return "off", None
    r = load(cfg, today)
    return ("ok", r) if r else ("none", None)


def _when(r):
    a = r["as_of"]
    return a.strftime("%I:%M %p").lstrip("0") if a else r["as_of_text"]


def _files(n):
    return "no worker files updated" if n == 0 else f"{n} worker file{'' if n == 1 else 's'} updated"


def screen_text(r):
    out = [f"Ecosystem check-in report, as of {r['as_of_text'] or '?'} (anything done since then isn't in it yet)"]
    for e in r["ecos"]:
        m = e["email"]
        block = [f"\n{e['label'].upper()}"]
        if m["skipped"]:
            block.append(f"  Email skipped: {m['skipped']}")
        else:
            block.append(f"  Email: {m['received'] if m['received'] is not None else '?'} received, "
                         f"{m['unread'] if m['unread'] is not None else '?'} unread, {len(m['important'])} starred or important")
            block += [f"    * {s}: {subj[:90]}" for s, subj in m["important"][:6]]
            if len(m["important"]) > 6:
                block.append(f"    ...and {len(m['important']) - 6} more")
        block.append(f"  Worker files: {len(e['files'])} updated in the last 24 hours")
        block += [f"    - {f}" for f in e["files"][:5]]
        out.append("\n".join(block))
    return "\n".join(out)


def spoken(r, max_items=3, sep=" "):
    """Short sentences to say aloud: the As-of time, then one ecosystem at a time, never mixed."""
    out = [f"Here's the check-in report as of {_when(r)}; anything done since then isn't in it yet."]
    for e in r["ecos"]:
        m, name = e["email"], e["label"]
        if m["skipped"]:
            out.append(f"{name}: email was skipped this time, and {_files(len(e['files']))}.")
            continue
        n, u = m["received"], m["unread"]
        s = f"{name}: {n if n is not None else 'some'} email{'' if n == 1 else 's'} came in, {u if u is not None else 'some'} unread"
        if m["important"]:
            picks = "; ".join(f"{a}, {b[:70]}" for a, b in m["important"][:max_items])
            more = f", and {len(m['important']) - max_items} more" if len(m["important"]) > max_items else ""
            s += f". Important: {picks}{more}"
        out.append(f"{s}. Also {_files(len(e['files']))}.")
    return sep.join(out)


MAIL_ASK = re.compile(r"\b(e-?mails?|mail|inbox(es)?)\b", re.I)
MAIL_WRITE = re.compile(r"\b(reply|respond|send|write|draft|compose|forward|delete|remove|trash|mark|answer|read the)\b", re.I)
CHECKIN = re.compile(r"^\s*(do my check-?in|check-?in|/checkin|/eco-checkin)\b", re.I)


def is_mail_check(msg):
    """'check my email' style questions (not replying, deleting or reading one message)."""
    return bool(MAIL_ASK.search(msg)) and not MAIL_WRITE.search(msg) and len(msg) < 80


def is_checkin(msg):
    return bool(CHECKIN.search(msg))
