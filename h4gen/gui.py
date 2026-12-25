"""Tkinter desktop interface for h4gen, styled after the Heroes IV editor.

All widget variables store stable internal keys; the visible text is looked up
from :mod:`h4gen.i18n` and the config label tables.  Switching language rebuilds
the widgets, so a translated label can never silently become the stored value.

Generation writes a temporary ``.h4c`` and shows it in the preview.  The player
then explicitly saves it into the game's ``maps`` folder (the default) or
discards it.
"""

from __future__ import annotations

import queue
import random
import shutil
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from . import h4map, preview
from .arena import EXTRA_OPTIONS, creature_label, creature_pool
from .config import (
    DIFFICULTY_LABELS,
    FACTION_CHOICES,
    HERO_CLASS_CHOICES,
    BIOME_CHOICES,
    MODE_LABELS,
    PlayerConfig,
    SIZE_LABELS,
    SIZES,
    TEMPLATE_LABELS,
    WATER_LABELS,
    WATER_MODES,
    GenerationConfig,
    HUT_KINDS,
    HUT_REWARDS,
    filename_errors,
)
from .data import CREATURE_NAMES, find_game_dir, is_game_dir, load_or_scan_catalog, maps_dir
from .generator import generate
from .knowledge import load_knowledge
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
)
from .validate import validate_map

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
RED = "#a33a30"
GREEN = "#5f8f4e"

# The game's own word for a random choice ("Losowo"/"Random"); set from the
# interface language whenever the window is built.
RANDOM_GLYPH = "Losowy"
LABEL_WIDTH = 27
CARD_LABEL_WIDTH = 14
PENCIL = "\u270e"
CHECK = "\u2713"

# Readable monster-strength scale.  The stored key is stable; resolve turns it
# into a multiplier only when the map is generated.
MONSTER_SCALE = (
    ("random", "random_f"),
    ("weak", "strength_weak"),
    ("normal", "strength_normal"),
    ("strong", "strength_strong"),
    ("brutal", "strength_brutal"),
)
MONSTER_VALUES = {"weak": 0.7, "normal": 1.0, "strong": 1.4, "brutal": 1.8}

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
        self.canvas.yview_scroll(int(-event.delta / 120), "units")


class Tip:
    """A word shown while the mouse rests on a widget that has only a picture."""

    def __init__(self, widget, text: str):
        self.widget, self.text, self.window, self.job = widget, text, None, None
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
        first = ttk.Button(row, text=yes, style="Gold.TButton", command=lambda: close(True))
        first.pack(side="left")
        if no:
            ttk.Button(row, text=no, command=lambda: close(False)).pack(side="left", padx=(8, 0))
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


class Segmented(ttk.Frame):
    """A row of toggle buttons that writes an internal key to ``variable``."""

    def __init__(self, master, variable, options, *, command=None,
                 small: bool = False, wrap: int = 0):
        super().__init__(master)
        self.variable = variable
        self.command = command
        self._buttons: dict[str, tk.Button] = {}
        self._trace = variable.trace_add("write", lambda *a: self.refresh())
        self.bind("<Destroy>", self._on_destroy)
        padx = 7 if small else 10
        pady = 2 if small else 4
        for i, (key, text) in enumerate(options):
            btn = tk.Button(
                self, text=text, font=_label_font(text, 8 if small else 9), bd=0,
                relief="flat",
                padx=padx, pady=pady, cursor="hand2",
                bg=PANEL_LIGHT, fg=PARCHMENT,
                activebackground=GOLD, activeforeground=BG,
                highlightthickness=0,
                command=lambda k=key: self._select(k),
            )
            if key in ("random", "auto") and _die_image() is not None:
                btn.configure(image=_die_image(), text="", width=30, height=18, padx=0, pady=1)
                Tip(btn, text)
            if wrap:
                row, col = divmod(i, wrap)
            else:
                row, col = 0, i
            btn.grid(row=row, column=col, padx=(0 if col == 0 else 1),
                     pady=(0 if row == 0 else 1), sticky="nsew")
            self._buttons[key] = btn
        self.refresh()

    def _select(self, key: str):
        if self.variable.get() != key:
            self.variable.set(key)
        if self.command:
            self.command()

    def refresh(self):
        current = self.variable.get()
        for key, btn in self._buttons.items():
            selected = key == current
            btn.configure(
                bg=GOLD if selected else PANEL_LIGHT,
                fg=BG if selected else PARCHMENT,
                activebackground=GOLD if selected else GOLD_DARK,
            )

    def _on_destroy(self, event):
        if event.widget is self:
            try:
                self.variable.trace_remove("write", self._trace)
            except Exception:
                pass


class Toggles(ttk.Frame):
    """Buttons switched on and off one by one; the last one on stays on."""

    def __init__(self, master, variables: dict, options, *, wrap: int):
        super().__init__(master)
        self.variables = variables
        self._buttons: dict[str, tk.Button] = {}
        for i, (key, text) in enumerate(options):
            row, col = divmod(i, wrap)
            btn = tk.Button(self, text=text, font=_label_font(text, 8), bd=0, relief="flat",
                            padx=7, pady=2, cursor="hand2", activeforeground=BG,
                            highlightthickness=0, command=lambda k=key: self._toggle(k))
            btn.grid(row=row, column=col, padx=(0 if col == 0 else 1),
                     pady=(0 if row == 0 else 1), sticky="ew")
            self._buttons[key] = btn
        self.refresh()

    def _toggle(self, key: str):
        on = [k for k, v in self.variables.items() if v.get()]
        if on != [key]:
            self.variables[key].set(key not in on)
        self.refresh()

    def refresh(self):
        for key, btn in self._buttons.items():
            on = self.variables[key].get()
            btn.configure(bg=GOLD if on else PANEL_LIGHT, fg=BG if on else PARCHMENT,
                          activebackground=GOLD if on else GOLD_DARK)


