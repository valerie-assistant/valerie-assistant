"""app/theme.py - Midnight Theme module for Valerie.
Python 3.8 compatible, plain tkinter only.
"""
import tkinter as tk
import tkinter.font as tkfont

# Exact palette constants
BG = "#0d0f1a"
PANEL = "#12152a"
CARD = "#141830"
LINE = "#262b45"
TEXT = "#e7e9f5"
MUTED = "#8f95bd"
VIOLET = "#7b5cff"
BLUE = "#4f7bff"
CYAN = "#22d3ee"
DANGER = "#e5484d"
SUCCESS = "#2fbf71"
INPUT = "#161a30"
CHIP = "#1b1f38"
YOU_BUBBLE = "#5b46d6"
BOT_BUBBLE = "#181c33"

FONT = "DejaVu Sans"

def pick_font(root):
    global FONT
    try:
        families = tkfont.families(root)
        if "Inter" in families:
            FONT = "Inter"
        else:
            FONT = "DejaVu Sans"
    except Exception:
        FONT = "DejaVu Sans"
    return FONT


def apply_root_defaults(root):
    pick_font(root)
    try:
        root.configure(bg=BG)
    except Exception:
        pass

    # option_add settings
    root.option_add("*Background", BG)
    root.option_add("*Foreground", TEXT)
    root.option_add("*Entry.background", INPUT)
    root.option_add("*Entry.foreground", TEXT)
    root.option_add("*Entry.insertBackground", TEXT)
    root.option_add("*Entry.relief", "flat")
    root.option_add("*Text.background", INPUT)
    root.option_add("*Listbox.background", INPUT)
    root.option_add("*selectBackground", VIOLET)
    root.option_add("*selectForeground", "#ffffff")
    root.option_add("*Menu.background", CARD)
    root.option_add("*Menu.foreground", TEXT)
    root.option_add("*highlightColor", VIOLET)
    root.option_add("*highlightBackground", LINE)


