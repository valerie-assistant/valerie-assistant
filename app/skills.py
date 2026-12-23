"""
skills.py - reusable prompt "skills" for Valerie.

A skill is a Markdown file in ~/.local/share/valerie-assistant/skills/
with a two-line header and a prompt body:

    name: kdp-metadata
    description: Write KDP title, subtitle, description, keywords, categories
    ---
    Write Amazon KDP metadata for this book: {input}
    ...

Use it in chat as "/kdp-metadata A coloring book of cozy cats". The
body's {input} is replaced with whatever follows the command. Add a
new skill by dropping another .md file in the folder - no code changes.
"""

import os

import config as cfg_mod


BUILTIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "builtin_skills")
if getattr(__import__("sys"), "frozen", False):  # Windows .exe: the skills are unpacked next to the code
    BUILTIN_DIR = os.path.join(getattr(__import__("sys"), "_MEIPASS", ""), "builtin_skills")


def load_skills():
    # Built-in skills ship with the program and load first. A user file in
    # SKILLS_DIR with the same name overrides the built-in one.
    skills = {}
    _load_folder(BUILTIN_DIR, skills)
    # Vetted online skills (installed by the owner's approval) add names only; they never replace a built-in.
    try:
        import va_skill_refresh
        online = va_skill_refresh.installed_dir()
    except Exception:  # noqa: BLE001
        online = None
    if online:
        extra = {}
        _load_folder(online, extra)
        for k, v in extra.items():
            skills.setdefault(k, v)
    _load_folder(cfg_mod.SKILLS_DIR, skills)
    return skills


def _load_folder(folder, skills):
    if not os.path.isdir(folder):
        return skills
    for fname in sorted(os.listdir(folder)):
        if not fname.endswith(".md"):
            continue
        try:
            with open(os.path.join(folder, fname), encoding="utf-8") as f:
                raw = f.read()
        except OSError:
            continue
        head, sep, body = raw.partition("\n---\n")
        if not sep:
            head, body = "", raw
        meta = {}
        for line in head.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip()
        name = meta.get("name") or fname[:-3]
        skills[name] = {"name": name, "description": meta.get("description", ""), "prompt": body.strip()}
    return skills


def render(skill, user_input):
    prompt = skill["prompt"]
    if "{input}" in prompt:
        return prompt.replace("{input}", user_input.strip() or "(no details given)")
    return f"{prompt}\n\n{user_input}".strip()
