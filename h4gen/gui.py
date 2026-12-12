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
from tkinter import filedialog, messagebox, ttk

from . import __version__, h4map
from .config import (
    DIFFICULTY_LABELS,
    FACTION_CHOICES,
    HERO_CLASS_CHOICES,
    MODE_LABELS,
    PlayerConfig,
    SIZE_LABELS,
    SIZES,
    TEMPLATE_LABELS,
    WATER_LABELS,
    WATER_MODES,
    GenerationConfig,
)
from .data import find_game_dir, is_game_dir, load_or_scan_catalog, maps_dir
from .generator import generate
from .i18n import LANGUAGE_NAMES, tr
from .layout import storage_to_visual, visual_anchors, visual_to_storage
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

RANDOM_GLYPH = "\u21bb\ufe0e"   # clockwise arrow, forced text presentation
PENCIL = "\u270e"
CHECK = "\u2713"

# Readable monster-strength scale.  The stored key is stable; resolve turns it
# into a multiplier only when the map is generated.
MONSTER_SCALE = (
    ("random", RANDOM_GLYPH),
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
    7: "#454252",   # subterranean
    8: "#6d5a42",   # dirt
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
            if wrap:
                row, col = divmod(i, wrap)
            else:
                row, col = 0, i
            btn.grid(row=row, column=col, padx=(0 if col == 0 else 1),
                     pady=(0 if row == 0 else 1), sticky="ew")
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


class TemplateGallery(ttk.Frame):
    """Square thumbnails for every built-in and saved custom layout."""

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
            label.pack(pady=(2, 0))
            points = self.app.gallery_points(key)
            _draw_thumbnail(canvas, points, dice=(key == "random"),
                            plus=(key == "__new__"))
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


def _draw_map_grid(canvas: tk.Canvas, left: float, top: float, side: float,
                   divisions: int = 8, *, outline: str = GOLD_DARK,
                   grid_color: str = "#3f5636", fill: str = "#31452a",
                   width: int = 2) -> None:
    """Draw a square map frame with a full isometric (diamond) tile lattice.

    The game stores tiles on a diamond grid, but the editor presents them as a
    square map seen through an isometric projection.  Two families of 45°
    diagonals across the whole square reproduce that look, clipping each line
    to the frame.
    """
    canvas.create_rectangle(left, top, left + side, top + side,
                            fill=fill, outline=outline, width=width)
    step = side / divisions
    for i in range(-divisions, divisions + 1):
        d = i * step
        # Lines with slope +1 in canvas space: y = x + d.
        x0 = max(0.0, -d)
        x1 = min(float(side), side - d)
        if x1 > x0:
            canvas.create_line(left + x0, top + x0 + d,
                               left + x1, top + x1 + d, fill=grid_color)
        # Lines with slope -1: y = d - x.
        x0 = max(0.0, d - side)
        x1 = min(float(side), d)
        if x1 > x0:
            canvas.create_line(left + x0, top + d - x0,
                               left + x1, top + d - x1, fill=grid_color)


def _draw_thumbnail(canvas: tk.Canvas, points, *, dice=False, plus=False):
    canvas.delete("all")
    cx = cy = 44
    half = 33
    left, top = cx - half, cy - half
    side = 2 * half
    _draw_map_grid(canvas, left, top, side, divisions=6)
    if dice:
        canvas.create_text(cx, cy, text=RANDOM_GLYPH, fill=GOLD,
                           font=_symbol_font(28, True))
        return
    if plus:
        canvas.create_line(cx - 12, cy, cx + 12, cy, fill=GOLD, width=2)
        canvas.create_line(cx, cy - 12, cx, cy + 12, fill=GOLD, width=2)
        return
    if not points:
        canvas.create_text(cx, cy, text="—", fill=MUTED, font=_font(18))
        return
    for i, (fx, fy) in enumerate(points):
        px = left + max(0.0, min(1.0, fx)) * side
        py = top + max(0.0, min(1.0, fy)) * side
        r = 5
        canvas.create_polygon(px, py - r, px + r, py, px, py + r, px - r, py,
                              fill=GOLD, outline=BG)
        canvas.create_text(px, py, text=str(i + 1), fill=BG,
                           font=_font(7, True))


def preview_points(key: str, count: int = 4) -> list[tuple[float, float]]:
    """Representative visual (square) anchors for a built-in template."""
    if key in ("custom", "__new__", "random"):
        return []
    rng = random.Random(sum(ord(ch) for ch in key) * 7919)
    return visual_anchors(key, count, rng)


class TemplateEditor(tk.Toplevel):
    """Graphical editor for a reusable custom start layout."""

    def __init__(self, master, app: "App", index: int | None = None):
        super().__init__(master)
        self.app = app
        self.index = index
        self.lang = app.language
        self.title(tr(self.lang, "custom_template_editor"))
        self.configure(bg=BG)
        self.transient(master)
        self.resizable(False, False)
        if index is not None:
            self.points = [tuple(p) for p in app.custom_templates[index]["points"]]
            name = app.custom_templates[index].get("name", "")
        else:
            self.points = [tuple(p) for p in app.custom_points]
            name = ""

        wrapper = ttk.Frame(self, padding=12)
        wrapper.pack(fill="both", expand=True)
        ttk.Label(wrapper, text=tr(self.lang, "template_hint"),
                  style="Sub.TLabel", wraplength=420).pack(anchor="w", pady=(0, 8))

        self.canvas = tk.Canvas(wrapper, width=440, height=440, bg=FIELD,
                                highlightthickness=1, highlightbackground=GOLD_DARK)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Button-3>", self._on_right)
        self.count_label = ttk.Label(wrapper, text="", style="Sub.TLabel")
        self.count_label.pack(anchor="w", pady=(6, 0))

        form = ttk.Frame(wrapper)
        form.pack(fill="x", pady=(8, 0))
        ttk.Label(form, text=tr(self.lang, "template_name")).pack(side="left")
        self.name_var = tk.StringVar(value=name)
        ttk.Entry(form, textvariable=self.name_var, width=28).pack(
            side="left", padx=(8, 0), fill="x", expand=True)

        buttons = ttk.Frame(wrapper)
        buttons.pack(fill="x", pady=(12, 0))
        ttk.Button(buttons, text=tr(self.lang, "cancel"),
                   command=self.destroy).pack(side="right", padx=4)
        ttk.Button(buttons, text=tr(self.lang, "save_template"),
                   style="Gold.TButton", command=self.save).pack(side="right", padx=4)
        if index is not None:
            ttk.Button(buttons, text=tr(self.lang, "delete_template"),
                       command=self.delete).pack(side="left", padx=4)

        self._redraw()
        self.grab_set()
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        self.geometry(f"+{master.winfo_rootx() + 120}+{master.winfo_rooty() + 60}")

    # -- geometry ---------------------------------------------------------
    def _geom(self):
        w = h = 440
        margin = 16
        return margin, margin, w - 2 * margin, h - 2 * margin

    def _to_canvas(self, u, v):
        left, top, width, height = self._geom()
        return left + u * width, top + v * height

    def _to_map(self, px, py):
        left, top, width, height = self._geom()
        u = (px - left) / max(width, 1)
        v = (py - top) / max(height, 1)
        return u, v

    def _redraw(self):
        self.canvas.delete("all")
        left, top, width, height = self._geom()
        _draw_map_grid(self.canvas, left, top, width, divisions=8,
                       outline=GOLD, width=2)
        for i, (fx, fy) in enumerate(self.points):
            px, py = self._to_canvas(fx, fy)
            r = 7
            self.canvas.create_polygon(
                px, py - r, px + r, py, px, py + r, px - r, py,
                fill=GOLD, outline=BG, width=2)
            self.canvas.create_text(px, py, text=str(i + 1), fill=BG,
                                    font=_font(8, True))
        self.count_label.configure(
            text=tr(self.lang, "points_count").format(count=len(self.points)))

    def _on_click(self, event):
        fx, fy = self._to_map(event.x, event.y)
        if not (0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0):
            return
        if len(self.points) >= 6:
            self.points.pop(0)
        self.points.append((round(fx, 4), round(fy, 4)))
        self._redraw()

    def _on_right(self, event):
        if not self.points:
            return
        best = None
        for i, (fx, fy) in enumerate(self.points):
            px, py = self._to_canvas(fx, fy)
            d = (px - event.x) ** 2 + (py - event.y) ** 2
            if best is None or d < best[0]:
                best = (d, i)
        if best and best[0] <= 18 ** 2:
            self.points.pop(best[1])
            self._redraw()

    def save(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showerror(tr(self.lang, "error"),
                                 tr(self.lang, "template_name_required"))
            return
        if not self.points:
            messagebox.showerror(tr(self.lang, "error"),
                                 tr(self.lang, "template_hint"))
            return
        self.app.save_custom_template(self.index, name, list(self.points))
        self.destroy()

    def delete(self):
        name = self.app.custom_templates[self.index].get("name", "")
        if not messagebox.askyesno(
                tr(self.lang, "delete_template"),
                tr(self.lang, "template_delete_confirm").format(name=name)):
            return
        self.app.delete_custom_template(self.index)
        self.destroy()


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
        self.custom_templates = self._load_custom_templates()
        self.custom_points: list[tuple[float, float]] = []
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

        self._init_vars()
        self.title(tr(self.language, "app_title"))
        self.configure(bg=BG)
        self.minsize(1100, 720)
        self._set_icon()
        self._build_style()
        self._place_window()
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<Escape>", lambda e: self.on_close())
        self.after(120, self._poll_queue)
        self.after(400, self._detect_game_async)
        self.log(tr(self.language, "ready"))

    # -- state ------------------------------------------------------------
    def _load_custom_templates(self) -> list[dict]:
        raw = self.settings.get("custom_templates", [])
        out = []
        if isinstance(raw, list):
            for item in raw:
                try:
                    name = str(item.get("name", "")).strip()
                    pts = [(float(x), float(y)) for x, y in item.get("points", [])]
                    if name and pts:
                        out.append({"name": name, "points": pts[:6]})
                except Exception:
                    continue
        return out

    def _default_player_state(self) -> dict[int, dict]:
        return {
            slot: {"color": "random", "human": slot == 0, "faction": "random",
                   "towns": "random", "hero_class": "random", "hero_name": ""}
            for slot in range(6)
        }

    def _init_vars(self):
        self.map_mode = tk.StringVar(value="classic")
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
        self.start_mines = tk.BooleanVar(value=False)
        self.team_mode = tk.StringVar(value="ffa")
        self.team_count = tk.StringVar(value="2")
        self.generator_mode = tk.StringVar(value="balanced")
        self.monster_strength = tk.StringVar(value="normal")
        self.decoration = tk.StringVar(value="normal")
        self.events = tk.BooleanVar(value=True)
        self.game_dir = tk.StringVar(
            value=normalize_path(self.settings.get("game_dir", "")))
        self.output_dir = tk.StringVar(
            value=normalize_path(self.settings.get("output_dir", "")))
        self.filename = tk.StringVar(value="")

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
                        relief="groove", borderwidth=1)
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
        style.configure("Dice.TButton", font=_symbol_font(12), padding=(4, 2))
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
        for child in self.winfo_children():
            child.destroy()
        self.gallery = None
        self.gallery_holder = None
        self.players_container = None
        self.water_spin = None
        self.edit_template_button = None
        self.delete_template_button = None

        root = ttk.Frame(self, padding=(16, 10))
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="h4gen", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="  Heroes of Might and Magic IV",
                  style="Sub.TLabel").pack(side="left", padx=(4, 0), pady=(8, 0))
        ttk.Label(header, text=f"v{__version__}", style="Sub.TLabel").pack(
            side="right", padx=(8, 0))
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
        self.status.pack(fill="x", pady=(8, 0))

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
            ("single_hero", tr(self.language, "mode_single_hero")),
            ("arena", tr(self.language, "mode_arena")),
        ], command=self._on_mode_change).pack(anchor="w")
        ttk.Label(box, text=tr(self.language, "map_mode_hint"),
                  style="Sub.TLabel", wraplength=680).pack(anchor="w", pady=(6, 0))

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
            ("random", RANDOM_GLYPH)] + [(k, self._size_label(k)) for k in SIZES], wrap=5)
        self._seg_field(box, tr(self.language, "underground"), self.underground, [
            ("random", RANDOM_GLYPH), ("no", tr(self.language, "no")),
            ("yes", tr(self.language, "yes"))])
        self._seg_field(box, tr(self.language, "water"), self.water,
                        [(k, self._water_label(k)) for k in WATER_MODES],
                        wrap=5, command=self._sync_water_state)
        self.water_row = ttk.Frame(box)
        self.water_row.pack(fill="x", pady=(2, 4))
        ttk.Label(self.water_row, text=tr(self.language, "water_percent")).pack(side="left")
        self.water_spin = ttk.Spinbox(
            self.water_row, from_=0, to=100, increment=5, width=6,
            textvariable=self.water_percent)
        self.water_spin.pack(side="left", padx=(8, 4))
        ttk.Label(self.water_row, text="%", style="Sub.TLabel").pack(side="left")
        ttk.Button(self.water_row, text=RANDOM_GLYPH, width=3, style="Dice.TButton",
                   command=lambda: self.water_percent.set("")).pack(side="left", padx=6)

        self.difficulty_row = self._seg_field(box, tr(self.language, "difficulty"),
                                              self.difficulty, [
            ("auto", RANDOM_GLYPH)] + [(str(k), self._difficulty_label(k))
                               for k in sorted(DIFFICULTY_LABELS)], wrap=6)
        self._sync_water_state()
        self._entry_field(box, tr(self.language, "title"), self.title_var)
        self._entry_field(box, tr(self.language, "description"), self.description)
        self._entry_field(box, tr(self.language, "notes"), self.notes)

        # Seed with a shuffle button.
        seed_row = ttk.Frame(box)
        seed_row.pack(fill="x", pady=3)
        ttk.Label(seed_row, text=tr(self.language, "seed")).pack(side="left")
        ttk.Entry(seed_row, textvariable=self.seed_var, width=16).pack(
            side="left", padx=(8, 4))
        ttk.Button(seed_row, text=RANDOM_GLYPH, width=3, style="Dice.TButton",
                   command=self._roll_seed).pack(side="left")

        # ---- template gallery -------------------------------------------
        box = Section(s, tr(self.language, "template"))
        box.pack(fill="x", pady=(0, 10))
        self.gallery_holder = ttk.Frame(box)
        self.gallery_holder.pack(anchor="w")
        self.gallery = TemplateGallery(self.gallery_holder, self)
        self.gallery.pack(anchor="w")
        buttons = ttk.Frame(box)
        buttons.pack(fill="x", pady=(6, 0))
        ttk.Button(buttons, text=f"{PENCIL} {tr(self.language, 'new_template')}",
                   style="Symbol.TButton",
                   command=lambda: TemplateEditor(self, self)).pack(side="left")
        self.edit_template_button = ttk.Button(
            buttons, text=tr(self.language, "edit_template"),
            command=self.edit_selected_template)
        self.edit_template_button.pack(side="left", padx=8)
        self.delete_template_button = ttk.Button(
            buttons, text=tr(self.language, "delete_template"),
            command=self.delete_selected_template)
        self.delete_template_button.pack(side="left")
        self._sync_template_buttons()

        # ---- players -----------------------------------------------------
        box = Section(s, tr(self.language, "players_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "faction_mode"), self.faction_mode, [
            ("random_town", tr(self.language, "faction_random_town")),
            ("concrete", tr(self.language, "faction_concrete")),
        ], wrap=2)
        if self.map_mode.get() != "single_hero":
            self._seg_field(box, tr(self.language, "towns_per_player"),
                            self.town_count, [
                                ("random", RANDOM_GLYPH)]
                            + [(str(n), str(n)) for n in range(1, 5)],
                            wrap=5)
        self._seg_field(box, tr(self.language, "hero_level"),
                        self.hero_level_mode, [
                            ("fixed", tr(self.language, "hero_level_fixed")),
                            ("random", tr(self.language, "hero_level_random")),
                        ], wrap=2)
        self._seg_field(box, tr(self.language, "player_count"), self.player_count, [
            ("random", RANDOM_GLYPH)] + [(str(n), str(n)) for n in range(1, 7)],
            wrap=7, command=self._refresh_players)
        self.players_container = ttk.Frame(box)
        self.players_container.pack(fill="x", pady=(6, 0))
        self._refresh_players()

        # ---- content -----------------------------------------------------
        self._build_content(s)

    def _build_arena_settings(self, s):
        box = Section(s, tr(self.language, "map_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "map_size"), self.size, [
            ("random", RANDOM_GLYPH)] + [(k, self._size_label(k)) for k in SIZES], wrap=5)
        self._seg_field(box, tr(self.language, "difficulty"), self.difficulty, [
            ("auto", RANDOM_GLYPH)] + [(str(k), self._difficulty_label(k))
                               for k in sorted(DIFFICULTY_LABELS)], wrap=6)
        self._entry_field(box, tr(self.language, "title"), self.title_var)
        self._entry_field(box, tr(self.language, "description"), self.description)
        self._entry_field(box, tr(self.language, "notes"), self.notes)
        seed_row = ttk.Frame(box)
        seed_row.pack(fill="x", pady=3)
        ttk.Label(seed_row, text=tr(self.language, "seed")).pack(side="left")
        ttk.Entry(seed_row, textvariable=self.seed_var, width=16).pack(
            side="left", padx=(8, 4))
        ttk.Button(seed_row, text=RANDOM_GLYPH, width=3, style="Dice.TButton",
                   command=self._roll_seed).pack(side="left")
        self._build_content(s)

    def _build_content(self, s):
        box = Section(s, tr(self.language, "content_section"))
        box.pack(fill="x", pady=(0, 10))
        self._seg_field(box, tr(self.language, "generator_mode"),
                        self.generator_mode, [
                            (k, MODE_LABELS[k][_idx(self.language)])
                            for k in ("balanced", "fun")], wrap=2)
        self._seg_field(box, tr(self.language, "monster_strength"),
                        self.monster_strength, [
                            (key, (RANDOM_GLYPH if label == RANDOM_GLYPH
                                   else tr(self.language, label)))
                            for key, label in MONSTER_SCALE
                        ], wrap=5)
        self._seg_field(box, tr(self.language, "decoration"), self.decoration, [
            ("none", tr(self.language, "deco_none")),
            ("sparse", tr(self.language, "deco_sparse")),
            ("normal", tr(self.language, "deco_normal")),
            ("dense", tr(self.language, "deco_dense")),
        ], wrap=4)
        ttk.Checkbutton(box, text=tr(self.language, "events"),
                        variable=self.events).pack(anchor="w", pady=2)
        if not self.map_mode.get() == "arena":
            ttk.Checkbutton(box, text=tr(self.language, "start_mines"),
                            variable=self.start_mines).pack(anchor="w", pady=2)

    def _build_output(self, s):
        box = Section(s, tr(self.language, "output_section"))
        box.pack(fill="x", pady=(0, 10))
        self._path_field(box, tr(self.language, "game_dir"), self.game_dir,
                         self._browse_game)
        self._path_field(box, tr(self.language, "output_dir"), self.output_dir,
                         self._browse_output)
        self._entry_field(box, tr(self.language, "filename"), self.filename)

    # -- small field helpers ---------------------------------------------
    def _seg_field(self, parent, label, variable, options, *, wrap=0, command=None):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=label, width=20).pack(side="left", anchor="n")
        Segmented(row, variable, options, wrap=wrap, command=command,
                  small=True).pack(side="left", anchor="w")
        return row

    def _entry_field(self, parent, label, variable, width=34):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=label, width=20).pack(side="left")
        ttk.Entry(row, textvariable=variable, width=width).pack(
            side="left", fill="x", expand=True)

    def _path_field(self, parent, label, variable, command):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=label, width=20).pack(side="left")
        ttk.Entry(row, textvariable=variable).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text=tr(self.language, "browse"),
                   command=command).pack(side="left", padx=(6, 0))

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
                            ], wrap=2, command=self._refresh_players)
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
        top.pack(fill="x", pady=(0, 4))
        swatch = tk.Label(top, width=2, relief="flat")
        swatch.pack(side="left")
        human = tk.BooleanVar(value=bool(state.get("human")))
        ttk.Checkbutton(top, text=tr(self.language, "human"), variable=human,
                        command=lambda s=slot, v=human: self._set_player(s, "human", v.get())
                        ).pack(side="left", padx=(10, 16))
        if self.map_mode.get() != "single_hero":
            ttk.Label(top, text=tr(self.language, "towns") + ":").pack(side="left")
            towns_var = tk.StringVar(value=str(state.get("towns", "random")))
            Segmented(top, towns_var, [("random", RANDOM_GLYPH)] +
                      [(str(n), str(n)) for n in range(1, 5)],
                      small=True,
                      command=lambda s=slot, v=towns_var: self._set_player(s, "towns", v.get())
                      ).pack(side="left", padx=(6, 0))

        color_row = ttk.Frame(card)
        color_row.pack(fill="x", pady=2)
        ttk.Label(color_row, text=tr(self.language, "color"),
                  width=10).pack(side="left")
        picker = ttk.Frame(color_row)
        picker.pack(side="left")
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
                else tr(self.language, "random"))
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
            wrap.pack(side="left", padx=(0, 2))
            tk.Button(wrap, text=text, width=3, height=1, bd=0, relief="flat",
                      bg=bg or PANEL_LIGHT, fg=fg,
                      activebackground=GOLD, activeforeground=BG,
                      highlightthickness=0, cursor="hand2",
                      font=font or _font(9),
                      command=lambda k=key: choose(k)).pack()
            frames[key] = wrap

        add_option("random", RANDOM_GLYPH, fg=GOLD, font=_symbol_font(11, True))
        for c in range(6):
            add_option(str(c), "", bg=PLAYER_COLORS[c], fg=BG)
        paint()

        faction_row = ttk.Frame(card)
        faction_row.pack(fill="x", pady=2)
        ttk.Label(faction_row, text=tr(self.language, "faction"),
                  width=10).pack(side="left")
        faction_var = tk.StringVar(value=state.get("faction", "random"))
        Segmented(faction_row, faction_var, [("random", RANDOM_GLYPH)] + [
            (f, h4map.FACTION_SHORT[f][_idx(self.language)])
            for f in FACTION_CHOICES if f != "random"
        ], small=True, wrap=4,
            command=lambda s=slot, v=faction_var: self._set_player(s, "faction", v.get())
        ).pack(side="left")

        class_row = ttk.Frame(card)
        class_row.pack(fill="x", pady=2)
        ttk.Label(class_row, text=tr(self.language, "hero_class"),
                  width=10).pack(side="left", anchor="n")
        class_var = tk.StringVar(value=state.get("hero_class", "random"))
        Segmented(class_row, class_var, [("random", RANDOM_GLYPH)] + [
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
            return tr(self.language, "random")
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
        self.canvas = tk.Canvas(box, bg=FIELD, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._redraw_preview())
        self.canvas.bind("<Button-1>", self._on_preview_click)
        self.canvas.bind("<Button-3>", self._on_preview_right_click)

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
        keys = [k for k in TEMPLATE_LABELS if k != "custom"]
        keys += [f"custom:{i}" for i in range(len(self.custom_templates))]
        keys.append("__new__")
        return keys

    def gallery_label(self, key: str) -> str:
        if key == "random":
            return RANDOM_GLYPH
        if key == "__new__":
            return tr(self.language, "new_template")
        if key.startswith("custom:"):
            idx = int(key.split(":")[1])
            return self.custom_templates[idx].get("name", "?")
        return TEMPLATE_LABELS.get(key, (key, key))[_idx(self.language)]

    def gallery_points(self, key: str) -> list[tuple[float, float]]:
        if key == "__new__":
            return []
        if key == "custom":
            return list(self.custom_points)
        if key.startswith("custom:"):
            idx = int(key.split(":")[1])
            return [tuple(p) for p in self.custom_templates[idx]["points"]]
        return preview_points(key, 4)

    def select_template(self, key: str):
        if key == "__new__":
            TemplateEditor(self, self)
            return
        self.template.set(key)
        if getattr(self, "gallery", None):
            self.gallery.refresh()
        self._sync_template_buttons()
        self._redraw_preview()

    def _refresh_gallery(self):
        if not getattr(self, "gallery_holder", None):
            return
        if getattr(self, "gallery", None):
            self.gallery.destroy()
        self.gallery = TemplateGallery(self.gallery_holder, self)
        self.gallery.pack(anchor="w")
        self._sync_template_buttons()

    def _selected_points(self) -> list[tuple[float, float]]:
        key = self.template.get()
        if key == "custom":
            return list(self.custom_points)
        if key.startswith("custom:"):
            try:
                idx = int(key.split(":")[1])
                return [tuple(p) for p in self.custom_templates[idx]["points"]]
            except Exception:
                return []
        return []

    def _set_selected_points(self, points: list[tuple[float, float]]):
        key = self.template.get()
        points = points[:6]
        if key == "custom":
            self.custom_points = points
        elif key.startswith("custom:"):
            try:
                idx = int(key.split(":")[1])
                self.custom_templates[idx]["points"] = points
                self._save_custom_templates()
            except Exception:
                pass
        if getattr(self, "gallery", None):
            self.gallery.refresh()
        self._redraw_preview()

    def _sync_template_buttons(self):
        if not getattr(self, "edit_template_button", None):
            return
        key = self.template.get()
        is_custom = key.startswith("custom:")
        state = "normal" if is_custom else "disabled"
        self.edit_template_button.configure(state=state)
        self.delete_template_button.configure(state=state)

    def edit_selected_template(self):
        key = self.template.get()
        if key.startswith("custom:"):
            TemplateEditor(self, self, int(key.split(":")[1]))

    def delete_selected_template(self):
        key = self.template.get()
        if not key.startswith("custom:"):
            return
        idx = int(key.split(":")[1])
        name = self.custom_templates[idx].get("name", "")
        if not messagebox.askyesno(
                tr(self.language, "delete_template"),
                tr(self.language, "template_delete_confirm").format(name=name)):
            return
        self.delete_custom_template(idx)

    def save_custom_template(self, index, name, points):
        item = {"name": name, "points": [[float(x), float(y)] for x, y in points]}
        if index is None:
            self.custom_templates.append(item)
            index = len(self.custom_templates) - 1
        else:
            self.custom_templates[index] = item
        self._save_custom_templates()
        self.template.set(f"custom:{index}")
        self.log(tr(self.language, "template_saved"))
        self._refresh_gallery()
        self._redraw_preview()

    def delete_custom_template(self, index):
        if 0 <= index < len(self.custom_templates):
            self.custom_templates.pop(index)
            self._save_custom_templates()
        self.template.set("random")
        self._refresh_gallery()
        self._redraw_preview()

    def _save_custom_templates(self):
        self.settings["custom_templates"] = [
            {"name": t["name"], "points": [[float(x), float(y)] for x, y in t["points"]]}
            for t in self.custom_templates
        ]
        try:
            save_json(settings_path(), self.settings)
        except Exception:
            pass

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
        enabled = self.water.get() == "percent"
        if enabled:
            self.water_spin.configure(state="normal")
            if not self.water_row.winfo_manager():
                before = getattr(self, "difficulty_row", None)
                if before is not None:
                    self.water_row.pack(fill="x", pady=(2, 4), before=before)
                else:
                    self.water_row.pack(fill="x", pady=(2, 4))
        else:
            self.water_spin.configure(state="disabled")
            self.water_row.pack_forget()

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
                    human=bool(state.get("human", slot == 0)),
                    faction=state.get("faction", "random"),
                    towns=state.get("towns", "1"),
                    hero_class=state.get("hero_class", "random"),
                    hero_name=state.get("hero_name", ""),
                ))
            if players:
                human_count = sum(1 for p in players if p.human)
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

        template_key = self.template.get()
        custom_positions = None
        if playable and template_key.startswith("custom"):
            points = self._selected_points()
            if points:
                custom_positions = [[float(x), float(y)] for x, y in points]
            template = "custom"
        elif playable:
            template = template_key
        else:
            template = "random"

        water = self.water.get()
        if water == "percent":
            raw = self.water_percent.get().strip()
            water_percent = "random" if not raw else int(raw)
        else:
            water_percent = None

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
            custom_positions_norm=custom_positions,
            town_count=("random" if self.town_count.get() == "random"
                        else int(self.town_count.get())),
            map_mode=mode,
            hero_level_mode=self.hero_level_mode.get(),
            start_mines=bool(self.start_mines.get()),
            generator_mode=self.generator_mode.get(),
            events=bool(self.events.get()),
            protect_events=True,
            monster_strength=monster_strength,
            decoration=self.decoration.get(),
            title=self.title_var.get().strip(),
            filename=self.filename.get().strip(),
            description=self.description.get().strip(),
            notes=self.notes.get().strip(),
        )

    # -- generation -------------------------------------------------------
    def start_generation(self):
        if self.worker and self.worker.is_alive():
            return
        if not self.title_var.get().strip():
            messagebox.showerror(tr(self.language, "error"),
                                 tr(self.language, "title_required"))
            return
        if not self.filename.get().strip():
            messagebox.showerror(tr(self.language, "error"),
                                 tr(self.language, "filename_required"))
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
                result = generate(
                    cfg, game_dir=game, output_path=out_path,
                    app_data_dir=app_data_dir(), seed=seed, catalog=catalog,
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
                    else:
                        self.log(tr(self.language, "game_not_found"))
                elif kind == "catalog":
                    _, a, b = item
                    self.status.configure(
                        text=f"{tr(self.language, 'catalog_status')} {a}/{b}")
                elif kind == "catalog_obj":
                    self.catalog = item[1]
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
        out_dir = self._ensure_output()
        base = self.filename.get().strip()
        if not base:
            messagebox.showerror(tr(self.language, "error"),
                                 tr(self.language, "filename_required"))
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
        if not hasattr(self, "canvas"):
            return
        if self.hide_preview.get():
            self.canvas.delete("all")
            self.canvas.create_text(
                max(100, self.canvas.winfo_width() // 2),
                max(100, self.canvas.winfo_height() // 2),
                text=tr(self.language, "preview_hidden"), fill=MUTED,
                font=_font(12), width=max(140, self.canvas.winfo_width() - 40),
                justify="center")
            return
        data = self.map_data
        if data is None:
            self.canvas.delete("all")
            self.canvas.create_text(
                max(100, self.canvas.winfo_width() // 2),
                max(100, self.canvas.winfo_height() // 2),
                text=tr(self.language, "no_preview"), fill=MUTED, font=_font(12))
            return
        w = max(200, self.canvas.winfo_width())
        h = max(150, self.canvas.winfo_height())
        self.canvas.delete("all")
        size = data["size"]
        rows = h4map.row_ranges(size)
        # The map is a diamond in (x, y), so its bounding box is only half the
        # tile count in each direction.  Compensate so the preview fills the
        # panel instead of sitting in the middle at half size.
        tw = 2.0 * max(1.0, w - 16) / size
        th = 2.0 * max(1.0, h - 16) / size
        tw = th = max(2.0, min(tw, th))
        cx, cy = w / 2, h / 2
        offset = size / 2 - 0.5
        per = sum(e - s for s, e in rows)
        row_start = []
        acc = 0
        for s, e in rows:
            row_start.append(acc)
            acc += e - s
        tiles = data["tiles"]
        for level in range(data["levels"]):
            if level != 0:
                continue
            base = level * per
            for x, (s, e) in enumerate(rows):
                for y in range(s, e):
                    tile = tiles[base + row_start[x] + (y - s)]
                    color = TERRAIN_COLORS.get(tile["terrain"], "#333333")
                    sx = cx + (y - offset) * tw / 2 - (x - offset) * tw / 2
                    sy = cy + (y - offset) * th / 2 + (x - offset) * th / 2
                    self.canvas.create_polygon(
                        sx, sy - th / 2, sx + tw / 2, sy,
                        sx, sy + th / 2, sx - tw / 2, sy,
                        fill=color, outline=color)
        # Editor-style square map frame around the isometric tiles.
        half_w = size * tw / 4.0
        half_h = size * th / 4.0
        self.canvas.create_rectangle(
            cx - half_w, cy - half_h, cx + half_w, cy + half_h,
            outline=GOLD_DARK, width=2)
        for o in data["objects"]:
            ox, oy, level = o["x"], o["y"], o["level"]
            if level != 0:
                continue
            sx = cx + (oy - offset) * tw / 2 - (ox - offset) * tw / 2
            sy = cy + (oy - offset) * th / 2 + (ox - offset) * th / 2
            t = o["type"]
            if t in ("town", "random_town"):
                color = (PLAYER_COLORS[o.get("owner") or 0]
                         if (o.get("owner") is not None and o.get("owner") < 6)
                         else "#cbb06a")
                r = max(2.5, tw * 0.45)
                self.canvas.create_polygon(
                    sx, sy - r, sx + r, sy, sx, sy + r, sx - r, sy,
                    fill=color, outline="#0d0a07")
            elif t == "__army__":
                if any(st[0] == "hero" for st in o.get("army", [])):
                    color = (PLAYER_COLORS[o.get("owner") or 0]
                             if (o.get("owner") is not None and o.get("owner") < 6)
                             else "#e0d2a0")
                    r = max(1.5, tw * 0.28)
                    self.canvas.create_oval(sx - r, sy - r, sx + r, sy + r,
                                            fill=color, outline="")
            elif t in ("mine", "mine_wood", "mine_ore"):
                r = max(1.0, tw * 0.2)
                self.canvas.create_polygon(
                    sx, sy - r * 2, sx + r * 2, sy, sx, sy + r * 2, sx - r * 2, sy,
                    fill="#8d8d8d", outline="")
        self.canvas.configure(scrollregion=(0, 0, w, h))
        if self.template.get().startswith("custom"):
            for i, (fx, fy) in enumerate(self._selected_points()):
                x, y = visual_to_storage(fx, fy, size)
                sx = cx + (y - offset) * tw / 2 - (x - offset) * tw / 2
                sy = cy + (y - offset) * th / 2 + (x - offset) * th / 2
                r = max(4, tw * 0.6)
                self.canvas.create_line(sx - r, sy, sx + r, sy,
                                        fill="#ffffff", width=2)
                self.canvas.create_line(sx, sy - r, sx, sy + r,
                                        fill="#ffffff", width=2)
                self.canvas.create_text(sx, sy - r - 6, text=str(i + 1),
                                        fill="#ffffff", font=_font(9, True))

    def _preview_geometry(self, data):
        w = max(200, self.canvas.winfo_width())
        h = max(150, self.canvas.winfo_height())
        size = data["size"]
        tw = 2.0 * max(1.0, w - 16) / size
        th = 2.0 * max(1.0, h - 16) / size
        side = max(2.0, min(tw, th))
        return w, h, side, side, size / 2 - 0.5, w / 2, h / 2

    def _tile_at(self, data, x, y, level=0):
        if not (0 <= x < data["size"] and 0 <= y < data["size"]):
            return None
        rows = h4map.row_ranges(data["size"])
        start, end = rows[x]
        if not (start <= y < end):
            return None
        per = sum(e - s for s, e in rows)
        offset = sum(rows[i][1] - rows[i][0] for i in range(x)) + (y - start)
        return data["tiles"][level * per + offset]

    def _on_preview_click(self, event):
        data = self.map_data
        if data is None or not self.template.get().startswith("custom"):
            return
        w, h, tw, th, off, cx, cy = self._preview_geometry(data)
        u = (event.x - cx) / max(tw, 1e-6) + (event.y - cy) / max(th, 1e-6)
        v = (event.y - cy) / max(th, 1e-6) - (event.x - cx) / max(tw, 1e-6)
        x, y = int(round(v + off)), int(round(u + off))
        best = None
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                tile = self._tile_at(data, x + dx, y + dy)
                if tile and tile["terrain"] != h4map.WATER_TERRAIN:
                    d = dx * dx + dy * dy
                    if best is None or d < best[0]:
                        best = (d, x + dx, y + dy)
        if best is None:
            return
        _, px, py = best
        u, v = storage_to_visual(px, py, data["size"])
        point = (round(u, 4), round(v, 4))
        points = self._selected_points()
        if point in points:
            return
        if len(points) >= 6:
            points.pop(0)
        points.append(point)
        self._set_selected_points(points)

    def _on_preview_right_click(self, _event):
        if not self.template.get().startswith("custom"):
            return
        points = self._selected_points()
        if points:
            points.pop()
            self._set_selected_points(points)

    # -- misc -------------------------------------------------------------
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
