# Valerie "Midnight" redesign - design (2026-12-15)

## Why
Jeremy says Valerie looks like a 1990s program; Settings looks like a Windows 98 dialog.
He wants her to look like a modern, technically advanced AI assistant.
He picked look **A. Midnight** from `docs/design/redesign-options-2026-12-15.html`.

## Goals
- Main window and Settings match the Midnight mockup: very dark navy, violet-to-cyan accent,
  rounded buttons and chips, chat bubbles, Inter font.
- A live "orb" by her name: glows when ready, pulses when listening, animates when thinking.
- Settings: grouped cards, on/off switches instead of checkboxes, pill-style choice buttons
  instead of radio buttons, a highlighted sidebar, a search box that jumps to the matching page.
- Small pop-up dialogs (confirm, add skill, scheduled task) use the same dark colors.

## Non-goals
- No new features, no change to what any button or setting does, no config format change.
- Phone/browser chat page (`valerie_web.py`) and the Chrome extension are not part of this round.

## Anti-goals (would count as failure even if it "looks nice")
- Any feature stops working, or Save stores something different from before.
- Valerie gets slower to start or uses noticeably more memory (laptop has 5.7 GB).
- Text that is hard to read (low contrast) or cut off.

## Constraints
- Plain Tkinter, Python 3.8+, runs on Ubuntu 20.04+. No see-through/blur effects.
- Laptop RAM is tight: animations must be cheap (one Canvas `after()` loop, stops when idle).

## Approaches considered
1. **Restyle plain Tkinter with a new `app/theme.py` (chosen).** One file holds the colors, fonts
   and small drawn widgets (rounded button, toggle switch, choice pills, card, orb). No new
   dependency, no packaging or setup-wizard change, works on old Python.
2. CustomTkinter add-on. Ready-made rounded widgets, but a new dependency in the .deb and setup
   wizard, every widget call must be rewritten (different options), and Python 3.8 support is unclear.
3. Move the desktop window to the web chat page in a browser window. Most modern look, but a
   rewrite of the whole desktop app - far beyond "appearance only".

Claude's call: approach 1 (Jeremy gave outcomes, not the how). This replaces the CustomTkinter
idea mentioned when the mockups were shown.

## The design
- `app/theme.py`: palette (bg `#0d0f1a`, panel `#12152a`, card `#141830`, line `#262b45`,
  text `#e7e9f5`, muted `#7e84ad`, violet `#7b5cff`, blue `#4f7bff`, cyan `#22d3ee`, danger `#f05a6b`),
  font picker (Inter if installed, else DejaVu Sans), helpers:
  `RoundButton` (Canvas, primary/secondary/danger, hover), `Toggle` (bound to a BooleanVar),
  `Segmented` (bound to a StringVar), `card(parent, title)`, `Orb` (states ready/listening/thinking/speaking),
  `style_entry/style_text/style_listbox/style_scrollbar/style_optionmenu/style_scale`, `dark_dialog(toplevel)`.
- `gui_bot.py`: header = orb + name + status pill + icon buttons (voice, focus, settings);
  quick actions as chips; chat log dark with bubble tags; rounded input, round mic and send buttons;
  Talk-mode panel dark with the orb large; status bar dim text. Orb state follows the existing
  `_voice_state`/thinking/speaking code paths.
- `settings_ui.py`: sidebar with highlighted current page; each `_section` becomes a card;
  Checkbutton -> Toggle, Radiobutton groups -> Segmented (same variable, same values);
  entries/text/lists styled dark; search box filters pages by their labels and jumps to the first hit;
  footer with "Changes not saved yet" note, Cancel and Save.
- Tests: a new `tests/test_theme.py` that builds the widgets offscreen (skips if no display) and checks
  Toggle/Segmented write the same variable values as before, plus a smoke test that opens
  SettingsWindow with a fake app and checks Save produces the same config as the old one for unchanged input.

## Left to the builder
Exact spacing, icon characters, hover shades, and how the search matches (substring of labels is fine).
