"""web_pin.py - the PIN that guards Valerie's web chat (phone, APK and browser on the home Wi-Fi).

Standard library only, so the first-run wizard can load it before the app's own packages exist.
The PIN is never stored: only a salted PBKDF2 hash goes in ~/.config/valerie-assistant/web_chat.json (mode 600).
"""
import hashlib
import hmac
import json
import os
import secrets

PIN_FILE = os.path.expanduser("~/.config/valerie-assistant/web_chat.json")  # own file, so the GUI never overwrites it
SESSIONS_FILE = os.path.expanduser("~/.config/valerie-assistant/web_sessions.json")  # phones that stay signed in
MIN_LENGTH = 6  # digits only; 4 digits is too easy to guess on a shared Wi-Fi


def hash_pin(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 200_000).hex()


def web_cfg():
    try:
        with open(PIN_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def write_web_cfg(w):
    os.makedirs(os.path.dirname(PIN_FILE), exist_ok=True)
    with open(PIN_FILE, "w") as f:
        json.dump(w, f)
    os.chmod(PIN_FILE, 0o600)


def has_pin():
    return bool(web_cfg().get("pin_hash"))


def check_pin(pin):
    w = web_cfg()
    if not w.get("pin_hash"):
        return False
    return hmac.compare_digest(hash_pin(str(pin), w["pin_salt"]), w["pin_hash"])


def pin_problem(pin, again):
    """Return a plain message if the PIN is not acceptable, or None if it is."""
    pin = str(pin or "")
    if not pin.isdigit():
        return "The PIN must use digits only (0 to 9)."
    if len(pin) < MIN_LENGTH:
        return "The PIN must be at least %d digits." % MIN_LENGTH
    if pin != str(again or ""):
        return "The two PINs don't match."
    return None


def sign_out_everyone():
    """Forget every signed-in phone or browser: the saved list and the copy the running server holds."""
    try:
        os.remove(SESSIONS_FILE)
    except OSError:
        pass
    try:
        import valerie_web  # only when the server runs in this process (the desktop app)
        valerie_web.sessions.clear()
    except Exception:
        pass


def save_pin(pin):
    """Save a new PIN and sign every phone out (they must sign in with the new PIN).
    Keeps the browser-extension pairing. Raises ValueError if the PIN is weak."""
    problem = pin_problem(pin, pin)
    if problem:
        raise ValueError(problem)
    salt = secrets.token_hex(16)
    w = web_cfg()
    w.update({"pin_salt": salt, "pin_hash": hash_pin(str(pin), salt)})
    write_web_cfg(w)
    sign_out_everyone()
