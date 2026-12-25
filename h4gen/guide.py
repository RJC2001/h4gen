"""The window that shows what a mission hut may hold, with the game's pictures."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import names
from .arena import creature_label
from .data import CREATURE_NAMES, load_creature_costs, load_creature_stats
from .extras import HIRE_DAYS, HIRE_FEE, PRICES
from .gui import (BG, GOLD, PANEL, PANEL_LIGHT, PARCHMENT, MUTED, ScrollFrame,
                  Section, Tip, _font, _idx, dark_title)
from .i18n import tr
from .objects import MISSION_HUT_TERRAINS, MISSION_HUTS, fight_size

HUT_NAMES = {
    "igloo": ("Igloo", "Igloo"), "mushroom": ("Giant mushroom", "Wielki grzyb"),
    "desolate": ("Crystal rock", "Skała z kryształami"), "obsidian": ("Obsidian rock", "Obsydianowa skała"),
    "farmhouse": ("Farm", "Gospodarstwo"), "normalhouse": ("Cottage with a chimney", "Domek z kominem"),
    "house": ("Cottage", "Domek"), "dillapidated house": ("Ruined cottage", "Zrujnowany domek"),
    "mansion": ("Mansion", "Dwór"), "shop": ("Tall house", "Piętrowy dom"), "cave": ("Cave", "Jaskinia"),
    "earthy": ("Clay hut under leaves", "Gliniana chata pod liśćmi"), "bone": ("Bone hut", "Chata z kości"),
    "evil temple": ("Dark temple", "Mroczna świątynia"), "sun_temple": ("Sun temple", "Świątynia słońca"),
    "point of power": ("Tower of light", "Wieża światła"), "houseboat": ("Houseboat", "Chata na wodzie"),
}
GROUNDS = {1: "biome_grass", 2: "biome_rough", 3: "biome_swamp", 4: "biome_volcanic",
           5: "biome_snow", 6: "biome_sand", 7: "biome_dirt", 8: "level_underground"}
# Picture of each kind of mission and reward: (entry of the game, layer).
SIGNS = {
    "hut_fight": ("layers.icons.skills.combat.52.h4d", "combat"),
    "hut_creatures": ("layers.icons.skills.tactics.52.h4d", "leadership"),
    "hut_goods": ("layers.icons.materials.64.h4d", "wood"),
    "hut_hunt": ("layers.icons.skills.combat.52.h4d", "archery"),
    "hut_level": ("layers.icons.skills.nobility.52.h4d", "nobility"),
    "hut_hire": ("layers.icons.skills.nobility.52.h4d", "diplomacy"),
    "hut_shop": ("layers.icons.skills.nobility.52.h4d", "estates"),
    "reward_units": ("layers.icons.creatures.52.h4d", "champion"),
    "reward_artifact": ("layers.icons.artifacts.weapon.h4d", "axe_of_legends"),
    "reward_resources": ("layers.icons.materials.64.h4d", "gold"),
    "reward_experience": ("layers.icons.stats.44.h4d", "experience"),
    "reward_bonus": ("layers.icons.stats.44.h4d", "damage"),
}
MATERIALS = ("gold", "wood", "ore", "crystal", "sulfur", "mercury", "gems")


def _span(numbers) -> str:
    low, high = min(numbers), max(numbers)
    return str(low) if low == high else f"{low}\u2013{high}"


def fights(hut: str, strength: float, stats: dict) -> list[tuple[str, str, str, str]]:
    """``(guards, how many, reward, how many)`` of every pair of a hut."""
    out = []
    for guard, prize in MISSION_HUTS[hut]["fights"]:
        sizes = [fight_size(guard, prize, n, strength, stats) for n in (1, 2, 3, 4)
                 ] if guard in stats and prize in stats else []
        out.append((guard, _span([a for a, _ in sizes]) if sizes else "",
                    prize, _span([b for _, b in sizes]) if sizes else ""))
    return out


def hires(hut: str, costs: dict) -> list[tuple[str, int, dict[int, str], int]]:
    """``(creature, how many, {material: amount}, days until the next group)``."""
    out = []
    for name in MISSION_HUTS[hut]["hires"]:
        if name not in costs:
            out.append((name, 0, {}, 7))
            continue
        growth, one = costs[name]
        if name in PRICES:
            price = {k: str(v) for k, v in PRICES[name].items()}
        else:
            price = {k: str(v * growth) for k, v in one.items()}
            price[0] = _span([round(one.get(0, 0) * growth * fee / 25) * 25 for fee in HIRE_FEE])
        out.append((name, growth, price, HIRE_DAYS.get(name, 7)))
    return out


class HutGuide(tk.Toplevel):
    def __init__(self, app, strength: float = 1.0):
        super().__init__(app, bg=BG)
        self.withdraw()
        self.app, self.strength, self.language = app, strength, app.language
        self.title(tr(self.language, "guide_title"))
        game = app.game_dir.get()
        self.stats = load_creature_stats(game) if game else {}
        self.costs = load_creature_costs(game) if game else {}
        width, height = min(1180, self.winfo_screenwidth() - 80), min(760, self.winfo_screenheight() - 120)
        self.geometry(f"{width}x{height}+{app.winfo_rootx() + 40}+{max(0, app.winfo_rooty() + 10)}")
        self.minsize(900, 420)
        self.transient(app)
        self.bind("<Escape>", self._close)
        self.chosen = None                 # a hut, or None for the rules
        self.tiles: dict[str | None, tuple] = {}
        self._build_huts(ttk.Frame(self, padding=(14, 12, 4, 10)))
        self.holder = ttk.Frame(self, padding=(10, 12, 6, 10))
        self.holder.pack(side="left", fill="both", expand=True)
        self._show()
        self.deiconify()
        dark_title(self)
        self.focus_set()

    def _close(self, _event=None):
        self.destroy()
        return "break"               # the main window closes on Escape as well

    def _build_huts(self, box):
        """Every hut to click on; the first tile holds the rules."""
        box.pack(side="left", fill="y")
        for i, look in enumerate((None, *MISSION_HUTS)):
            tile = tk.Frame(box, bg=PANEL, padx=2, pady=2)
            tile.grid(row=i // 3, column=i % 3, padx=(0, 4), pady=(0, 4), sticky="nsew")
            word = tr(self.language, "guide_all") if look is None else HUT_NAMES[look][_idx(self.language)]
            image = look and self.app.picture("hut", f"seer's hut.{look}", 72)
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
        scroll = ScrollFrame(self.holder)
        scroll.pack(fill="both", expand=True)
        page = ttk.Frame(scroll.inner)
        page.pack(fill="both", expand=True, padx=(0, 10))
        if not self.app.pictures():
            self._note(page, "guide_no_game")
        if self.chosen is None:
            self._overview(page)
        else:
            self._hut(page, self.chosen)

    # -- pieces -----------------------------------------------------------
    def _note(self, parent, key: str):
        ttk.Label(parent, text=tr(self.language, key), style="Sub.TLabel", wraplength=640,
                  justify="left").pack(anchor="w", pady=(0, 8))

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

    def _overview(self, page):
        self._note(page, "guide_intro")
        for title, keys in (("guide_missions", [k for k in SIGNS if k.startswith("hut_")]),
                            ("guide_rewards", [k for k in SIGNS if k.startswith("reward_")])):
            box = self._section(page, title)
            for key in keys:
                row = ttk.Frame(box)
                row.pack(fill="x", pady=4)
                self._image(row, self.app.picture("png", *SIGNS[key], 48), 52).pack(side="left", anchor="n")
                words = ttk.Frame(row)
                words.pack(side="left", padx=(12, 0), fill="x", expand=True)
                ttk.Label(words, text=tr(self.language, key), style="Heading.TLabel").pack(anchor="w")
                ttk.Label(words, text=tr(self.language, f"guide_{key}"), wraplength=560,
                          justify="left").pack(anchor="w")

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
        ttk.Label(words, text=tr(lang, "guide_at_sea" if look == "houseboat" else "guide_also"),
                  style="Sub.TLabel", wraplength=430, justify="left").pack(anchor="w", pady=(4, 0))

        box = self._section(page, "guide_fights")
        self._note(box, "guide_fights_hint")
        grid = ttk.Frame(box)
        grid.pack(anchor="w")
        for i, (guard, guards, prize, given) in enumerate(fights(look, self.strength, self.stats)):
            card = tk.Frame(grid, bg=PANEL, padx=8, pady=6)
            card.grid(row=i // 2, column=i % 2, padx=(0, 8), pady=(0, 8), sticky="ew")
            self._creature(card, guard, guards).pack(side="left")
            tk.Label(card, text="\u27a4", bg=PANEL, fg=GOLD, font=("Segoe UI Symbol", 16)).pack(
                side="left", padx=4)
            self._creature(card, prize, given).pack(side="left")

        box = self._section(page, "guide_hires")
        self._note(box, "guide_hires_hint")
        grid = ttk.Frame(box)
        grid.pack(anchor="w")
        for i, (name, count, price, days) in enumerate(hires(look, self.costs)):
            card = tk.Frame(grid, bg=PANEL, padx=8, pady=6)
            card.grid(row=i // 2, column=i % 2, padx=(0, 8), pady=(0, 8), sticky="ew")
            self._creature(card, name, str(count) if count else "").pack(side="left")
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
            if days != 7:
                tk.Label(cost, text=tr(lang, "guide_days").format(days=days), bg=PANEL, fg=MUTED,
                         font=_font(9)).pack(anchor="w")

    def _creature(self, parent, name: str, count: str):
        """Icon, name and number of a creature, always as wide."""
        box = tk.Frame(parent, bg=PANEL, width=176, height=64)
        box.pack_propagate(False)
        self._image(box, self.app.picture("creature", name, 52), 56, PANEL).pack(side="left")
        words = tk.Frame(box, bg=PANEL)
        words.pack(side="left", padx=(8, 0))
        tk.Label(words, text=creature_label(CREATURE_NAMES.index(name), self.language), bg=PANEL,
                 fg=PARCHMENT, font=_font(10), wraplength=108, justify="left").pack(anchor="w")
        if count:
            tk.Label(words, text=count, bg=PANEL, fg=GOLD, font=_font(11, True)).pack(anchor="w")
        return box
