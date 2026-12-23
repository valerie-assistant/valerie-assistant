"""Smoke tests for the desktop window and Settings (needs a display; skips without one).

- Settings round trip: opening Settings on the default config and pressing Save must store
  exactly what the pre-redesign code stored (tests/fixtures/settings_roundtrip_expected.json).
- Redesign checks: Midnight colors, the orb, no classic checkboxes/radio buttons/buttons left.

No brain, microphone or network is started; the real config file is never read or written.
"""
import copy
import json
import os
import sys
import tkinter as tk
import unittest
from unittest import mock

APP = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app"))
sys.path.insert(0, APP)
FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "settings_roundtrip_expected.json")


def _walk(w):
    yield w
    for c in w.winfo_children():
        yield from _walk(c)


class UiCase(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        self.root.withdraw()
        import config as cfg_mod
        import brain
        import listen
        import gui_bot
        self.cfg_mod = cfg_mod
        self.saved = []
        self.patches = [
            mock.patch.object(cfg_mod, "load_config", lambda: copy.deepcopy(cfg_mod.DEFAULT_CONFIG)),
            mock.patch.object(cfg_mod, "seed_user_data", lambda: None),
            mock.patch.object(cfg_mod, "save_config", lambda c: self.saved.append(copy.deepcopy(c))),
            mock.patch.object(brain, "warm_up", lambda *a, **k: None),
            mock.patch.object(listen, "preload", lambda *a, **k: None),
            mock.patch.object(listen, "available", lambda: False),
            mock.patch.object(gui_bot.ValerieAssistantGUI, "welcome_protocol", lambda self: None),
            mock.patch("tkinter.messagebox.showinfo", lambda *a, **k: None),
            mock.patch("tkinter.messagebox.showerror", lambda *a, **k: self.fail("showerror: %r" % (a,))),
        ]
        for p in self.patches:
            p.start()
        self.app = gui_bot.ValerieAssistantGUI(self.root)
        self.root.update()

    def tearDown(self):
        for p in reversed(getattr(self, "patches", [])):
            p.stop()
        if hasattr(self, "root"):
            self.root.destroy()

    def open_settings(self):
        self.app.open_settings()
        s = self.app._settings_win
        for name in s.PAGES:
            s.show(name)
            self.root.update()
        return s


class TestSettingsRoundTrip(UiCase):
    def test_save_unchanged_matches_baseline(self):
        s = self.open_settings()
        s.save()
        self.assertEqual(len(self.saved), 1)
        if os.environ.get("VALERIE_WRITE_FIXTURE"):
            os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)
            with open(FIXTURE, "w") as f:
                json.dump(self.saved[0], f, indent=1, sort_keys=True)
        with open(FIXTURE) as f:
            expected = json.load(f)
        expected = json.loads(json.dumps(expected).replace("{HOME}", os.path.expanduser("~")))
        self.assertEqual(json.loads(json.dumps(self.saved[0])), expected)


class TestMidnightLook(UiCase):
    def test_main_window(self):
        import theme
        self.assertEqual(self.root.cget("bg"), theme.BG)
        self.assertIsInstance(self.app.orb, theme.Orb)
        self.assertEqual(self.app.chat_log.cget("bg"), theme.BG)
        for w in _walk(self.root):
            self.assertNotEqual(w.winfo_class(), "Button", "classic tk.Button left: %s" % w)
        for st, want in (("Listening...", "listening"), ("Thinking...", "thinking"),
                         ("Speaking...", "speaking"), ("Paused - click Resume", "off")):
            self.app._voice_state(st)
            self.assertEqual(self.app.orb.state, want, st)
        self.app.orb.stop()

    def test_settings_window(self):
        import theme
        s = self.open_settings()
        self.assertEqual(s.win.cget("bg"), theme.BG)
        classes = {w.winfo_class() for w in _walk(s.win)}
        for bad in ("Checkbutton", "Radiobutton", "Button"):
            self.assertNotIn(bad, classes, "classic %s left in Settings" % bad)
        toggles = [w for w in _walk(s.win) if isinstance(w, theme.Toggle)]
        segs = [w for w in _walk(s.win) if isinstance(w, theme.Segmented)]
        self.assertGreaterEqual(len(toggles), 5)
        self.assertGreaterEqual(len(segs), 5)
        # search box jumps to the page that mentions the words
        s.search_var.set("microphone")
        self.root.update()
        self.assertEqual(s.current, "Voice & Mic")


if __name__ == "__main__":
    unittest.main()
