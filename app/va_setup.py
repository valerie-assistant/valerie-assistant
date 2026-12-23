"""va_setup.py - first-run setup interview for new users.

Five generic questions. Answers are saved locally in setup_answers.json.
Nothing here connects an account, signs in, or stores a password or token.
"""

import json
import os

import config as cfg_mod

SETUP_TOPIC = "Valerie setup"

SETUP_QUESTIONS = [
    "What would you like Valerie to help you with most?",
    "Do you want Valerie to work offline when there is no internet? (yes, no, or not sure)",
    "Which accounts do you use for mail, calendar, files and documents?",
    "Would you like one connection hub for those accounts? (yes, no, or not sure)",
    "Is there anything else Valerie should know about you?",
]


RECOMMENDATION = (
    "Connect your accounts through Composio, then give Valerie that one connection. "
    "Valerie never sees your passwords. Composio is optional; offline skills work without it."
)

def answers_path():
    return os.path.join(cfg_mod.DATA_DIR, "setup_answers.json")


def pairs_to_answers(qa_pairs):
    """Turn [(question, answer), ...] into a dict keyed by question number. A skipped answer is saved as empty."""
    out = {}
    for idx, (q, a) in enumerate(qa_pairs, 1):
        out[str(idx)] = {"question": q, "answer": "" if a == "(Skipped)" else a}
    return out


def save_answers(qa_pairs, path=None):
    path = path or answers_path()
    data = {"questions": pairs_to_answers(qa_pairs)}
    _check_no_secrets(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def load_answers(path=None):
    path = path or answers_path()
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def clear_answers(path=None):
    path = path or answers_path()
    if os.path.isfile(path):
        os.remove(path)
        return True
    return False


def _check_no_secrets(obj):
    # Guard: refuse to save anything that looks like a credential key name.
    if isinstance(obj, dict):
        for k, v in obj.items():
            if any(bad in str(k).lower() for bad in ("password", "token", "secret")):
                raise ValueError("setup answers must not contain passwords or tokens")
            _check_no_secrets(v)
    elif isinstance(obj, list):
        for v in obj:
            _check_no_secrets(v)