class CreaturePicker(ttk.Frame):
    """Creatures of one level by their faces; the die leaves the choice open.

    ``picks`` is changed in place: as many entries as the army has places for
    this level, each a creature's number as text or ``"random"``.
    """

    def __init__(self, master, app: "App", pool: list[int], picks: list[str]):
        super().__init__(master)
        self.picks = picks
        self.tiles: dict[str, tuple] = {}
        die = _die_image()
        for i, key in enumerate(["random"] + [str(k) for k in pool]):
            name = tr(app.language, "random_f") if key == "random" else creature_label(int(key), app.language)
            image = (_dice_image() or die) if key == "random" else app.picture(
                "creature", CREATURE_NAMES[int(key)], 52)
            tile = tk.Frame(self, bg=BG, highlightthickness=2, highlightbackground=BG, cursor="hand2")
            tile.grid(row=i // 6, column=i % 6, padx=(0, 3), pady=(0, 3), sticky="nsew")
            parts = [tile]
            if image is not None:
                face = tk.Canvas(tile, width=84, height=60, bg=BG, highlightthickness=0, bd=0, cursor="hand2")
                face.create_image(42, 31, image=image)
                face.pack()
                parts.append(face)
            if key != "random" or image is None:
                label = tk.Label(tile, text=name, bg=BG, fg=PARCHMENT, font=_font(8), wraplength=82,
                                 cursor="hand2")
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
    """The small die that stands for a random choice."""
    if "die" not in _THUMB_CACHE:
        try:
            _THUMB_CACHE["die"] = tk.PhotoImage(file=str(_ASSETS / "die.png"))
        except tk.TclError:
            return None
    return _THUMB_CACHE["die"]


def _town_marker(canvas: tk.Canvas, px: float, py: float, r: float, color: str):
    """A town as the minimap shows it: a diamond in the owner's colour."""
    canvas.create_polygon(px, py - r, px + r, py, px, py + r, px - r, py,
                          fill=color, outline=preview._shade(color, 0.55))


def _draw_thumbnail(canvas: tk.Canvas, points, *, dice=False, plus=False,
                    scatter=False, towns: int = 1, seed: int = 1):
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
        px = left + max(0.08, min(0.92, fx)) * side
        py = top + max(0.08, min(0.92, fy)) * side
        color = colors[i % len(colors)]
        for k in range(1, max(1, towns)):
            ox, oy = ring[(k - 1) % len(ring)]
            tx, ty = px + ox, py + oy
            if left + 3 <= tx <= left + side - 3 and top + 3 <= ty <= top + side - 3:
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
        self.language = self.settings.get("language", "pl")
        if self.language not in LANGUAGE_NAMES:
            self.language = "pl"
        self.catalog = None
        self.knowledge = None
        self.player_state = self._default_player_state()
        self.team_assignment: dict[int, int] = {}
        self.team_vars: dict[int, tk.IntVar] = {}
        self.map_data = None
        self.pending_map: str | None = None
        self.last_map: str | None = None
        self.queue: queue.Queue = queue.Queue()
        self.worker: threading.Thread | None = None
        self.log_lines: list[str] = []
        self._preview_counter = 0
        self._output_checked = False
        self._gallery_signature: tuple[int, int] | None = None

        self._init_vars()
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
        self.after(120, self._poll_queue)
        self.after(400, self._detect_game_async)
        self.log(tr(self.language, "ready"))

    # -- state ------------------------------------------------------------
    def _default_player_state(self) -> dict[int, dict]:
        return {
            slot: {"color": "random", "human": slot == 0, "faction": "random",
                   "towns": "random", "hero_class": "random", "hero_name": ""}
            for slot in range(6)
        }

    def _init_vars(self):
        self._pictures_of, self._pictures, self._images = None, None, {}
        self.map_mode = tk.StringVar(value="classic")
        # Arena: terrain, the two free army slots and each side's army.
        self.arena_terrain = tk.StringVar(value="random")
        self.arena_extra = [tk.StringVar(value="random"), tk.StringVar(value="random")]
        self.arena_state = {slot: {"faction": "random", "units": {}} for slot in (0, 1)}
        self.single_hero = tk.StringVar(value="no")
        self.biome_mode = tk.StringVar(value="random")
        self.biome = tk.StringVar(value="random")
        self.blacksmith = tk.StringVar(value="yes")
        self.size = tk.StringVar(value="random")
        self.underground = tk.StringVar(value="random")
        self.water = tk.StringVar(value="random")
        self.water_percent = tk.StringVar(value="")
        self.template = tk.StringVar(value="random")
        self.difficulty = tk.StringVar(value="auto")
        self.seed_var = tk.StringVar(value="")
        self.title_var = tk.StringVar(value="")
        self.description = tk.StringVar(value="")
        self.notes = tk.StringVar(value="")
        self.hide_preview = tk.BooleanVar(
            value=bool(self.settings.get("hide_preview", False)))
        self.player_count = tk.StringVar(value="random")
        self.faction_mode = tk.StringVar(value="random_town")
        self.town_count = tk.StringVar(value="1")
        self.hero_level_mode = tk.StringVar(value="fixed")
        self.team_mode = tk.StringVar(value="ffa")
        self.team_count = tk.StringVar(value="2")
        self.generator_mode = tk.StringVar(value="balanced")
        self.monster_strength = tk.StringVar(value="normal")
        self.decoration = tk.StringVar(value="normal")
        self.events = tk.StringVar(value="yes")
        self.mission_huts = tk.StringVar(value="yes")
        self.hut_kinds = {k: tk.BooleanVar(value=True) for k in HUT_KINDS}
        self.hut_rewards = {k: tk.BooleanVar(value=True) for k in HUT_REWARDS}
        self.game_dir = tk.StringVar(
            value=normalize_path(self.settings.get("game_dir", "")))
        self.output_dir = tk.StringVar(
            value=normalize_path(self.settings.get("output_dir", "")))
        self.filename = tk.StringVar(value="")
        self.preview_level_var = tk.StringVar(value="0")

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
        for name in ("TButton", "Gold.TButton", "Dice.TButton", "Symbol.TButton"):
            style.configure(name, **edge)
            style.map(name, lightcolor=[("active", GOLD_DARK)], darkcolor=[("active", GOLD_DARK)],
                      bordercolor=[("focus", GOLD)])
        style.map("TButton", background=[("disabled", PANEL), ("active", GOLD_DARK)],
                  foreground=[("disabled", MUTED), ("active", "#fff8e6")])
        style.map("Gold.TButton", background=[("disabled", PANEL), ("active", GOLD)],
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
        global RANDOM_GLYPH
        RANDOM_GLYPH = tr(self.language, "random")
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
            [(code, name) for code, name in LANGUAGE_NAMES.items()],
            command=self._on_language, small=True,
        ).pack(side="right", padx=(8, 0))
        ttk.Label(header, text=tr(self.language, "language") + ":",
                  style="Sub.TLabel").pack(side="right")

        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3, uniform="body")
        body.columnconfigure(1, weight=2, uniform="body")
        body.rowconfigure(0, weight=1)

        left = ScrollFrame(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")

        self._settings_scroll = left
        self._build_settings(left.inner)
        self._build_preview(right)

        actions = ttk.Frame(root)
        actions.pack(fill="x", pady=(8, 0))
        self.generate_button = ttk.Button(
            actions, text=tr(self.language, "generate"), style="Gold.TButton",
            command=self.start_generation)
        self.generate_button.pack(side="left")
        self.save_button = ttk.Button(
            actions, text=tr(self.language, "save"), command=self.save_pending)
        self.save_button.pack(side="left", padx=8)
        self.discard_button = ttk.Button(
            actions, text=tr(self.language, "discard"), command=self.discard_pending)
        self.discard_button.pack(side="left")
        self._sync_action_buttons()

        self.progress = ttk.Progressbar(actions, mode="indeterminate", length=180)
        self.progress.pack(side="right", padx=(8, 0))

        self.status = ttk.Label(root, text=tr(self.language, "ready"),
                                style="Status.TLabel", anchor="w")
        # On a low screen the settings give way, not the bars below them.
        body.pack_forget()
        actions.pack_forget()
        self.status.pack(side="bottom", fill="x", pady=(8, 0))
        actions.pack(side="bottom", fill="x", pady=(8, 0))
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
            ("classic", tr(self.language, "mode_classic")),
            ("arena", tr(self.language, "mode_arena")),
        ], command=self._on_mode_change).pack(anchor="w")

        if self.map_mode.get() == "arena":
            self._build_arena_settings(s)
        else:
            self._build_normal_settings(s)

        self._build_output(s)

    def _build_normal_settings(self, s):
        # ---- map ---------------------------------------------------------
        box = Section(s, tr(self.language, "map_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "map_size"), self.size, [
            ("random", tr(self.language, "random_m"))] + [(k, self._size_label(k)) for k in SIZES], wrap=5)
        self._seg_field(box, tr(self.language, "underground"), self.underground, [
            ("random", tr(self.language, "random_n")), ("no", tr(self.language, "no")),
            ("yes", tr(self.language, "yes"))])
        self._seg_field(box, tr(self.language, "water"), self.water,
                        [(k, self._water_label(k)) for k in WATER_MODES],
                        wrap=5, command=self._sync_water_state)
        self.water_row, holder = self._row(box, tr(self.language, "water_percent"))
        self.water_spin = ttk.Spinbox(
            holder, from_=0, to=100, increment=5, width=6,
            textvariable=self.water_percent)
        self.water_spin.pack(side="left")
        ttk.Label(holder, text="%", style="Sub.TLabel").pack(side="left", padx=(4, 0))

        self._seg_field(box, tr(self.language, "biome_mode"), self.biome_mode, [
            ("random", tr(self.language, "random_adv")),
            ("one", tr(self.language, "biome_one")),
            ("many", tr(self.language, "biome_many"))], command=self._sync_biome)
        self.biome_row = self._seg_field(box, tr(self.language, "biome"), self.biome, [
            ("random", tr(self.language, "random_m"))] + [
            (k, tr(self.language, f"biome_{k}")) for k in BIOME_CHOICES if k != "random"], wrap=4)
        self.difficulty_row = self._seg_field(box, tr(self.language, "difficulty"),
                                              self.difficulty, [
            ("auto", tr(self.language, "random_m"))] + [(str(k), self._difficulty_label(k))
                               for k in sorted(DIFFICULTY_LABELS)], wrap=6)
        self._sync_biome()
        self._sync_water_state()
        self._entry_field(box, tr(self.language, "title"), self.title_var)
        self._entry_field(box, tr(self.language, "description"), self.description)
        self._entry_field(box, tr(self.language, "notes"), self.notes)

        self._seed_field(box)

        # ---- template gallery -------------------------------------------
        box = Section(s, tr(self.language, "template"))
        box.pack(fill="x", pady=(0, 10))
        self.gallery_holder = ttk.Frame(box)
        self.gallery_holder.pack(anchor="w")
        keys = self.gallery_keys()
        columns = max(1, (len(keys) + 1) // 2)
        self.gallery = TemplateGallery(self.gallery_holder, self, columns=columns)
        self.gallery.pack(anchor="w")
        self.gallery_caption = ttk.Label(box, text="", style="Sub.TLabel")
        self.gallery_caption.pack(anchor="w", pady=(4, 0))
        self._gallery_signature = self.gallery_counts()
        self._update_gallery_caption()

        # ---- players -----------------------------------------------------
        box = Section(s, tr(self.language, "players_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "mode_single_hero"), self.single_hero, [
            ("random", tr(self.language, "random_adv")),
            ("no", tr(self.language, "heroes_many")),
            ("yes", tr(self.language, "heroes_one"))], command=self._on_heroes_change)
        if self.single_hero.get() == "yes":
            ttk.Label(box, text=tr(self.language, "single_hero_hint"), style="Sub.TLabel",
                      wraplength=680).pack(anchor="w", pady=(0, 4))
        self._seg_field(box, tr(self.language, "faction_mode"), self.faction_mode, [
            ("random_town", tr(self.language, "faction_random_town")),
            ("concrete", tr(self.language, "faction_concrete")),
            ("random", tr(self.language, "faction_mode_random")),
        ], wrap=3)
        if self.single_hero.get() != "yes":
            self._seg_field(box, tr(self.language, "towns_per_player"),
                            self.town_count, [
                                ("random", tr(self.language, "random_f"))]
                            + [(str(n), str(n)) for n in range(1, 5)],
                            wrap=5, command=self._sync_gallery)
        self._seg_field(box, tr(self.language, "hero_level"),
                        self.hero_level_mode, [
                            ("fixed", tr(self.language, "hero_level_fixed")),
                            ("veteran", tr(self.language, "hero_level_veteran")),
                            ("random", tr(self.language, "hero_level_random")),
                        ], wrap=3)
        self._seg_field(box, tr(self.language, "player_count"), self.player_count, [
            ("random", tr(self.language, "random_f"))] + [(str(n), str(n)) for n in range(1, 7)],
            wrap=7, command=self._on_player_change)
        self.players_container = ttk.Frame(box)
        self.players_container.pack(fill="x", pady=(6, 0))
        self._refresh_players()

        # ---- content -----------------------------------------------------
        self._build_content(s)

    def _build_arena_settings(self, s):
        box = Section(s, tr(self.language, "map_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "difficulty"), self.difficulty, [
            ("auto", tr(self.language, "random_m"))] + [(str(k), self._difficulty_label(k))
                               for k in sorted(DIFFICULTY_LABELS)], wrap=6)
        self._entry_field(box, tr(self.language, "title"), self.title_var)
        self._entry_field(box, tr(self.language, "description"), self.description)
        self._entry_field(box, tr(self.language, "notes"), self.notes)
        self._seed_field(box)
        self._build_arena_armies(s)
        self._build_content(s)

    # -- arena armies -----------------------------------------------------
    def _extra_options(self):
        lang = self.language
        return [("random", tr(lang, "random_n")), ("hero", tr(lang, "arena_hero"))] + [
            (str(n), tr(lang, "arena_level").format(level=n)) for n in range(1, 5)]

    def _build_arena_armies(self, s):
        box = Section(s, tr(self.language, "arena_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "arena_terrain"), self.arena_terrain, [
            ("random", tr(self.language, "random_f")),
            ("land", tr(self.language, "arena_land")),
            ("water", tr(self.language, "arena_water")),
        ], wrap=3, command=self._refresh_arena_players)
        for n in (0, 1):
            self._seg_field(box, tr(self.language, "arena_extra").format(n=n + 1),
                            self.arena_extra[n], self._extra_options(), wrap=6,
                            command=lambda n=n: self._on_arena_extra(n))
        ttk.Label(box, text=tr(self.language, "arena_extra_hint"), style="Sub.TLabel",
                  wraplength=680).pack(anchor="w", pady=(4, 0))
        self.arena_players = ttk.Frame(box)
        self.arena_players.pack(fill="x", pady=(8, 0))
        self._refresh_arena_players()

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
        for child in frame.winfo_children():
            child.destroy()
        lang = self.language
        water = self.arena_terrain.get() == "water"
        extras = [v.get() for v in self.arena_extra]
        for slot in (0, 1):
            state = self.arena_state.setdefault(slot, {"faction": "random", "units": {}})
            card = ttk.LabelFrame(frame, text=tr(lang, "arena_player").format(n=slot + 1),
                                  padding=8)
            card.pack(fill="x", pady=(0, 6))
            row = ttk.Frame(card)
            row.pack(fill="x", pady=2)
            ttk.Label(row, text=tr(lang, "faction"), width=CARD_LABEL_WIDTH).pack(
                side="left", anchor="n")
            fvar = tk.StringVar(value=state.get("faction", "random"))

            def set_faction(s=slot, v=fvar):
                self.arena_state[s]["faction"] = v.get()
                self.arena_state[s]["units"] = {}
                self._refresh_arena_players()

            Segmented(row, fvar, [("random", tr(lang, "random_f"))] + [
                (f, h4map.FACTION_SHORT[f][_idx(lang)])
                for f in FACTION_CHOICES if f != "random"
            ], small=True, wrap=4, command=set_faction).pack(side="left")
            faction = state.get("faction", "random")
            if faction == "random":
                ttk.Label(card, text=tr(lang, "arena_units_random"), style="Sub.TLabel",
                          wraplength=640).pack(anchor="w", pady=(4, 0))
                continue
            for level in (1, 2, 3, 4):
                stacks = 1 + extras.count(str(level))
                pool = creature_pool(faction, level, water)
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

    def _build_content(self, s):
        box = Section(s, tr(self.language, "content_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "generator_mode"),
                        self.generator_mode, [
                            (k, MODE_LABELS[k][_idx(self.language)])
                            for k in ("random", "balanced", "fun")], wrap=3)
        self._seg_field(box, tr(self.language, "monster_strength"),
                        self.monster_strength, [
                            (key, tr(self.language, label))
                            for key, label in MONSTER_SCALE
                        ], wrap=5)
        self._seg_field(box, tr(self.language, "decoration"), self.decoration, [
            ("random", tr(self.language, "random_f")),
            ("none", tr(self.language, "deco_none")),
            ("sparse", tr(self.language, "deco_sparse")),
            ("normal", tr(self.language, "deco_normal")),
            ("dense", tr(self.language, "deco_dense")),
        ], wrap=5)
        if self.map_mode.get() == "arena":
            return                 # no towns and nothing to visit there
        for key, variable in (("events", self.events), ("blacksmith", self.blacksmith)):
            self._seg_field(box, tr(self.language, key), variable, [
                ("random", tr(self.language, "random_adv")),
                ("no", tr(self.language, "no")), ("yes", tr(self.language, "yes"))])
        self._seg_field(box, tr(self.language, "mission_huts"), self.mission_huts, [
            ("random", tr(self.language, "random_adv")), ("no", tr(self.language, "no")),
            ("yes", tr(self.language, "yes"))], command=self._sync_huts)
        self.hut_rows = []
        for key, prefix, chosen in (("hut_kinds", "hut", self.hut_kinds),
                                    ("hut_rewards", "reward", self.hut_rewards)):
            row, holder = self._row(box, tr(self.language, key))
            Toggles(holder, chosen, [(k, tr(self.language, f"{prefix}_{k}")) for k in chosen],
                    wrap=4).pack(side="left", anchor="w")
            self.hut_rows.append(row)
        row, holder = self._row(box)
        ttk.Button(holder, text=tr(self.language, "guide_open"), command=self._open_guide).pack(side="left")
        self.hut_rows.append(row)
        self._sync_huts()

    def _open_guide(self):
        from .guide import HutGuide
        old = getattr(self, "_guide", None)
        if old is not None and old.winfo_exists():
            old.destroy()
        self._guide = HutGuide(self, MONSTER_VALUES.get(self.monster_strength.get(), 1.0))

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

    def _sync_huts(self):
        """What the huts hold is only asked about when there may be any."""
        for row in self.hut_rows:
            if self.mission_huts.get() == "no":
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
        self._entry_field(box, tr(self.language, "filename"), self.filename)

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

    def _seg_field(self, parent, label, variable, options, *, wrap=0, command=None):
        row, holder = self._row(parent, label)
        Segmented(holder, variable, options, wrap=wrap, command=command,
                  small=True).pack(side="left", anchor="w")
        return row

    def _entry_field(self, parent, label, variable, width=34):
        row, holder = self._row(parent, label)
        ttk.Entry(holder, textvariable=variable, width=width).pack(
            side="left", fill="x", expand=True)

    def _path_field(self, parent, label, variable, command):
        row, holder = self._row(parent, label)
        ttk.Entry(holder, textvariable=variable).pack(side="left", fill="x", expand=True)
        ttk.Button(holder, text=tr(self.language, "browse"),
                   command=command).pack(side="left", padx=(6, 0))

    def _seed_field(self, parent):
        row, holder = self._row(parent, tr(self.language, "seed"))
        ttk.Entry(holder, textvariable=self.seed_var, width=16).pack(side="left")
        roll = ttk.Button(holder, text=tr(self.language, "roll"), style="Dice.TButton",
                          command=self._roll_seed)
        if _die_image() is not None:
            roll.configure(image=_die_image())
            Tip(roll, tr(self.language, "roll"))
        roll.pack(side="left", padx=(6, 0))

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
        if not getattr(self, "players_container", None):
            return
        for child in self.players_container.winfo_children():
            child.destroy()
        self.team_vars.clear()
        self.team_swatches = {}
        slots = self._active_slots()
        if not slots:
            ttk.Label(self.players_container,
                      text=tr(self.language, "players_random_hint"),
                      style="Sub.TLabel", wraplength=680).pack(anchor="w", pady=4)
            return

        # Game mode: FFA or teams (teams need at least two players).
        if len(slots) >= 2:
            self._seg_field(self.players_container, tr(self.language, "team_mode"),
                            self.team_mode, [
                                ("ffa", tr(self.language, "ffa")),
                                ("teams", tr(self.language, "teams_mode")),
                                ("random", tr(self.language, "random_adv")),
                            ], wrap=3, command=self._refresh_players)
        else:
            self.team_mode.set("ffa")
        if len(slots) >= 2 and self.team_mode.get() == "teams":
            max_teams = len(slots)
            self._seg_field(self.players_container, tr(self.language, "team_count"),
                            self.team_count, [
                                (str(n), str(n)) for n in range(2, max_teams + 1)
                            ], wrap=5, command=self._refresh_players)
            self._build_team_table(self.players_container, slots)

        for slot in slots:
            self._build_player_card(self.players_container, slot)

    def _build_player_card(self, parent, slot: int):
        state = self.player_state.setdefault(
            slot, {"color": "random", "human": slot == 0, "faction": "random",
                   "towns": "random", "hero_class": "random", "hero_name": ""})
        card = Section(parent, f"{tr(self.language, 'player_color')} {slot + 1}")
        card.pack(fill="x", pady=(6, 0))

        top = ttk.Frame(card)
        top.pack(fill="x", pady=(0, 2))
        ttk.Label(top, text=tr(self.language, "controller"), width=CARD_LABEL_WIDTH).pack(side="left")
        human = tk.StringVar(value={True: "yes", False: "no"}.get(state.get("human"), "random"))
        Segmented(top, human, [("random", tr(self.language, "random_adv")),
                               ("yes", tr(self.language, "human")),
                               ("no", tr(self.language, "computer"))], small=True,
                  command=lambda s=slot, v=human: self._set_player(
                      s, "human", {"yes": True, "no": False}.get(v.get(), "random"))
                  ).pack(side="left")
        if self.single_hero.get() != "yes":
            towns_row = ttk.Frame(card)
            towns_row.pack(fill="x", pady=2)
            ttk.Label(towns_row, text=tr(self.language, "towns"),
                      width=CARD_LABEL_WIDTH).pack(side="left")
            towns_var = tk.StringVar(value=str(state.get("towns", "random")))
            Segmented(towns_row, towns_var, [("random", tr(self.language, "random_f"))] +
                      [(str(n), str(n)) for n in range(1, 5)],
                      small=True,
                      command=lambda s=slot, v=towns_var: self._set_player(s, "towns", v.get())
                      ).pack(side="left")

        color_row = ttk.Frame(card)
        color_row.pack(fill="x", pady=2)
        ttk.Label(color_row, text=tr(self.language, "color"),
                  width=CARD_LABEL_WIDTH).pack(side="left")
        picker = ttk.Frame(color_row)
        picker.pack(side="left")
        swatch = tk.Label(color_row, width=2, relief="flat")
        swatch.pack(side="left", padx=(8, 0))
        color_name = ttk.Label(color_row, text="", width=14)
        color_name.pack(side="left", padx=(8, 0))
        color_var = tk.StringVar(value=str(state.get("color", "random")))
        frames: dict[str, tk.Frame] = {}

        def paint():
            raw = color_var.get()
            chosen = (int(raw) if raw.isdigit()
                      and 0 <= int(raw) < len(PLAYER_COLORS) else None)
            swatch.configure(bg=PLAYER_COLORS[chosen] if chosen is not None else PANEL_LIGHT)
            color_name.configure(
                text=self._color_label(chosen) if chosen is not None
                else "")
            for key, frame in frames.items():
                frame.configure(bg=GOLD if key == raw else BG)
            self._update_team_swatch(slot)

        def choose(key: str):
            color_var.set(key)
            self._set_player(slot, "color", key)
            paint()

        def add_option(key: str, text: str = "", *, bg: str | None = None,
                       fg: str = BG, font=None):
            wrap = tk.Frame(picker, bg=BG, padx=2, pady=2)
            wrap.pack(side="left", padx=(0, 2), fill="y")
            button = tk.Button(wrap, text=text, width=3, height=1, bd=0, relief="flat",
                               bg=bg or PANEL_LIGHT, fg=fg,
                               activebackground=GOLD, activeforeground=BG,
                               highlightthickness=0, cursor="hand2",
                               font=font or _font(9),
                               command=lambda k=key: choose(k))
            button.pack(fill="both", expand=True)
            if key == "random" and _die_image() is not None:
                button.configure(image=_die_image(), text="", width=26, height=22)
                Tip(button, text)
            frames[key] = wrap

        add_option("random", tr(self.language, "random_m"), fg=GOLD, font=_font(9, True))
        for c in range(6):
            add_option(str(c), "", bg=PLAYER_COLORS[c], fg=BG)
        paint()

        faction_row = ttk.Frame(card)
        faction_row.pack(fill="x", pady=2)
        ttk.Label(faction_row, text=tr(self.language, "faction"),
                  width=CARD_LABEL_WIDTH).pack(side="left", anchor="n")
        faction_var = tk.StringVar(value=state.get("faction", "random"))
        Segmented(faction_row, faction_var, [("random", tr(self.language, "random_f"))] + [
            (f, h4map.FACTION_SHORT[f][_idx(self.language)])
            for f in FACTION_CHOICES if f != "random"
        ], small=True, wrap=4,
            command=lambda s=slot, v=faction_var: self._set_player(s, "faction", v.get())
        ).pack(side="left")

        class_row = ttk.Frame(card)
        class_row.pack(fill="x", pady=2)
        ttk.Label(class_row, text=tr(self.language, "hero_class"),
                  width=CARD_LABEL_WIDTH).pack(side="left", anchor="n")
        class_var = tk.StringVar(value=state.get("hero_class", "random"))
        Segmented(class_row, class_var, [("random", tr(self.language, "random_f"))] + [
            (k, h4map.HERO_CLASS_NAMES[k][_idx(self.language)])
            for k in HERO_CLASS_CHOICES if k != "random"
        ], small=True, wrap=4,
            command=lambda s=slot, v=class_var: self._set_player(s, "hero_class", v.get())
        ).pack(side="left")

    def _set_player(self, slot: int, key: str, value):
        state = self.player_state.setdefault(slot, {})
        if key == "towns" and value != "random":
            value = int(value)
        state[key] = value

    def _color_text(self, slot: int) -> str:
        chosen = self._slot_color(slot)
        if chosen is None:
            return tr(self.language, "random_m")
        return self._color_label(chosen)

    def _update_team_swatch(self, slot: int):
        entry = getattr(self, "team_swatches", {}).get(slot)
        if not entry:
            return
        swatch, label = entry
        chosen = self._slot_color(slot)
        swatch.configure(bg=PLAYER_COLORS[chosen] if chosen is not None else PANEL_LIGHT)
        label.configure(text=self._color_text(slot))

    def _build_team_table(self, parent, slots):
        team_count = int(self.team_count.get() or 2)
        if team_count < 2:
            team_count = 2
        if team_count > len(slots):
            team_count = len(slots)
            self.team_count.set(str(team_count))
        frame = Section(parent, tr(self.language, "alliances"))
        frame.pack(fill="x", pady=(6, 0))
        for slot in slots:
            if slot not in self.team_assignment:
                self.team_assignment[slot] = slot % team_count
            if self.team_assignment[slot] >= team_count:
                self.team_assignment[slot] = slot % team_count
        for slot in slots:
            row = ttk.Frame(frame)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=f"{tr(self.language, 'player_color')} {slot + 1}",
                      width=12).pack(side="left")
            swatch = tk.Label(row, width=2, relief="flat")
            swatch.pack(side="left", padx=(0, 8))
            color_label = ttk.Label(row, text=self._color_text(slot), width=12)
            color_label.pack(side="left", padx=(0, 8))
            self.team_swatches[slot] = (swatch, color_label)
            var = tk.IntVar(value=self.team_assignment[slot])
            self.team_vars[slot] = var
            for t in range(team_count):
                tk.Radiobutton(
                    row, text=str(t + 1), value=t, variable=var,
                    indicatoron=False, bd=0, relief="flat", padx=10, pady=2,
                    bg=PANEL_LIGHT, fg=PARCHMENT, selectcolor=GOLD,
                    activebackground=GOLD_DARK, activeforeground="#fff3d0",
                    highlightthickness=0, font=_font(9),
                    command=lambda s=slot, t=t: self.team_assignment.__setitem__(s, t),
                ).pack(side="left", padx=(0, 2))
        self._refresh_team_swatches()

    def _refresh_team_swatches(self):
        for slot in list(getattr(self, "team_swatches", {})):
            self._update_team_swatch(slot)

    # -- preview ----------------------------------------------------------
    def _build_preview(self, parent):
        box = Section(parent, tr(self.language, "preview"))
        box.pack(fill="both", expand=True)
        ttk.Checkbutton(box, text=tr(self.language, "hide_preview"),
                        variable=self.hide_preview,
                        command=self._on_hide_preview).pack(anchor="w", pady=(0, 6))
        Segmented(box, self.preview_level_var, [
            ("0", tr(self.language, "level_surface")),
            ("1", tr(self.language, "level_underground")),
        ], command=lambda *_: self._redraw_preview(), small=True).pack(anchor="w", pady=(0, 6))
        self.canvas = tk.Canvas(box, bg=FIELD, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._redraw_preview())

        log_box = Section(parent, tr(self.language, "log"))
        log_box.pack(fill="both", expand=False, pady=(10, 0))
        self.log_text = tk.Text(log_box, height=8, bg=FIELD, fg=PARCHMENT,
                                insertbackground=PARCHMENT, relief="flat",
                                font=("Consolas", 9), wrap="word")
        log_scroll = ttk.Scrollbar(log_box, orient="vertical",
                                   command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set, state="disabled")
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")
        if self.log_lines:
            self.log_text.configure(state="normal")
            self.log_text.insert("end", "\n".join(self.log_lines) + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

    # -- gallery ----------------------------------------------------------
    def gallery_keys(self) -> list[str]:
        return list(TEMPLATE_LABELS)

    def gallery_counts(self) -> tuple[int, int]:
        """Numeric players and towns used to draw the template thumbnails.

        ``random`` has no concrete count, so a representative 4 players and 2
        towns are drawn; the caption spells out that the value is random.
        """
        raw_players = str(self.player_count.get())
        players = int(raw_players) if raw_players.isdigit() else 4
        players = max(1, min(6, players))
        if self.single_hero.get() == "yes":
            return players, 1
        raw_towns = str(self.town_count.get())
        towns = int(raw_towns) if raw_towns.isdigit() else 2
        return players, max(1, min(4, towns))

    def gallery_display_counts(self) -> tuple[str, str]:
        """Player/town counts as shown in the caption (numbers or ``random``)."""
        raw_players = str(self.player_count.get())
        players = raw_players if raw_players.isdigit() else tr(
            self.language, "random_f").lower()
        if self.single_hero.get() == "yes":
            return players, "1"
        raw_towns = str(self.town_count.get())
        towns = raw_towns if raw_towns.isdigit() else tr(
            self.language, "random_f").lower()
        return players, towns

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
        self._update_gallery_caption()

    def _update_gallery_caption(self):
        if not getattr(self, "gallery_caption", None):
            return
        players, towns = self.gallery_display_counts()
        self.gallery_caption.configure(
            text=tr(self.language, "gallery_counts").format(
                players=players, towns=towns))

    def _sync_gallery(self):
        """Rebuild the thumbnails when the player/town selection changes."""
        if not getattr(self, "gallery_holder", None):
            return
        signature = self.gallery_counts()
        if signature != self._gallery_signature:
            self._gallery_signature = signature
            self._refresh_gallery()
        else:
            self._update_gallery_caption()

    def _on_heroes_change(self):
        # The number of towns applies only to players with many heroes, so
        # the form changes; it stays scrolled where it was.
        at = self._settings_scroll.canvas.yview()[0]
        self._rebuild_ui()
        self.update_idletasks()
        self._settings_scroll.canvas.yview_moveto(at)

    def _sync_biome(self):
        """The biome can be chosen unless the map mixes several."""
        row = getattr(self, "biome_row", None)
        if row is None or not row.winfo_exists():
            return
        if self.biome_mode.get() == "one":
            row.pack(fill="x", pady=3, before=self.difficulty_row)
        else:
            row.pack_forget()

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

    # -- water / seed helpers --------------------------------------------
    def _sync_water_state(self):
        if not getattr(self, "water_spin", None):
            return
        # The amount applies to every mode with water; "none" disables it.
        # The row stays in place so the form does not jump.
        enabled = self.water.get() != "none"
        self.water_spin.configure(state="normal" if enabled else "disabled")

    def _roll_seed(self):
        self.seed_var.set(str(random.SystemRandom().randint(0, 0xFFFFFFFF)))

    # -- game detection ---------------------------------------------------
    def _detect_game_async(self):
        if self.game_dir.get() and is_game_dir(self.game_dir.get()):
            self._apply_default_output()
            return
        self.log(tr(self.language, "searching_game"))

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
            self.catalog = None
            self._refresh_arena_players()
            self.log(f"{tr(self.language, 'game_dir')}: {path}")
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
            self.log(message.replace("\n", " "))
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
                    towns=state.get("towns", "1"),
                    hero_class=state.get("hero_class", "random"),
                    hero_name=state.get("hero_name", ""),
                ))
            if players:
                human_count = sum(1 for p in players if p.human is True)
            if slots and self.team_mode.get() == "teams":
                tcount = max(2, min(len(slots), int(self.team_count.get() or 2)))
                groups = [[] for _ in range(tcount)]
                for slot in slots:
                    t = self.team_assignment.get(slot, slot % tcount)
                    if not 0 <= t < tcount:
                        t = slot % tcount
                    groups[t].append(slot)
                teams = [g for g in groups if g]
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

        strength_key = self.monster_strength.get().strip()
        if strength_key == "random" or strength_key not in MONSTER_VALUES:
            monster_strength = "random"
        else:
            monster_strength = MONSTER_VALUES[strength_key]

        seed_raw = self.seed_var.get().strip()
        seed = int(seed_raw) if seed_raw.isdigit() else None

        return GenerationConfig(
            seed=seed,
            size=self.size.get(),
            underground=self.underground.get(),
            difficulty="auto" if self.difficulty.get() == "auto" else int(self.difficulty.get()),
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
            town_count=("random" if self.town_count.get() == "random"
                        else int(self.town_count.get())),
            map_mode=mode,
            arena_terrain=self.arena_terrain.get(),
            arena_extra=[v.get() for v in self.arena_extra],
            single_hero=self.single_hero.get() if playable else "no",
            blacksmith=self.blacksmith.get(),
            biome_mode=self.biome_mode.get(),
            biome=self.biome.get() if self.biome_mode.get() == "one" else "random",
            hero_level_mode=self.hero_level_mode.get(),
            generator_mode=self.generator_mode.get(),
            events=self.events.get(),
            mission_huts=self.mission_huts.get(),
            hut_kinds=[k for k, v in self.hut_kinds.items() if v.get()],
            hut_rewards=[k for k, v in self.hut_rewards.items() if v.get()],
            protect_events=True,
            monster_strength=monster_strength,
            decoration=self.decoration.get(),
            title=self.title_var.get().strip(),
            filename=self.filename.get().strip(),
            description=self.description.get().strip(),
            notes=self.notes.get().strip(),
            language=self.language,
        )

    # -- generation -------------------------------------------------------
    def start_generation(self):
        if self.worker and self.worker.is_alive():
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

        seed = cfg.seed
        if seed is None:
            seed = random.SystemRandom().randint(0, 0xFFFFFFFF)
        seed = int(seed) & 0xFFFFFFFF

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
        self.discard_button.configure(state="disabled")
        self.progress.start(12)
        self.status.configure(text=tr(self.language, "generating"))
        self.log(f"{tr(self.language, 'generating_status')} seed={seed:08X}")

        def worker():
            try:
                catalog = self.catalog
                if catalog is None:
                    catalog = load_or_scan_catalog(
                        game, app_data_dir(),
                        progress=lambda a, b, n: self.queue.put(("catalog", a, b)),
                    )
                    self.queue.put(("catalog_obj", catalog))
                knowledge = self.knowledge
                if knowledge is None:
                    knowledge = load_knowledge(
                        game, app_data_dir(),
                        progress=lambda a, b, n: self.queue.put(("knowledge", a, b)),
                    )
                    self.queue.put(("knowledge_obj", knowledge))
                result = generate(
                    cfg, game_dir=game, output_path=out_path,
                    app_data_dir=app_data_dir(), seed=seed, catalog=catalog,
                    knowledge=knowledge,
                    progress=lambda stage, a, b: self.queue.put(("progress", stage, a, b)),
                )
                issues = validate_map(out_path)
                self.queue.put(("done", result, issues))
            except Exception as exc:
                self.queue.put(("error", exc))

        self.worker = threading.Thread(target=worker, daemon=True)
        self.worker.start()

    def _poll_queue(self):
        try:
            while True:
                item = self.queue.get_nowait()
                kind = item[0]
                if kind == "game":
                    found = item[1]
                    if found:
                        found = normalize_path(found)
                        self.game_dir.set(found)
                        self.settings["game_dir"] = found
                        save_json(settings_path(), self.settings)
                        self.log(f"{tr(self.language, 'game_dir')}: {found}")
                        self.catalog = None
                        self._apply_default_output()
                        self._refresh_arena_players()
                    else:
                        self.log(tr(self.language, "game_not_found"))
                elif kind == "catalog":
                    _, a, b = item
                    self.status.configure(
                        text=f"{tr(self.language, 'catalog_status')} {a}/{b}")
                elif kind == "catalog_obj":
                    self.catalog = item[1]
                elif kind == "knowledge":
                    _, a, b = item
                    self.status.configure(
                        text=f"{tr(self.language, 'knowledge_status')} {a}/{b}")
                elif kind == "knowledge_obj":
                    self.knowledge = item[1]
                elif kind == "progress":
                    _, stage, a, b = item
                    text = {
                        "terrain": tr(self.language, "generating_status"),
                        "writing": tr(self.language, "writing_status"),
                    }.get(stage, tr(self.language, "generating_status"))
                    self.status.configure(text=text)
                elif kind == "done":
                    _, result, issues = item
                    self._on_generated(result, issues)
                elif kind == "error":
                    self._on_error(item[1])
        except queue.Empty:
            pass
        self.after(120, self._poll_queue)

    def _on_generated(self, result, issues):
        self.progress.stop()
        self.generate_button.configure(state="normal")
        self.pending_map = result.path
        self.last_map = result.path
        self.log("")
        self.log(f"{tr(self.language, 'done')} {result.path}")
        self.log(tr(self.language, "map_summary").format(
            seed=f"{result.seed:08X}", size=result.size, levels=result.levels,
            objects=result.object_count))
        for w in result.warnings:
            self.log(f"{tr(self.language, 'warning')}: {w}")
        if issues:
            self.log(f"{tr(self.language, 'validation_issues')}:")
            for i in issues:
                self.log(f"  - {i}")
            self.status.configure(text=f"{tr(self.language, 'validation_issues')}: "
                                       f"{len(issues)}")
        else:
            self.log(tr(self.language, "validation_ok"))
            self.status.configure(text=tr(self.language, "done"))
        self._load_preview(result.path)
        self._sync_action_buttons()

    def _on_error(self, exc):
        self.progress.stop()
        self.generate_button.configure(state="normal")
        self.status.configure(text=tr(self.language, "error"))
        self.log(f"{tr(self.language, 'error')}: {exc}")
        self._sync_action_buttons()
        messagebox.showerror(tr(self.language, "error"), str(exc))

    def _sync_action_buttons(self):
        if not hasattr(self, "save_button"):
            return
        has_map = bool(self.pending_map and Path(self.pending_map).exists())
        state = "normal" if has_map else "disabled"
        self.save_button.configure(state=state)
        self.discard_button.configure(state=state)

    # -- save / discard ---------------------------------------------------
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
        self.log(tr(self.language, "saved_to").format(path=dest))
        messagebox.showinfo(tr(self.language, "save_title"),
                            tr(self.language, "saved_to").format(path=dest))
        try:
            Path(self.pending_map).unlink(missing_ok=True)
        except Exception:
            pass
        self.pending_map = None
        self._sync_action_buttons()

    def discard_pending(self):
        if self.pending_map:
            try:
                Path(self.pending_map).unlink(missing_ok=True)
            except Exception:
                pass
        self.pending_map = None
        self.map_data = None
        self._sync_action_buttons()
        self._redraw_preview()
        self.status.configure(text=tr(self.language, "discarded"))
        self.log(tr(self.language, "discarded"))

    # -- preview ----------------------------------------------------------
    def _load_preview(self, path):
        try:
            self.map_data = h4map.parse(path)
        except Exception as exc:
            self.log(f"{tr(self.language, 'error')}: {exc}")
            return
        self._redraw_preview()

    def _on_hide_preview(self):
        self.settings["hide_preview"] = bool(self.hide_preview.get())
        save_json(settings_path(), self.settings)
        self._redraw_preview()

    def _redraw_preview(self):
        if not hasattr(self, "canvas") or self.canvas is None:
            return
        canvas = self.canvas
        cw = max(200, canvas.winfo_width())
        ch = max(150, canvas.winfo_height())
        canvas.delete("all")
        if self.hide_preview.get():
            canvas.create_text(cw // 2, ch // 2, text=tr(self.language, "preview_hidden"),
                               fill=MUTED, font=_font(12), width=max(140, cw - 40),
                               justify="center")
            return
        data = self.map_data
        if data is None:
            canvas.create_text(cw // 2, ch // 2, text=tr(self.language, "no_preview"),
                               fill=MUTED, font=_font(12))
            return
        # The editor's minimap: the map as an upright square, one colour per
        # tile, objects drawn over their impassable cells.
        level = min(int(self.preview_level_var.get() or 0), data["levels"] - 1)
        side = max(64, min(cw, ch) - 12)
        cache_key = (id(data), level, side)
        if getattr(self, "_preview_cache_key", None) != cache_key:
            shapes = self.knowledge.shapes if self.knowledge is not None else None
            rows = preview.render_rows(data, level, side, shapes)
            img = tk.PhotoImage(width=side, height=side)
            img.put(" ".join("{" + " ".join(r) + "}" for r in rows))
            self._preview_image = img
            self._preview_cache_key = cache_key
        canvas.create_image(cw // 2, ch // 2, image=self._preview_image)
        canvas.create_rectangle(cw // 2 - side // 2 - 1, ch // 2 - side // 2 - 1,
                                cw // 2 + side // 2, ch // 2 + side // 2,
                                outline=GOLD_DARK, width=2)

    def log(self, text: str):
        line = text.rstrip()
        self.log_lines.append(line)
        if not hasattr(self, "log_text"):
            return
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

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
        self.destroy()


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
