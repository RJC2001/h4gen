"""The windows behind the scrolls: what the huts, gates and finds may hold, with
the game's pictures."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont, ttk

from . import names
from .arena import creature_label
from .config import BOX_KINDS, GATE_TASKS, HUT_KINDS, HUT_REWARDS
from .data import CREATURE_NAMES, load_creature_costs, load_creature_stats
from .extras import game_range, hire_price, hire_range
from .gui import (BG, GOLD, PANEL, PANEL_LIGHT, PARCHMENT, MUTED, ScrollFrame,
                  Section, Tip, _font, _idx, dark_title)
from .i18n import tr
from .objects import MISSION_HUT_TERRAINS, MISSION_HUTS, fight_size, hut_hires

HUT_NAMES = {
    "igloo": ("Igloo", "Igloo"), "mushroom": ("Giant mushroom", "Wielki grzyb"),
    "desolate": ("Rock hermitage", "Skalna pustelnia"), "obsidian": ("Obsidian rock", "Obsydianowa skała"),
    "farmhouse": ("Farm", "Gospodarstwo"), "normalhouse": ("Forester's lodge", "Leśniczówka"),
    "house": ("Cottage", "Chałupa"), "dillapidated house": ("Ruin", "Rudera"),
    "mansion": ("Mansion", "Dwór"), "shop": ("Workshop", "Warsztat"), "cave": ("Cave", "Jaskinia"),
    "earthy": ("Mud hut", "Lepianka"), "bone": ("Bone lair", "Kościane leże"),
    "evil temple": ("Dark temple", "Mroczna świątynia"), "sun_temple": ("Sun temple", "Świątynia słońca"),
    "point of power": ("Mage's tower", "Wieża maga"), "houseboat": ("House on the water", "Dom na wodzie"),
}
GROUNDS = {1: "biome_grass", 2: "biome_rough", 3: "biome_swamp", 4: "biome_volcanic",
           5: "biome_snow", 6: "biome_sand", 7: "biome_dirt", 8: "level_underground"}
NAME = 122                          # pixels for the name of a creature
CARD = 400                          # width of a guard and its prize
# Picture of each kind of mission and reward, all from the game's skills so that
# they look alike: (branch, skill).
SIGNS = {name: (f"layers.icons.skills.{branch}.52.h4d", skill) for name, branch, skill in (
    ("hut_fight", "combat", "combat"),
    ("hut_hunt", "combat", "archery"),
    ("hut_creatures", "tactics", "leadership"),
    ("hut_tribute", "scouting", "pathfinding"),
    ("hut_goods", "scouting", "seamanship"),
    ("hut_find", "scouting", "scouting"),
    ("hut_level", "nobility", "nobility"),
    ("hut_skill", "order", "enchantment"),
    ("hire_once", "nobility", "diplomacy"),
    ("hire_again", "nature", "nature"),
    ("reward_units", "tactics", "tactics"),
    ("reward_gold", "nobility", "estates"),
    ("reward_resources", "nobility", "mining"),
    ("reward_artifact", "chaos", "conjuration"),
    ("reward_experience", "nature", "meditation"),
    ("reward_attack", "tactics", "offense"),
    ("reward_defence", "tactics", "defense"),
    ("reward_magic", "order", "mind"),
    ("reward_speed", "chaos", "sorcery"),
    ("reward_choice", "scouting", "stealth"),
    ("box_bonus", "combat", "toughness"),
    ("passage_quest", "life", "healing"),
    ("passage_key", "order", "charm"),
    ("passage_garrison", "combat", "resistance"),
    ("passage_castle", "death", "demonology"),
    ("finds_box", "chaos", "pyromancy"),
    ("finds_event", "nature", "summoning"),
    ("gate_wealth", "life", "spirit"),
    ("gate_stores", "nature", "herbalism"),
)}
RULES = "adv_object.artifacts.tomes-books-manuals.parchment.h4d"     # lies open among the huts
# Signs of the tasks of the gates and of what the boxes hold.
GATE_SIGNS = {"toll": "hut_tribute", "wealth": "gate_wealth", "goods": "hut_goods", "stores": "gate_stores",
              "level": "hut_level", "hunt": "hut_hunt"}
BOX_SIGNS = {"gold": "reward_gold", "goods": "reward_resources", "exp": "reward_experience",
             "troops": "reward_units", "artifact": "reward_artifact", "bonus": "box_bonus",
             "choice": "reward_choice", "ambush": "hut_fight"}
# The windows of the gates and the finds: ``{kind: ((heading, ((picture, text key), ...)), ...)}``.
# A picture is a sign of the huts or ``(entry, layer)``.
TASKS = {
    "gates": (
        ("ways", ((("adv_object.miscellaneous.toll gate.h4d", None), "way_gate"),
                  (("adv_object.miscellaneous.quest guard.h4d", None), "way_guard"),
                  (("adv_object.borderguard-bordergate.b gate teal.h4d", None), "way_password"),
                  (("adv_object.borderguard-bordergate.b guard teal.h4d", None), "way_border"),
                  (("adv_object.miscellaneous.garrison.h4d", None), "way_garrison"),
                  (("adv_object.miscellaneous.Dark_Castle.h4d", None), "way_castle"))),
        ("tasks", tuple((GATE_SIGNS[task], f"task_{task}") for task in GATE_TASKS))),
    "finds": (
        ("ways", ((("adv_object.resources.pandoras box.h4d", None), "find_box"),
                  (("layers.button.find_army.h4d", "released"), "find_spot"))),
        ("box_holds", tuple((BOX_SIGNS[kind], f"box_{kind}") for kind in BOX_KINDS)),
        ("spot_holds", (("reward_units", "spot_units"), ("reward_artifact", "spot_artifact"),
                        ("reward_gold", "spot_gold"), ("reward_resources", "spot_goods"),
                        ("reward_experience", "spot_exp"),
                        ("reward_choice", "spot_choice")))),
}

MATERIALS = ("gold", "wood", "ore", "crystal", "sulfur", "mercury", "gems")


def _span(numbers) -> str:
    low, high = min(numbers), max(numbers)
    return str(low) if low == high else f"{low}\u2013{high}"


def _rank(name: str, stats: dict) -> tuple:
    """The weaker first: by level, and by power within it."""
    one = stats.get(name)
    return (one["level"], one["power"]) if one else (9, 0)


def fights(hut: str, strength: float | None, stats: dict) -> list[tuple[str, str, str, str]]:
    """``(guards, how many, reward, how many)`` of every pair of a hut.  Without
    a ``strength`` the game draws the guards, so their number is only about right."""
    out = []
    for guard, prize in sorted(MISSION_HUTS[hut]["fights"], key=lambda p: _rank(p[0], stats)):
        sizes = [fight_size(guard, prize, n, strength or 1.0, stats) for n in (1, 2, 3, 4)
                 ] if guard in stats and prize in stats else []
        guards = [a for a, _ in sizes]
        if guards and not strength:
            guards = game_range(stats[guard], guards[0], guards[-1])
        out.append((guard, ("" if strength else "~") + _span(guards) if guards else "",
                    prize, _span([b for _, b in sizes]) if sizes else ""))
    return out


def hires(hut: str, stats: dict, costs: dict) -> list[tuple[str, str, dict[int, str], int]]:
    """``(creature, how many, {material: amount}, days until the next group or 0)``."""
    out = []
    for name in sorted(hut_hires(hut), key=lambda n: _rank(n, stats)):
        if name not in costs or name not in stats:
            out.append((name, "", {}, 0))
            continue
        low, high, days = hire_range(name, costs, stats)
        prices = [hire_price(name, n, costs) for n in (low, high)]
        out.append((name, _span((low, high)), {k: _span([p[k] for p in prices]) for k in prices[0]}, days))
    return out


class Guide(tk.Toplevel):
    """A window over the main one, with the pieces its pages are made of."""

    def __init__(self, app, title: str, width: int, height: int, least: int):
        super().__init__(app, bg=BG)
        self.withdraw()
        self.app, self.language = app, app.language
        self.title(tr(self.language, title))
        width, height = min(width, self.winfo_screenwidth() - 80), min(height, self.winfo_screenheight() - 120)
        self.geometry(f"{width}x{height}+{app.winfo_rootx() + 40}+{max(0, app.winfo_rooty() + 10)}")
        self.minsize(least, 420)
        self.transient(app)
        self.bind("<Escape>", self._close)

    def _open(self):
        self.deiconify()
        dark_title(self)
        self.focus_set()

    def _close(self, _event=None):
        self.destroy()
        return "break"               # the main window closes on Escape as well

    def _page(self, holder):
        scroll = ScrollFrame(holder)
        scroll.pack(fill="both", expand=True)
        page = ttk.Frame(scroll.inner)
        page.pack(fill="both", expand=True, padx=(0, 10))
        if not self.app.pictures():
            ttk.Label(page, text=tr(self.language, "guide_no_game"), style="Sub.TLabel", wraplength=640,
                      justify="left").pack(anchor="w", pady=(0, 8))
        return page

    def _section(self, page, key: str):
        box = Section(page, tr(self.language, key))
        box.pack(fill="x", pady=(0, 10))
        return box

    def _image(self, parent, image, side: int, bg: str = BG):
        """A picture in a square of its own, empty when there is none."""
        cell = tk.Canvas(parent, width=side, height=side, bg=bg, highlightthickness=0, bd=0)
        if image is not None:
            cell.create_image(side // 2, side // 2, image=image)
        return cell

    def _signs(self, page, title: str, signs, side: int = 48):
        """Pictures in two columns: ``(picture, name, a line about it)``."""
        grid = ttk.Frame(self._section(page, title))
        grid.pack(fill="x")
        grid.columnconfigure((0, 1), weight=1, uniform="half")
        for i, (image, name, line) in enumerate(signs):
            row = ttk.Frame(grid)
            row.grid(row=i // 2, column=i % 2, sticky="new", pady=4)
            self._image(row, self.app.picture("png", *image, side), side + 4).pack(side="left", anchor="n")
            words = ttk.Frame(row)
            words.pack(side="left", padx=(12, 0), fill="x", expand=True)
            ttk.Label(words, text=tr(self.language, name), style="Heading.TLabel").pack(anchor="w")
            ttk.Label(words, text=tr(self.language, line), wraplength=300, justify="left").pack(anchor="w")


class TaskGuide(Guide):
    """What to expect of the gates with a task, or of the boxes and events."""

    def __init__(self, app, kind: str):
        super().__init__(app, f"guide_{kind}", 860, 690, 700)
        holder = ttk.Frame(self, padding=(14, 12, 6, 10))
        holder.pack(fill="both", expand=True)
        page = self._page(holder)
        for title, signs in TASKS[kind]:
            self._signs(page, f"guide_{title}", [
                (SIGNS.get(image, image) if isinstance(image, str) else image, key, f"about_{key}")
                for image, key in signs], 48 if isinstance(signs[0][0], str) else 72)
        self._open()


class HutGuide(Guide):
    def __init__(self, app, strength: float | None = 1.0):
        super().__init__(app, "guide_huts", 1180, 760, 900)
        self.strength = strength
        game = app.game_dir.get()
        self.stats = load_creature_stats(game) if game else {}
        self.costs = load_creature_costs(game) if game else {}
        self.chosen = None                 # a hut, or None for the rules
        self.tiles: dict[str | None, tuple] = {}
        self._build_huts(ttk.Frame(self, padding=(14, 12, 4, 10)))
        self._names = None
        self.holder = ttk.Frame(self, padding=(10, 12, 6, 10))
        self.holder.pack(side="left", fill="both", expand=True)
        self._show()
        self._open()

    def _build_huts(self, box):
        """Every hut to click on; the first tile holds the rules."""
        box.pack(side="left", fill="y")
        for i, look in enumerate((None, *MISSION_HUTS)):
            tile = tk.Frame(box, bg=PANEL, padx=2, pady=2)
            tile.grid(row=i // 3, column=i % 3, padx=(0, 4), pady=(0, 4), sticky="nsew")
            word = tr(self.language, "guide_all") if look is None else HUT_NAMES[look][_idx(self.language)]
            image = (self.app.picture("png", RULES, None, 64) if look is None else
                     self.app.picture("hut", f"seer's hut.{look}", 72))
            face = tk.Label(tile, bg=PANEL, fg=PARCHMENT, cursor="hand2", font=_font(9), wraplength=74)
            if image:
                face.configure(image=image, width=78, height=74)
                Tip(face, word)
            else:
                face.configure(text=word)
            face.pack(fill="both", expand=True)
            face.bind("<Button-1>", lambda e, look=look: self._choose(look))
            self.tiles[look] = (tile, face)

    def _choose(self, look: str | None):
        self.chosen = look
        self._show()

    def _show(self):
        for look, (tile, face) in self.tiles.items():
            tile.configure(bg=GOLD if look == self.chosen else PANEL)
            face.configure(bg=PANEL_LIGHT if look == self.chosen else PANEL)
        for child in self.holder.winfo_children():
            child.destroy()
        page = self._page(self.holder)
        if self.chosen is None:
            self._overview(page)
        else:
            self._hut(page, self.chosen)

    def _overview(self, page):
        for title, start, kinds in (("guide_missions", "hut", HUT_KINDS), ("guide_rewards", "reward", HUT_REWARDS)):
            keys = [f"{start}_{k}" for k in kinds]
            self._signs(page, title, [(SIGNS[k], k, f"guide_{k}") for k in keys])
        self._signs(page, "guide_hires", [(SIGNS[k], k, f"guide_{k}") for k in ("hire_once", "hire_again")])

    def _hut(self, page, look: str):
        lang = self.language
        head = ttk.Frame(page)
        head.pack(fill="x", pady=(0, 10))
        self._image(head, self.app.picture("hut", f"seer's hut.{look}", 130), 136).pack(side="left")
        words = ttk.Frame(head)
        words.pack(side="left", padx=(14, 0))
        ttk.Label(words, text=HUT_NAMES[look][_idx(lang)], style="Title.TLabel").pack(anchor="w")
        grounds = [tr(lang, GROUNDS[g]).lower() for g in MISSION_HUT_TERRAINS.get(look, ()) if g in GROUNDS]
        where = (tr(lang, "guide_sea").lower() if look == "houseboat" else
                 tr(lang, "guide_any_ground") if len(grounds) > 6 else ", ".join(grounds))
        ttk.Label(words, text=tr(lang, "guide_stands").format(where=where)).pack(anchor="w")

        box = self._section(page, "guide_fights")
        grid = ttk.Frame(box)
        grid.pack(anchor="w")
        grid.columnconfigure((0, 1), uniform="card")
        for i, (guard, guards, prize, given) in enumerate(fights(look, self.strength, self.stats)):
            card = tk.Frame(grid, bg=PANEL, padx=8, pady=6)
            card.grid(row=i // 2, column=i % 2, padx=(0, 8), pady=(0, 8), sticky="ew")
            card.pack_propagate(False)
            card.configure(width=CARD, height=76)
            # The arrow stands halfway between the words and the next picture.
            self._creature(card, guard, guards, tight=True).pack(side="left")
            self._creature(card, prize, given).pack(side="right")
            tk.Label(card, text="\u27a4", bg=PANEL, fg=GOLD, font=("Segoe UI Symbol", 16), bd=0,
                     padx=0).pack(expand=True)

        ttk.Label(box, text=tr(lang, "guide_middle"), style="Sub.TLabel").pack(anchor="w")

        box = self._section(page, "guide_hires")
        grid = ttk.Frame(box)
        grid.pack(anchor="w")
        for i, (name, count, price, days) in enumerate(hires(look, self.stats, self.costs)):
            card = tk.Frame(grid, bg=PANEL, padx=8, pady=6)
            card.grid(row=i // 2, column=i % 2, padx=(0, 8), pady=(0, 8), sticky="ew")
            self._creature(card, name, count).pack(side="left")
            cost = tk.Frame(card, bg=PANEL)
            cost.pack(side="left", padx=(6, 0))
            for kind, amount in sorted(price.items()):
                line = tk.Frame(cost, bg=PANEL)
                line.pack(anchor="w")
                icon = self.app.picture("png", "layers.icons.materials.32.h4d", MATERIALS[kind], 22)
                if icon is not None:
                    self._image(line, icon, 24, PANEL).pack(side="left")
                    text = amount
                else:
                    text = names.cost_text(lang, {kind: amount})
                tk.Label(line, text=text, bg=PANEL, fg=PARCHMENT, font=_font(10)).pack(
                    side="left", padx=(4, 0))
            tk.Label(cost, text=tr(lang, "guide_days").format(days=days) if days else tr(lang, "guide_once"),
                     bg=PANEL, fg=GOLD if days else MUTED, font=_font(9)).pack(anchor="w")

    def _name_font(self) -> tuple:
        """One size for all names: the largest that fits the longest in a line."""
        if self._names is None:
            words = [creature_label(CREATURE_NAMES.index(n), self.language)
                     for hut in MISSION_HUTS.values() for pair in hut["fights"] for n in pair]
            for size in (10, 9, 8):
                font = tkfont.Font(self, font=_font(size))
                if max(map(font.measure, words)) <= NAME:
                    break
            self._names = _font(size)
        return self._names

    def _creature(self, parent, name: str, count: str, tight: bool = False):
        """Icon, name and number of a creature, always as wide unless ``tight``."""
        box = tk.Frame(parent, bg=PANEL, width=64 + NAME, height=64)
        box.pack_propagate(tight)
        self._image(box, self.app.picture("creature", name, 52), 56, PANEL).pack(side="left")
        words = tk.Frame(box, bg=PANEL)
        words.pack(side="left", padx=(6, 0))
        tk.Label(words, text=creature_label(CREATURE_NAMES.index(name), self.language), bg=PANEL,
                 fg=PARCHMENT, font=self._name_font()).pack(anchor="w")
        if count:
            tk.Label(words, text=count, bg=PANEL, fg=GOLD, font=_font(11, True)).pack(anchor="w")
        return box