class RoundButton(tk.Canvas):
    def __init__(self, parent, text="", command=None, kind="primary", font=None, padx=14, pady=7,
                 radius=10, width=None, **kw):
        self._text = text
        self._command = command
        self._kind = kind
        self._font = font or (FONT, 10, "bold")
        self._padx = padx
        self._pady = pady
        self._radius = radius
        self._custom_width = width
        self._state = kw.pop("state", "normal")
        self._bg = kw.pop("bg", None)
        self._fg = kw.pop("fg", None)
        self._activebackground = kw.pop("activebackground", None)
        self._activeforeground = kw.pop("activeforeground", None)
        self._cursor = kw.pop("cursor", "hand2")

        # Determine colors based on kind
        self._update_colors()

        # Compute initial size
        self._f = tkfont.Font(root=parent, name="TkDefaultFont", exists=True)
        # We can also use a custom font if specified
        if isinstance(self._font, tuple):
            family, size = self._font[0], self._font[1]
            weight = self._font[2] if len(self._font) > 2 else "normal"
            try:
                self._f = tkfont.Font(family=family, size=size, weight=weight)
            except Exception:
                pass

        text_w = self._f.measure(self._text)
        text_h = self._f.metrics("linespace")

        req_w = self._custom_width if self._custom_width is not None else text_w + 2 * padx
        req_h = text_h + 2 * pady

        kw["width"] = req_w
        kw["height"] = req_h
        kw["highlightthickness"] = kw.get("highlightthickness", 0)
        kw["bd"] = kw.get("bd", 0)

        # parent background for canvas bg
        parent_bg = parent.cget("bg") if parent.winfo_exists() else BG
        kw["bg"] = kw.get("bg", parent_bg)

        super().__init__(parent, **kw)
        if self._cursor:
            self.configure(cursor=self._cursor)

        self._hovered = False

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Configure>", self._on_configure)

        self._redraw()

    def _update_colors(self):
        if self._kind == "primary":
            self._fill = VIOLET if not self._bg else self._bg
            self._text_color = "#ffffff" if not self._fg else self._fg
            self._active_fill = "#8b6fff" if not self._activebackground else self._activebackground
        elif self._kind == "secondary" or self._kind == "chip":
            self._fill = CHIP if not self._bg else self._bg
            self._text_color = TEXT if not self._fg else self._fg
            self._active_fill = LINE if not self._activebackground else self._activebackground
            if self._kind == "chip":
                self._radius = 999
        elif self._kind == "danger":
            self._fill = DANGER if not self._bg else self._bg
            self._text_color = "#ffffff" if not self._fg else self._fg
            self._active_fill = "#ff6b70" if not self._activebackground else self._activebackground
        elif self._kind == "ghost":
            # transparent-ish against parent bg
            try:
                parent_bg = self.master.cget("bg")
            except Exception:
                parent_bg = BG
            self._fill = parent_bg if not self._bg else self._bg
            self._text_color = MUTED if not self._fg else self._fg
            self._active_fill = LINE if not self._activebackground else self._activebackground
        else:
            self._fill = VIOLET if not self._bg else self._bg
            self._text_color = "#ffffff" if not self._fg else self._fg
            self._active_fill = "#8b6fff" if not self._activebackground else self._activebackground

        if self._state == "disabled":
            self._text_color = MUTED
            # dim fill

    def _on_enter(self, event):
        if self._state == "normal":
            self._hovered = True
            self._redraw()

    def _on_leave(self, event):
        self._hovered = False
        self._redraw()

    def _on_press(self, event):
        if self._state == "normal":
            pass

    def _on_release(self, event):
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        if self._state == "normal" and self._command and inside:
            self._command()

    def _on_configure(self, event):
        self._redraw()

    def invoke(self):
        if self._state == "normal" and self._command:
            return self._command()

    def configure(self, cnf=None, **kw):
        if cnf is not None and isinstance(cnf, dict):
            kw.update(cnf)

        redraw_needed = False
        if "text" in kw:
            self._text = kw.pop("text")
            redraw_needed = True
        if "command" in kw:
            self._command = kw.pop("command")
        if "kind" in kw:
            self._kind = kw.pop("kind")
            redraw_needed = True
        if "state" in kw:
            self._state = kw.pop("state")
            self._update_colors()
            redraw_needed = True
        if "bg" in kw:
            self._bg = kw.pop("bg")
            self._update_colors()
            redraw_needed = True
        if "fg" in kw:
            self._fg = kw.pop("fg")
            self._update_colors()
            redraw_needed = True
        if "activebackground" in kw:
            self._activebackground = kw.pop("activebackground")
            self._update_colors()
            redraw_needed = True
        if "font" in kw:
            self._font = kw.pop("font")
            if isinstance(self._font, tuple):
                try:
                    self._f = tkfont.Font(family=self._font[0], size=self._font[1], weight=self._font[2] if len(self._font)>2 else "normal")
                except Exception:
                    pass
            redraw_needed = True
        if "cursor" in kw:
            super().configure(cursor=kw.pop("cursor"))

        res = super().configure(**kw)
        if redraw_needed:
            self._update_colors()
            if self._custom_width is None:   # grow/shrink with new text or font
                super().configure(width=self._f.measure(self._text) + 2 * self._padx,
                                  height=self._f.metrics("linespace") + 2 * self._pady)
            self._redraw()
        return res

    config = configure

    def cget(self, key):
        if key == "text":
            return self._text
        if key == "command":
            return self._command
        if key == "bg" or key == "background":
            return self._fill
        if key == "fg" or key == "foreground":
            return self._text_color
        if key == "state":
            return self._state
        if key == "activebackground":
            return self._activebackground
        return super().cget(key)

    def _redraw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10 or h < 10:
            w = int(super().cget("width") or 60)
            h = int(super().cget("height") or 30)

        fill_color = self._active_fill if self._hovered and self._state == "normal" else self._fill
        if self._state == "disabled":
            fill_color = LINE

        r = self._radius
        if r > h / 2:
            r = int(h / 2)

        # Draw rounded rectangle polygon / arcs
        self._create_rounded_rect(2, 2, w - 2, h - 2, r, fill=fill_color, outline="")

        # Draw text centered
        self.create_text(w / 2, h / 2, text=self._text, fill=self._text_color, font=self._font, anchor="center")

    def _create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1
        ]
        return self.create_polygon(points, smooth=True, **kwargs)


