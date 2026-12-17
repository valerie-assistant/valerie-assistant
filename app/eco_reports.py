"""eco_reports.py - developer-build feature: read the per-ecosystem email reports.

Some setups run an outside job that checks each ecosystem's own Gmail and writes
<dir>/<eco>/EMAIL-latest.md (one folder per ecosystem). When this is switched on,
Check-in and "check my email" read those files first instead of logging into the
mailboxes. It is OFF by default and is not part of the normal open-source setup.

config.json:
  "developer": {"eco_email_reports": {"enabled": true,
                                       "dir": "~/Documents/claude/worker-reports",
                                       "ecosystems": {"author": "Author", "moc": "MOC", "cairn": "Cairn"}}}

Each ecosystem is reported on its own line; nothing is mixed between them.
"""

import os
import re
import time

STALE_HOURS = 14
DEFAULT_DIR = "~/Documents/claude/worker-reports"
DEFAULT_ECOS = {"author": "Author", "moc": "MOC", "cairn": "Cairn"}


def _settings(cfg):
    s = ((cfg or {}).get("developer") or {}).get("eco_email_reports") or {}
    return s if s.get("enabled") else None


def enabled(cfg):
    return _settings(cfg) is not None


def parse(text):
    """Report text -> {skipped, received, unread, important:[(sender, subject)], others}."""
    r = {"skipped": None, "received": None, "unread": None, "important": [], "others": 0}
    m = re.search(r"^SKIPPED:\s*(.+)$", text, re.M)
    if m:
        r["skipped"] = m.group(1).strip()
        return r
    m = re.search(r"(\d+)\s+received,\s*(\d+)\s+unread", text)
    if m:
        r["received"], r["unread"] = int(m.group(1)), int(m.group(2))
    section = None
    for line in text.splitlines():
        if line.startswith("## "):
            section = "imp" if "important" in line.lower() or "starred" in line.lower() else "other"
            continue
        if not line.startswith("- "):
            continue
        parts = [p.strip() for p in line[2:].split("|")]
        if len(parts) < 3:
            continue
        sender = parts[1].split("<")[0].strip().strip('"') or parts[1]
        subject = re.sub(r"\s*\[starred/important\]\s*$", "", "|".join(parts[2:])).strip()
        if section == "imp":
            r["important"].append((sender, subject))
        else:
            r["others"] += 1
    return r


def load(cfg, now=None):
    """[{eco, label, path, age_h, ...parse()}] for every report found; [] when off or none exist."""
    s = _settings(cfg)
    if not s:
        return []
    base = os.path.expanduser(s.get("dir") or DEFAULT_DIR)
    now = now or time.time()
    out = []
    for eco, label in (s.get("ecosystems") or DEFAULT_ECOS).items():
        p = os.path.join(base, eco, "EMAIL-latest.md")
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                text = f.read()
            age = (now - os.path.getmtime(p)) / 3600.0
        except OSError:
            continue
        r = parse(text)
        r.update({"eco": eco, "label": label, "path": p, "age_h": age})
        out.append(r)
    return out


def _age(r):
    h = r["age_h"]
    if h < STALE_HOURS:
        return ""
    return f" (this report is {int(h // 24)} days old)" if h >= 48 else f" (this report is {int(h)} hours old)"


def screen_text(reports):
    """What goes on screen: one block per ecosystem."""
    out = []
    for r in reports:
        head = f"{r['label'].upper()} email{_age(r)}"
        if r["skipped"]:
            out.append(f"{head}\n  Skipped: {r['skipped']}")
            continue
        lines = [f"{head}\n  {r['received'] if r['received'] is not None else '?'} received, "
                 f"{r['unread'] if r['unread'] is not None else '?'} unread, {len(r['important'])} starred or important"]
        lines += [f"  * {s}: {subj[:90]}" for s, subj in r["important"][:6]]
        if len(r["important"]) > 6:
            lines.append(f"  ...and {len(r['important']) - 6} more")
        out.append("\n".join(lines))
    return "\n\n".join(out)


def spoken(reports, max_items=3, sep=" "):
    """Short sentences to say aloud, one ecosystem per sentence group, never mixed."""
    out = []
    for r in reports:
        name = r["label"]
        if r["skipped"]:
            out.append(f"{name}: the email report was skipped this time{_age(r)}.")
            continue
        n, u = r["received"], r["unread"]
        first = f"{name}: {n if n is not None else 'some'} email{'' if n == 1 else 's'} came in, {u if u is not None else 'some'} unread"
        imp = r["important"]
        if imp:
            picks = "; ".join(f"{s}, {subj[:70]}" for s, subj in imp[:max_items])
            more = f", and {len(imp) - max_items} more" if len(imp) > max_items else ""
            out.append(f"{first}{_age(r)}. Important: {picks}{more}.")
        else:
            out.append(f"{first}{_age(r)}. Nothing marked important.")
    return sep.join(out)


MAIL_ASK = re.compile(r"\b(e-?mails?|mail|inbox(es)?)\b", re.I)
MAIL_WRITE = re.compile(r"\b(reply|respond|send|write|draft|compose|forward|delete|remove|trash|mark|answer|read the)\b", re.I)
CHECKIN = re.compile(r"^\s*(do my check-?in|check-?in|/checkin)\b", re.I)


def is_mail_check(msg):
    """'check my email' style questions (not replying, deleting or reading one message)."""
    return bool(MAIL_ASK.search(msg)) and not MAIL_WRITE.search(msg) and len(msg) < 80


def is_checkin(msg):
    return bool(CHECKIN.search(msg))
