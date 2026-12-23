"""va_skill_refresh.py - vetted, versioned refresh of the Valerie skills from the ai-skills repo.

Flow (nothing runs automatically, and no permission is widened):
  1. check:   read the valerie/ folder at one commit from GitHub, download each skill file into a
              staging folder, validate it (name, size, text only, no key-like content, frontmatter name),
              and return a summary. Nothing is installed.
  2. install: needs the owner's approval (owner_gate). The approval is bound to the exact commit and the
              sha256 of every staged file. Install re-checks those hashes before writing anything.
  3. Installed skills go to DATA_DIR/online_skills/<commit>/ with a manifest; the previous install is kept
     for rollback. Online skills never replace a built-in skill with the same name.
The model can run check and ask for install; it cannot approve it.
"""
import datetime as dt
import hashlib
import json
import os
import re
import shutil

import config as cfg_mod

OWNER, REPO, SUBDIR, REF = "HtmlGifted-cyber", "ai-skills", "valerie", "master"
API = "https://api.github.com/repos/%s/%s" % (OWNER, REPO)
ROOT = os.path.join(cfg_mod.DATA_DIR, "online_skills")
STAGING = os.path.join(ROOT, "staging")
CURRENT = os.path.join(ROOT, "current.json")
PREVIOUS = os.path.join(ROOT, "previous.json")
MAX_BYTES = 64 * 1024
MAX_FILES = 40
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
BAD = ("begin private", "begin rsa", "api_key=", "apikey=", "password=", "token=", "sk-", "ghp_")
SKIP = ("readme.md",)


class RefreshError(Exception):
    pass


def _get(url, fetch=None, timeout=20):
    if fetch:
        return fetch(url)
    import requests
    r = requests.get(url, timeout=timeout, headers={"Accept": "application/vnd.github+json"})
    if r.status_code != 200:
        raise RefreshError("GitHub answered HTTP %d" % r.status_code)
    return r.content


def validate(name, data):
    """Return (ok, reason). Text skills only; nothing is executed."""
    stem = name[:-3]
    if not NAME_RE.match(stem):
        return False, "file name is not a plain skill name"
    if len(data) > MAX_BYTES:
        return False, "file is larger than 64 KB"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return False, "not UTF-8 text"
    if "\x00" in text:
        return False, "contains binary data"
    low = text.lower()
    for b in BAD:
        if b in low:
            return False, "contains a key-like string (%s)" % b.strip()
    m = re.search(r"^name:\s*(\S+)", text, re.M)
    if m and m.group(1) != stem:
        return False, "frontmatter name does not match the file name"
    return True, ""


def check(fetch=None):
    """Stage the current valerie/ folder. Returns the staged manifest (not installed)."""
    listing = json.loads(_get("%s/contents/%s?ref=%s" % (API, SUBDIR, REF), fetch))
    commit = json.loads(_get("%s/commits/%s" % (API, REF), fetch))["sha"]
    files = [f for f in listing if f.get("type") == "file" and f["name"].endswith(".md")
             and f["name"].lower() not in SKIP]
    if len(files) > MAX_FILES:
        raise RefreshError("too many skill files (%d)" % len(files))
    stage = os.path.join(STAGING, commit[:12])
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(stage)
    accepted, rejected = [], []
    for f in sorted(files, key=lambda x: x["name"]):
        data = _get(f["download_url"], fetch)
        ok, why = validate(f["name"], data)
        if not ok:
            rejected.append({"name": f["name"], "reason": why})
            continue
        with open(os.path.join(stage, f["name"]), "wb") as out:
            out.write(data)
        accepted.append({"name": f["name"], "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)})
    manifest = {"source": "%s/%s/%s@%s" % (OWNER, REPO, SUBDIR, REF), "commit": commit,
                "staged": dt.datetime.now().isoformat(timespec="seconds"),
                "files": accepted, "rejected": rejected}
    with open(os.path.join(stage, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
    return manifest


def summary(m):
    lines = ["Skill source %s at commit %s." % (m["source"], m["commit"][:12]),
             "Ready to install: %s" % (", ".join(f["name"][:-3] for f in m["files"]) or "none")]
    for r in m["rejected"]:
        lines.append("Rejected %s: %s" % (r["name"], r["reason"]))
    return "\n".join(lines)


def payload_for(m):
    """What the owner approves: the exact commit and the hash of every file."""
    return {"commit": m["commit"], "files": sorted((f["name"], f["sha256"]) for f in m["files"])}


def install(payload):
    """Install a staged revision, only if its files match the approved hashes exactly."""
    stage = os.path.join(STAGING, payload["commit"][:12])
    try:
        with open(os.path.join(stage, "manifest.json"), encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        raise RefreshError("That staged revision is gone. Check for skills again.")
    if m["commit"] != payload["commit"] or sorted((f["name"], f["sha256"]) for f in m["files"]) != [tuple(x) for x in payload["files"]]:
        raise RefreshError("The staged files no longer match what you approved. Nothing was installed.")
    for f in m["files"]:
        with open(os.path.join(stage, f["name"]), "rb") as fh:
            data = fh.read()
        if hashlib.sha256(data).hexdigest() != f["sha256"]:
            raise RefreshError("A staged file changed after approval. Nothing was installed.")
        ok, why = validate(f["name"], data)
        if not ok:
            raise RefreshError("%s failed a safety check: %s" % (f["name"], why))
    dest = os.path.join(ROOT, payload["commit"][:12])
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    shutil.copytree(stage, dest)
    if os.path.exists(CURRENT):
        shutil.copy(CURRENT, PREVIOUS)
    with open(CURRENT, "w", encoding="utf-8") as f:
        json.dump({"commit": payload["commit"], "dir": dest, "installed": dt.datetime.now().isoformat(timespec="seconds")}, f)
    return "Installed %d Valerie skills from commit %s. Rollback: skill_refresh action rollback." % (len(m["files"]), payload["commit"][:12])


def rollback():
    if not os.path.exists(PREVIOUS):
        raise RefreshError("There is no earlier install to roll back to.")
    shutil.copy(PREVIOUS, CURRENT)
    with open(CURRENT, encoding="utf-8") as f:
        return "Rolled back to commit %s." % json.load(f)["commit"][:12]


def installed_dir():
    """Folder of the installed online skills, or None."""
    try:
        with open(CURRENT, encoding="utf-8") as f:
            d = json.load(f)["dir"]
        return d if os.path.isdir(d) else None
    except (OSError, ValueError, KeyError):
        return None


def latest_staged():
    """The most recently checked (staged) manifest, or None."""
    try:
        dirs = [os.path.join(STAGING, d) for d in os.listdir(STAGING)]
    except OSError:
        return None
    best, best_t = None, -1
    for d in dirs:
        mp = os.path.join(d, "manifest.json")
        if os.path.exists(mp) and os.path.getmtime(mp) > best_t:
            best, best_t = mp, os.path.getmtime(mp)
    if not best:
        return None
    with open(best, encoding="utf-8") as f:
        return json.load(f)