class Toggle(tk.Frame):
    def __init__(self, parent, variable, text="", note=None, bg=None, command=None, **kw):
        bg_col = bg or (parent.cget("bg") if parent.winfo_exists() else BG)
        kw["bg"] = bg_col
        super().__init__(parent, **kw)

        self.variable = variable
        self._command = command
        self._bg = bg_col

        self.canvas = tk.Canvas(self, width=38, height=22, bg=bg_col, highlightthickness=0, bd=0, cursor="hand2")
        self.canvas.pack(side="left", padx=(0, 10))

        lbl_frame = tk.Frame(self, bg=bg_col)
        lbl_frame.pack(side="left", fill="both", expand=True)

        if text:
            self.lbl_text = tk.Label(lbl_frame, text=text, bg=bg_col, fg=TEXT, font=(FONT, 10, "bold"), anchor="w")
            self.lbl_text.pack(anchor="w")
        if note:
            self.lbl_note = tk.Label(lbl_frame, text=note, bg=bg_col, fg=MUTED, font=(FONT, 9), anchor="w")
            self.lbl_note.pack(anchor="w")

        self.canvas.bind("<Button-1>", self._on_click)
        self.variable.trace_add("write", self._on_var_change)

        self._redraw()

    def _on_click(self, event):
        val = not self.variable.get()
        self.variable.set(val)
        if self._command:
            self._command()

    def _on_var_change(self, *args):
        self._redraw()

    def is_on(self):
        try:
            return bool(self.variable.get())
        except Exception:
            return False

    def invoke(self):
        val = not self.variable.get()
        self.variable.set(val)
        if self._command:
            self._command()

    def _redraw(self):
        self.canvas.delete("all")
        is_on = self.is_on()

        # Track background
        if is_on:
            track_fill = VIOLET # or gradient, but solid VIOLET or cyan is clean
            knob_x = 27
        else:
            track_fill = "#2a2f52"
            knob_x = 11

        # Draw track rounded rect (38x22)
        self._create_rounded_rect(0, 0, 38, 22, 11, fill=track_fill, outline="")
        # Draw knob circle (16x16 at knob_x, 11)
        self.canvas.create_oval(knob_x - 8, 3, knob_x + 8, 19, fill="#ffffff", outline="")

    def _create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1
        ]
        return self.canvas.create_polygon(points, smooth=True, **kwargs)


class Segmented(tk.Frame):
    def __init__(self, parent, variable, options, command=None, bg=None, per_row=None, font=None, **kw):
        bg_col = bg or (parent.cget("bg") if parent.winfo_exists() else BG)
        kw["bg"] = bg_col
        super().__init__(parent, **kw)

        self.variable = variable
        self.options = options  # list of (value, label)
        self._command = command
        self._per_row = per_row
        self._font = font or (FONT, 9)
        self._bg = bg_col

        # Pill-group background frame "#0f1226" rounded/styled container
        self.container = tk.Frame(self, bg="#0f1226", bd=0, highlightthickness=0)
        self.container.pack(anchor="w", fill="x")

        self.buttons = {}
        self._build_options()

        self.variable.trace_add("write", self._on_var_change)

    def _build_options(self):
        # Clear container
        for widget in self.container.winfo_children():
            widget.destroy()

        current_val = self.variable.get()

        # Rows / grid layout if per_row is specified
        row = 0
        col = 0
        for val, label in self.options:
            is_selected = (val == current_val)
            btn_bg = VIOLET if is_selected else "#0f1226"
            fg_col = "#ffffff" if is_selected else MUTED

            lbl = tk.Label(self.container, text=label, bg=btn_bg, fg=fg_col, font=self._font, padx=10, pady=5, cursor="hand2")
            lbl.bind("<Button-1>", lambda e, v=val: self.select(v))
            lbl.bind("<Enter>", lambda e, l=lbl, v=val: self._on_enter(l, v))
            lbl.bind("<Leave>", lambda e, l=lbl, v=val: self._on_leave(l, v))

            if self._per_row:
                lbl.grid(row=row, column=col, sticky="nsew", padx=1, pady=1)
                col += 1
                if col >= self._per_row:
                    col = 0
                    row += 1
            else:
                lbl.pack(side="left", padx=2, pady=2)

            self.buttons[val] = lbl

    def _on_enter(self, lbl, val):
        if val != self.variable.get():
            lbl.configure(fg=TEXT)

    def _on_leave(self, lbl, val):
        if val != self.variable.get():
            lbl.configure(fg=MUTED)

    def select(self, value):
        self.variable.set(value)
        self._update_selection()
        if self._command:
            self._command()

    def selected(self):
        return self.variable.get()

    def _on_var_change(self, *args):
        self._update_selection()

    def _update_selection(self):
        current_val = self.variable.get()
        for val, lbl in self.buttons.items():
            is_selected = (val == current_val)
            btn_bg = VIOLET if is_selected else "#0f1226"
            fg_col = "#ffffff" if is_selected else TEXT
            lbl.configure(bg=btn_bg, fg=fg_col)


