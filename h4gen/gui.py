"""Tkinter desktop interface for h4gen, styled after the Heroes IV editor.

All widget variables store stable internal keys; the visible text is looked up
from :mod:`h4gen.i18n` and the config label tables.  Switching language rebuilds
the widgets, so a translated label can never silently become the stored value.

Generation writes a temporary ``.h4c`` and shows it in the preview.  The player
then explicitly saves it into the game's ``maps`` folder (the default); a map
not saved goes away with the next one or with the window.
"""

from __future__ import annotations

import json
import math
import multiprocessing
import queue
import random
import shutil
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from . import h4map, preview, skills, sounds
from .pointers import Pointers, clicks
from .scenes import LAND_SCENES, SCENES, SEA_SCENES
from .arena import CLASS_PAIRS, ELEMENTALS, creature_label, creature_pool
from .config import (
    DIFFICULTY_LABELS,
    FACTION_CHOICES,
    HERO_CLASS_CHOICES,
    GROUNDS, LIQUIDS, USUAL,
    MODE_LABELS,
    MONSTER_LEVELS,
    PlayerConfig,
    SIZE_LABELS,
    SIZES,
    TEMPLATE_LABELS,
    WATER_LABELS,
    WATER_MODES,
    GenerationConfig,
    BOX_KINDS,
    FIND_KINDS,
    GATE_TASKS,
    HIRE_KINDS,
    HUT_KINDS,
    HUT_REWARDS,
    PASSAGE_KINDS,
    MAX_HERO_LEVEL,
    filename_errors,
)
from .data import CREATURE_NAMES, find_game_dir, is_game_dir, maps_dir
from .i18n import LANGUAGE_NAMES, tr
from .layout import visual_anchors
from .world import Noise
from .pictures import Pictures
from .paths import (
    app_data_dir,
    load_json,
    normalize_path,
    sanitize_filename,
    save_json,
    settings_path,
    system_language,
)
from .worker import serve

# ---------------------------------------------------------------------------
# palette / styling
# ---------------------------------------------------------------------------
BG = "#1c1712"
PANEL = "#2b231a"
PANEL_LIGHT = "#3b3124"
FIELD = "#171310"
GOLD = "#c9a14a"
GOLD_DARK = "#8a6a2b"
PARCHMENT = "#e8d9b8"
MUTED = "#a2906f"
DEFAULT_VOLUME = 25
RED = "#a33a30"
GREEN = "#5f8f4e"

LABEL_WIDTH = 27
SIGN = 26                          # side of the signs on buttons
CARD_LABEL_WIDTH = 14
# A hero of the game for every class; the ring round the face has the colour of
# the faction.
FACES = {
    "barbarian": ("might", "waerjak"), "knight": ("life", "lord_lysander"),
    "priest": ("life", "alita eventide"), "lord": ("order", "tharj"),
    "mage": ("order", "emilia_nighthaven"), "death_knight": ("death", "suraze"),
    "necromancer": ("death", "gauldoth"), "thief": ("chaos", "tawni_balfour"),
    "sorcerer": ("chaos", "cyrca"), "archer": ("nature", "gramin"), "druid": ("nature", "elwin"),
}
PENCIL = "\u270e"
CHECK = "\u2713"

TERRAIN_COLORS = {
    0: "#2a5a86",   # water
    1: "#679347",   # grass
    2: "#86744c",   # rough
    3: "#536b4b",   # swamp
    4: "#794237",   # volcanic
    5: "#c3ced4",   # snow
    6: "#c9b579",   # sand
    7: "#6d5a42",   # dirt
    8: "#454252",   # subterranean
    9: "#4a7f9e",   # river
    10: "#a2442f",  # lava
    11: "#a9c6cf",  # ice
}
# The helmets by which the game shows how hard a map is.
HELMETS = ("easy", "normal", "hard", "expert", "impossible")
PLAYER_COLORS = ("#d24b3f", "#3f76c9", "#4f9c4a", "#d08a35", "#8b5bb5", "#3fa3a3")


def _font(size: int, bold: bool = False) -> tuple:
    return ("Palatino Linotype", size, "bold" if bold else "normal")


def _symbol_font(size: int, bold: bool = False) -> tuple:
    # Palatino has no shuffle glyph, so symbolic labels need a fallback face.
    return ("Segoe UI Symbol", size, "bold" if bold else "normal")


def _label_font(text: str, size: int, bold: bool = False) -> tuple:
    if any(ord(ch) > 0x2100 for ch in text):
        return _symbol_font(size + 2, bold)
    return _font(size, bold)


def _idx(language: str) -> int:
    return 0 if language == "en" else 1


# ---------------------------------------------------------------------------
# reusable widgets
# ---------------------------------------------------------------------------
class ScrollFrame(ttk.Frame):
    """Vertically scrollable frame (mouse wheel + scrollbar)."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        self.canvas.bind("<Enter>", lambda e: self._bind_wheel())
        self.canvas.bind("<Leave>", lambda e: self._unbind_wheel())

    def _on_inner(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas(self, event):
        self.canvas.itemconfigure(self._win, width=event.width)

    def _bind_wheel(self):
        self.canvas.bind_all("<MouseWheel>", self._wheel)

    def _unbind_wheel(self):
        self.canvas.unbind_all("<MouseWheel>")

    def _wheel(self, event):
        # What fits as a whole stays where it is.
        # A window built anew leaves the wheel bound to the old one for a moment.
        if self.inner.winfo_exists() and self.inner.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")


class Speaker(tk.Canvas):
    """A loudspeaker to click on, crossed out while the sound is off."""

    def __init__(self, master, app: "App", volume: "Volume"):
        super().__init__(master, width=28, height=24, bg=PANEL_LIGHT, highlightthickness=0, bd=0,
                         cursor="hand2")
        self.app, self.volume = app, volume
        volume.speaker = self
        self.tip = Tip(self, "")
        self.bind("<Button-1>", self._toggle, add="+")
        self.refresh()

    def _toggle(self, _event):
        self.app.set_sound(not self.app.sound_on())
        self.refresh()
        self.volume.refresh()

    def refresh(self):
        on = self.app.sound_on()
        self.tip.text = tr(self.app.language, "sound_on" if on else "sound_off")
        self.delete("all")
        colour = GOLD if on else MUTED
        self.create_polygon(5, 9, 9, 9, 14, 4, 14, 20, 9, 15, 5, 15, fill=colour, outline=colour)
        if on:
            for r in (3, 7):
                self.create_arc(14 - r, 12 - r, 14 + r, 12 + r, start=-50, extent=100, style="arc",
                                outline=colour, width=2)
        else:
            self.create_line(17, 8, 24, 16, fill=colour, width=2)
            self.create_line(24, 8, 17, 16, fill=colour, width=2)


class Sign(tk.Canvas):
    """A small button drawn like the loudspeaker: a disk, a folder or an arrow back."""

    def __init__(self, master, sign: str, word: str, command, high: int = 24):
        super().__init__(master, width=round(high * 28 / 24), height=high, bg=PANEL_LIGHT,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.tip = Tip(self, word)
        getattr(self, f"_{sign}")()        # drawn 24 high
        self.scale("all", 0, 0, high / 24, high / 24)
        self.bind("<ButtonRelease-1>", lambda e: command() if (
            0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height()) else None)
        self.bind("<Enter>", lambda e: self.configure(bg=GOLD_DARK), add="+")
        self.bind("<Leave>", lambda e: self.configure(bg=PANEL_LIGHT), add="+")

    def _disk(self):
        self.create_polygon(6, 4, 19, 4, 22, 7, 22, 20, 6, 20, fill=GOLD, outline=GOLD)
        self.create_rectangle(10, 4, 17, 9, fill=PANEL, outline=PANEL)
        self.create_rectangle(14, 5, 15, 8, fill=GOLD, outline=GOLD)
        self.create_rectangle(9, 13, 19, 20, fill=PANEL, outline=PANEL)
        for y in (15, 18):
            self.create_line(11, y, 18, y, fill=GOLD)

    def _folder(self):
        self.create_polygon(4, 19, 4, 5, 11, 5, 13, 7, 21, 7, 21, 19, fill=GOLD_DARK, outline=GOLD)
        self.create_polygon(4, 19, 8, 10, 25, 10, 21, 19, fill=GOLD, outline=GOLD)

    def _back(self):
        self.create_arc(7, 5, 21, 19, start=-150, extent=270, style="arc", outline=GOLD, width=2)
        self.create_polygon(3, 12, 12, 12, 7, 19, fill=GOLD, outline=GOLD)


class Volume(tk.Canvas):
    """How loud the clicks are, in steps of five; heard once the mouse lets go."""

    LEFT, LONG = 8, 90                 # where the line begins and how long it is

    def __init__(self, master, app: "App"):
        super().__init__(master, width=self.LEFT + self.LONG + 50, height=24, bg=BG,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.app, self.speaker = app, None
        self.slides = True
        self.bind("<Button-1>", self._drag)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", lambda e: self.app.set_sound(self.app.volume() > 0))
        self.refresh()

    def _drag(self, event):
        share = (event.x - self.LEFT) / self.LONG
        self.app.settings["volume"] = max(0, min(100, round(share * 20) * 5))
        self.app.settings["sound"] = self.app.volume() > 0
        self.refresh()
        self.speaker.refresh()

    def refresh(self):
        colour, volume = GOLD if self.app.sound_on() else MUTED, self.app.volume()
        x = self.LEFT + self.LONG * volume / 100
        self.delete("all")
        self.create_line(self.LEFT, 12, self.LEFT + self.LONG, 12, fill=PANEL_LIGHT, width=4)
        self.create_line(self.LEFT, 12, x, 12, fill=colour, width=4)
        self.create_oval(x - 6, 6, x + 6, 18, fill=colour, outline=colour)
        self.create_text(self.LEFT + self.LONG + 48, 12, text=f"{volume}%", anchor="e", fill=colour,
                         font=_font(9))


class Tip:
    """A word shown while the mouse rests on a widget that has only a picture."""

    def __init__(self, widget, text: str):
        self.widget, self.text, self.window, self.job = widget, text, None, None
        widget.has_tip = True
        widget.bind("<Enter>", self._wait, add="+")
        for event in ("<Leave>", "<Button>", "<Destroy>"):
            widget.bind(event, self._hide, add="+")

    def _wait(self, _event):
        self._hide()
        self.job = self.widget.after(400, self._show)

    def _show(self):
        self.window = tk.Toplevel(self.widget)
        self.window.overrideredirect(True)
        tk.Label(self.window, text=self.text, bg=PANEL, fg=PARCHMENT, font=_font(9), padx=8, pady=3,
                 highlightthickness=1, highlightbackground=GOLD_DARK).pack()
        x, y = self.widget.winfo_rootx(), self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.window.geometry(f"+{x}+{y}")

    def _hide(self, _event=None):
        if self.job:
            self.widget.after_cancel(self.job)
            self.job = None
        if self.window:
            self.window.destroy()
            self.window = None


def dark_title(window) -> None:
    """The window's title bar in the colours of the program (Windows 10 and up)."""
    try:
        import ctypes
        window.update_idletasks()
        handle = ctypes.windll.user32.GetParent(window.winfo_id())
        dark, colour = ctypes.c_int(1), ctypes.c_int(int(BG[5:7] + BG[3:5] + BG[1:3], 16))
        for key, value in ((20, dark), (35, colour)):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, key, ctypes.byref(value), 4)
    except (ImportError, AttributeError, OSError):
        pass


class messagebox:
    """Messages that look like the rest of the program."""

    @staticmethod
    def _ask(title: str, text: str, yes: str, no: str | None = None) -> bool:
        app = tk._get_default_root()
        box = tk.Toplevel(app, bg=BG)
        box.withdraw()
        box.title(title)
        box.resizable(False, False)
        answer = []

        def close(value: bool):
            answer.append(value)
            box.destroy()
            return "break"

        ttk.Label(box, text=title, style="Heading.TLabel").pack(anchor="w", padx=20, pady=(16, 4))
        ttk.Label(box, text=text, wraplength=460, justify="left").pack(anchor="w", padx=20)
        row = ttk.Frame(box)
        row.pack(anchor="e", padx=20, pady=16)
        # The tick and the cross of the game's own messages.
        cross, tick = (option[2] for option in app._yes_no())
        frame, first = _new_button(row, yes, tick, font=_font(10), padx=16, pady=4,
                                   command=lambda: close(True))
        _paint_button(first, True)
        frame.pack(side="left")
        if no:
            frame, other = _new_button(row, no, cross, font=_font(10), padx=16, pady=4,
                                       command=lambda: close(False))
            _paint_button(other, False)
            frame.pack(side="left", padx=(8, 0))
        box.bind("<Return>", lambda e: close(True))
        box.bind("<Escape>", lambda e: close(False))
        box.protocol("WM_DELETE_WINDOW", lambda: close(False))
        box.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - box.winfo_reqwidth()) // 2
        y = app.winfo_rooty() + (app.winfo_height() - box.winfo_reqheight()) // 3
        box.geometry(f"+{max(0, x)}+{max(0, y)}")
        box.transient(app)
        box.deiconify()
        dark_title(box)
        box.grab_set()
        first.focus_set()
        app.wait_window(box)
        return bool(answer and answer[-1])

    @staticmethod
    def showinfo(title: str, text: str) -> None:
        messagebox._ask(title, text, "OK")

    showerror = showwarning = showinfo

    @staticmethod
    def askyesno(title: str, text: str) -> bool:
        language = getattr(tk._get_default_root(), "language", "pl")
        return messagebox._ask(title, text, tr(language, "yes"), tr(language, "no"))


class Section(ttk.LabelFrame):
    def __init__(self, master, text, **kwargs):
        super().__init__(master, text=text, **kwargs)
        self.configure(padding=10)


