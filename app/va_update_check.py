"""va_update_check.py - tells the owner when a newer Valerie is on GitHub. Read-only.

check_for_update() downloads one small file (app/version.py) from the public repo and compares
the version in it with this build's version. It sends nothing about the owner. It never installs
anything. If the laptop is offline or GitHub can't be reached, it returns a plain message instead
of raising.
"""
import re
import urllib.error
import urllib.request

REPO = "valerie-assistant/valerie-assistant"
VERSION_URL = f"https://raw.githubusercontent.com/{REPO}/main/app/version.py"
PAGE_URL = f"https://github.com/{REPO}"
TIMEOUT = 8

_VERSION_LINE = re.compile(r'VERSION\s*=\s*["\']([^"\']+)["\']')
_NUMBERS = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def parse_version(text):
    """'3.1.4~dev1' -> (3, 1, 4). Returns None when there are no three numbers."""
    m = _NUMBERS.search(str(text or ""))
    if not m:
        return None
    return tuple(int(x) for x in m.groups())


def current_version():
    try:
        from version import VERSION
    except ImportError:
        return "0.0.0"
    return VERSION


def _fetch_remote_version(timeout=TIMEOUT):
    req = urllib.request.Request(VERSION_URL, headers={"User-Agent": "Valerie-assistant"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = r.read(20000).decode("utf-8", "replace")
    m = _VERSION_LINE.search(text)
    if not m:
        raise ValueError("version file has no VERSION line")
    return m.group(1)


def check_for_update(current=None, fetch=None):
    """Return a dict: current, latest, update_available, page, error (error is None when the check worked)."""
    current = current or current_version()
    fetch = fetch or _fetch_remote_version
    out = {"current": current, "latest": None, "update_available": False, "page": PAGE_URL, "error": None}
    try:
        latest = fetch()
    except urllib.error.HTTPError as e:
        out["error"] = "GitHub answered with an error (%s) for the version file, so the update check could not run." % e.code
        return out
    except (urllib.error.URLError, OSError, ValueError) as e:
        out["error"] = "Could not reach GitHub to check for updates (%s). Try again when the laptop is online." % (
            type(e).__name__,)
        return out
    out["latest"] = latest
    cur, new = parse_version(current), parse_version(latest)
    if cur is None or new is None:
        out["error"] = "The version numbers could not be compared (installed: %s, GitHub: %s)." % (current, latest)
        return out
    out["update_available"] = new > cur
    return out


def describe(result):
    """Plain sentence for Valerie to say to the owner."""
    if result.get("error"):
        return result["error"]
    if result["update_available"]:
        return ("A newer Valerie is on GitHub: version %s. You have %s. Get it here: %s. "
                "I have not changed anything; tell me if you want help updating."
                % (result["latest"], result["current"], result["page"]))
    return "You have the latest Valerie (%s). No update is waiting on GitHub." % result["current"]