class Orb(tk.Canvas):
    def __init__(self, parent, size=40, bg=None, **kw):
        bg_col = bg or (parent.cget("bg") if parent.winfo_exists() else BG)
        kw["width"] = size
        kw["height"] = size
        kw["bg"] = bg_col
        kw["highlightthickness"] = 0
        kw["bd"] = 0
        super().__init__(parent, **kw)

        self.size = size
        self.state = "ready"
        self._job = None
        self._anim_step = 0

        self.bind("<Destroy>", self._on_destroy)
        self.set_state("ready")

    def set_state(self, s):
        valid_states = {"ready", "listening", "thinking", "speaking", "off"}
        if s not in valid_states:
            raise ValueError(f"Invalid Orb state: {s}")
        self.state = s
        self._stop_anim()

        if s == "listening":
            self._job = self.after(50, self._animate_listening)
        elif s == "thinking":
            self._job = self.after(50, self._animate_thinking)
        elif s == "speaking":
            self._job = self.after(50, self._animate_speaking)
        else:
            self._redraw()

    def stop(self):
        self._stop_anim()
        self.state = "off"
        self._redraw()

    def _stop_anim(self):
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def _on_destroy(self, event):
        self._stop_anim()

    def _animate_listening(self):
        if self.state != "listening":
            return
        self._anim_step = (self._anim_step + 1) % 40
        self._redraw_glow(pulse=True)
        self._job = self.after(50, self._animate_listening)

    def _animate_thinking(self):
        if self.state != "thinking":
            return
        self._anim_step = (self._anim_step + 1) % 40
        self._redraw_thinking()
        self._job = self.after(50, self._animate_thinking)

    def _animate_speaking(self):
        if self.state != "speaking":
            return
        self._anim_step = (self._anim_step + 1) % 40
        self._redraw_speaking()
        self._job = self.after(50, self._animate_speaking)

    def _redraw(self):
        self.delete("all")
        sz = self.size
        cx, cy = sz / 2, sz / 2
        r = sz / 2 - 4

        if self.state == "off":
            # gray #3a3f5c
            self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#3a3f5c", outline="")
            return

        # Core gradient / concentric circles representation
        # ~6 concentric circles from CYAN(outer) to VIOLET to light violet "#b9a6ff"(center)
        colors = ["#b9a6ff", "#957bff", "#7b5cff", "#4f7bff", "#30b2d6", "#22d3ee"]
        for i, col in enumerate(colors):
            rad = r * (1.0 - i * 0.12)
            if rad > 0:
                self.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, fill=col, outline="")

    def _redraw_glow(self, pulse=True):
        self.delete("all")
        sz = self.size
        cx, cy = sz / 2, sz / 2
        r = sz / 2 - 4

        # Expanding pulse ring effect
        offset = (self._anim_step % 20) / 20.0
        pr = r + offset * 10
        alpha_col = CYAN
        self.create_oval(cx - pr, cy - pr, cx + pr, cy + pr, outline=alpha_col, width=2)

        # Base core
        colors = ["#b9a6ff", "#7b5cff", "#22d3ee"]
        for i, col in enumerate(colors):
            rad = r * (1.0 - i * 0.2)
            if rad > 0:
                self.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, fill=col, outline="")

    def _redraw_thinking(self):
        self.delete("all")
        sz = self.size
        cx, cy = sz / 2, sz / 2
        r = sz / 2 - 4

        # Base core
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=VIOLET, outline="")

        # Rotating arc / orbiting dots in CYAN
        import math
        angle = (self._anim_step / 40.0) * 2 * math.pi
        for i in range(3):
            a = angle + (i * 2 * math.pi / 3)
            ax = cx + (r - 2) * math.cos(a)
            ay = cy + (r - 2) * math.sin(a)
            self.create_oval(ax - 3, ay - 3, ax + 3, ay + 3, fill=CYAN, outline="")

    def _redraw_speaking(self):
        self.delete("all")
        sz = self.size
        cx, cy = sz / 2, sz / 2
        r = sz / 2 - 4

        # Gently grow / shrink core
        import math
        scale = 1.0 + 0.15 * math.sin((self._anim_step / 40.0) * 2 * math.pi)
        tr = r * scale

        colors = ["#b9a6ff", "#7b5cff", "#22d3ee"]
        for i, col in enumerate(colors):
            rad = tr * (1.0 - i * 0.2)
            if rad > 0:
                self.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, fill=col, outline="")


