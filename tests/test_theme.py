"""Tests for app/theme.py - the Midnight look's colors and drawn widgets.

Run: venv/bin/python -m unittest tests.test_theme   (needs a display; skips without one)
"""
import os
import sys
import tkinter as tk
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app")))
import theme  # noqa: E402


def _lum(hex_color):
    h = hex_color.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class TestPalette(unittest.TestCase):
    def test_palette_values(self):
        self.assertEqual(theme.BG, "#0d0f1a")
        self.assertEqual(theme.PANEL, "#12152a")
        self.assertEqual(theme.CARD, "#141830")
        self.assertEqual(theme.VIOLET, "#7b5cff")
        self.assertEqual(theme.CYAN, "#22d3ee")
        for name in ("BG", "PANEL", "CARD", "LINE", "TEXT", "MUTED", "VIOLET", "BLUE", "CYAN",
                     "DANGER", "SUCCESS", "INPUT", "CHIP", "YOU_BUBBLE", "BOT_BUBBLE"):
            v = getattr(theme, name)
            self.assertRegex(v, r"^#[0-9a-fA-F]{6}$", name)

    def test_text_is_readable(self):
        for bg in (theme.BG, theme.PANEL, theme.CARD, theme.BOT_BUBBLE, theme.INPUT):
            self.assertGreaterEqual(contrast(theme.TEXT, bg), 7.0, bg)
            self.assertGreaterEqual(contrast(theme.MUTED, bg), 4.5, bg)
        self.assertGreaterEqual(contrast("#ffffff", theme.YOU_BUBBLE), 4.5)
        self.assertGreaterEqual(contrast("#ffffff", theme.VIOLET), 4.0)


class TkCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.root = tk.Tk()
        except tk.TclError:
            raise unittest.SkipTest("no display")
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()


class TestWidgets(TkCase):
    def test_pick_font(self):
        self.assertIn(theme.pick_font(self.root), ("Inter", "DejaVu Sans"))

    def test_apply_root_defaults(self):
        theme.apply_root_defaults(self.root)
        e = tk.Entry(self.root)
        self.assertEqual(e.cget("background"), theme.INPUT)
        e.destroy()

    def test_round_button(self):
        hits = []
        b = theme.RoundButton(self.root, text="SEND", command=lambda: hits.append(1), kind="primary")
        self.assertIsInstance(b, tk.Canvas)
        self.assertEqual(b.cget("text"), "SEND")
        b.invoke()
        self.assertEqual(hits, [1])
        b.config(text="STOP", bg=theme.DANGER, fg="white", activebackground="#ff7080")
        self.assertEqual(b.cget("text"), "STOP")
        self.assertEqual(b.cget("bg"), theme.DANGER)
        b.configure(command=lambda: hits.append(2))
        b.invoke()
        self.assertEqual(hits, [1, 2])
        b.config(state="disabled")
        b.invoke()
        self.assertEqual(hits, [1, 2])
        b.config(state="normal")
        for kind in ("secondary", "danger", "ghost", "chip"):
            theme.RoundButton(self.root, text=kind, kind=kind).destroy()
        b.destroy()

    def test_round_button_mouse_click(self):
        hits = []
        b = theme.RoundButton(self.root, text="Go", command=lambda: hits.append(1))
        b.pack()
        self.root.deiconify(); self.root.update()   # mouse events only reach a visible window
        try:
            b.event_generate("<ButtonPress-1>", x=5, y=5)
            b.event_generate("<ButtonRelease-1>", x=5, y=5)
            self.root.update()
            self.assertEqual(hits, [1])
        finally:
            self.root.withdraw()
            b.destroy()

    def test_toggle(self):
        var = tk.BooleanVar(value=False)
        t = theme.Toggle(self.root, variable=var, text="Read replies aloud")
        self.assertFalse(t.is_on())
        t.invoke()
        self.assertTrue(var.get())
        self.assertTrue(t.is_on())
        var.set(False)           # changed from outside -> redraws
        self.root.update()
        self.assertFalse(t.is_on())
        t.destroy()

    def test_segmented(self):
        var = tk.StringVar(value="ollama")
        seen = []
        s = theme.Segmented(self.root, variable=var,
                            options=[("ollama", "Local"), ("anthropic", "Claude"), ("openai", "ChatGPT")],
                            command=lambda: seen.append(var.get()))
        self.assertEqual(s.selected(), "ollama")
        s.select("anthropic")
        self.assertEqual(var.get(), "anthropic")
        self.assertEqual(seen, ["anthropic"])
        var.set("openai")
        self.root.update()
        self.assertEqual(s.selected(), "openai")
        s.destroy()

    def test_segmented_wraps(self):
        var = tk.StringVar(value="a")
        s = theme.Segmented(self.root, variable=var, options=[(c, c.upper()) for c in "abcdef"], per_row=3)
        s.select("f")
        self.assertEqual(var.get(), "f")
        s.destroy()

    def test_orb(self):
        o = theme.Orb(self.root, size=40)
        self.assertEqual(o.state, "ready")
        for st in ("listening", "thinking", "speaking", "off", "ready"):
            o.set_state(st)
            self.assertEqual(o.state, st)
        with self.assertRaises(ValueError):
            o.set_state("dancing")
        o.set_state("thinking")
        o.stop()
        self.assertIsNone(o._job)
        o.destroy()

    def test_style_helpers(self):
        top = tk.Toplevel(self.root)
        theme.style_dialog(top)
        self.assertEqual(top.cget("bg"), theme.BG)
        self.assertIs(theme.style_entry(tk.Entry(top)).__class__, tk.Entry)
        theme.style_text(tk.Text(top))
        theme.style_listbox(tk.Listbox(top))
        theme.style_scrollbar(tk.Scrollbar(top))
        v = tk.StringVar(value="x")
        theme.style_optionmenu(tk.OptionMenu(top, v, "x", "y"))
        theme.style_scale(tk.Scale(top))
        lab = theme.section(top, "AI brain", "Local is free")
        self.assertIsInstance(lab, tk.Frame)
        top.destroy()


if __name__ == "__main__":
    unittest.main()