def _arrange(buttons: list, wrap: int, first_alone: bool) -> None:
    """Rows of buttons without a gap at the end of the last one.

    What does not divide evenly gets either the first button (the random
    choice) as high as all rows, or rows of nearly as many buttons, each row
    as wide as the others.
    """
    n = len(buttons)
    rows = math.ceil(n / wrap) if wrap else 1
    master = buttons[0].master
    if rows > 1 and first_alone and n % rows and (n - 1) % rows == 0:
        buttons[0].grid(row=0, column=0, rowspan=rows, sticky="nsew", padx=(0, 1))
        across = (n - 1) // rows
        for i, btn in enumerate(buttons[1:]):
            btn.grid(row=i // across, column=1 + i % across, sticky="nsew", padx=(0, 1), pady=(0, 1))
        return
    counts = [n // rows + (r < n % rows) for r in range(rows)]
    columns = math.lcm(*counts)
    if len(set(counts)) > 1:
        for c in range(columns):
            master.columnconfigure(c, weight=1, uniform="cell")
    left = iter(buttons)
    for r, count in enumerate(counts):
        span = columns // count
        for c in range(count):
            next(left).grid(row=r, column=c * span, columnspan=span, sticky="nsew",
                            padx=(0, 1), pady=(0, 1))


def _new_button(master, text: str, image=None, **options) -> tuple[tk.Frame, tk.Button]:
    """``(frame, button)``.  With a picture the word shows under the mouse."""
    frame = tk.Frame(master, bg=PANEL_LIGHT)
    btn = tk.Button(frame, text=text, bd=0, relief="flat", cursor="hand2", fg=PARCHMENT,
                    activeforeground=BG, highlightthickness=0, **options)
    btn.pictured = image is not None
    if btn.pictured:
        btn.configure(image=image, text="", padx=0, pady=0, width=image.width() + 4,
                      height=max(image.height(), SIGN))
        Tip(btn, text)
    btn.pack(fill="both", expand=True, padx=2 * btn.pictured, pady=2 * btn.pictured)
    return frame, btn


def _paint_button(btn: tk.Button, on: bool) -> None:
    """A chosen word is on gold; a chosen picture has a gold frame."""
    if btn.pictured:
        btn.configure(bg=PANEL_LIGHT, activebackground=GOLD_DARK)
        btn.master.configure(bg=GOLD if on else PANEL_LIGHT)
    else:
        btn.configure(bg=GOLD if on else PANEL_LIGHT, fg=BG if on else PARCHMENT,
                      activebackground=GOLD if on else GOLD_DARK)


class Segmented(ttk.Frame):
    """Buttons that write the key of the chosen one to ``variable``.

    An option is ``(key, word)`` or ``(key, word, picture)``; with a picture
    the word only shows under the mouse, unless ``both`` is set.
    """

    def __init__(self, master, variable, options, *, command=None,
                 small: bool = False, wrap: int = 0, both: bool = False, face: int = 0,
                 rows: bool = False):
        super().__init__(master)
        self.variable = variable
        self.command = command
        self._buttons: dict[str, tk.Button] = {}
        self._trace = variable.trace_add("write", lambda *a: self.refresh())
        self.bind("<Destroy>", self._on_destroy)
        padx = 7 if small else 10
        pady = 2 if small else 4
        cells = []
        for key, text, *picture in options:
            image = _die_image() if key in ("random", "auto") else picture[0] if picture else None
            frame, btn = _new_button(
                self, text, None if both else image, font=_label_font(text, 8 if small else 9),
                padx=padx, pady=pady, command=lambda k=key: self._select(k))
            if image is not None and both:
                btn.configure(image=image, compound="left", text=" " + text)
            elif btn.pictured and face and key not in ("random", "auto"):
                btn.configure(width=face + 4)    # as wide as the pictures of another row
            self._buttons[key] = btn
            cells.append(frame)
        if not rows and all(btn.pictured for btn in self._buttons.values()):
            wrap = 0                       # pictures are small enough for one row
        _arrange(cells, wrap, options[0][0] in ("random", "auto"))
        self.refresh()

    def _select(self, key: str):
        if self.variable.get() != key:
            self.variable.set(key)
        if self.command:
            self.command()

    def refresh(self):
        current = self.variable.get()
        for key, btn in self._buttons.items():
            _paint_button(btn, key == current)

    def _on_destroy(self, event):
        if event.widget is self:
            try:
                self.variable.trace_remove("write", self._trace)
            except Exception:
                pass


class Toggles(ttk.Frame):
    """Buttons switched on and off one by one; the last one on stays on.

    With ``die``, the word for a random choice, there is a die in front: it is
    on while nothing else is.  ``empty`` lets the last one go off too.  The one
    called ``alone`` goes off as soon as another is on, and the other way round.
    """

    def __init__(self, master, variables: dict, options, *, wrap: int, die: str = "",
                 face: int = 0, command=None, empty: bool = False, alone: str = ""):
        super().__init__(master)
        self.empty = empty
        self.alone = alone
        if alone and any(v.get() for k, v in variables.items() if k != alone):
            variables[alone].set(False)        # settings of an older version
        self.variables = variables
        self.command = command
        self._buttons: dict[str, tk.Button] = {}
        cells = []
        self.die = None
        if die:
            frame, self.die = _new_button(self, die, _die_image(), font=_font(8), padx=7, pady=2,
                                          command=self._clear)
            cells.append(frame)
        for key, text, image in options:
            frame, btn = _new_button(self, text, image, font=_label_font(text, 8), padx=7, pady=2,
                                     command=lambda k=key: self._toggle(k))
            if btn.pictured and face:
                btn.configure(width=face + 4)
            self._buttons[key] = btn
            cells.append(frame)
        _arrange(cells, wrap if die or image is None else 0, False)
        self.refresh()

    def _clear(self):
        for v in self.variables.values():
            v.set(False)
        self.refresh()
        if self.command:
            self.command()

    def _toggle(self, key: str):
        on = [k for k, v in self.variables.items() if v.get()]
        if on != [key] or self.die is not None or self.empty:
            self.variables[key].set(key not in on)
        if self.alone and key not in on:
            for k, v in self.variables.items():
                if (k == self.alone) != (key == self.alone):
                    v.set(False)
        self.refresh()
        if self.command:
            self.command()

    def refresh(self):
        for key, btn in self._buttons.items():
            _paint_button(btn, self.variables[key].get())
        if self.die is not None:
            _paint_button(self.die, not any(v.get() for v in self.variables.values()))


class NumberField(ttk.Frame):
    """A number to type, or the die next to it: an empty field is random."""

    def __init__(self, master, app: "App", variable, low: int, high: int, step: int = 1, unit: str = ""):
        super().__init__(master)
        self.variable = variable
        word = tr(app.language, "random_f")
        frame, self.die = _new_button(self, word, _die_image(), font=_font(8), padx=7, pady=2,
                                      command=lambda: variable.set(""))
        frame.pack(side="left", padx=(0, 6))
        digits = (self.register(lambda text: text == "" or (text.isdigit() and low <= int(text) <= high)), "%P")
        self.spin = ttk.Spinbox(self, from_=low, to=high, increment=step, width=6,
                                textvariable=variable, validate="key", validatecommand=digits)
        self.spin.pack(side="left")
        if unit:
            ttk.Label(self, text=unit, style="Sub.TLabel").pack(side="left", padx=(4, 0))
        self._trace = variable.trace_add("write", lambda *a: self.refresh())
        self.bind("<Destroy>", self._on_destroy)
        self.refresh()

    def refresh(self):
        _paint_button(self.die, not self.variable.get().strip())

    def enable(self, on: bool):
        for part in (self.die, self.spin):
            part.configure(state="normal" if on else "disabled")

    def _on_destroy(self, event):
        if event.widget is self:
            self.variable.trace_remove("write", self._trace)


class CreaturePicker(ttk.Frame):
    """Creatures of one level by their faces; the die leaves the choice open.

    ``picks`` is changed in place: as many entries as the army has places for
    this level, each a creature's number as text or ``"random"``.  The two
    creatures of the town stand first, under those of the other levels, and
    the four elementals make a row of their own.  Every column is as wide as
    the others, on every level.
    """

    def __init__(self, master, app: "App", pool: list[int], picks: list[str]):
        super().__init__(master)
        self.picks = picks
        self.tiles: dict[str, tuple] = {}
        die = _die_image()
        first = ["random"] + [str(k) for k in pool if k not in ELEMENTALS]
        second = [str(k) for k in pool if k in ELEMENTALS]
        place = {key: (r, r + c) for r, line in enumerate((first, second)) for c, key in enumerate(line)}
        for c in range(6):
            self.columnconfigure(c, minsize=91, uniform="tile")
        for key, (row, column) in place.items():
            name = tr(app.language, "random_f") if key == "random" else creature_label(int(key), app.language)
            image = (_dice_image() or die) if key == "random" else app.picture(
                "creature", CREATURE_NAMES[int(key)], 52)
            tile = tk.Frame(self, bg=BG, highlightthickness=2, highlightbackground=BG, cursor="hand2")
            tile.grid(row=row, column=column, padx=(0, 3), pady=(0, 3), sticky="nsew")
            parts = [tile]
            if image is not None:
                face = tk.Canvas(tile, width=84, height=60, bg=BG, highlightthickness=0, bd=0, cursor="hand2")
                face.create_image(42, 31, image=image)
                face.pack()
                parts.append(face)
            if key != "random" or image is None:
                label = tk.Label(tile, text=name, bg=BG, fg=PARCHMENT, font=_font(8), wraplength=72, anchor="n",
                                 bd=0, padx=0, cursor="hand2")
                label.pack(fill="both", expand=True, padx=2)
                parts.append(label)
            else:
                Tip(parts[-1], name)
            for part in parts:
                part.bind("<Button-1>", lambda e, k=key: self._pick(k))
            self.tiles[key] = tuple(parts)
        self.refresh()

    def _pick(self, key: str):
        picks = self.picks
        if key == "random":
            picks[:] = ["random"] * len(picks)
        elif key in picks:
            picks[picks.index(key)] = "random"
        elif "random" in picks:
            picks[picks.index("random")] = key
        else:                          # full: the one chosen first makes room
            picks[:] = picks[1:] + [key]
        self.refresh()

    def refresh(self):
        for key, parts in self.tiles.items():
            on = key in self.picks
            parts[0].configure(highlightbackground=GOLD if on else BG)
            for part in parts:
                part.configure(bg=PANEL_LIGHT if on else BG)


class SkillPicker(ttk.Frame):
    """The skills of an arena hero, a column for each primary skill with its
    three secondary ones below: might on the left, magic on the right.

    A click teaches a rank, together with what it asks for, and a right click
    takes one back.  ``ranks`` is changed in place.
    """

    ICON = 44

    def __init__(self, master, app: "App", ranks: dict[str, int], barbarian: bool = False):
        super().__init__(master)
        self.app, self.ranks, self.barbarian = app, ranks, barbarian
        head = ttk.Frame(self)
        head.pack(anchor="w", pady=(0, 3))
        frame, self.die = _new_button(head, tr(app.language, "random_f"), _die_image(), font=_font(8),
                                      padx=7, pady=2, command=self._clear)
        frame.pack(side="left", padx=(0, 8))
        self.left = ttk.Label(head, style="Sub.TLabel")
        self.left.pack(side="left")
        grid = ttk.Frame(self)
        grid.pack(anchor="w")
        self.cells: dict[str, tk.Canvas] = {}
        for column, primary in enumerate(skills.SKILLS):
            for row, skill in enumerate((primary, *skills.SECONDARY[primary])):
                cell = tk.Canvas(grid, width=self.ICON + 16, height=self.ICON + 14, bg=BG, bd=0,
                                 highlightthickness=2, highlightbackground=BG, cursor="hand2")
                cell.grid(row=row, column=column, padx=(0, 2), pady=(0, 2))
                middle = self.ICON // 2 + 10
                # The game's files call combat "toughness" and melee "combat".
                layer = {"combat": "toughness", "toughness": "combat"}.get(skill, skill)
                image = app.picture("png", f"layers.icons.skills.{primary}.52.h4d", layer, self.ICON)
                name = skills.NAMES[skill][_idx(app.language)]
                if image is not None:
                    cell.create_image(middle, self.ICON // 2 + 3, image=image)
                else:
                    cell.create_text(middle, self.ICON // 2 + 3, text=name, fill=PARCHMENT,
                                     font=_font(8), width=self.ICON + 16, justify="center")
                for n in range(skills.MAX_RANK):
                    x = middle + (n - 2) * 9
                    cell.create_oval(x - 3, self.ICON + 7, x + 3, self.ICON + 13, tags=f"rank{n}",
                                     outline=GOLD_DARK)
                cell.bind("<Button-1>", lambda e, s=skill: self._change(skills.raised(self.ranks, s)))
                cell.bind("<Button-3>", lambda e, s=skill: self._change(skills.lowered(self.ranks, s)))
                Tip(cell, name + "\n" + tr(app.language, "skills_hint"))
                self.cells[skill] = cell
        self._trace = app.hero_level.trace_add("write", lambda *a: self.refresh())
        self.bind("<Destroy>", self._on_destroy)
        self.refresh()

    def _on_destroy(self, event):
        if event.widget is self:
            self.app.hero_level.trace_remove("write", self._trace)

    def _clear(self):
        self.ranks.clear()
        self.refresh()

    def _change(self, new: dict[str, int]):
        level = self.app._arena_level() or 1
        total = sum(new.values())
        if total <= max(skills.points(level, self.barbarian), sum(self.ranks.values()) - 1):
            self.ranks.clear()
            self.ranks.update(new)
            self.refresh()
        else:
            self.bell()

    def refresh(self):
        level = self.app._arena_level()
        left = skills.points(level or 1, self.barbarian) - sum(self.ranks.values())
        words = "skills_over" if left < 0 else "skills_left" if self.ranks else "skills_all"
        self.left.configure(text=tr(self.app.language, words).format(n=abs(left)))
        _paint_button(self.die, not self.ranks)
        for skill, cell in self.cells.items():
            rank = self.ranks.get(skill, 0)
            cell.configure(bg=PANEL_LIGHT if rank else BG, highlightbackground=GOLD if rank else BG)
            for n in range(skills.MAX_RANK):
                cell.itemconfigure(f"rank{n}", fill=GOLD if n < rank else BG)


class TemplateGallery(ttk.Frame):
    """Square thumbnails for every built-in start layout."""

    def __init__(self, master, app: "App", columns: int = 5):
        super().__init__(master)
        self.app = app
        self.columns = columns
        self.tiles: dict[str, tk.Frame] = {}
        self._build()

    def _build(self):
        for child in self.winfo_children():
            child.destroy()
        self.tiles.clear()
        keys = self.app.gallery_keys()
        players, towns = self.app.gallery_counts()
        for i, key in enumerate(keys):
            row, col = divmod(i, self.columns)
            tile = tk.Frame(self, bg=BG, highlightthickness=2,
                            highlightbackground=BG, cursor="hand2")
            tile.grid(row=row, column=col, padx=4, pady=4, sticky="n")
            canvas = tk.Canvas(tile, width=88, height=88, bg=FIELD,
                               highlightthickness=0, bd=0, cursor="hand2")
            canvas.pack()
            label = tk.Label(tile, text=self.app.gallery_label(key), bg=BG,
                             fg=PARCHMENT, font=_label_font(
                                 self.app.gallery_label(key), 9),
                             wraplength=92, cursor="hand2")
            if key == "random" and _dice_image() is not None:
                Tip(canvas, self.app.gallery_label(key))
            else:
                label.pack(pady=(2, 0))
            points = self.app.gallery_points(key, players)
            _draw_thumbnail(canvas, points, dice=(key == "random"),
                            scatter=(key == "scattered"),
                            plus=(key == "__new__"), towns=towns,
                            seed=sum(ord(ch) * (n + 1) for n, ch in enumerate(key)))
            for widget in (tile, canvas, label):
                widget.bind("<Button-1>", lambda e, k=key: self.app.select_template(k))
            self.tiles[key] = tile
        self.refresh()

    def refresh(self):
        current = self.app.template.get()
        for key, tile in self.tiles.items():
            selected = key == current
            tile.configure(highlightbackground=GOLD if selected else BG,
                           bg=PANEL_LIGHT if selected else BG)


_THUMB_CACHE: dict = {}
_ASSETS = Path(__file__).resolve().parent.parent / "assets"


def _minimap_background(side: int, seed: int) -> tk.PhotoImage:
    """A small map in the style of the editor's minimap: terrain patches in
    the editor's colours, darker decorations and grey objects."""
    key = ("bg", side, seed)
    img = _THUMB_CACHE.get(key)
    if img is not None:
        return img
    rng = random.Random(seed)
    biome = Noise(rng, 22.0, 3)
    detail = Noise(rng, 4.0, 2)
    deco = Noise(rng, 2.5, 1)
    palette = [
        preview.TERRAIN_COLORS[(1, 0)], preview.TERRAIN_COLORS[(1, 1)],
        preview.TERRAIN_COLORS[(3, 0)], preview.TERRAIN_COLORS[(2, 0)],
        preview.TERRAIN_COLORS[(7, 0)],
    ]
    rows = []
    specks = set()
    for _ in range(side // 4):
        x, y = rng.randrange(side - 2), rng.randrange(side - 2)
        specks.update({(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)})
    for y in range(side):
        row = []
        for x in range(side):
            b = biome(x, y) * 0.88 + detail(x, y) * 0.12
            idx = min(len(palette) - 1, int(max(0.0, b - 0.2) / 0.6 * len(palette)))
            c = palette[idx]
            if (x, y) in specks:
                c = preview.OBJECT_COLOR
            elif deco(x, y) > 0.8:
                c = preview._shade(c, 0.72)
            row.append(c)
        rows.append("{" + " ".join(row) + "}")
    img = tk.PhotoImage(width=side, height=side)
    img.put(" ".join(rows))
    _THUMB_CACHE[key] = img
    return img


def _dice_image() -> tk.PhotoImage | None:
    img = _THUMB_CACHE.get("dice")
    if img is None:
        try:
            img = tk.PhotoImage(file=str(_ASSETS / "dice.png"))
        except tk.TclError:
            return None
        _THUMB_CACHE["dice"] = img
    return img


def _die_image() -> tk.PhotoImage | None:
    """What stands for a random choice: the game's own sign, or a small die."""
    if _THUMB_CACHE.get("sign") is not None:
        return _THUMB_CACHE["sign"]
    if "die" not in _THUMB_CACHE:
        try:
            _THUMB_CACHE["die"] = tk.PhotoImage(file=str(_ASSETS / "die.png"))
        except tk.TclError:
            return None
    return _THUMB_CACHE["die"]


def _flag(code: str) -> tk.PhotoImage | None:
    """The flag that stands for a language."""
    key = f"flag_{code}"
    if key not in _THUMB_CACHE:
        try:
            _THUMB_CACHE[key] = tk.PhotoImage(file=str(_ASSETS / f"{key}.png"))
        except tk.TclError:
            return None
    return _THUMB_CACHE[key]


def _town_marker(canvas: tk.Canvas, px: float, py: float, r: float, color: str):
    """A town as the minimap shows it: a diamond in the owner's colour."""
    canvas.create_polygon(px, py - r, px + r, py, px, py + r, px - r, py,
                          fill=color, outline=preview._shade(color, 0.55))


def _draw_thumbnail(canvas: tk.Canvas, points, *, dice=False, plus=False,
                    scatter=False, towns: tuple = (), seed: int = 1):
    canvas.delete("all")
    cx = cy = 44
    half = 33
    left, top = cx - half, cy - half
    side = 2 * half
    canvas.create_image(left, top, anchor="nw", image=_minimap_background(side, seed))
    canvas.create_rectangle(left - 1, top - 1, left + side, top + side,
                            outline=GOLD_DARK, width=2)
    if dice:
        img = _dice_image()
        if img is not None:
            canvas.create_image(cx, cy, image=img)
        return
    if scatter:
        # Towns thrown anywhere: coloured town markers, each with a question
        # mark, instead of the dice that stand for a random template.
        spots = ((0.24, 0.30), (0.70, 0.20), (0.50, 0.55), (0.20, 0.78),
                 (0.80, 0.68))
        colors = list(preview.PLAYER_COLORS.values())
        for i, (fx, fy) in enumerate(spots):
            px, py = left + fx * side, top + fy * side
            _town_marker(canvas, px, py + 4, 5, colors[i % len(colors)])
            canvas.create_oval(px - 6, py - 14, px + 6, py - 2, fill="#1a1410",
                               outline=GOLD_DARK)
            canvas.create_text(px, py - 8, text="?", fill=GOLD, font=_font(9, True))
        return
    if plus:
        canvas.create_line(cx - 12, cy, cx + 12, cy, fill=GOLD, width=2)
        canvas.create_line(cx, cy - 12, cx, cy + 12, fill=GOLD, width=2)
        return
    if not points:
        return
    colors = list(preview.PLAYER_COLORS.values())
    # Extra towns sit beside their owner's first town, so a 2-player/2-town
    # layout differs at a glance from a 4-player/1-town one.
    ring = ((11, 0), (0, -11), (-11, 0), (0, 11))
    for i, (fx, fy) in enumerate(points):
        # The whole marker stays on the map, with a little ground around it.
        px, py = left + 8 + fx * (side - 16), top + 8 + fy * (side - 16)
        color = colors[i % len(colors)]
        for k in range(1, towns[i] if i < len(towns) else 1):
            ox, oy = ring[(k - 1) % len(ring)]
            tx, ty = px + ox, py + oy
            if left + 5 <= tx <= left + side - 5 and top + 5 <= ty <= top + side - 5:
                _town_marker(canvas, tx, ty, 3, color)
        _town_marker(canvas, px, py, 5, color)


def preview_points(key: str, count: int = 4) -> list[tuple[float, float]]:
    """Representative visual (square) anchors for a built-in template."""
    if key in ("__new__", "random"):
        return []
    rng = random.Random(sum(ord(ch) for ch in key) * 7919)
    return visual_anchors(key, count, rng)


# ---------------------------------------------------------------------------
# application
# ---------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.settings = load_json(settings_path(), {})
        self.language = self.settings.get("language")
        if self.language not in LANGUAGE_NAMES:
            self.language = system_language()
        self.player_state = self._default_player_state()
        self.team_assignment: dict[int, int] = {}
        self.preview_map: tuple[str, int] | None = None     # path, levels
        self.pending_map: str | None = None
        self.last_map: str | None = None
        self.queue: queue.Queue = queue.Queue()
        self.worker = None                 # the process that makes the maps
        self.busy = 0                      # number of the map being made
        self.pointers: Pointers | None = None
        self._preview_counter = 0
        self._previews: dict[tuple, tk.PhotoImage] = {}
        self._asked = None
        self._output_checked = False
        self._gallery_signature: tuple[int, tuple] | None = None

        self._init_vars()
        self._defaults = self.options()
        self.title(tr(self.language, "app_title"))
        self.configure(bg=BG)
        self.minsize(1100, 720)
        self._set_icon()
        self._build_style()
        self._place_window()
        dark_title(self)
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<Escape>", lambda e: self.on_close())
        self.bind_all("<Button-1>", self._on_press, add="+")
        self.after(120, self._poll_queue)
        self.after(400, self._detect_game_async)
        self.after(600, self._start_worker)

    # -- state ------------------------------------------------------------
    def _default_player_state(self) -> dict[int, dict]:
        return {
            slot: {"color": "random", "human": slot == 0, "faction": "random",
                   "towns": "default", "hero_class": "random", "hero_name": ""}
            for slot in range(6)
        }

    def _init_vars(self):
        self._pictures_of, self._pictures, self._images = None, None, {}
        self.map_mode = tk.StringVar(value="classic")
        # Arena: terrain, the two free army slots and each side's army.
        self.arena_terrain = tk.StringVar(value="random")
        self.arena_scene = tk.StringVar(value="random")
        self.arena_extra = [tk.StringVar(value="random"), tk.StringVar(value="random")]
        self.arena_state = {slot: {"faction": "random", "units": {}, "hero": "random", "skills": {}}
                            for slot in (0, 1)}
        self.single_hero = tk.StringVar(value="no")
        self.biomes, self.cave_biomes = ({k: tk.BooleanVar(value=k == USUAL) for k in (USUAL, *GROUNDS, *LIQUIDS)}
                                         for _ in range(2))
        self.blacksmith = tk.StringVar(value="yes")
        self.town_bans = tk.StringVar(value="no")
        self.neutral_variety = tk.StringVar(value="yes")
        self.size = tk.StringVar(value="random")
        # Levels of the map; none chosen = left to chance.
        self.map_levels = {k: tk.BooleanVar(value=True) for k in ("surface", "underground")}
        self.water = tk.StringVar(value="random")
        self.water_percent = tk.StringVar(value="")
        self.template = tk.StringVar(value="random")
        self.difficulty = tk.StringVar(value="1")
        self.monster_strength = tk.StringVar(value="game")
        self.title_var = tk.StringVar(value="")
        self.description = tk.StringVar(value="")
        self.notes = tk.StringVar(value="")
        self.hide_preview = tk.BooleanVar(
            value=bool(self.settings.get("hide_preview", False)))
        self.player_count = tk.StringVar(value="random")
        self.faction_mode = tk.StringVar(value="random_town")
        self.human_towns = tk.StringVar(value="1")
        self.computer_towns = tk.StringVar(value="1")
        self.hero_level = tk.StringVar(value="1")
        self.team_mode = tk.StringVar(value="ffa")
        self.generator_mode = tk.StringVar(value="balanced")
        self.decoration = tk.StringVar(value="normal")
        self.quest_gates = tk.StringVar(value="yes")
        self.pandora = tk.StringVar(value="yes")
        self.mission_huts = tk.StringVar(value="yes")
        self.hire_kinds = {k: tk.BooleanVar(value=True) for k in HIRE_KINDS}
        self.passage_kinds = {k: tk.BooleanVar(value=True) for k in PASSAGE_KINDS}
        self.gate_tasks = {k: tk.BooleanVar(value=True) for k in GATE_TASKS}
        self.find_kinds = {k: tk.BooleanVar(value=True) for k in FIND_KINDS}
        self.box_kinds = {k: tk.BooleanVar(value=True) for k in BOX_KINDS}
        self.hut_kinds = {k: tk.BooleanVar(value=True) for k in HUT_KINDS}
        self.hut_rewards = {k: tk.BooleanVar(value=True) for k in HUT_REWARDS}
        self.game_dir = tk.StringVar(
            value=normalize_path(self.settings.get("game_dir", "")))
        self.output_dir = tk.StringVar(
            value=normalize_path(self.settings.get("output_dir", "")))
        self.filename = tk.StringVar(value="")
        self.preview_level_var = tk.StringVar(value="0")

    # -- all options at once ----------------------------------------------
    # The texts, the file name and the folders belong to one map or one computer.
    OPTIONS = ("map_mode", "arena_terrain", "arena_scene", "arena_extra", "single_hero", "biomes",
               "cave_biomes",
               "blacksmith", "town_bans", "neutral_variety", "size", "map_levels", "water",
               "water_percent", "template", "difficulty", "monster_strength", "player_count",
               "faction_mode", "human_towns", "computer_towns", "hero_level", "team_mode",
               "generator_mode", "decoration", "quest_gates", "pandora", "mission_huts", "hire_kinds",
               "passage_kinds", "gate_tasks", "find_kinds", "box_kinds", "hut_kinds", "hut_rewards")

    def options(self) -> dict:
        """What is chosen in the window, as it goes to a file."""
        def read(v):
            if isinstance(v, dict):
                return {k: x.get() for k, x in v.items()}
            return [x.get() for x in v] if isinstance(v, list) else v.get()

        out = {name: read(getattr(self, name)) for name in self.OPTIONS}
        out.update(players=self.player_state, arena=self.arena_state, teams=self.team_assignment)
        return json.loads(json.dumps(out))         # a copy of its own, as a file would give it back

    def _put_options(self, given: dict) -> None:
        """Choose ``given``; whatever it does not name gets the default."""
        def fit(new, old):
            """``new`` where it is of the same kind as ``old``."""
            if isinstance(old, dict) and isinstance(new, dict):
                return {k: fit(new.get(k, v), v) for k, v in old.items()}
            if isinstance(old, list):
                return new if isinstance(new, list) and len(new) == len(old) else old
            return new if type(new) is type(old) else old

        base = self._defaults
        for name in self.OPTIONS:
            here, value = getattr(self, name), fit(given.get(name), base[name])
            if isinstance(here, dict):
                if name.endswith("biomes") and any(v for k, v in value.items() if k != USUAL):
                    value[USUAL] = False           # settings from before there was such a tile
                for k, x in here.items():
                    x.set(value[k])
            elif isinstance(here, list):
                for x, v in zip(here, value):
                    x.set(str(v))
            else:
                here.set(value)

        def slots(name: str) -> dict:
            got = given.get(name)
            return {int(k): v for k, v in got.items()} if isinstance(got, dict) else {}

        players, arena = slots("players"), slots("arena")
        self.player_state = {s: {**state, **{k: v for k, v in players.get(s, {}).items() if k in state}}
                             for s, state in self._default_player_state().items()}
        self.arena_state = {int(s): {**json.loads(json.dumps(state)), **arena.get(int(s), {})}
                            for s, state in base["arena"].items()}
        self.team_assignment = {s: int(t) for s, t in slots("teams").items()}

    def _choose_options(self, given: dict) -> bool:
        """Show the window with ``given`` chosen, or as it was if that cannot be."""
        before = self.options()
        try:
            self._put_options(given)
            self._rebuild_ui()
            if self._collect_config().validate() or self.template.get() not in ("random", *TEMPLATE_LABELS):
                raise ValueError("not a valid choice")
            return True
        except Exception:
            self._put_options(before)
            self._rebuild_ui()
            return False

    def _options_dir(self) -> str:
        folder = Path(app_data_dir()) / "options"
        folder.mkdir(parents=True, exist_ok=True)
        return str(folder)

    def save_options(self):
        path = filedialog.asksaveasfilename(
            parent=self, title=tr(self.language, "options_save"), initialdir=self._options_dir(),
            initialfile=tr(self.language, "options_name"), defaultextension=".json",
            filetypes=[(tr(self.language, "options_files"), "*.json")])
        if not path:
            return
        try:
            save_json(path, {"h4gen": 1, **self.options()})
        except OSError as exc:
            messagebox.showerror(tr(self.language, "error"), str(exc))
            return
        self.say(tr(self.language, "options_saved").format(path=normalize_path(path)))

    def open_options(self):
        path = filedialog.askopenfilename(
            parent=self, title=tr(self.language, "options_open"), initialdir=self._options_dir(),
            filetypes=[(tr(self.language, "options_files"), "*.json")])
        if not path:
            return
        given = load_json(path, None)
        if isinstance(given, dict) and "h4gen" in given and self._choose_options(given):
            self.say(tr(self.language, "options_opened").format(path=normalize_path(path)))
        else:
            messagebox.showerror(tr(self.language, "error"), tr(self.language, "options_bad"))

    def reset_options(self):
        if self.options() != self._defaults:
            if not messagebox.askyesno(tr(self.language, "options_reset"),
                                       tr(self.language, "options_reset_ask")):
                return
            self._choose_options(self._defaults)
        self.say(tr(self.language, "options_default"))

    # -- chrome -----------------------------------------------------------
    def _set_icon(self):
        ico = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
        png = Path(__file__).resolve().parent.parent / "assets" / "icon.png"
        for p in (ico, png):
            try:
                if p.exists():
                    self.iconphoto(True, tk.PhotoImage(file=str(p)))
                    break
            except Exception:
                pass

    def _build_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background=BG, foreground=PARCHMENT,
                        fieldbackground=FIELD, font=_font(10))
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=PARCHMENT)
        style.configure("Heading.TLabel", background=BG, foreground=GOLD,
                        font=_font(10, True))
        style.configure("Title.TLabel", background=BG, foreground=GOLD,
                        font=_font(22, True))
        style.configure("Sub.TLabel", background=BG, foreground=MUTED, font=_font(9))
        style.configure("Status.TLabel", background=PANEL, foreground=PARCHMENT,
                        font=_font(9), padding=6)
        style.configure("TLabelframe", background=BG, bordercolor=GOLD_DARK,
                        lightcolor=BG, darkcolor=BG,
                        relief="solid", borderwidth=1)
        style.configure("TLabelframe.Label", background=BG, foreground=GOLD,
                        font=_font(11, True))
        style.configure("TButton", background=PANEL_LIGHT, foreground=PARCHMENT,
                        bordercolor=GOLD_DARK, focusthickness=0, padding=(10, 5))
        style.map("TButton",
                  background=[("active", GOLD_DARK), ("pressed", GOLD_DARK)],
                  foreground=[("active", "#fff8e6")])
        style.configure("Gold.TButton", background=GOLD_DARK, foreground="#fff3d0",
                        font=_font(11, True), padding=(16, 7))
        style.map("Gold.TButton",
                  background=[("active", GOLD), ("pressed", GOLD)],
                  foreground=[("active", "#1c1712")])
        style.configure("Main.TButton", background=GOLD_DARK, foreground="#fff3d0",
                        font=_font(14, True), padding=(48, 9))
        style.configure("Dice.TButton", font=_font(9), padding=(8, 1))
        style.map("Dice.TButton",
                  background=[("active", GOLD_DARK), ("pressed", GOLD_DARK)],
                  foreground=[("active", "#fff8e6")])
        style.configure("Symbol.TButton", font=_symbol_font(9), padding=(10, 5))
        style.configure("TCheckbutton", background=BG, foreground=PARCHMENT)
        style.map("TCheckbutton", background=[("active", BG)],
                  foreground=[("active", GOLD)])
        style.configure("TRadiobutton", background=BG, foreground=PARCHMENT)
        style.map("TRadiobutton", background=[("active", BG)],
                  foreground=[("active", GOLD)])
        style.configure("TEntry", fieldbackground=FIELD, foreground=PARCHMENT,
                        insertcolor=PARCHMENT, bordercolor=GOLD_DARK)
        style.configure("TSpinbox", fieldbackground=FIELD, foreground=PARCHMENT,
                        arrowcolor=GOLD, bordercolor=GOLD_DARK)
        style.configure("TScrollbar", background=PANEL_LIGHT, troughcolor=BG,
                        arrowcolor=GOLD, bordercolor=BG)
        style.configure("TSeparator", background=GOLD_DARK)
        # What the "clam" theme would leave light grey.
        edge = dict(lightcolor=PANEL_LIGHT, darkcolor=PANEL_LIGHT, bordercolor=GOLD_DARK)
        for name in ("TButton", "Gold.TButton", "Main.TButton", "Dice.TButton", "Symbol.TButton"):
            style.configure(name, **edge)
            style.map(name, lightcolor=[("active", GOLD_DARK)], darkcolor=[("active", GOLD_DARK)],
                      bordercolor=[("focus", GOLD)])
        style.map("TButton", background=[("disabled", PANEL), ("active", GOLD_DARK)],
                  foreground=[("disabled", MUTED), ("active", "#fff8e6")])
        for name in ("Gold.TButton", "Main.TButton"):
            style.map(name, background=[("disabled", PANEL), ("active", GOLD)],
                      foreground=[("disabled", MUTED), ("active", "#1c1712")])
        for name in ("TEntry", "TSpinbox"):
            style.configure(name, lightcolor=FIELD, darkcolor=FIELD, background=PANEL_LIGHT,
                            selectbackground=GOLD_DARK, selectforeground="#fff3d0")
            style.map(name, fieldbackground=[("disabled", PANEL)], foreground=[("disabled", MUTED)],
                      bordercolor=[("focus", GOLD)], lightcolor=[("focus", FIELD)],
                      background=[("active", GOLD_DARK)])
        style.configure("TScrollbar", lightcolor=PANEL_LIGHT, darkcolor=PANEL_LIGHT, gripcount=0)
        style.map("TScrollbar", background=[("disabled", BG), ("active", GOLD_DARK)],
                  arrowcolor=[("disabled", PANEL_LIGHT)])
        style.configure("Horizontal.TProgressbar", background=GOLD, troughcolor=FIELD,
                        bordercolor=GOLD_DARK, lightcolor=GOLD, darkcolor=GOLD_DARK)
        style.configure("TCheckbutton", indicatorbackground=FIELD, indicatorforeground=GOLD,
                        upperbordercolor=GOLD_DARK, lowerbordercolor=GOLD_DARK)
        style.map("TCheckbutton", indicatorbackground=[("selected", FIELD), ("active", PANEL_LIGHT)])

    def _place_window(self):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(1500, int(sw * 0.92))
        h = min(950, int(sh * 0.90))
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(1100, 720)
        # Start maximized (a normal, resizable window), not borderless fullscreen.
        try:
            self.state("zoomed")
        except tk.TclError:
            try:
                self.attributes("-zoomed", True)
            except tk.TclError:
                pass

    # -- layout -----------------------------------------------------------
    def _build_ui(self):
        if self.pointers is None:
            self.pointers = Pointers(self)
        self.pointers.load(self.pictures())
        _THUMB_CACHE["sign"] = self.picture("emblem", "random", SIGN)
        for child in self.winfo_children():
            child.destroy()
        self.gallery = None
        self.gallery_holder = None
        self.players_container = None
        self.water_spin = None

        root = ttk.Frame(self, padding=(16, 10))
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="h4gen", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="  Heroes of Might and Magic IV",
                  style="Sub.TLabel").pack(side="left", padx=(4, 0), pady=(8, 0))
        Segmented(
            header, self.language_var(),
            [(code, name, _flag(code)) for code, name in LANGUAGE_NAMES.items()],
            command=self._on_language, small=True,
        ).pack(side="right")
        volume = Volume(header, self)
        volume.pack(side="right", padx=(0, 16))
        self.speaker = Speaker(header, self, volume)
        self.speaker.pack(side="right", padx=(0, 6))

        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3, uniform="body")
        body.columnconfigure(1, weight=2, uniform="body")
        body.rowconfigure(0, weight=1)

        side = ttk.Frame(body)
        side.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")

        # Making a map belongs to the settings, saving it to its picture: one line.
        making = ttk.Frame(side)
        making.pack(side="bottom", fill="x", pady=(8, 0))
        making = ttk.Frame(making)
        making.pack()
        self.generate_button = ttk.Button(
            making, text=tr(self.language, "generate"), style="Main.TButton",
            command=self.start_generation)
        if self.busy:
            self.generate_button.configure(state="disabled")
        self.generate_button.pack(side="left", padx=(0, 8))
        for sign, key, command in (("disk", "options_save", self.save_options),
                                   ("folder", "options_open", self.open_options),
                                   ("back", "options_reset", self.reset_options)):
            Sign(making, sign, tr(self.language, key), command,
                 self.generate_button.winfo_reqheight()).pack(side="left", padx=(0, 4))
        left = ScrollFrame(side)
        left.pack(fill="both", expand=True)
        self._settings_scroll = left
        self._build_settings(left.inner)
        self._build_preview(right)

        bottom = ttk.Frame(root)
        self.status = ttk.Label(bottom, text=tr(self.language, "ready"),
                                style="Status.TLabel", anchor="w")
        self.status.pack(side="left", fill="x", expand=True)
        self.progress = ttk.Progressbar(bottom, mode="indeterminate", length=180)
        if self.busy:
            self._show_progress()
        # On a low screen the settings give way, not the bar below them.
        body.pack_forget()
        bottom.pack(side="bottom", fill="x", pady=(8, 0))
        body.pack(fill="both", expand=True)

    def language_var(self) -> tk.StringVar:
        if not hasattr(self, "_language_var"):
            self._language_var = tk.StringVar(value=self.language)
        else:
            self._language_var.set(self.language)
        return self._language_var

    # -- settings ---------------------------------------------------------
    def _build_settings(self, parent):
        s = ttk.Frame(parent)
        s.pack(fill="both", expand=True, padx=(0, 8))

        # ---- map mode ----------------------------------------------------
        box = Section(s, tr(self.language, "map_mode"))
        box.pack(fill="x", pady=(0, 10))
        Segmented(box, self.map_mode, [
            ("classic", tr(self.language, "mode_classic"),
             self.picture("png", "adv_object.castle.haven.castle r.h4d", None, 48)),
            ("arena", tr(self.language, "mode_arena"),
             self.picture("png", "adv_object.power ups.arena.h4d", None, 48)),
        ], command=self._on_mode_change).pack(anchor="w")

        if self.map_mode.get() == "arena":
            self._build_arena_settings(s)
        else:
            self._build_normal_settings(s)

        self._build_description(s)
        self._build_output(s)

    def _build_normal_settings(self, s):
        # ---- map ---------------------------------------------------------
        box = Section(s, tr(self.language, "map_section"))
        box.pack(fill="x", pady=(0, 10))
        sizes = [(k, self._size_label(k), self.picture("png", "layers.icons.map_size.h4d", layer, 40))
                 for k, layer in zip(SIZES, ("small", "medium", "large", "x_large"))]
        self._seg_field(box, tr(self.language, "map_size"), self.size,
                        [("random", tr(self.language, "random_m")), *sizes], wrap=5)
        _, holder = self._row(box, tr(self.language, "map_levels"))
        Toggles(holder, self.map_levels, [
            (key, tr(self.language, f"level_{key}"),
             self.picture("png", f"layers.button.{key}.h4d", "released", 36))
            for key in self.map_levels], wrap=0, die=tr(self.language, "random_m"),
            face=max(image.width() if image else 0 for *_, image in sizes),
            command=self._sync_water_state).pack(side="left", anchor="w")
        grounds = [(k, key) for k, (key, _) in GROUNDS.items()]
        plain = [g for g in grounds if not g[0].startswith("magic")]
        tiles = [*plain, *zip(LIQUIDS, ((0, 0), (0, 1), (9, 0), (10, 0), (11, 0))),
                 *(g for g in grounds if g not in plain)]
        self.biome_rows = {}
        for name, usual in (("biomes", ((1, 1), (6, 0), (5, 0), (4, 1))),
                            ("cave_biomes", ((8, 0), (7, 0), (8, 1), (4, 1)))):
            self.biome_rows[name], holder = self._row(box, tr(self.language, name))
            Toggles(holder, getattr(self, name), [
                (USUAL, tr(self.language, f"usual_{name}"), self.picture("mix", usual, 40, 22)),
                *((k, tr(self.language, f"ground_{k}"), self.picture("ground", *key, 40, 22)) for k, key in tiles)],
                wrap=10, die=tr(self.language, "random_f"), alone=USUAL).pack(side="left", anchor="w")
        self.decoration_row = self._seg_field(box, tr(self.language, "decoration"), self.decoration, [
            ("random", tr(self.language, "random_f")),
            *((k, tr(self.language, f"deco_{k}"), self.picture("view", f"trees_{k}"))
              for k in ("none", "sparse", "normal", "dense")),
        ], wrap=5)
        self.water_kind = self._seg_field(box, tr(self.language, "water"), self.water,
                        [(k, self._water_label(k), self.picture("view", f"water_{k}") if k != "random" else None)
                         for k in WATER_MODES],
                        wrap=5, command=self._sync_water_state)
        self.water_row, holder = self._row(box, tr(self.language, "water_percent"))
        self.water_spin = NumberField(holder, self, self.water_percent, 0, 100, 5, "%")
        self.water_spin.pack(side="left")
        self._sync_water_state()

        # ---- rules --------------------------------------------------------
        self._build_rules(s)

        # ---- template gallery -------------------------------------------
        box = Section(s, tr(self.language, "template"))
        box.pack(fill="x", pady=(0, 10))
        self.gallery_holder = ttk.Frame(box)
        self.gallery_holder.pack(anchor="w")
        keys = self.gallery_keys()
        columns = max(1, (len(keys) + 1) // 2)
        self.gallery = TemplateGallery(self.gallery_holder, self, columns=columns)
        self.gallery.pack(anchor="w")
        self._gallery_signature = self.gallery_counts()

        # ---- players -----------------------------------------------------
        box = Section(s, tr(self.language, "players_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "player_count"), self.player_count, [
            ("random", tr(self.language, "random_f"))] + [self._number(n) for n in range(2, 7)],
            wrap=7, command=self._on_player_change)
        for key, variable in (("human_towns", self.human_towns), ("computer_towns", self.computer_towns)):
            self._seg_field(
                box, tr(self.language, key), variable,
                [("random", tr(self.language, "random_f"))] + [self._number(n) for n in range(1, 5)],
                wrap=5, command=self._sync_gallery)
        _, holder = self._row(box, tr(self.language, "hero_level"))
        NumberField(holder, self, self.hero_level, 1, MAX_HERO_LEVEL).pack(side="left")
        # The game asks for the factions left to chance, or the map has them.
        no, yes = self._yes_no()
        row = self._seg_field(box, tr(self.language, "faction_mode"), self.faction_mode, [
            ("random", tr(self.language, "random_adv")),
            ("concrete", *no[1:]), ("random_town", *yes[1:])])
        Tip(row.winfo_children()[0], tr(self.language, "faction_mode_hint"))
        self.players_container = ttk.Frame(box)
        self.players_container.pack(fill="x", pady=(6, 0))
        self.team_box = ttk.Frame(self.players_container)
        self.team_box.pack(fill="x")
        self.cards_box = ttk.Frame(self.players_container)
        self.cards_box.pack(fill="x")
        self.player_cards = {}
        self.color_rows = {}
        self._refresh_players()
        self._build_missions(s)

    def _build_arena_settings(self, s):
        self._build_arena_armies(s)

    def _faction_options(self):
        """Factions by the signs the game shows them with."""
        return [("random", tr(self.language, "random_f"))] + [
            (f, h4map.FACTION_SHORT[f][_idx(self.language)], self.picture("emblem", f, SIGN))
            for f in FACTION_CHOICES if f != "random"]

    # -- arena armies -----------------------------------------------------
    def _extra_options(self):
        lang = self.language
        return [("random", tr(lang, "random_n")), ("hero", tr(lang, "arena_hero"), self._button_picture("find_hero"))] + [
            self._number(n, tr(lang, "arena_level").format(level=n)) for n in range(1, 5)]

    def _build_arena_armies(self, s):
        box = Section(s, tr(self.language, "rules_section"))
        box.pack(fill="x", pady=(0, 10))
        self._difficulty_field(box)
        terrain = self._seg_field(box, tr(self.language, "arena_terrain"), self.arena_terrain, [
            ("random", tr(self.language, "random_f")),
            ("land", tr(self.language, "arena_land"),
             self.picture("png", "layers.cursor.move.h4d", "1", 34)),
            ("water", tr(self.language, "arena_water"),
             self.picture("png", "layers.cursor.boat_move.h4d", "1", 34)),
        ], wrap=3, command=self._on_arena_terrain)
        _, self.arena_scenes = self._row(box, tr(self.language, "arena_scene"))
        self._scenes_pack = dict(fill="x", pady=3, after=terrain)
        self._show_scenes()
        _, holder = self._row(box, tr(self.language, "hero_level"))
        NumberField(holder, self, self.hero_level, 1, MAX_HERO_LEVEL).pack(side="left")

        box = Section(s, tr(self.language, "arena_section"))
        box.pack(fill="x", pady=(0, 10))
        for n in (0, 1):
            self._seg_field(box, tr(self.language, "arena_extra").format(n=n + 1),
                            self.arena_extra[n], self._extra_options(), wrap=6,
                            command=lambda n=n: self._on_arena_extra(n))
        self.arena_players = ttk.Frame(box)
        self.arena_players.pack(fill="x", pady=(8, 0))
        self.arena_cards = {}
        self._refresh_arena_players()

    def _on_arena_terrain(self):
        self._show_scenes()
        self._refresh_arena_players()

    def _show_scenes(self):
        """The landscapes of the chosen kind of arena; none while it is random."""
        for old in self.arena_scenes.winfo_children():
            old.destroy()
        keys = {"land": LAND_SCENES, "water": SEA_SCENES}.get(self.arena_terrain.get(), ())
        if self.arena_scene.get() not in keys:
            self.arena_scene.set("random")
        if not keys:
            self.arena_scenes.master.pack_forget()
            return
        self.arena_scenes.master.pack(**self._scenes_pack)
        Segmented(self.arena_scenes, self.arena_scene, [("random", tr(self.language, "random_m"))] + [
            (key, tr(self.language, f"scene_{key}"),
             self.picture("png", f"adv_object.{SCENES[key].icon}.h4d", None, 40))
            for key in keys], wrap=10, small=True, face=40, rows=True).pack(side="left", anchor="w")

    def _on_arena_extra(self, n: int):
        # The two extras differ, so no option is taken three times.
        other = self.arena_extra[1 - n]
        if self.arena_extra[n].get() != "random" and other.get() == self.arena_extra[n].get():
            other.set("random")
        self._refresh_arena_players()

    def _refresh_arena_players(self):
        frame = getattr(self, "arena_players", None)
        if frame is None or not frame.winfo_exists():
            return
        for slot in (0, 1):
            if slot not in self.arena_cards:
                card = Section(frame, tr(self.language, "arena_player").format(n=slot + 1))
                card.pack(fill="x", pady=(0, 6))
                self.arena_cards[slot] = card
            self._fill_arena_card(slot)

    def _arena_level(self) -> int | None:
        text = self.hero_level.get().strip()
        return max(1, int(text)) if text else None

    def _fill_arena_card(self, slot: int):
        """The army of one side; the other side is not touched."""
        card = self.arena_cards[slot]
        for child in card.winfo_children():
            child.destroy()
        lang = self.language
        water = self.arena_terrain.get() == "water"
        extras = [v.get() for v in self.arena_extra]
        state = self.arena_state[slot]

        def field(label: str) -> ttk.Frame:
            row = ttk.Frame(card)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=label, width=CARD_LABEL_WIDTH).pack(side="left", anchor="n", pady=(3, 0))
            return row

        fvar = tk.StringVar(value=state["faction"])

        def set_faction():
            state.update(faction=fvar.get(), units={}, skills={})
            self._fill_arena_card(slot)

        Segmented(field(tr(lang, "faction")), fvar, self._faction_options(), small=True, wrap=4,
                  command=set_faction).pack(side="left")
        faction = state["faction"]

        # One hero of might or of magic, or one of each.  All of them may learn
        # the same skills, so these can be chosen whoever it turns out to be.
        both = "hero" in extras
        pair = CLASS_PAIRS.get(faction)
        kinds = ("might", "magic") if both else ("one",)
        if not both and faction != "might":
            hvar = tk.StringVar(value=state["hero"])

            def set_hero():
                state["hero"] = hvar.get()
                self._fill_arena_card(slot)

            Segmented(field(tr(lang, "arena_hero")), hvar, [("random", tr(lang, "random_m"))] + [
                self._class_option(pair[n], kind) if pair else (kind, tr(lang, f"arena_{kind}"), self.picture(
                    "png", "layers.icons.stats.44.h4d", ("melee_attack", "spell_points")[n], SIGN))
                for n, kind in enumerate(("might", "magic"))], small=True, wrap=3,
                command=set_hero).pack(side="left")
        state["kinds"] = kinds             # those with skills to choose
        for kind in kinds:
            ranks = state["skills"].setdefault(kind, {})
            label = tr(lang, "skills") if not both else tr(lang, f"arena_{kind}") if not pair else (
                h4map.HERO_CLASS_NAMES[pair[kind == "magic"]][_idx(lang)])
            SkillPicker(field(label), self, ranks, faction == "might").pack(side="left", anchor="w")
        if faction == "random":
            return

        for level in (1, 2, 3, 4):
            stacks = 1 + extras.count(str(level))
            pool = creature_pool(faction, level)
            lrow = ttk.Frame(card)
            lrow.pack(fill="x", pady=2)
            head = ttk.Frame(lrow)
            head.pack(side="left", anchor="n", pady=(4, 0))
            ttk.Label(head, text=tr(lang, "arena_level").format(level=level),
                      width=CARD_LABEL_WIDTH).pack(anchor="w")
            if stacks > 1:
                ttk.Label(head, text=tr(lang, "arena_two"), style="Sub.TLabel").pack(anchor="w")
            picks = state["units"].setdefault(str(level), [])
            # Only what this kind of arena offers can stay chosen.
            picks[:] = [k for k in picks if k == "random" or int(k) in pool]
            picks.sort(key=lambda k: k == "random")
            picks[:] = (picks + ["random"] * stacks)[:stacks]
            CreaturePicker(lrow, self, pool, picks).pack(side="left", anchor="w")

    def _difficulty_field(self, box):
        self._seg_field(box, tr(self.language, "difficulty"), self.difficulty, [
            ("random", tr(self.language, "random_m"))] + [
            (str(k), self._difficulty_label(k),
             self.picture("png", "layers.icons.difficulty_60.h4d", HELMETS[k], SIGN))
            for k in sorted(DIFFICULTY_LABELS)], wrap=6)

    def _build_description(self, s):
        box = Section(s, tr(self.language, "description_section"))
        box.pack(fill="x", pady=(0, 10))
        self._entry_field(box, tr(self.language, "description"), self.description)
        self._entry_field(box, tr(self.language, "notes"), self.notes)

    def _build_rules(self, s):
        box = Section(s, tr(self.language, "rules_section"))
        box.pack(fill="x", pady=(0, 10))
        switch = [("random", tr(self.language, "random_adv")), *self._yes_no()]
        self._difficulty_field(box)
        self._seg_field(box, tr(self.language, "monster_strength"), self.monster_strength, [
            ("random", tr(self.language, "random_f"))] + [
            (str(k), f"{names[_idx(self.language)]} ×{k:g}".replace(
                ".", "," if self.language == "pl" else "."), self.picture("png", "layers.icons.difficulty_60.h4d", helmet, SIGN))
            for (k, names), helmet in zip(MONSTER_LEVELS.items(), HELMETS)] + [
            ("game", tr(self.language, "strength_game"),
             self.picture("png", "layers.dialog.new_game.h4d", "allies_released", SIGN))], wrap=7)
        self._seg_field(box, tr(self.language, "generator_mode"),
                        self.generator_mode, [
                            (k, MODE_LABELS[k][_idx(self.language)],
                             self.picture("png", f"adv_object.resources.{loot}.h4d", None, 34) if loot else None)
                            for k, loot in (("random", ""), ("balanced", "gold"),
                                            ("fun", "treasure chest"))], wrap=3)
        # No tavern: everybody has one hero, and losing them loses the game.
        no, yes = self._yes_no()
        row = self._seg_field(box, tr(self.language, "tavern"), self.single_hero, [
            switch[0], ("yes", *no[1:]), ("no", *yes[1:])])
        Tip(row.winfo_children()[0], tr(self.language, "tavern_hint"))
        self._seg_field(box, tr(self.language, "blacksmith"), self.blacksmith, switch)
        for key, var in (("neutral_variety", self.neutral_variety), ("town_bans", self.town_bans)):
            row = self._seg_field(box, tr(self.language, key), var, switch)
            Tip(row.winfo_children()[0], tr(self.language, key + "_hint"))

    def _build_missions(self, s):
        switch = [("random", tr(self.language, "random_adv")), *self._yes_no()]

        # Everything with a task for a hero is in one place.
        from .guide import BOX_SIGNS, GATE_SIGNS, SIGNS
        self.follow_rows = []              # (switch, row): shown unless it is off
        box = Section(s, tr(self.language, "missions_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "quest_gates"), self.quest_gates, switch,
                        command=self._sync_missions, guide="gates")
        self._toggle_row(box, "passage_kinds", "passage", self.passage_kinds,
                         {k: SIGNS[f"passage_{k}"] for k in PASSAGE_KINDS}, self.quest_gates)
        self._toggle_row(box, "gate_tasks", "task", self.gate_tasks,
                         {k: SIGNS[s] for k, s in GATE_SIGNS.items()}, self.quest_gates)
        self._seg_field(box, tr(self.language, "pandora"), self.pandora, switch,
                        command=self._sync_missions, guide="finds")
        self._toggle_row(box, "find_kinds", "finds", self.find_kinds,
                         {k: SIGNS[f"finds_{k}"] for k in FIND_KINDS}, self.pandora)
        self._toggle_row(box, "box_kinds", "box", self.box_kinds,
                         {k: SIGNS[s] for k, s in BOX_SIGNS.items()}, self.pandora)
        self._seg_field(box, tr(self.language, "mission_huts"), self.mission_huts, switch,
                        command=self._sync_missions, guide="huts")
        for key, prefix, chosen in (("hut_kinds", "hut", self.hut_kinds),
                                    ("hut_rewards", "reward", self.hut_rewards)):
            self._toggle_row(box, key, prefix, chosen,
                             {k: SIGNS[f"{prefix}_{k}"] for k in chosen}, self.mission_huts)
        self._toggle_row(box, "hire_kinds", "hire", self.hire_kinds,
                         {k: SIGNS[f"hire_{k}"] for k in HIRE_KINDS}, self.mission_huts, empty=True)
        self._sync_missions()

    def _toggle_row(self, box, key: str, prefix: str, chosen: dict, signs: dict, switch,
                    empty: bool = False):
        """Buttons for what may come, one picture each, under their switch."""
        # An empty holder keeps the place while the row is hidden.
        place = ttk.Frame(box)
        place.pack(fill="x")
        ttk.Frame(place, height=1).pack()
        row, holder = self._row(place, tr(self.language, key))
        Toggles(holder, chosen, [(k, tr(self.language, f"{prefix}_{k}"), self.picture("png", *signs[k], 34))
                                 for k in chosen], wrap=4, empty=empty).pack(side="left", anchor="w")
        self.follow_rows.append((switch, row))

    def _open_guide(self, kind: str = "huts"):
        from .guide import HutGuide, TaskGuide
        old = getattr(self, "_guide", None)
        if old is not None and old.winfo_exists():
            old.destroy()
        self._guide = TaskGuide(self, kind) if kind != "huts" else HutGuide(
            self, {"game": None, **{str(k): k for k in MONSTER_LEVELS}}.get(self.monster_strength.get(), 1.0))

    # -- pictures of the game ----------------------------------------------
    def pictures(self) -> Pictures | None:
        game = self.game_dir.get().strip()
        if game != self._pictures_of:
            self._pictures_of, self._images = game, {}
            self._pictures = Pictures(game) if game and is_game_dir(game) else None
        return self._pictures

    def picture(self, kind: str, *args) -> tk.PhotoImage | None:
        """A picture of the installed game, kept for as long as the program runs."""
        source = self.pictures()
        if source is None:
            return None
        if (kind, args) not in self._images:
            data = getattr(source, kind)(*args)
            self._images[kind, args] = tk.PhotoImage(data=data, format="png") if data else None
        return self._images[kind, args]

    def _button_picture(self, name: str) -> tk.PhotoImage | None:
        """The picture of one of the game's own buttons."""
        return self.picture("png", f"layers.button.{name}.h4d", "released", 36)

    def _class_option(self, cls: str, key: str = "") -> tuple:
        """A button for a class of heroes: a face, its name under the mouse."""
        faction, hero = FACES[cls]
        return (key or cls, h4map.HERO_CLASS_NAMES[cls][_idx(self.language)],
                self.picture("png", f"layers.icons.hero.{faction}.52.h4d", hero, 36))

    def _number(self, n: int, word: str = "") -> tuple:
        """A button for a number: the numeral of the game's team flags."""
        return str(n), word or str(n), self.picture("emblem", f"team_{n}", SIGN)

    def _swatch(self, colour: str, width: int) -> tk.PhotoImage:
        """A plain field of a player's colour."""
        key = ("swatch", (colour, width))
        if key not in self._images:
            image = tk.PhotoImage(width=width, height=SIGN)
            image.put(colour, to=(0, 0, width, SIGN))
            self._images[key] = image
        return self._images[key]

    def _sync_missions(self):
        """What gates, boxes and huts hold is only asked about when there may be any."""
        for switch, row in self.follow_rows:
            if switch.get() == "no":
                row.pack_forget()
            else:
                row.pack(fill="x", pady=3)

    def _build_output(self, s):
        box = Section(s, tr(self.language, "output_section"))
        box.pack(fill="x", pady=(0, 10))
        self._path_field(box, tr(self.language, "game_dir"), self.game_dir,
                         self._browse_game)
        self._path_field(box, tr(self.language, "output_dir"), self.output_dir,
                         self._browse_output)

    def _yes_no(self) -> list[tuple]:
        """No and yes with the cross and the tick of the game's own buttons."""
        return [(key, tr(self.language, key), self.picture("png", f"layers.button.{name}.h4d", "released", 48))
                for key, name in (("no", "cancel"), ("yes", "ok"))]

    # -- small field helpers ---------------------------------------------
    def _row(self, parent, label: str = ""):
        """One form row: a fixed-width label column and a holder for the input."""
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=label, width=LABEL_WIDTH).pack(side="left", anchor="n",
                                                           pady=(3, 0))
        holder = ttk.Frame(row)
        holder.pack(side="left", fill="x", expand=True, anchor="w")
        return row, holder

    def _seg_field(self, parent, label, variable, options, *, wrap=0, command=None, face=0, guide=""):
        row, holder = self._row(parent, label)
        Segmented(holder, variable, options, wrap=wrap, command=command, face=face,
                  small=True).pack(side="left", anchor="w")
        if guide:                          # a scroll that tells what to expect
            from .guide import RULES
            frame, btn = _new_button(
                holder, tr(self.language, f"guide_{guide}"), self.picture("png", RULES, None, SIGN),
                font=_font(8), padx=7, pady=2, command=lambda: self._open_guide(guide))
            _paint_button(btn, False)
            frame.pack(side="left", padx=(8, 0))
        return row

    def _entry_field(self, parent, label, variable, width=34):
        row, holder = self._row(parent, label)
        ttk.Entry(holder, textvariable=variable, width=width).pack(
            side="left", fill="x", expand=True)

    def _path_field(self, parent, label, variable, command):
        row, holder = self._row(parent, label)
        ttk.Entry(holder, textvariable=variable).pack(side="left", fill="x", expand=True)
        frame, btn = _new_button(holder, tr(self.language, "browse"), self._button_picture("find_army"),
                                 font=_font(9), padx=10, pady=4, command=command)
        _paint_button(btn, False)
        frame.pack(side="left", padx=(6, 0))

    # -- dynamic player area ---------------------------------------------
    def _active_slots(self) -> list[int]:
        value = self.player_count.get()
        if value.isdigit():
            return list(range(int(value)))
        return []

    def _slot_color(self, slot: int) -> int | None:
        raw = str(self.player_state.get(slot, {}).get("color", "random"))
        if raw.isdigit() and 0 <= int(raw) < len(PLAYER_COLORS):
            return int(raw)
        return None

    def _refresh_players(self):
        """Teams for the chosen number of players; cards that stay are left alone."""
        if not getattr(self, "players_container", None):
            return
        box = self.team_box
        for child in box.winfo_children():
            child.destroy()
        self.team_swatches = {}
        slots = self._active_slots()
        # A player who comes back may find the old colour taken.
        seen = set()
        for slot in slots:
            colour = self._slot_color(slot)
            if colour is not None and colour in seen:
                self.player_state[slot]["color"] = "random"
            seen.add(colour)
        # Two players cannot have an ally, so there is nothing to choose.
        if len(slots) >= 3:
            row = self._seg_field(box, tr(self.language, "team_mode"),
                            self.team_mode, [
                                ("random", tr(self.language, "random_adv")),
                                ("ffa", tr(self.language, "ffa"),
                                 self.picture("png", "layers.icons.skills.combat.52.h4d", "combat", 36)),
                                ("teams", tr(self.language, "teams_mode"),
                                 self.picture("png", "layers.icons.skills.nobility.52.h4d", "diplomacy", 36)),
                            ], wrap=3, command=self._refresh_players)
            Tip(row.winfo_children()[0], tr(self.language, "team_mode_hint"))
        else:
            self.team_mode.set("ffa")
            box.configure(height=1)        # an empty frame would keep its height
        if self.team_mode.get() == "teams":
            self._build_team_table(box, slots)
        for slot in [s for s in self.player_cards if s not in slots]:
            self.player_cards.pop(slot).destroy()
        if not slots:
            self.cards_box.configure(height=1)
        for slot in slots:
            if slot not in self.player_cards:
                self.player_cards[slot] = self._build_player_card(self.cards_box, slot)
        self._sync_colors()

    def _build_player_card(self, parent, slot: int):
        state = self.player_state.setdefault(
            slot, {"color": "random", "human": slot == 0, "faction": "random",
                   "towns": "default", "hero_class": "random", "hero_name": ""})
        card = Section(parent, f"{tr(self.language, 'player_color')} {slot + 1}")
        card.pack(fill="x", pady=(6, 0))

        top = ttk.Frame(card)
        top.pack(fill="x", pady=(0, 2))
        ttk.Label(top, text=tr(self.language, "controller"), width=CARD_LABEL_WIDTH).pack(side="left")
        human = tk.StringVar(value={True: "yes", False: "no"}.get(state.get("human"), "random"))
        Segmented(top, human, [("random", tr(self.language, "random_adv")),
                               ("yes", tr(self.language, "human"), self._button_picture("combat.retreat")),
                               ("no", tr(self.language, "computer"),
                                self._button_picture("combat.options"))], small=True,
                  command=lambda s=slot, v=human: self._set_player(
                      s, "human", {"yes": True, "no": False}.get(v.get(), "random"))
                  ).pack(side="left")
        towns_row = ttk.Frame(card)
        towns_row.pack(fill="x", pady=2)
        ttk.Label(towns_row, text=tr(self.language, "towns"),
                  width=CARD_LABEL_WIDTH).pack(side="left")
        towns_var = tk.StringVar(value=str(state.get("towns", "default")))
        Segmented(towns_row, towns_var, [("random", tr(self.language, "random_f"))] +
                  [self._number(n) for n in range(1, 5)] +
                  [("default", tr(self.language, "as_above"),
                    self.picture("png", "layers.button.spellbook.last_hero.h4d", "released", SIGN))],
                  small=True,
                  command=lambda s=slot, v=towns_var: self._set_player(s, "towns", v.get())
                  ).pack(side="left")

        color_row = ttk.Frame(card)
        color_row.pack(fill="x", pady=2)
        ttk.Label(color_row, text=tr(self.language, "color"),
                  width=CARD_LABEL_WIDTH).pack(side="left")
        color_var = tk.StringVar(value=str(state.get("color", "random")))

        def set_color():
            self._set_player(slot, "color", color_var.get())
            self._update_team_swatch(slot)
            self._sync_colors()

        # As wide as the signs of the factions below, so the two rows end together.
        signs = [option[2] for option in self._faction_options()[1:]]
        self.color_rows[slot] = Segmented(color_row, color_var, [("random", tr(self.language, "random_m"))] + [
            (str(c), self._color_label(c),
             self._swatch(PLAYER_COLORS[c], signs[c].width() if signs[c] else SIGN))
            for c in range(6)], small=True, command=set_color)
        self.color_rows[slot].pack(side="left")

        faction_row = ttk.Frame(card)
        faction_row.pack(fill="x", pady=2)
        ttk.Label(faction_row, text=tr(self.language, "faction"),
                  width=CARD_LABEL_WIDTH).pack(side="left", anchor="n")
        faction_var = tk.StringVar(value=state.get("faction", "random"))
        Segmented(faction_row, faction_var, self._faction_options(), small=True, wrap=4,
            command=lambda s=slot, v=faction_var: self._set_player(s, "faction", v.get())
        ).pack(side="left")

        class_row = ttk.Frame(card)
        class_row.pack(fill="x", pady=2)
        ttk.Label(class_row, text=tr(self.language, "hero_class"),
                  width=CARD_LABEL_WIDTH).pack(side="left", anchor="n")
        class_var = tk.StringVar(value=state.get("hero_class", "random"))
        Segmented(class_row, class_var, [("random", tr(self.language, "random_f"))] + [
            self._class_option(k) for k in HERO_CLASS_CHOICES if k != "random"
        ], small=True, wrap=4,
            command=lambda s=slot, v=class_var: self._set_player(s, "hero_class", v.get())
        ).pack(side="left")
        return card

    def _set_player(self, slot: int, key: str, value):
        state = self.player_state.setdefault(slot, {})
        state[key] = value
        if key in ("human", "towns"):
            self._sync_gallery()

    def _sync_colors(self):
        """A colour one player has taken is dimmed for the others."""
        slots = self._active_slots()
        for slot in slots:
            row = self.color_rows.get(slot)
            if row is None or not row.winfo_exists():
                continue
            taken = {self._slot_color(s) for s in slots if s != slot}
            for c in range(6):
                btn, free = row._buttons[str(c)], c not in taken
                colour = PLAYER_COLORS[c] if free else preview._shade(PLAYER_COLORS[c], 0.35)
                # Left out of "disabled", which would draw a grid of dots on it.
                btn.configure(image=self._swatch(colour, btn.cget("width") - 4),
                              command=(lambda r=row, k=str(c): r._select(k)) if free else "",
                              cursor="hand2" if free else "arrow")
                btn._clicks = free             # neither the hand nor the sound of a button

    def _update_team_swatch(self, slot: int):
        entry = getattr(self, "team_swatches", {}).get(slot)
        if not entry:
            return
        chosen = self._slot_color(slot)
        if chosen is None:
            entry.configure(image=_die_image() or "", bg=BG)
        else:
            entry.configure(image="", bg=PLAYER_COLORS[chosen])

    def _build_team_table(self, parent, slots):
        """A row for every player.  With one team fewer than players somebody
        always has an ally; a team nobody is in does not count."""
        team_count = len(slots) - 1
        frame = Section(parent, tr(self.language, "alliances"))
        frame.pack(fill="x", pady=(6, 0))
        for slot in slots:
            if self.team_assignment.get(slot, team_count) >= team_count:
                self.team_assignment[slot] = slot % 2
        self._keep_enemy(slots, team_count)
        for slot in slots:
            row = ttk.Frame(frame)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=f"{tr(self.language, 'player_color')} {slot + 1}",
                      width=12).pack(side="left")
            place = tk.Frame(row, width=SIGN, height=SIGN, bg=BG)
            place.pack_propagate(False)
            place.pack(side="left", padx=(0, 12))
            swatch = tk.Label(place, bg=BG, bd=0)
            swatch.pack(fill="both", expand=True)
            self.team_swatches[slot] = swatch
            var = tk.StringVar(value=str(self.team_assignment[slot]))
            Segmented(row, var, [
                (str(t), *self._number(t + 1, f"{tr(self.language, 'team')} {t + 1}")[1:])
                for t in range(team_count)],
                small=True, command=lambda s=slot, v=var: self._set_team(slots, s, int(v.get()))
            ).pack(side="left")
        self._refresh_team_swatches()

    def _keep_enemy(self, slots, count: int) -> None:
        """Never everybody in one team: somebody else goes over to another."""
        teams = {self.team_assignment[s] for s in slots}
        if len(teams) > 1:
            return
        self.team_assignment[slots[-1]] = next(t for t in range(count) if t not in teams)

    def _set_team(self, slots, slot: int, team: int):
        before = self.team_assignment[slot]
        self.team_assignment[slot] = team
        if {self.team_assignment[s] for s in slots} == {team}:
            # The last one of a team left it: another player takes the place.
            other = next(s for s in reversed(slots) if s != slot)
            self.team_assignment[other] = before
            self.after_idle(self._refresh_players)

    def _refresh_team_swatches(self):
        for slot in list(getattr(self, "team_swatches", {})):
            self._update_team_swatch(slot)

    # -- preview ----------------------------------------------------------
    def _build_preview(self, parent):
        # In one line with the button that makes the map.
        self.save_button = ttk.Button(
            parent, text=tr(self.language, "save"), style="Main.TButton", command=self.save_pending)
        self.save_button.pack(side="bottom", pady=(8, 0))
        self._sync_action_buttons()
        box = Section(parent, tr(self.language, "preview"))
        box.pack(fill="both", expand=True)
        hiding = ttk.Frame(box)
        hiding.pack(anchor="w", pady=(0, 6))
        ttk.Label(hiding, text=tr(self.language, "hide_preview")).pack(side="left", padx=(0, 10))
        hide = tk.StringVar(value="yes" if self.hide_preview.get() else "no")
        Segmented(hiding, hide, self._yes_no(), small=True, command=lambda: (
            self.hide_preview.set(hide.get() == "yes"), self._on_hide_preview())).pack(side="left")
        self.level_switch = Segmented(box, self.preview_level_var, [
            ("0", tr(self.language, "level_surface"), self._button_picture("surface")),
            ("1", tr(self.language, "level_underground"), self._button_picture("underground")),
        ], command=lambda *_: self._redraw_preview(), small=True)
        saving = ttk.Frame(box)
        saving.pack(side="bottom", fill="x", pady=(8, 0))
        saving.columnconfigure(1, weight=1)
        for row, (key, variable) in enumerate((("title", self.title_var), ("filename", self.filename))):
            ttk.Label(saving, text=tr(self.language, key)).grid(row=row, column=0, sticky="w")
            ttk.Entry(saving, textvariable=variable).grid(row=row, column=1, sticky="ew", padx=(8, 0), pady=2)
        self.canvas = tk.Canvas(box, bg=FIELD, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._on_canvas_size)

    # -- gallery ----------------------------------------------------------
    def gallery_keys(self) -> list[str]:
        return list(TEMPLATE_LABELS)

    def gallery_counts(self) -> tuple[int, tuple]:
        """Players and the towns of each used to draw the template thumbnails.

        ``random`` has no concrete count, so a representative 4 players and 2
        towns are drawn; the caption spells out that the value is random.
        """
        raw_players = str(self.player_count.get())
        players = int(raw_players) if raw_players.isdigit() else 4
        players = max(1, min(6, players))
        towns = []
        for slot in range(players):
            state = self.player_state.get(slot, {})
            raw = str(state.get("towns", "default"))
            if raw == "default":
                human = state.get("human", slot == 0) is True
                raw = (self.human_towns if human else self.computer_towns).get()
            towns.append(int(raw) if raw.isdigit() else 2)
        return players, tuple(towns)

    def gallery_label(self, key: str) -> str:
        if key == "random":
            return tr(self.language, "random_m")
        return TEMPLATE_LABELS.get(key, (key, key))[_idx(self.language)]

    def gallery_points(self, key: str, players: int = 0) -> list[tuple[float, float]]:
        return preview_points(key, players or self.gallery_counts()[0])

    def select_template(self, key: str):
        self.template.set(key)
        if getattr(self, "gallery", None):
            self.gallery.refresh()
        self._redraw_preview()

    def _refresh_gallery(self):
        if not getattr(self, "gallery_holder", None):
            return
        if getattr(self, "gallery", None):
            self.gallery.destroy()
        keys = self.gallery_keys()
        columns = max(1, (len(keys) + 1) // 2)
        self.gallery = TemplateGallery(self.gallery_holder, self, columns=columns)
        self.gallery.pack(anchor="w")

    def _sync_gallery(self):
        """Rebuild the thumbnails when the player/town selection changes."""
        if not getattr(self, "gallery_holder", None):
            return
        signature = self.gallery_counts()
        if signature != self._gallery_signature:
            self._gallery_signature = signature
            self._refresh_gallery()

    def _rebuild_in_place(self):
        at = self._settings_scroll.canvas.yview()[0]
        self._rebuild_ui()
        self.update_idletasks()
        self._settings_scroll.canvas.yview_moveto(at)

    def _on_player_change(self):
        self._refresh_players()
        self._sync_gallery()

    # -- labels -----------------------------------------------------------
    def _size_label(self, key):
        return SIZE_LABELS[key][_idx(self.language)]

    def _difficulty_label(self, key):
        return DIFFICULTY_LABELS[key][_idx(self.language)]

    def _water_label(self, key):
        return WATER_LABELS[key][_idx(self.language)]

    def _color_label(self, color):
        names = h4map.COLOR_NAMES.get(color)
        if not names:
            return str(color)
        return names[0] if self.language == "en" else names[1]

    # -- sound -------------------------------------------------------------
    def sound_on(self) -> bool:
        return bool(self.settings.get("sound", True))

    def volume(self) -> int:
        """Loudness of the clicks in percent; 100 is how the game has them."""
        value = self.settings.get("volume", DEFAULT_VOLUME)
        return max(0, min(100, int(value))) if isinstance(value, (int, float)) else DEFAULT_VOLUME

    def set_sound(self, on: bool):
        if on and not self.volume():
            self.settings["volume"] = DEFAULT_VOLUME
        self.settings["sound"] = on
        save_json(settings_path(), self.settings)
        if on:
            self._click()

    def _on_press(self, event):
        """Whatever can be clicked shows a hand; the speaker and the volume click by themselves."""
        widget = event.widget
        if isinstance(widget, str) or isinstance(widget, (Speaker, Volume)) or not self.sound_on():
            return
        try:
            off = "disabled" in str(widget.cget("state"))
        except tk.TclError:
            off = False
        if not off and clicks(widget) and widget.winfo_class() != "TScrollbar":
            self._click()

    def _click(self):
        source = self.pictures()
        if source is not None:
            sounds.play(source.click(self.volume()))

    # -- language / mode --------------------------------------------------
    def _on_language(self):
        code = self._language_var.get()
        if code == self.language:
            return
        self.language = code
        self.settings["language"] = code
        save_json(settings_path(), self.settings)
        self._rebuild_ui()

    def _on_mode_change(self):
        self._rebuild_ui()

    def _rebuild_ui(self):
        self.title(tr(self.language, "app_title"))
        self._build_ui()
        self._redraw_preview()
        self.status.configure(text=tr(self.language, "ready"))

    # -- water --------------------------------------------
    def _depth(self) -> str:
        """The chosen levels as the generator names them."""
        on = [k for k, v in self.map_levels.items() if v.get()]
        return {0: "random", 2: "yes"}.get(len(on)) or ("no" if on == ["surface"] else "only")

    def _sync_water_state(self):
        if not getattr(self, "water_spin", None):
            return
        # Caves have no sea to ask about.
        for row in (self.water_kind, self.water_row):
            if self._depth() == "only":
                row.pack_forget()
            elif not row.winfo_manager():
                row.pack(fill="x", pady=3)      # the last rows of the section
        # Nor does a map without caves ask what they are made of.
        depth = self._depth()
        shown = [self.biome_rows[name] for name, off in (("biomes", "only"), ("cave_biomes", "no")) if depth != off]
        for row in self.biome_rows.values():
            row.pack_forget()
        for row in shown:
            row.pack(fill="x", pady=3, before=self.decoration_row)
        # The amount applies to every mode with water; "none" disables it.
        # The row stays in place so the form does not jump.
        enabled = self.water.get() != "none"
        self.water_spin.enable(enabled)

    # -- game detection ---------------------------------------------------
    def _detect_game_async(self):
        if self.game_dir.get() and is_game_dir(self.game_dir.get()):
            self._apply_default_output()
            return
        self.say(tr(self.language, "searching_game"))

        def worker():
            found = find_game_dir(self.settings.get("game_dir"))
            self.queue.put(("game", found))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_default_output(self):
        if not self.output_dir.get().strip() and self.game_dir.get():
            if is_game_dir(self.game_dir.get()):
                self.output_dir.set(normalize_path(maps_dir(self.game_dir.get())))
        self._ensure_output(silent=True)

    def _browse_game(self):
        initial = self.game_dir.get() or str(Path.home())
        path = filedialog.askdirectory(initialdir=initial,
                                       title=tr(self.language, "game_dir"))
        if not path:
            return
        path = normalize_path(path)
        if is_game_dir(path):
            self.game_dir.set(path)
            self.settings["game_dir"] = path
            save_json(settings_path(), self.settings)
            self._rebuild_in_place()       # pictures of the game
            self.say(f"{tr(self.language, 'game_dir')}: {path}")
            if not self.output_dir.get().strip():
                self.output_dir.set(normalize_path(maps_dir(path)))
            self._ensure_output(silent=True)
        else:
            messagebox.showerror(tr(self.language, "error"),
                                 tr(self.language, "game_not_found"))

    def _browse_output(self):
        initial = self.output_dir.get() or str(Path.home() / "Documents")
        path = filedialog.askdirectory(initialdir=initial,
                                       title=tr(self.language, "output_dir"))
        if path:
            path = normalize_path(path)
            self.output_dir.set(path)
            self.settings["output_dir"] = path
            save_json(settings_path(), self.settings)

    def _writable(self, path: str) -> bool:
        try:
            p = Path(path)
            p.mkdir(parents=True, exist_ok=True)
            probe = p / ".h4gen_write_test"
            probe.write_bytes(b"x")
            probe.unlink()
            return True
        except Exception:
            return False

    def _ensure_output(self, *, silent: bool = False) -> str:
        out = self.output_dir.get().strip()
        if not out:
            if self.game_dir.get() and is_game_dir(self.game_dir.get()):
                out = normalize_path(maps_dir(self.game_dir.get()))
            else:
                out = normalize_path(Path.home() / "Documents" / "H4Gen")
            self.output_dir.set(out)
        if not self._writable(out):
            fallback = normalize_path(Path(app_data_dir()) / "maps")
            self._writable(fallback)
            message = tr(self.language, "output_not_writable").format(path=fallback)
            self.say(message)
            self.output_dir.set(fallback)
            if not silent:
                messagebox.showwarning(tr(self.language, "warning"), message)
            return fallback
        return out

    # -- config -----------------------------------------------------------
    def _collect_config(self) -> GenerationConfig:
        mode = self.map_mode.get()
        playable = mode != "arena"

        players: list[PlayerConfig] = []
        if mode == "arena":
            for slot in (0, 1):
                state = self.arena_state.get(slot, {})
                players.append(PlayerConfig(
                    slot=slot, human=slot == 0,
                    faction=state.get("faction", "random"),
                    arena_units={k: list(v) for k, v in state.get("units", {}).items()},
                    arena_hero=state.get("hero", "random"),
                    arena_skills={kind: skills.trimmed(dict(r), self._arena_level() or 1,
                                                       state.get("faction") == "might")
                                  for kind, r in state.get("skills", {}).items()
                                  if r and kind in state.get("kinds", ())},
                ))
        teams = None
        ffa = True
        human_count = None
        if playable:
            slots = self._active_slots()
            for slot in slots:
                state = self.player_state.get(slot, {})
                players.append(PlayerConfig(
                    color=state.get("color", "random"),
                    slot=slot,
                    enabled=True,
                    human=state.get("human", slot == 0),
                    faction=state.get("faction", "random"),
                    towns=None if (count := state.get("towns", "default")) == "default" else count,
                    hero_class=state.get("hero_class", "random"),
                    hero_name=state.get("hero_name", ""),
                ))
            if players:
                human_count = sum(1 for p in players if p.human is True)
            if slots and self.team_mode.get() == "teams":
                teams = [group for t in range(len(slots)) if (group := [
                    s for s in slots if self.team_assignment.get(s, s % 2) == t])]
                ffa = False
            elif self.team_mode.get() == "random":
                ffa = "random"

        template_key = self.template.get()
        template = template_key if playable else "random"

        water = self.water.get()
        if water == "none":
            water_percent = None
        else:
            raw = self.water_percent.get().strip()
            water_percent = "random" if not raw else int(raw)

        return GenerationConfig(
            size=self.size.get(),
            underground=self._depth(),
            difficulty=int(self.difficulty.get()) if self.difficulty.get().isdigit() else self.difficulty.get(),
            monster_strength=self.monster_strength.get(),
            water=water,
            water_percent=water_percent,
            player_count=None if not playable else (
                int(self.player_count.get()) if self.player_count.get().isdigit() else None),
            human_count=human_count,
            faction_mode=self.faction_mode.get(),
            ffa=ffa,
            teams=teams,
            players=players,
            template=template,
            human_towns=self.human_towns.get(),
            computer_towns=self.computer_towns.get(),
            map_mode=mode,
            arena_terrain=self.arena_terrain.get(),
            arena_scene=self.arena_scene.get(),
            arena_extra=[v.get() for v in self.arena_extra],
            single_hero=self.single_hero.get() if playable else "no",
            blacksmith=self.blacksmith.get(),
            town_bans=self.town_bans.get(),
            neutral_variety=self.neutral_variety.get(),
            biomes=[k for k, v in self.biomes.items() if v.get()],
            cave_biomes=[k for k, v in self.cave_biomes.items() if v.get()],
            hero_level=int(self.hero_level.get()) if self.hero_level.get().strip() else "random",
            generator_mode=self.generator_mode.get(),
            quest_gates=self.quest_gates.get(),
            passage_kinds=[k for k, v in self.passage_kinds.items() if v.get()],
            gate_tasks=[k for k, v in self.gate_tasks.items() if v.get()],
            pandora=self.pandora.get(),
            find_kinds=[k for k, v in self.find_kinds.items() if v.get()],
            box_kinds=[k for k, v in self.box_kinds.items() if v.get()],
            mission_huts=self.mission_huts.get(),
            hire_kinds=[k for k, v in self.hire_kinds.items() if v.get()],
            hut_kinds=[k for k, v in self.hut_kinds.items() if v.get()],
            hut_rewards=[k for k, v in self.hut_rewards.items() if v.get()],
            protect_events=True,
            decoration=self.decoration.get(),
            title=self.title_var.get().strip(),
            filename=self.filename.get().strip(),
            description=self.description.get().strip(),
            notes=self.notes.get().strip(),
            language=self.language,
        )

    # -- generation -------------------------------------------------------
    def start_generation(self):
        if self.busy:
            return
        game = self.game_dir.get().strip()
        if not game or not is_game_dir(game):
            found = find_game_dir(game or self.settings.get("game_dir"))
            if not found:
                messagebox.showerror(tr(self.language, "error"),
                                     tr(self.language, "game_not_found"))
                return
            game = found
            self.game_dir.set(normalize_path(game))
        try:
            cfg = self._collect_config()
            errors = cfg.validate()
            if errors:
                raise ValueError("\n".join(errors))
        except Exception as exc:
            messagebox.showerror(tr(self.language, "error"), str(exc))
            return

        seed = random.SystemRandom().randint(0, 0xFFFFFFFF)

        preview_dir = Path(tempfile.gettempdir()) / "h4gen_preview"
        preview_dir.mkdir(parents=True, exist_ok=True)
        if self.pending_map:
            try:
                Path(self.pending_map).unlink(missing_ok=True)
            except Exception:
                pass
            self.pending_map = None
        self._preview_counter += 1
        out_path = str(preview_dir / f"preview_{seed:08X}_{self._preview_counter}.h4c")

        self.settings["game_dir"] = game
        save_json(settings_path(), self.settings)

        self.generate_button.configure(state="disabled")
        self.save_button.configure(state="disabled")
        self._show_progress()
        self.say(tr(self.language, "generating_status"))

        self._start_worker()
        self.busy = self._preview_counter
        self.jobs.put(("generate", self.busy, cfg, game, out_path, seed))
        self.pointers.refresh()

    def _show_progress(self):
        self.progress.pack(side="right", padx=(8, 0))
        self.progress.start(12)

    def _start_worker(self):
        """The process that makes the maps, so the window never waits for one."""
        if self.worker is not None and self.worker.is_alive():
            return
        context = multiprocessing.get_context("spawn")
        self.jobs, self.answers = context.Queue(), context.Queue()
        self.worker = context.Process(target=serve, args=(self.jobs, self.answers), daemon=True)
        self.worker.start()

    def _next_answer(self):
        for source in (self.queue, getattr(self, "answers", None)):
            try:
                if source is not None:
                    return source.get_nowait()
            except queue.Empty:
                pass
        return None

    def _poll_queue(self):
        try:
            while (item := self._next_answer()) is not None:
                kind = item[0]
                if kind == "game":
                    found = item[1]
                    if found:
                        found = normalize_path(found)
                        self.game_dir.set(found)
                        self.settings["game_dir"] = found
                        save_json(settings_path(), self.settings)
                        self.say(f"{tr(self.language, 'game_dir')}: {found}")
                        self._apply_default_output()
                        self._rebuild_in_place()
                    else:
                        self.say(tr(self.language, "game_not_found"))
                elif kind == "catalog":
                    _, a, b = item
                    self.status.configure(
                        text=f"{tr(self.language, 'catalog_status')} {a}/{b}")
                elif kind == "knowledge":
                    _, a, b = item
                    self.status.configure(
                        text=f"{tr(self.language, 'knowledge_status')} {a}/{b}")
                elif kind == "progress":
                    _, stage, a, b = item
                    text = {
                        "terrain": tr(self.language, "generating_status"),
                        "writing": tr(self.language, "writing_status"),
                    }.get(stage, tr(self.language, "generating_status"))
                    self.status.configure(text=text)
                elif kind == "done":
                    _, number, result, issues = item
                    if number == self.busy:
                        self.busy = 0
                        self._on_generated(result, issues)
                elif kind == "rows":
                    self._show_rows(*item[1:])
                elif kind == "no rows":
                    self.say(f"{tr(self.language, 'error')}: {item[1]}")
                elif kind == "error":
                    if item[1] == self.busy:
                        self.busy = 0
                        self._on_error(item[2])
            if self.busy and not self.worker.is_alive():
                self.busy = 0
                self._on_error(tr(self.language, "worker_gone"))
        finally:
            self.after(120, self._poll_queue)

    def _on_generated(self, result, issues):
        self.progress.stop()
        self.progress.pack_forget()
        self.generate_button.configure(state="normal")
        self.pointers.refresh()
        self.pending_map = result.path
        self.last_map = result.path
        done = [tr(self.language, "done"), tr(self.language, "map_summary").format(
            size=result.size, levels=result.levels, objects=result.object_count)]
        if issues:
            done = [f"{tr(self.language, 'validation_issues')} ({len(issues)}): {'; '.join(issues)}"]
        done += [f"{tr(self.language, 'warning')}: {w}" for w in result.warnings]
        self.say("  ".join(done))
        self.preview_map = (result.path, result.levels)
        self.preview_level_var.set("0")
        self._redraw_preview()
        self._sync_action_buttons()

    def _on_error(self, exc):
        self.progress.stop()
        self.progress.pack_forget()
        self.generate_button.configure(state="normal")
        self.pointers.refresh()
        self.say(f"{tr(self.language, 'error')}: {exc}")
        self._sync_action_buttons()
        messagebox.showerror(tr(self.language, "error"), str(exc))

    def _sync_action_buttons(self):
        if not hasattr(self, "save_button"):
            return
        has_map = bool(self.pending_map and Path(self.pending_map).exists())
        state = "normal" if has_map else "disabled"
        self.save_button.configure(state=state)

    # -- save -------------------------------------------------------------
    def save_pending(self):
        if not self.pending_map or not Path(self.pending_map).exists():
            messagebox.showinfo(tr(self.language, "error"),
                                tr(self.language, "generate_first"))
            return
        title = self.title_var.get().strip()
        if not title:
            messagebox.showerror(tr(self.language, "error"),
                                 tr(self.language, "title_required"))
            return
        out_dir = self._ensure_output()
        base = self.filename.get().strip()
        name_errors = filename_errors(base)
        if name_errors:
            key = "filename_required" if name_errors == ["required"] \
                else f"filename_{name_errors[0]}"
            messagebox.showerror(tr(self.language, "error"),
                                 tr(self.language, key))
            return
        base = sanitize_filename(base)
        if not base.lower().endswith(".h4c"):
            base += ".h4c"
        dest = Path(out_dir) / base
        if dest.exists():
            if not messagebox.askyesno(
                    tr(self.language, "save_title"),
                    f"{dest}\n\n{tr(self.language, 'overwrite_prompt')}"):
                return
        try:
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            h4map.rename_map(self.pending_map, title)
            shutil.copy2(self.pending_map, dest)
        except Exception as exc:
            messagebox.showerror(
                tr(self.language, "error"),
                tr(self.language, "save_failed").format(error=exc))
            return
        self.last_map = str(dest)
        self.settings["output_dir"] = out_dir
        save_json(settings_path(), self.settings)
        self.say(tr(self.language, "saved_to").format(path=dest))
        messagebox.showinfo(tr(self.language, "save_title"),
                            tr(self.language, "saved_to").format(path=dest))
        try:
            Path(self.pending_map).unlink(missing_ok=True)
        except Exception:
            pass
        self.pending_map = None
        self._sync_action_buttons()

    # -- preview ----------------------------------------------------------
    def _on_canvas_size(self, _event=None):
        """Drawn anew once the window has settled at its size."""
        if getattr(self, "_size_job", None):
            self.after_cancel(self._size_job)
        self._size_job = self.after(150, self._redraw_preview)

    def _on_hide_preview(self):
        self.settings["hide_preview"] = bool(self.hide_preview.get())
        save_json(settings_path(), self.settings)
        self._redraw_preview()

    def _redraw_preview(self):
        if not hasattr(self, "canvas") or self.canvas is None:
            return
        # Only a map with an underground has something to switch to.
        if self.preview_map and self.preview_map[1] > 1 and not self.hide_preview.get():
            self.level_switch.pack(anchor="w", pady=(0, 6), before=self.canvas)
        else:
            self.level_switch.pack_forget()
        canvas = self.canvas
        cw = max(200, canvas.winfo_width())
        ch = max(150, canvas.winfo_height())
        canvas.delete("all")
        if self.hide_preview.get():
            canvas.create_text(cw // 2, ch // 2, text=tr(self.language, "preview_hidden"),
                               fill=MUTED, font=_font(12), width=max(140, cw - 40),
                               justify="center")
            return
        if self.preview_map is None:
            canvas.create_text(cw // 2, ch // 2, text=tr(self.language, "no_preview"),
                               fill=MUTED, font=_font(12))
            return
        # The editor's minimap: the map as an upright square, one colour per
        # tile, objects drawn over their impassable cells.
        path, levels = self.preview_map
        level = min(int(self.preview_level_var.get() or 0), levels - 1)
        side = max(64, min(cw, ch) - 12)
        key = (path, level, side)
        if key not in self._previews:
            if key != self._asked:
                self._asked = key
                self._start_worker()
                self.jobs.put(("render", *key))
            return
        canvas.create_image(cw // 2, ch // 2, image=self._previews[key])
        canvas.create_rectangle(cw // 2 - side // 2 - 1, ch // 2 - side // 2 - 1,
                                cw // 2 + side // 2, ch // 2 + side // 2,
                                outline=GOLD_DARK, width=2)

    def _show_rows(self, path: str, level: int, side: int, rows: str):
        image = tk.PhotoImage(width=side, height=side)
        image.put(rows)
        # Both levels of one map at one size are kept, nothing older.
        self._previews = {k: v for k, v in self._previews.items() if (k[0], k[2]) == (path, side)}
        self._previews[path, level, side] = image
        self._redraw_preview()

    def say(self, text: str):
        """The last thing that happened, in the bar at the bottom."""
        self.status.configure(text=text.replace("\n", " "))

    def on_close(self):
        self.settings["game_dir"] = self.game_dir.get().strip()
        self.settings["output_dir"] = self.output_dir.get().strip()
        self.settings["language"] = self.language
        try:
            save_json(settings_path(), self.settings)
        except Exception:
            pass
        if self.pending_map:
            try:
                Path(self.pending_map).unlink(missing_ok=True)
            except Exception:
                pass
        if self.worker is not None and self.worker.is_alive():
            self.worker.terminate()
        self.destroy()


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