def style_dialog(toplevel):
    try:
        toplevel.configure(bg=BG)
    except Exception:
        pass
    return toplevel


def style_entry(w):
    try:
        w.configure(bg=INPUT, fg=TEXT, insertbackground=TEXT, relief="flat", highlightthickness=1, highlightbackground=LINE, highlightcolor=VIOLET)
    except Exception:
        pass
    return w


def style_text(w):
    try:
        w.configure(bg=INPUT, fg=TEXT, insertbackground=TEXT, relief="flat", highlightthickness=1, highlightbackground=LINE, highlightcolor=VIOLET)
    except Exception:
        pass
    return w


def style_listbox(w):
    try:
        w.configure(bg=INPUT, fg=TEXT, relief="flat", highlightthickness=1, highlightbackground=LINE, highlightcolor=VIOLET, selectbackground=VIOLET, selectforeground="#ffffff")
    except Exception:
        pass
    return w


def style_scrollbar(w):
    try:
        w.configure(bg=CARD, troughcolor=BG, activebackground=VIOLET, relief="flat")
    except Exception:
        pass
    return w


def style_optionmenu(w):
    try:
        w.configure(bg=CARD, fg=TEXT, relief="flat", highlightthickness=1, highlightbackground=LINE, highlightcolor=VIOLET, activebackground=VIOLET, activeforeground="#ffffff")
        menu = w["menu"]
        menu.configure(bg=CARD, fg=TEXT, activebackground=VIOLET, activeforeground="#ffffff")
    except Exception:
        pass
    return w


def style_scale(w):
    try:
        w.configure(bg=BG, fg=TEXT, troughcolor=INPUT, highlightthickness=0, activebackground=VIOLET)
    except Exception:
        pass
    return w


def section(parent, title, note=None, bg=None):
    bg_col = bg or (parent.cget("bg") if parent.winfo_exists() else BG)
    f = tk.Frame(parent, bg=bg_col)
    f.pack(anchor="w", fill="x", pady=(14, 4))

    # 3px VIOLET accent bar + title
    header_row = tk.Frame(f, bg=bg_col)
    header_row.pack(anchor="w", fill="x")

    accent = tk.Canvas(header_row, width=3, height=16, bg=VIOLET, highlightthickness=0, bd=0)
    accent.pack(side="left", padx=(0, 6))

    lbl_title = tk.Label(header_row, text=title, bg=bg_col, fg=TEXT, font=(FONT, 11, "bold"))
    lbl_title.pack(side="left")

    if note:
        lbl_note = tk.Label(f, text=note, bg=bg_col, fg=MUTED, font=(FONT, 9), wraplength=560, justify="left")
        lbl_note.pack(anchor="w", padx=(9, 0), pady=(2, 0))

    return f
