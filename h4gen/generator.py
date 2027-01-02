"""High-level map generation pipeline.

1. plan zones (:mod:`world`): a home zone per player, neutral zones between
   them, water and caverns, impassable borders with guarded passages;
2. paint terrain in broad regions and store the editor's own transition masks;
3. place towns, heroes and the zone content with fixed per-zone recipes, so
   every player gets the same economy at the same distances;
4. reserve paths from every visitable object, then fill borders and the
   wilderness with decorations that fit the terrain under them;
5. verify that every player can reach every visitable object.
"""

from __future__ import annotations

import itertools
import math
import random
import struct
import time
from collections import Counter, deque
from dataclasses import dataclass

from . import extras, h4map, names, skills
from .biomes import OPEN_AIR, scenery_suits, suits
from .boosts import fill_bare, give_basics, level_boosts
from .pockets import open_pockets, open_tunnels
from .config import GenerationConfig, resolve
from .data import (BOAT_BY_FACTION, CREATURE_NAMES, CREATURES_BY_FACTION_LEVEL, EXPANSION_LEVELS, FEW_MAPS, Catalog,
                   GameMapsError, Template,
                   load_artifact_names, load_or_scan_catalog)
from .heroes import load_heroes
from .h4map import FACTION_BITS, FACTION_KEYS, p8, p16, pi32, ps16
from .knowledge import Knowledge, load_knowledge
from .alliances import shares, spare_towns, supplies, with_troops
from .altars import KNOWN, MIGHT, level_perks, suit_altars, uneven_perks
from .arena import arena_army, hero_classes
from .cavewalls import build_cave_walls
from .doors import open_doors
from .experience import fit_levels
from .guards import thin_guards
from .mines import level_mines, scarce, uneven_mines
from .passages import clear_passages
from .ranges import vary_ranges
from .retreats import retreats
from .reach import GATE_DETOUR, cut_off, idle_gates
from .sailing import open_seas, seas
from .scenery import settle
from .scenes import SCENES, fault, lay_ground, paint, tidy
from .signposts import write_signs
from .startsafety import clear_starts
from .starts import ARMY, cramped, even_army, level_artifacts, level_gems, level_loot, uneven_loot
from .objects import (
    FACTION_WORDS,
    MISSION_HUT_TERRAINS,
    _hero_string_offsets,
    _set_hero_string,
    choose_mission_hut,
    TOWN_BLACKSMITH,
    TOWN_TAVERN,
    hero_loss_event,
    make_quest_barrier,
    set_town_buildings,
    start_buildings,
    town_bans,
    arena_victory_event,
    make_army_object,
    make_town,
    neutral_buildings,
    starting_army,
    player_link,
    with_patrol,
    with_random_link,
)
from .placement import (TOP_ROWS, Occupancy, Placed, diagonal_seals, is_water_model, orth_neighbours, sticks_out,
                        random_monster_raw)
from .world import (FACTION_BIOMES, WATER, LayoutPlan, World, _components, build_passages, build_surface, build_underground, cave_in, closed_homes, curve, disc,
                    shortest_path)
from .h4map import pi16


@dataclass
class GenerationResult:
    path: str
    seed: int
    size: int
    levels: int
    title: str
    player_count: int
    object_count: int
    elapsed: float
    warnings: list[str]


# Hero record class byte (verified against the installed maps).
HERO_CLASS_IDS = {
    "knight": 0, "priest": 1, "lord": 2, "mage": 3, "death_knight": 4,
    "necromancer": 5, "thief": 6, "sorcerer": 7, "archer": 8, "druid": 9,
    "barbarian": 10,
}
FACTION_CLASSES = {
    "life": ("knight", "priest"),
    "order": ("lord", "mage"),
    "death": ("death_knight", "necromancer"),
    "chaos": ("thief", "sorcerer"),
    "nature": ("archer", "druid"),
    "might": ("barbarian",),
}

# Guard level (1..4) of every mine, by its ``major`` type.
MINE_GUARD = {
    "sawmill": 1, "ore_pit": 1, "woodcutters_cottage": 1, "miners_guild": 1,
    "sulfur_mine": 2, "alchemists_lab": 2, "gem_mine": 2, "crystal_mine": 2,
    "gold_mine": 3,
}
# So many layouts are drawn before everybody has to do without a sawmill or
# an ore pit because somebody has no room for one.
MINE_TRIES = 3
# So many have to be as even as they should be.  A small map is drawn in a few
# seconds, so there it is worth trying longer.
TRIES, SMALL_TRIES, SMALL_SIZE = 6, 14, 100
TOWN_TRIES = 5          # layouts drawn to hold all the towns asked for
MORE_TRIES = 6          # and so many more only to have wood and ore by the towns
# Where nobody asked for that much water, too small islands of a small map grow (on
# a larger one the sea would fall apart into lakes, and nobody could sail across):
# from the third layout on by so many percent of the map, down to these.
EBB, LOW_WATER = 3, {"islands": 25, "normal": 5}
# What may stand in for a mine: 10 wood or ore and 500 gold a week instead of
# 14, or 5 of a rare material and 500 gold instead of 7.  By a town it is drawn
# once, the same for every player.  All of them also come as places of their
# own further out (VISITABLE_TYPES, extras.WAYSIDE).
STAND_INS = {"sawmill": "woodcutters_cottage", "ore_pit": "miners_guild",
             "sulfur_mine": "imp_pit", "alchemists_lab": "apprentices_lab",
             "gem_mine": "leprechaun", "crystal_mine": "crystal_garden"}
STAND_IN_HOME, STAND_IN_WILD = 0.15, 0.2
RARE_MINES = ("sulfur_mine", "alchemists_lab", "gem_mine", "crystal_mine")
ARTIFACT_GUARD = {"item": 1, "treasure": 2, "minor": 2, "major": 3, "relic": 4}
# How much stronger each class is than the previous one: a relic is worth
# several majors, so its guard is several times bigger, not one level up.
ARTIFACT_VALUE = {"item": 0.6, "treasure": 1.0, "minor": 1.3, "major": 1.8, "relic": 3.5}
# Approximate weekly growth of a creature of each level (HoMM IV dwellings)
CREATURE_GROWTH = {1: 12, 2: 6, 3: 3, 4: 1.2}
# The number in a random monster is no head count: the game buys creatures for
# four times as much experience (two thirds of that for a start at the lowest
# level, three times that at the highest).  These are the numbers of guards as
# strong as the game makes them itself, read from its saved games.
GUARD_FORCE = {1: 83, 2: 185, 3: 460, 4: 1300}
# The largest guard is twice the smallest, as for most creatures of Heroes III.
GUARD_SPREAD = (0.67, 1.33)
DWELLING_NAME_FIX = {"saytr": "satyr", "devil": "archdevil", "angel": "archangel"}

VISITABLE_TYPES = (
    "shrine", "random_shrine", "school", "teacher", "random_teacher", "fountain",
    "magic_gem", "mana_recharger", "movement_booster", "idol_of_fortune",
    "windmill", "weekly_material_generator", "random_weekly_material_generator",
    "tree_of_knowledge", "sphinx", "arena", "coliseum", "sanctuary", "faerie_ring",
    "clover_field", "sacred_grove", "trading_post",
    "blacksmith", "mercenary_camp", "training_grounds",
    "rainbow", "medicine_wagon", "campfire", "corpse",
    "academy", "temple", "random_temple", "blattner_stone",
    "tavern", "tower", "conservatory", "random_conservatory", "vein",
)
# Pandora's boxes need an event of their own: see extras.finds.

# How often the original maps use each of the three roads on a ground.
ROAD_KINDS = {1: (4, 4, 1), 2: (2, 3, 4), 3: (3, 5, 2), 4: (7, 2, 1), 5: (3, 5, 2),
              6: (4, 3, 3), 7: (6, 3, 1)}


# ---------------------------------------------------------------------------
# records
# ---------------------------------------------------------------------------


def _creature_level(kind: int) -> int:
    name = CREATURE_NAMES[kind]
    if name in EXPANSION_LEVELS:
        return EXPANSION_LEVELS[name]
    for pools in CREATURES_BY_FACTION_LEVEL.values():
        for lvl, pool in enumerate(pools):
            if kind in pool:
                return lvl + 1
    return 2


def dwelling_level(tmpl: Template) -> int:
    if tmpl.type == "random_creature_dwelling":
        try:
            return int((tmpl.major or "level_1").split("_")[1])
        except (IndexError, ValueError):
            return 1
    name = (tmpl.major or "").replace("_dwelling", "").replace("_", " ")
    name = DWELLING_NAME_FIX.get(name, name)
    if name in CREATURE_NAMES:
        return _creature_level(CREATURE_NAMES.index(name))
    return 2


def _hero_template(catalog: Catalog, rng: random.Random) -> Template | None:
    pool = [t for t in catalog.of_type("__army__")
            if t.hero_off is not None and t.hero_len]
    plain = [t for t in pool if t.hero_level == 255]
    return rng.choice(plain or pool) if pool else None


def hero_record(tmpl: Template, cls: str | None, level: int = 1,
                rng: random.Random | None = None, hero_name: str = "",
                who: dict | None = None, ranks: dict | None = None) -> bytes:
    """A hero with a random portrait and the given class (``None`` = any), or
    ``who`` from the game's own list.

    Byte 4 is the class, byte 5 the gender (1 male, 0 female) and byte 6 the
    starting level (0 = the default level 1), as in the installed maps.  The
    original maps leave both class and gender at 255 for a fully random
    hero, and always pair a chosen class with a chosen gender; a class with
    gender 255 is never seen there, so it is not written either.
    """
    hb = bytearray(tmpl.raw[tmpl.hero_off:tmpl.hero_off + tmpl.hero_len])
    struct.pack_into("<h", hb, 2, -1)
    class_id = HERO_CLASS_IDS.get(cls, 255) if cls else 255
    hb[4] = class_id
    hb[5] = 255 if class_id == 255 else (rng.randint(0, 1) if rng else 1)
    hb[6] = level if level > 1 else 0
    if who:
        struct.pack_into("<h", hb, 2, who["portrait"])
        hb[5] = 1 if who["male"] else 0
    bio, _ = _hero_string_offsets(bytes(hb))
    _set_hero_string(hb, bio, who["biography"] if who else "")
    _, name = _hero_string_offsets(bytes(hb))
    _set_hero_string(hb, name, hero_name)
    if ranks:
        # Own skills and spells in place of those the game would draw.
        r = h4map.R(bytes(hb))
        r.pos = _hero_string_offsets(bytes(hb))[1]
        r.text()
        at = r.pos
        if r.u8():
            r.take(36)
        h4map.read_spell_set(r)
        hb[at:r.pos] = p8(1) + skills.skill_bytes(ranks) + p8(2) + skills.spell_bytes(skills.spells(ranks))
    return bytes(hb)


def bomb_marker(x: int, y: int, level: int, name: str) -> bytes:
    out = pi32(x) + pi32(y) + pi32(level) + p8(0)
    out += ps16("Editor.Bomb") + p16(0) + p16(0x17) + ps16("deletion_marker")
    out += p16(0) + ps16("") + p16(0) + ps16("")
    out += p16(1) + ps16(name)
    return out


def timed_detonation(day: int, name: str, text: str, colour: int, blow: bool = True) -> bytes:
    """A timed event at the start of the turn of ``colour`` that removes every
    object under ``name`` markers, or only tells about it."""
    script = p16(2) + ps16("seq") + (p16(1) + ps16("detonate") + ps16(name) if blow else p16(0))
    return (p16(0) + script + ps16(text) + pi32(0) * 7 + ps16(name)
            + p16(day) + p16(0) + p8(1 << colour) + p8(3))


def _towns_mask(faction: str, random_town: bool) -> int:
    return 0x3F if random_town else FACTION_BITS.get(faction, 0x3F)


# ---------------------------------------------------------------------------
# builder
# ---------------------------------------------------------------------------
class Builder:
    def __init__(self, rc, catalog: Catalog, knowledge: Knowledge,
                 rng: random.Random, warnings: list[str]):
        self.rc = rc
        self.cat = catalog
        self.k = knowledge
        self.rng = rng
        self.warn = warnings
        self.world = World(rc.size, rc.levels, rc.cave_only)
        self.occ = Occupancy(self.world, knowledge, rng)
        self.guards = {}
        for t in catalog.of_type("random_monster"):
            try:
                self.guards[int((t.major or "").split("_")[1])] = t
            except (IndexError, ValueError):
                pass
        rr = catalog.of_type("random_random_monster")
        self.any_monster = rr[0] if rr else None
        self.scene = SCENES.get(rc.arena_scene)      # landscape of a land arena
        self.var_index = 0
        self.hut_seen: set = set()       # missions and rewards one player already has
        self.hut_holds: set = set()      # those of the hut made last
        self.global_events: list[bytes] = []
        self.steady_hut = False            # a cave where somebody is for hire again and again
        self.placed_events: list[bytes] = []
        self.heroes: dict[int, list[tuple[int, int, int]]] = {}
        self.fun = rc.generator_mode == "fun"
        self._zone_sets: dict[int, set] = {}
        self.sealed: set = set()       # beside a border or quest guard: never a way
        self.starts: list[tuple[int, int, int]] = []
        self.town_owners: dict[int, int] = {}
        self.networks: set = set()
        self.bridges: list = []               # where the bridges come ashore
        self.gateways: list[set] = []         # doors of the two-way monoliths above
        self.closed: dict[int, int] = {}      # homes without a tunnel -> where they come out
        self.guard_spots: list[tuple[int, int, int]] = []
        self.guard_exp: list[tuple] = []      # (x, y, level, experience at the middle difficulty)
        self.level_tasks: list[tuple] = []    # (level asked for, its words for any level)
        self.level_limit = None               # the highest level the map can ask for
        self.wall_ends: list = []
        self.garrisoned: set[int] = set()    # creatures holding a garrison
        self.springs: list = []         # tiles behind a waterfall
        self.prison_used = False
        self.key_colours: list[str] = []
        self._nets: dict[int, set] = {}
        self.closed_water: set = set()        # bays behind a water outpost
        self.ports: set[int] = set()          # towns whose ships can be boarded
        self.ocean: set | None = None         # the largest sea, once it is asked for
        self.leaders: dict[int, str] = {}     # colour -> name of the only hero
        self._grounds: dict[int, set] = {}
        self._artifact_names: dict[str, str] | None = None
        self.creature_costs: dict | None = None
        self.creature_stats: dict | None = None
        self._heroes: list[dict] | None = None
        self.game_dir = ""
        self.kin_affinity: dict | None = None
        self.banned = tuple(n for n, off in (
            (TOWN_BLACKSMITH, not rc.blacksmith), (TOWN_TAVERN, rc.single_hero)) if off)
        # What the players may not build adds up with those two.
        self.player_banned = self.banned + (
            town_bans(random.Random(rc.seed ^ 0x70A7)) if rc.town_bans else ())
        self.visitables = [t for t in VISITABLE_TYPES
                           if not (t == "blacksmith" and not rc.blacksmith)
                           # No heroes or armies for hire with a single hero.
                           and not (t in ("mercenary_camp", "tavern") and rc.single_hero)]

    # -- template choice ------------------------------------------------------
    def templates(self, *types: str, water: bool | None = False) -> list[Template]:
        out = self.cat.of_type(*types)
        if water is not None:
            out = [t for t in out if is_water_model(t) == water]
        return out

    def grounds(self, zone) -> set:
        """Terrains that make up a good part of ``zone``."""
        if zone.index not in self._grounds:
            self._grounds[zone.index] = extras.zone_grounds(self.world, zone)
        return self._grounds[zone.index]

    def fitting(self, pool: list, zone) -> list:
        """The templates of ``pool`` whose climate the zone has."""
        if zone is None:
            return pool
        grounds = self.grounds(zone)
        if self.world.dark[zone.level]:
            pool = [t for t in pool if not t.model.lower().startswith(OPEN_AIR)]
        return [t for t in pool if any(suits(t.model, g) for g in grounds)]

    def pick(self, types, *, zone=None, exclude_models=()) -> Template | None:
        """A template of one of ``types`` that suits ``zone``.  The type is
        drawn first, so a type with many models (25 shrines) does not crowd
        out those with one."""
        by_type: dict[str, list] = {}
        for t in self.fitting(self.templates(*types), zone):
            if t.model not in exclude_models and "water wheel" not in t.model.lower():
                by_type.setdefault(t.type, []).append(t)
        if not by_type:
            return None
        kinds = sorted(by_type)
        kind = self.rng.choices(kinds, [len(by_type[k]) ** 0.5 for k in kinds])[0]
        pool = by_type[kind]
        if kind == "weekly_material_generator":
            # Six kinds that hardly suit the same grounds: the scarcest first.
            have = {t.model: sum(p.model == t.model for p in self.occ.objects) for t in pool}
            pool = [t for t in pool if have[t.model] == min(have.values())]
        return self.rng.choice(pool)

    def artifact_name(self, tmpl: Template) -> str:
        """The artifact's name for a text on the map."""
        if self.rc.language == "pl":
            if self._artifact_names is None:
                self._artifact_names = load_artifact_names(self.game_dir)
            name = self._artifact_names.get((tmpl.major or "").lower())
            if name:
                return name
        return (tmpl.major or "").replace("_", " ").capitalize()

    def game_hero(self, cls: str) -> dict | None:
        """One of the game's own heroes of the class, each at most once."""
        if self._heroes is None:
            self._heroes = load_heroes(self.game_dir)
        pool = [h for h in self._heroes if h["cls"] == cls and h["name"] not in self.leaders.values()]
        return self.rng.choice(pool) if pool else None

    def mine(self, major: str) -> Template | None:
        pool = [t for t in self.cat.of_type("mine", "weekly_material_generator") if t.major == major]
        return self.rng.choice(pool) if pool else None

    def artifact(self, grade: str) -> Template | None:
        """Something the game draws at every start.  Only relics are certain
        ones: the game has no random relic, and all artifacts of the
        expansions are relics."""
        special = {"item": ("random_potion", 0.5), "major": ("random_staff", 0.25),
                   "relic": ("random_tome", 0.25)}.get(grade)
        if special and self.rng.random() < special[1]:
            pool = self.cat.of_type(special[0])
            if pool:
                return self.rng.choice(pool)
        pool = [t for t in self.cat.of_type("random_artifact") if (t.major or "") == grade]
        if not pool and grade == "relic":
            pool = [t for t in self.cat.of_type("artifact")
                    if (t.artifact_level or "").lower() == "relic" and t.major != "grail"]
        if not pool:
            pool = [t for t in self.cat.of_type("random_artifact") if (t.major or "") == "major"]
        return self.rng.choice(pool) if pool else None

    def dwelling(self, level: int, *, random_kind: bool, zone=None) -> Template | None:
        if random_kind:
            pool = [t for t in self.cat.of_type("random_creature_dwelling")
                    if dwelling_level(t) == level]
        else:
            pool = [t for t in self.cat.of_type("creature_dwelling")
                    if dwelling_level(t) == level and not is_water_model(t)]
            pool = self.fitting(pool, zone) or [
                t for t in self.cat.of_type("random_creature_dwelling")
                if dwelling_level(t) == level]
        return self.rng.choice(pool) if pool else None

    def guard_level(self, base: int) -> int:
        s = self.rc.monster_strength
        if s < 0.85:
            base -= 1
        elif s >= 1.7 or (s >= 1.2 and self.rng.random() < 0.5):
            base += 1
        return max(1, min(4, base))

    @property
    def way_guard(self) -> int:
        """Level of the monsters at gates and monoliths, alike on a whole map."""
        return 2 + self.rc.seed % 2

    # -- placing ----------------------------------------------------------------
    def zone_cells(self, zone) -> list:
        border = self.world.border[zone.level]
        return [c for c in zone.cells if c not in border]

    def water_cells(self, zone) -> list:
        w = self.world
        zo = w.zone_of[zone.level]
        return [c for c in w.cells if zo.get(c) == zone.index and w.is_water(zone.level, c)]

    def safe_area(self, c, level: int) -> bool:
        """True near a town gate or a hero's start: monsters there would
        attack the player as soon as the game starts (H4 stacks attack armies
        they can see, about five or six tiles away)."""
        x, y = c
        for sx, sy, lv in self.starts:
            if lv == level and -SAFE_RADIUS < x - sx < SAFE_RADIUS and -SAFE_RADIUS < y - sy < SAFE_RADIUS:
                return True
        return False

    def near_guard(self, c, level: int, radius: int = 3) -> bool:
        """Another guard stands close by: two monsters side by side look like
        one object guarded twice."""
        return any(lv == level and self.world.tile_distance(c, (x, y)) <= radius
                   for x, y, lv in self.guard_spots)

    def place(self, tmpl: Template | None, zone, *, near=None, max_dist=None, min_dist=0,
              owner=None, raw=None, water=False, guarded=False) -> Placed | None:
        if tmpl is None or zone is None:
            return None
        if self.world.dark[zone.level] and tmpl.model.lower().startswith(OPEN_AIR):
            return None
        cells = self.water_cells(zone) if water else self.zone_cells(zone)
        if not water:
            ground = self.world.terrain[zone.level]
            cells = [c for c in cells if suits(tmpl.model, ground[c][0])]
        if guarded:
            cells = [c for c in cells if not self.safe_area(c, zone.level)]
        for attempt in range(6):
            p = self.occ.place_in(tmpl, cells, zone.level, near=near if attempt < 3 else None,
                                  max_dist=max_dist, min_dist=min_dist, owner=owner, raw=raw,
                                  zone=zone.index, water=water)
            if p is None:
                if near is None or attempt >= 3:
                    return None
                continue
            if guarded and p.access is not None and (
                    self.safe_area(p.access, zone.level)
                    or self.near_guard(p.access, zone.level)):
                self.remove(p)
                cells = [c for c in cells if c != (p.x, p.y)]
                continue
            if water or zone.core is None:
                return p
            # The object only stays if a path from its entrance to the zone
            # centre exists; the path is reserved at once so later objects
            # cannot wall it in.
            if self.link(zone, p.access):
                return p
            self.remove(p)
            cells = [c for c in cells if c != (p.x, p.y)]
        return None

    def link(self, zone, cell) -> list | None:
        """Reserve a path from ``cell`` to the zone's network of paths."""
        if zone.core is None:
            return None
        net = self._nets.get(zone.index)
        if net is None:
            occ = self.occ
            lv = zone.level

            def free(c):
                return (self.world.is_open(lv, c) and c not in occ.blocked[lv]
                        and (c not in occ.used[lv] or c in occ.keep[lv]))
            root = zone.core
            if not free(root):
                cand = [c for c in zone.cells if free(c)]
                if not cand:
                    return None
                root = min(cand, key=lambda c: self.world.tile_distance(c, zone.core))
            net = self._nets[zone.index] = {root}
            occ.keep[lv].add(root)
        allowed = self._zone_sets.get(zone.index)
        if allowed is None:
            allowed = self._zone_sets[zone.index] = set(zone.cells)
        # Not along the wooded border, or two paths side by side would open it.
        inner = allowed - self.world.border[zone.level] - self.sealed
        inner.add(cell)
        return (self.occ.connect(zone.level, cell, net, allowed=inner)
                or self.occ.connect(zone.level, cell, net, allowed=allowed - self.sealed))

    def guard(self, obj: Placed | None, level: int, *, cell=None, value: float = 1.0) -> bool:
        """Put a level-tagged random monster on the object's access cell."""
        if obj is not None:
            if obj.access is None:
                return False
            x, y, lv = obj.access[0], obj.access[1], obj.level
        elif cell is not None:
            x, y, lv = cell
        else:
            return False
        if obj is not None and self.safe_area((x, y), lv):
            return False
        lvl = self.guard_level(level)
        tmpl = self.guards.get(lvl)
        if tmpl is None:
            return False
        w = self.world
        if (x, y) in w.rim:
            # A unit at the edge looks half off the map: a step further in.
            spots = [c for c in w.cells if w.tile_distance(c, (x, y)) <= 4 and c not in w.rim
                     and w.is_open(lv, c) == w.is_open(lv, (x, y))
                     and c not in self.occ.used[lv] and c not in self.occ.blocked[lv]
                     and not (obj is None and self.safe_area(c, lv))]
            if not spots:
                return False
            x, y = min(spots, key=lambda c: (w.tile_distance(c, (x, y)), c))
        # The original maps leave the number to the game nearly always (0).
        blank = self.rc.game_counts
        if blank and value >= 1.8:
            # Then only more stacks can stand for a better thing to guard.
            faction = self.rng.choice(list(CREATURES_BY_FACTION_LEVEL.values()))
            kinds = [k for k in faction[lvl - 1] if k not in extras.SEA_CREATURES]
            stacks = [(kinds[i % len(kinds)], 0) for i in range(min(3, round(value)))]
            self.occ.put_raw(make_army_object(x, y, lv, 6, stacks), "__army__", "monster",
                             x, y, lv, blocking=False, keep=True)
        elif blank and self.rng.random() < 0.14:
            # Now and then a certain creature instead of a random one.  Only
            # with a blank number: a written one grows ninefold, not
            # threefold, when the game starts at the highest level.
            kind = self.rng.choice([k for k in extras.creatures_of_level(lvl)
                                    if CREATURE_NAMES[k] != "mega dragon"])
            self.occ.put_raw(make_army_object(x, y, lv, 6, [(kind, 0)]), "__army__", "monster",
                             x, y, lv, blocking=False, keep=True)
        elif blank and lvl <= 2 and value <= 1.0 and self.any_monster and self.rng.random() < 0.15:
            # Now and then a plain "Random Monster" of any level, with the
            # game's own army size.
            raw = struct.pack("<iii", x, y, lv) + random_monster_raw(
                self.any_monster, count=(0, 0))[12:]
            self.occ.put_raw(raw, "random_random_monster", self.any_monster.model, x, y, lv,
                             blocking=False, keep=True)
        else:
            # The force is that of the level asked for: guard_level already
            # turned the strength into other creatures, not into more of them.
            force = GUARD_FORCE[max(1, min(4, level))] * value * self.rc.monster_strength
            lo, hi = (0, 0) if blank else (max(1, round(force * part)) for part in GUARD_SPREAD)
            raw = struct.pack("<iii", x, y, lv) + random_monster_raw(tmpl, count=(lo, hi))[12:]
            self.occ.put_raw(raw, "random_monster", tmpl.model, x, y, lv,
                             blocking=False, keep=True)
        self.guard_spots.append((x, y, lv))
        # The weakest guard the game may draw here.
        gives = GUARD_FORCE[lvl] if blank else GUARD_FORCE[max(1, min(4, level))] * value * self.rc.monster_strength
        self.guard_exp.append((x, y, lv, 4 * GUARD_SPREAD[0] * gives))
        if obj is not None:
            obj.guarded = True
        return True

    def roamer(self, cell: tuple, level: int, reach: int) -> bool:
        """Monsters that guard nothing and wander up to ``reach`` tiles around
        ``cell``, whatever the players choose for the guards."""
        x, y, lv = cell
        lvl = self.guard_level(level)
        tmpl = self.guards.get(lvl)
        if tmpl is None:
            return False
        force = GUARD_FORCE[max(1, min(4, level))] * self.rc.monster_strength
        lo, hi = (0, 0) if self.rc.game_counts else (max(1, round(force * part)) for part in GUARD_SPREAD)
        raw = with_patrol(random_monster_raw(tmpl, count=(lo, hi)), reach)
        if raw is None:
            return False
        self.occ.put_raw(struct.pack("<iii", x, y, lv) + raw[12:], "random_monster", tmpl.model,
                         x, y, lv, blocking=False, keep=True)
        self.guard_spots.append(cell)
        return True

    def remove(self, p: Placed) -> None:
        self.occ.objects.remove(p)
        self.occ.used[p.level] -= set(p.cells)
        self.occ.blocked[p.level] -= set(p.blocked)
        # Its doorstep is free again, unless a path to somewhere else crosses it.
        if (p.access and not any(p.access in net for i, net in self._nets.items()
                                 if self.world.zones[i].level == p.level)
                and not (p.level == 0 and any(p.access in ps.cells for ps in self.world.passages))):
            self.occ.keep[p.level].discard(p.access)

    # -- zone content -----------------------------------------------------------
    def fill_zone(self, zone, recipe: dict, anchor) -> None:
        """Place one recipe; identical recipes give identical economies.

        Everything of value is guarded and stands outside the safe area
        around towns; only a few small resource piles near a town are free.
        """
        rng = self.rng
        for major, (dmin, dmax) in recipe.get("mines", ()):
            weekly = major == "weekly_rare"
            if weekly:
                # Imps and leprechauns are choosy about the ground.
                major = rng.choice([r for r in RARE_MINES if self.fitting(
                    [t for t in (self.mine(STAND_INS[r]),) if t], zone)] or RARE_MINES)
            elif major == "rare":
                major = rng.choice(RARE_MINES)
            if weekly or (major in STAND_INS and zone.kind != "player"
                          and rng.random() < STAND_IN_WILD):
                major = STAND_INS[major]
            # Every mine is neutral and guarded: players take their own.
            p = self.place(self.mine(major), zone, near=anchor, min_dist=dmin, max_dist=dmax,
                           guarded=True)
            if p is None and major in STAND_INS.values():
                # No cottage stands on snow or sand; a mine stands anywhere.
                major = next(m for m, w in STAND_INS.items() if w == major)
                p = self.place(self.mine(major), zone, near=anchor, min_dist=dmin, max_dist=dmax,
                               guarded=True)
            if p:
                self.guard(p, MINE_GUARD.get(major, 2))
        for level, (dmin, dmax), random_kind in recipe.get("dwellings", ()):
            # Out in the wild a certain dwelling, now and then a random one.
            some = random_kind or rng.random() < 0.2
            p = self.place(self.dwelling(level, random_kind=some, zone=zone), zone,
                           near=anchor, min_dist=dmin, max_dist=dmax, guarded=True)
            if p and p.type == "creature_dwelling" and self.by_town(p):
                # Beside a town it is a dwelling of that town's own faction.
                self.remove(p)
                p = self.place(self.dwelling(level, random_kind=True), zone, near=p.access or anchor,
                               max_dist=8, guarded=True)
            if p:
                self.guard(p, level)
        for grade in recipe.get("artifacts", ()):
            tmpl = self.artifact(grade)
            p = self.place(tmpl, zone, guarded=True,
                           raw=extras.with_spell(self, tmpl) if tmpl is not None
                           and tmpl.type == "artifact" else None)
            if p:
                self.guard(p, ARTIFACT_GUARD.get(grade, 2), value=ARTIFACT_VALUE.get(grade, 1.0))
        for _ in range(recipe.get("free_resources", 0)):
            self.place(self.pick(("material_pile", "random_material_pile")), zone,
                       near=anchor, min_dist=2, max_dist=SAFE_RADIUS - 2)
        for _ in range(recipe.get("resources", 0)):
            p = self.place(self.pick(("material_pile", "random_material_pile")), zone,
                           guarded=True)
            if p:
                self.guard(p, 1)
        for _ in range(recipe.get("treasures", 0)):
            p = self.place(self.pick(("treasure",)), zone, guarded=True)
            if p:
                self.guard(p, 2)
        for _ in range(recipe.get("abandoned", 0)):
            # The game itself puts Chaos or Death creatures inside (seen in game;
            # 82 of the 85 such mines in the original maps leave it to the game).
            # Nobody sees them from outside, so somebody stands at the door too.
            p = self.place(self.pick(("abandoned_mine",)), zone, guarded=True)
            if p and not self.guard(p, 2):
                self.remove(p)
        for _ in range(recipe.get("prisons", 0)):
            if not self.prison_used and not self.rc.single_hero:
                p = self.place(self.pick(("prison",)), zone, guarded=True)
                if p and not self.fair(p):
                    # A strong hero near one home only is no equal start.
                    self.remove(p)
                    p = None
                if p:
                    self.prison_used = True
                    self.guard(p, 3)
        for _ in range(recipe.get("banks", 0)):
            # Creature banks hold their own guards.
            self.place(self.pick(("creature_bank",), zone=zone), zone, guarded=True)
        exclude: set = set()
        types = self.visitables
        for _ in range(recipe.get("visitables", 0)):
            p = self.place(self.pick(types, zone=zone, exclude_models=exclude), zone, guarded=True)
            if p:
                exclude.add(p.model)
                self.guard(p, 1 if zone.richness <= 1 else 2)
        # One of 35 kinds would hardly ever come; most original maps have a few.
        if zone.kind != "player" and self.rng.random() < 0.4:
            p = self.place(self.pick(("sphinx",)), zone, guarded=True)
            if p:
                self.guard(p, 2)

    def recipes(self) -> dict:
        m = 2 if self.fun else 1
        far = (SAFE_RADIUS, SAFE_RADIUS + 9)

        def some(*things, chance: float = 0.6) -> list:
            """A chance, not a rule. Drawn once a map for a kind of land, so
            that every player still has the same."""
            return [t for t in things if self.rng.random() < chance]

        def upto(most: int) -> int:
            return self.rng.randint(0, most)

        def everywhere(model: str) -> bool:
            """Whether it suits most of the ground of every home."""
            for z in self.world.zones:
                cells = self.zone_cells(z) if z.kind == "player" else ()
                fit = sum(suits(model, self.world.terrain[z.level][c][0]) for c in cells)
                if fit < 0.6 * len(cells):
                    return False
            return True

        def basic(major: str) -> str:
            if self.rng.random() >= STAND_IN_HOME:
                return major
            tmpl = self.mine(STAND_INS[major])
            return STAND_INS[major] if tmpl and everywhere(tmpl.model) else major

        # Only wood and ore are certain by a town.
        rare = "weekly_rare" if self.rng.random() < STAND_IN_HOME else "rare"
        home = dict(
            mines=[(basic("sawmill"), far), (basic("ore_pit"), far), *some((rare, (SAFE_RADIUS + 2, 22)))],
            dwellings=some((1, far, True), (2, (SAFE_RADIUS + 2, 22), True)),
            free_resources=upto(4), resources=upto(2 * m), treasures=upto(2 * m),
            visitables=upto(3 * m), artifacts=some("item", "treasure"),
        )
        normal = dict(
            mines=[("rare", (0, 999)), ("sawmill", (0, 999))],
            dwellings=some((self.rng.choice((1, 2)), (0, 999), False)),
            resources=3 * m, treasures=1 * m, visitables=2 * m, banks=1,
            artifacts=["minor"],
        )
        rich = dict(
            mines=[("gold_mine", (0, 999)), ("rare", (0, 999))],
            dwellings=some((3, (0, 999), False)),
            resources=3 * m, treasures=2 * m, visitables=2 * m, banks=1,
            artifacts=["minor", "major"], abandoned=1,
        )
        centre = dict(
            mines=[("gold_mine", (0, 999)), ("rare", (0, 999))],
            dwellings=some((4, (0, 999), False), (3, (0, 999), False)),
            resources=4 * m, treasures=2 * m, visitables=3 * m, banks=1,
            artifacts=["major", "relic"], abandoned=1, prisons=1,
        )
        cave = dict(
            mines=[("rare", (0, 999)), ("ore_pit", (0, 999))],
            dwellings=some((2, (0, 999), False), (3, (0, 999), False)),
            resources=3 * m, treasures=2 * m, visitables=3 * m, banks=1,
            artifacts=["treasure", "minor"],
        )
        hall = dict(
            mines=[("gold_mine", (0, 999)), ("rare", (0, 999))],
            dwellings=some((4, (0, 999), False), (3, (0, 999), False)),
            resources=4 * m, treasures=2 * m, visitables=3 * m, banks=1,
            artifacts=["minor", "major"], abandoned=1, prisons=1,
        )
        return {0: home, 1: normal, 2: rich, 3: centre, "cave": cave, "hall": hall}

    # -- towns and heroes -----------------------------------------------------
    def town_templates(self, faction: str, random_town: bool,
                       any_size: bool = False) -> list[Template]:
        if random_town:
            pool = list(self.cat.of_type("random_town"))
        else:
            word = FACTION_WORDS.get(faction, ("Haven",))[0].lower()
            pool = [t for t in self.cat.of_type("town")
                    if word in t.model.lower() and (any_size or "fort" in t.model.lower())]
            pool = pool or [t for t in self.cat.of_type("town") if word in t.model.lower()]
        self.rng.shuffle(pool)
        if any_size and self.rng.random() < 0.7:
            pool.sort(key=lambda t: "village" not in t.model.lower())
        return pool

    def fair(self, p: Placed, near: int = 35) -> bool:
        """Whether ``p`` is far from all players' starts, or about as near to each."""
        far = [min(self.world.tile_distance(p.access or (p.x, p.y), h[:2]) for h in own)
               for own in self.heroes.values() if own]
        return not far or min(far) > near or max(far) - min(far) <= near // 3

    def by_town(self, p: Placed, radius: int = 20) -> bool:
        return p.access is not None and any(
            t.level == p.level and t.access and id(t) in self.town_owners
            and self.world.tile_distance(t.access, p.access) <= radius for t in self.occ.objects)

    def link_dwellings(self, radius: int = 20) -> None:
        """A random dwelling near a town, or anywhere in a player's home, takes
        the faction of the town's owner; far ones and those by a neutral town
        stay random."""
        towns = [p for p in self.occ.objects if id(p) in self.town_owners]
        for p in self.occ.objects:
            if p.type != "random_creature_dwelling" or p.access is None:
                continue
            zone = self.world.zone_of[p.level]
            home = zone.get(p.access)
            home = home if home is not None and self.world.zones[home].kind == "player" else None
            near = [t for t in towns if t.level == p.level and t.access
                    and (self.world.tile_distance(t.access, p.access) <= radius
                         or home is not None and zone.get(t.access) == home)]
            if not near:
                continue
            town = min(near, key=lambda t: self.world.tile_distance(t.access, p.access))
            owner = self.town_owners[id(town)]
            raw = None if owner == 6 else with_random_link(p.raw, player_link(owner))
            if raw is not None:
                p.raw = raw

    def town_gap(self) -> int:
        """Tiles between any two towns, where the land allows: a second town
        is a place to travel to, not a house next door."""
        return {76: 24, 152: 34, 228: 44}.get(self.rc.size, 52)

    def place_town(self, zone, spec: dict, owner: int, far_from=None, gaps=None) -> Placed | None:
        """A town, by default as near the middle of its zone as possible; with
        ``gaps``, that many tiles from every other town, the first gap that
        finds room."""
        if gaps:
            towns = [t.access for t in self.occ.objects
                     if t.level == zone.level and t.access and id(t) in self.town_owners]
            for gap in gaps:
                town = self._town_at(zone, spec, owner, far_from, [
                    c for c in self.zone_cells(zone)
                    if all(self.world.tile_distance(c, t) >= gap for t in towns)])
                if town is not None:
                    return town
            return None
        return self._town_at(zone, spec, owner, far_from, self.zone_cells(zone))

    def _town_at(self, zone, spec: dict, owner: int, far_from, open_cells) -> Placed | None:
        w = self.world
        border = w.border[zone.level]
        if far_from is not None and w.zone_of[zone.level].get(far_from) == zone.index:
            # A second town in the same zone goes as far from the first as
            # the zone allows, but not against its edge.
            cells = [c for c in open_cells if w.tile_distance(c, far_from) >= 12]
            cells.sort(key=lambda c: abs(w.tile_distance(c, zone.core) - 6) + self.rng.random() * 2)
        else:
            cells = sorted(open_cells,
                           key=lambda c: w.tile_distance(c, zone.core) + self.rng.random() * 2)
        for tmpl in self.town_templates(spec["faction"], spec.get("random_town", False),
                                        spec.get("any_size", False)):
            banned = self.banned if owner == 6 else self.player_banned
            raw = make_town(tmpl, 0, 0, zone.level, owner, banned=banned)
            # Places where a ship could lie out of reach come last.
            awkward: list = []
            for c in itertools.chain(cells[:800], awkward):
                x, y = c[0] - 3, c[1] - 3
                acc = self.occ.fits(tmpl, x, y, zone.level, spacing=2)
                if acc is None:
                    continue
                shape = self.k.shape(tmpl.model)
                moor = _moorings(self, {(x + dx, y + dy) for dx, dy in shape.cells}, zone.level, acc)
                if moor is not None and not moor and c not in awkward and len(awkward) < 60:
                    awkward.append(c)
                    continue
                if any((acc[0] + dx, acc[1] + dy) in border
                       for dx in range(-2, 3) for dy in range(-2, 3)):
                    continue
                town = self.occ.put(tmpl, x, y, zone.level, acc, raw=raw, zone=zone.index)
                self.town_owners[id(town)] = owner
                # Only a town by the water may build a shipyard.
                coast = bool(moor)
                if coast:
                    self.ports.add(id(town))
                    self.occ.keep[zone.level] |= moor
                if owner == 6 and self.rc.neutral_variety:
                    town.raw = neutral_buildings(town.raw, tmpl.model, self.rng, banned, coast=coast)
                else:
                    town.raw = start_buildings(set_town_buildings(town.raw, banned, coast=coast),
                                               "stronghold" in tmpl.model.lower())
                if owner != 6 and tmpl.type == "random_town" and any(
                        o == owner and i != id(town) for i, o in self.town_owners.items()):
                    # The next towns are of the first one's faction, as in the
                    # original maps; on its own each would draw another.
                    town.raw = with_random_link(town.raw, player_link(owner)) or town.raw
                if owner != 6:
                    self.starts.append((acc[0], acc[1], zone.level))
                    self.starts.append((x + 3, y + 3, zone.level))
                # A walkable ring around the walls keeps other objects apart.
                for cx, cy in town.cells:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            n = (cx + dx, cy + dy)
                            if n not in self.occ.used[zone.level] and w.is_open(zone.level, n):
                                self.occ.keep[zone.level].add(n)
                return town
        return None

    def place_hero(self, spec: dict, cell, level: int = 0, *, arena: bool = False) -> bool:
        tmpl = _hero_template(self.cat, self.rng)
        if tmpl is None:
            self.warn.append("No hero record found in the installed maps.")
            return False
        faction = spec["faction"]
        cls = spec.get("hero_class")
        if arena:
            more = self.rc.arena_extra
            classes = hero_classes(faction, more, spec.get("arena_hero"), self.rng)
            hero = []
            wishes = dict(spec.get("arena_skills") or {})
            one = wishes.pop("one", None)
            if one:
                # Chosen for a single hero of any class.  Where chance adds a
                # second one, they go to the hero they suit.
                suits = spec.get("arena_hero")
                if suits not in ("might", "magic"):
                    best = max(skills.SKILLS, key=lambda s: one.get(s, 0))
                    suits = "might" if best in MIGHT else "magic"
                wishes = {suits: one} if len(classes) > 1 else {"might": one, "magic": one}
            for c in classes:
                kind = "might" if skills.CLASS_SKILL[c] in MIGHT else "magic"
                wish = wishes.get(kind)
                if len(hero) and classes[0] == c:
                    wish = wishes.get("magic")     # the second barbarian
                ranks = skills.grow(c, faction, self.rc.hero_level, self.rng, wish)
                hero.append(hero_record(tmpl, c, self.rc.hero_level, self.rng, ranks=ranks))
            stacks = arena_army(faction, more, spec.get("arena_units"), self.rng,
                                count_of=lambda kind, power: extras.strong_count(self, kind, power))
            boat = None
            if self.world.is_water(level, cell):
                boat = BOAT_BY_FACTION.get(faction, 0)
            raw = make_army_object(cell[0], cell[1], level, spec["color"], stacks,
                                   hero_raw=hero, boat=boat)
            # A hero starting on water sails: the game puts the army in a boat.
            self.occ.put_raw(raw, "__army__", "hero", cell[0], cell[1], level,
                             blocking=False, keep=True)
            self.heroes.setdefault(spec["color"], []).append((cell[0], cell[1], level))
            self.starts.append((cell[0], cell[1], level))
            return True
        if cls in (None, "", "random"):
            cls = None if spec.get("random_town") else self.rng.choice(
                FACTION_CLASSES.get(faction, ("knight",)))
        name = (spec.get("hero_name") or "").strip()
        who = None
        if self.rc.single_hero:
            # The defeat script names the hero, so it must be known here: one
            # of the game's own, with the portrait, name and story it has there.
            if not name or name in self.leaders.values():
                who = self.game_hero(cls)
                name = who["name"] if who else names.leader_name(spec["color"], self.rc.language)
            self.leaders[spec["color"]] = name
        hero = hero_record(tmpl, cls, self.rc.hero_level, self.rng, name, who)
        # As on the original maps the game draws the troops at every start.  Only
        # the larger army of a smaller team has to be written down, and that
        # takes a known faction.
        more = spec.get("share", 1)
        own = more > 1 and not spec.get("random_town")
        stacks = even_army(starting_army(faction, 1, self.rng), extras.creature_stats(self),
                           CREATURE_NAMES, ARMY * more) if own else []
        raw = make_army_object(cell[0], cell[1], level, spec["color"], stacks, hero_raw=hero,
                               default=not own)
        self.occ.put_raw(raw, "__army__", "hero", cell[0], cell[1], level,
                         blocking=False, keep=True)
        self.heroes.setdefault(spec["color"], []).append((cell[0], cell[1], level))
        self.starts.append((cell[0], cell[1], level))
        return True

    # -- transport ----------------------------------------------------------------
    def gate_pair(self, zone_a, zone_b, down: Template, up: Template) -> bool:
        a = self.place(down, zone_a, near=zone_a.core, min_dist=4, max_dist=40)
        if a is None:
            return False
        bb = self.place(up, zone_b, near=zone_b.core, min_dist=2, max_dist=40)
        if bb is None:
            self.remove(a)
            return False
        return True

    def teleport_network(self, zones: list, two_way: bool, number: int, only_way=False) -> bool:
        """Two-way gateways, or a one-way entrance with one or more exits.
        Says whether it works."""
        if len(zones) < 2:
            return False
        # Every network has a colour of its own, or two would be one.
        number = next((n for n in (*range(number, 7), *range(1, number))
                       if (two_way, n) not in self.networks), None)
        if number is None:
            return False
        self.networks.add((two_way, number))
        if two_way:
            pool = [t for t in self.cat.of_type("gateway") if (t.major or "") == str(number)]
            placed = []
            if pool:
                placed = [p for p in (self.place(pool[0], z, guarded=True)
                                      or (self.place(pool[0], z) if only_way else None)
                                      for z in zones) if p]
                if len(placed) == 1:
                    self.remove(placed[0])
                else:
                    for p in placed:
                        self.guard(p, self.way_guard)
                    self.gateways.append({p.access for p in placed if p.level == 0})
            return len(placed) > 1
        ins = [t for t in self.cat.of_type("teleporter_entrance") if (t.major or "") == str(number)]
        outs = [t for t in self.cat.of_type("teleporter_exit") if (t.major or "") == str(number)]
        if not ins or not outs:
            return False
        first = self.place(self.rng.choice(ins), zones[0], guarded=True)
        if first is None:
            return False
        if not any([self.place(self.rng.choice(outs), z) for z in zones[1:]]):
            self.remove(first)           # an entrance that leads nowhere
            return False
        self.guard(first, self.way_guard)
        return True

    # -- decoration -------------------------------------------------------------------
    def decor_pools(self, level: int = 0) -> dict:
        """Decorations by terrain key, from where they stand in the originals.
        Cave growth stays underground even where the ground is the same."""
        pools: dict[str, list] = {}
        for t in self.cat.of_type("decorative", "nothing"):
            model = t.model.lower()
            if model.startswith(CHAIN_ONLY) or is_water_model(t):
                continue
            shape = self.k.shape(model)
            # Columns stand in pairs and animals where they live (see extras); a
            # waterfall needs a cliff over a river.
            if model.startswith(("columns.", "animals.", "water falls.", "seer's hut.")):
                continue
            if not shape.blocked or shape.width * shape.height > 36:
                continue
            for key, n in extras.grounds_of(self, model, level):
                pools.setdefault(key, []).append((t, shape, (n * len(shape.blocked)) ** 0.5))
        if level:                          # cave rock on the magic grounds too
            rock = [p for p in pools.get("8.0", []) if ".subterranean" in p[0].model.lower()]
            for key in (f"{t}.{s}" for t in range(12, 19) for s in (0, 1)):
                pools[key] = pools.get(key, []) + rock
        return pools

    def _crags(self, pools: dict, water_pool: list, key_of, try_at) -> None:
        """Rocks and small mountains all along the cliffs, and sharp rocks in the
        deep water at their foot."""
        w, occ, rng = self.world, self.occ, self.rng
        stone = {key: [p for p in pool if p[0].model.lower().startswith(("mountains.", "rocks."))
                       and len(p[1].blocked) <= 9] for key, pool in pools.items()}
        reefs = [p for p in water_pool if p[0].model.lower().startswith("rocks.water")
                 and len(p[1].blocked) <= 4]
        cliffs = sorted(w.cliffs)
        for small in (False, True):
            for c in rng.sample(cliffs, len(cliffs)):
                if c not in occ.blocked[0] and c not in occ.keep[0] and c not in occ.used[0]:
                    try_at(0, c, stone.get(key_of(0, c), []), small=small)
        foot = sorted({n for c in cliffs for n in w.neighbours8(c) if w.is_water(0, n)})
        for c in rng.sample(foot, len(foot) // 9):
            # Only at the edge of open water, never in a channel.
            around = [(c[0] + dx, c[1] + dy) for dx in range(-3, 4) for dy in range(-3, 4)]
            if sum(q in w.cell_set and w.is_water(0, q) for q in around) >= 0.5 * len(around):
                try_at(0, c, reefs, water=True)

    def decorate(self, density: float) -> None:
        """Scenery."""
        w = self.world
        occ = self.occ
        rng = self.rng
        pools = self.decor_pools(w.dark[0])
        water_pool = [(t, self.k.shape(t.model), 1.0) for t in self.cat.of_type("decorative")
                      if is_water_model(t) and self.k.shape(t.model).blocked]
        soft_water = [(t, self.k.shape(t.model), 1.0) for t in self.cat.of_type("decorative")
                      if is_water_model(t) and not self.k.shape(t.model).blocked]

        def sea_pool(c, pool, lv=0):
            """Ice drifts in cold seas, lilies grow in warm, still water."""
            zi = w.zone_of[lv].get(c)
            biome = w.zones[zi].biome if zi is not None else ""
            cold, warm = biome == "snow", w.dark[lv] or biome in ("grass", "swamp", "dirt")
            return [p for p in pool
                    if (cold or ".ice" not in p[0].model.lower())
                    and (warm or "lily pad" not in p[0].model.lower())]

        def key_of(lv, c):
            t, s = w.terrain[lv][c]
            return f"{t}.{s}"

        def try_at(lv, c, pool, *, water=False, small=False):
            if not pool:
                return False
            if small:
                pool = [p for p in pool if len(p[1].blocked) <= 3]
            if w.row(c) < TOP_ROWS and not water:
                pool = [p for p in pool if p[0].model.lower().startswith(("mountains.", "trees."))]
            if not pool:
                return False
            for tmpl, shape, _ in rng.choices(pool, [p[2] for p in pool], k=6):
                bx, by = rng.choice(shape.blocked or [(0, 0)])
                x, y = c[0] - bx, c[1] - by
                cells = [(x + dx, y + dy) for dx in range(shape.width) for dy in range(shape.height)]
                blocked = [(x + dx, y + dy) for dx, dy in shape.blocked]
                ok = True
                for cc in cells:
                    if (cc not in w.cell_set or cc in occ.used[lv] or cc in occ.keep[lv]
                            or w.rock[lv][cc] or water != w.is_water(lv, cc)):
                        ok = False
                        break
                if not ok or any(bc in occ.blocked[lv] for bc in blocked) or sticks_out(w, tmpl.model, cells):
                    continue
                # No snowy mountain that lies mostly in the meadow next door.
                fit = sum(scenery_suits(tmpl.model, w.terrain[lv][bc][0], w.dark[lv]) for bc in blocked)
                if not water and fit * 3 < len(blocked) * 2:
                    continue
                raw = struct.pack("<iii", x, y, lv) + tmpl.raw[12:]
                occ.objects.append(Placed(raw, "decorative", tmpl.model, x, y, lv,
                                          None, cells, blocked, decor=True))
                occ.blocked[lv] |= set(blocked)
                occ.decor[lv] |= set(cells)
                return True
            return False

        # A stream that falls from a rock: the rock stands behind the waterfall.
        for c in self.springs:
            stone = [p for p in pools.get(key_of(0, c), [])
                     if p[0].model.lower().startswith(("mountains.", "rocks."))]
            for some in (stone, stone, stone):
                if c in w.cell_set and c not in occ.blocked[0] and try_at(0, c, some):
                    break

        # A wall that does not end against rock gets a mountain or a tall tree
        # beyond its last post, so it never just stops in the open.
        tall = {}
        for key, pool in pools.items():
            tall[key] = [p for p in pool if len(p[1].blocked) >= 3
                         and p[0].model.lower().split(".")[0] in ("mountains", "trees")]
        for end, beyond in self.wall_ends:
            if beyond not in w.cell_set or w.rock[0].get(beyond) or beyond in occ.blocked[0]:
                continue
            for _ in range(3):
                if try_at(0, beyond, tall.get(key_of(0, beyond), [])):
                    break

        for lv in range(w.levels):
            pools = self.decor_pools(w.dark[lv])
            band = [c for c in w.border[lv] if c not in occ.keep[lv] and c not in occ.used[lv]]
            rng.shuffle(band)
            for c in band:
                if c not in occ.blocked[lv]:
                    try_at(lv, c, pools.get(key_of(lv, c), []))
            for c in band:
                if c not in occ.blocked[lv]:
                    try_at(lv, c, pools.get(key_of(lv, c), []), small=True)
            if lv == 0 and w.cliffs and density:
                self._crags(pools, water_pool, key_of, try_at)
            free = [c for c in w.cells if w.is_open(lv, c) and c not in occ.used[lv]
                    and c not in occ.keep[lv] and c not in occ.blocked[lv]
                    and c not in w.border[lv]]
            target = int(len(free) * density)
            placed = attempts = 0
            while free and placed < target and attempts < target * 6:
                attempts += 1
                c = rng.choice(free)
                if c in occ.blocked[lv] or c in occ.decor[lv]:
                    continue
                pool = pools.get(key_of(lv, c), [])
                if try_at(lv, c, pool):
                    placed += 1
                    last = occ.objects[-1]
                    fam = _family(last.model)
                    if fam.startswith(GROUPED_FAMILIES):
                        # Pieces that never stand alone in the original maps
                        # (mountains, farm fields, pine forests...) grow into
                        # a small group around the first one.
                        same = [p for p in pool if _family(p[0].model) == fam]
                        for _ in range(rng.randint(2, 5)):
                            around = [n for bc in last.blocked for n in w.neighbours8(bc)
                                      if n not in occ.blocked[lv] and n not in occ.decor[lv]]
                            if not around or not try_at(lv, rng.choice(around), same):
                                break
                            placed += 1
            _drop_lonely(occ, w, lv)
            # Nowhere a wide stretch with nothing on it: what is empty gets a
            # small group of trees, rocks or whatever grows there.
            step = 0 if not density or self.rc.arena else 7 if density < 0.04 else 4 if density < 0.08 else 3
            if step:
                near = extras.within(w, occ.used[lv] | occ.blocked[lv]
                                     | {c for c in w.cells if not w.is_open(lv, c)}, step - 1)
                empty = [c for c in w.cells if c not in near]
                rng.shuffle(empty)
                for c in empty:
                    if c in near:
                        continue
                    pool = [p for p in pools.get(key_of(lv, c), []) if p[1].width * p[1].height <= 9
                            and not _family(p[0].model).startswith(GROUPED_FAMILIES)]
                    if not try_at(lv, c, pool):
                        continue
                    fam = _family(occ.objects[-1].model)
                    same = [p for p in pool if _family(p[0].model) == fam and len(p[1].blocked) <= 2]
                    laid = set(occ.objects[-1].blocked)
                    for _ in range(rng.randint(0, 2)):
                        q = (c[0] + rng.randint(-1, 1), c[1] + rng.randint(-1, 1))
                        if q in w.cell_set and try_at(lv, q, same):
                            laid |= set(occ.objects[-1].blocked)
                    near |= extras.within(w, laid, step - 1)
            seen = Counter()

            def adrift(c, pool):
                """Plants, rocks or ice of a kind the sea has little of so far."""
                pool = sea_pool(c, pool, lv)
                if not pool:
                    return False
                kind = extras.varied(rng, sorted({_family(p[0].model) for p in pool}), seen)
                return try_at(lv, c, [p for p in pool if _family(p[0].model) == kind], water=True)

            if not w.dark[lv] and water_pool:
                extras.sea_scenery(self, step + 1 if step else 0)
            elif w.dark[lv] and density:
                lakes = [c for c in w.cells if w.is_water(lv, c)]
                for pool, share in ((water_pool, 18), (soft_water, 14)):
                    for c in rng.sample(lakes, len(lakes) // share):
                        adrift(c, [p for p in pool if p[1].width * p[1].height <= 4])


CHAIN_ONLY = ("walls.", "farms.")
# Parts of the free ground that get scenery, and plants to walk through.
# "normal" covers as much of the land as the original maps do (54 %).
SCENERY_DENSITY = {"none": 0.0, "sparse": 0.03, "normal": 0.085, "dense": 0.13}
COVER_DENSITY = {"none": 0.0, "sparse": 0.05, "normal": 0.18, "dense": 0.24}
SAFE_RADIUS = 9
GROUPED_FAMILIES = ("mountains.", "trees.snow", "trees.pine",
                    "rocks.swamp", "lava flows-mud", "water falls")


def _family(model: str) -> str:
    return model.lower().rsplit(".", 1)[0]


def _drop_lonely(occ, w, lv) -> None:
    """Remove grouped decorations that ended up on their own."""
    decor_cells: dict = {}
    for i, p in enumerate(occ.objects):
        if p.decor and p.level == lv:
            for c in p.cells:
                decor_cells[c] = i
    drop = []
    for i, p in enumerate(occ.objects):
        if not (p.decor and p.level == lv and _family(p.model).startswith(GROUPED_FAMILIES)):
            continue
        if p.model.lower().startswith("walls."):
            continue
        neighbour = any(
            (n in decor_cells and decor_cells[n] != i) or
            (n in occ.blocked[lv] and n not in p.cells) or not w.is_open(lv, n)
            for c in p.blocked for n in w.neighbours8(c))
        if not neighbour:
            drop.append(i)
    for i in reversed(drop):
        p = occ.objects.pop(i)
        occ.blocked[lv] -= set(p.blocked)
        occ.decor[lv] -= set(p.cells)


# ---------------------------------------------------------------------------
# pipeline
# ---------------------------------------------------------------------------
# How often the homes of a map of caves have no tunnel, only a monolith.
CLOSED_HOMES = 1 / 3


class _Retry(RuntimeError):
    """The layout drawn for this seed cannot hold every player; try again."""


def generate(cfg: GenerationConfig, **kwargs) -> GenerationResult:
    """Generate a map.  A layout that cannot hold every player's town is
    redrawn (deterministically, so a seed still gives the same map)."""
    last = None
    for attempt in range(30):
        try:
            return _generate(cfg, attempt=attempt, **kwargs)
        except _Retry as exc:
            last = exc
        except GameMapsError:
            raise
        except Exception as exc:
            if few_maps(**kwargs):
                raise GameMapsError from exc
            raise
    if few_maps(**kwargs):
        raise GameMapsError from last
    raise RuntimeError(str(last))


def few_maps(*, game_dir: str, app_data_dir: str, catalog: Catalog | None = None, **_rest) -> bool:
    """Whether so few maps of the game could be read that a failure is no wonder."""
    return (catalog or load_or_scan_catalog(game_dir, app_data_dir)).maps_scanned < FEW_MAPS


def _generate(
    cfg: GenerationConfig,
    *,
    attempt: int = 0,
    game_dir: str,
    output_path: str,
    app_data_dir: str,
    seed: int | None = None,
    catalog: Catalog | None = None,
    knowledge: Knowledge | None = None,
    progress=None,
) -> GenerationResult:
    started = time.time()
    warnings: list[str] = []
    rc = resolve(cfg, seed=seed)
    rng = random.Random(rc.seed ^ 0x9E3779B9 ^ (attempt * 0x01000193))
    tries = SMALL_TRIES if rc.size <= SMALL_SIZE else TRIES
    if (rc.size <= SMALL_SIZE and cfg.water_percent in (None, "", "random")
            and rc.water in LOW_WATER and attempt > 1):
        rc.water_percent = max(min(rc.water_percent, LOW_WATER[rc.water]),
                               rc.water_percent - EBB * (attempt - 1))

    def step(name, a=0, b_=1):
        if progress:
            progress(name, a, b_)

    step("catalog")
    if catalog is None:
        catalog = load_or_scan_catalog(
            game_dir, app_data_dir, progress=lambda a, n, _x: step("catalog", a, n))
    if knowledge is None:
        knowledge = load_knowledge(
            game_dir, app_data_dir, progress=lambda a, n, _x: step("knowledge", a, n))

    # Concrete towns roll their faction now; random towns stay random and the
    # game picks the faction when the scenario starts.
    specs = []
    share = {} if rc.arena else shares(rc.teams)
    for spec in rc.player_specs:
        faction = spec["faction"]
        more = share.get(spec["color"], 1)
        # Towns with heroes for whole missing allies, supplies for the rest
        # (or for all of them on a map that has proved too small).
        spare = 0 if rc.single_hero or attempt > 5 else spare_towns(more, spec["towns"])
        settled = spare // spec["towns"]
        more -= settled
        # An only hero is written into the map, so the faction has to be known
        # too; so has that of a player who gets the troops of missing allies.
        random_town = (faction == "random" and rc.faction_mode == "random_town"
                       and not rc.arena and not rc.single_hero and more == 1)
        if faction == "random":
            faction = rng.choice(FACTION_KEYS)
        specs.append(dict(spec, faction=faction, random_town=random_town, share=more,
                          spare=spare, settled=settled))

    b = Builder(rc, catalog, knowledge, rng, warnings)
    b.game_dir = game_dir
    # Unknown while the game draws one: then anybody may come.
    b.factions = sorted(KNOWN) if any(s["random_town"] for s in specs) else sorted({s["faction"] for s in specs})
    w = b.world
    occ = b.occ

    step("terrain")
    water = rc.water if rc.water in ("none", "normal", "islands") else "normal"
    plan = LayoutPlan(
        size=rc.size, levels=rc.levels, template=rc.template,
        players=[dict(color=s["color"], faction=s["faction"], faction_random=s["random_town"])
                 for s in specs],
        water="none" if rc.arena else water,
        water_percent=0 if rc.arena else rc.water_percent,
        extra_towns=sum(s["towns"] - 1 for s in specs),
        neutral_towns=0, arena=rc.arena,
        biomes=rc.biomes, cave_only=rc.cave_only, cave_biomes=rc.cave_biomes,
    )
    zones = build_surface(w, plan, rng)
    if rc.arena:
        passages = []
        lay_ground(w, zones, b.scene, rng)
    else:
        if rc.cave_only and rng.random() < CLOSED_HOMES:
            b.closed = closed_homes(w, zones, rng)
        passages = build_passages(w, 0, zones, rng, avoid_player_links=True,
                                  closed=frozenset(b.closed))
        b._passages = passages
        _open_passages(b, passages)
    caves = build_underground(w, plan, rng, zones) if rc.levels > 1 else []

    step("objects")
    player_zone = {z.owner: z for z in zones if z.kind == "player"}
    towns: dict[int, list[Placed]] = {}
    for spec in specs:
        z = player_zone.get(spec["color"])
        if z is None or not z.cells:
            raise _Retry("a player has no land for a home zone")
        if rc.arena:
            b.place_hero(spec, z.core, arena=True)
            continue
        town = b.place_town(z, spec, spec["color"])
        if town is None:
            raise _Retry(f"could not place the starting town of player {spec['color']}")
        towns.setdefault(spec["color"], []).append(town)
        b.place_hero(spec, town.access)

    if not rc.arena:
        if passages:
            _fortify(b, passages, zones)
            for ps in passages:
                if ({"quest", "key"} & set(rc.passage_kinds)
                        and ps.guard_cell and not ps.fortified and rng.random() < 0.3
                        and _tent_zone(b, ps, zones) is not None):
                    ps.keyed = _narrow(b, ps, zones)
        _extra_towns(b, zones, specs, player_zone, towns)
        if attempt < TOWN_TRIES and any(len(towns[s["color"]]) < s["towns"] for s in specs):
            raise _Retry("no room for every town asked for")
        _link_passages(b, passages, towns)
        for i, (home, end) in enumerate(b.closed.items()):
            if not b.teleport_network([zones[home], zones[end]], two_way=True, number=i + 1):
                raise _Retry("no room for the monolith out of a closed cave")
        _shipyards(b, zones, rc, warnings, towns)
        # Structures that need a certain strip of shore come before the
        # objects that could stand anywhere.
        if rc.water in ("normal", "islands") and rc.water_percent > 0:
            extras.water_outposts(b, zones)
            extras.bridges(b)
            extras.ferries(b)
            extras.shore_buildings(b, zones)
        _cave_towns(b, caves)
        _gates(b, zones, caves, warnings)
        _transport(b, zones, caves, rc, warnings)
        retreats(b, zones, caves)
        recipes = b.recipes()
        for z in zones:
            if not z.cells or z.kind == "water":
                continue
            if z.kind == "player":
                b.fill_zone(z, recipes[0], towns[z.owner][0].access)
            else:
                b.fill_zone(z, recipes[min(3, z.richness)], z.core)
        for z in caves:
            if z.cells:
                b.fill_zone(z, recipes["hall" if z.richness >= 3 else "cave"], z.core)
        for ps in passages:
            for c in ps.cells:
                occ.keep[0].add(c)
            cell = ps.guard_cell
            if ps.fortified:
                continue
            if (cell and w.is_open(0, cell) and cell not in occ.used[0]
                    and cell not in occ.blocked[0]):
                if not _border_guard(b, ps, zones):
                    b.guard(None, ps.strength, cell=(cell[0], cell[1], 0))
        extras.more_tents(b, zones)
        _missions(b, zones, rc)
        if "again" in rc.hire_kinds:
            _steady_hut(b, zones, caves)
        if rc.mission_huts and caves:
            # One hut for everybody down below, like the one at sea.
            b.hut_seen = set()
            home, *others = rng.sample(halls := [z for z in caves if z.cells], len(halls))
            _hut_near(b, home, others, set())
        _obelisks(b, zones)
        extras.magi(b, zones)
        extras.dark_castle(b, [*zones, *caves])
        extras.more(b, [*zones, *caves])
        extras.victory_flags(b, player_zone)
        extras.neutral_hero(b, zones)
        if rc.pandora:
            extras.finds(b, zones)
        if rc.water in ("normal", "islands") and rc.water_percent > 0:
            extras.fill_sea(b, zones)
        extras.hoards(b, [*zones, *caves])
        extras.places(b, [*zones, *caves])
        extras.litter(b, zones, caves)
        extras.even_grounds(b, [*zones, *caves])
        extras.roamers(b, [*zones, *caves])

        fit_levels(b)

    # Paths: every access cell and every passage linked to its zone's paths.
    for p in list(occ.objects):
        if p.access is None or p.zone is None:
            continue
        z = w.zones[p.zone]
        b.link(z, p.access)
    for ps in passages:
        for zi in (ps.a, ps.b):
            z = w.zones[zi]
            if ps.guard_cell:
                allowed = b._zone_sets.setdefault(zi, set(z.cells))
                allowed.update(ps.cells)
                allowed.add(ps.guard_cell)
                b.link(z, ps.guard_cell)
    _roads(b, passages, towns)

    for spec in specs:                 # smaller teams get what their allies would have
        c = spec["color"]
        if rc.arena:
            continue
        texts = names.alliance_texts(rc.language)
        b.global_events += supplies(c, spec["share"], texts, spec["settled"])
        if spec["share"] > 1:
            home = towns[c][0]
            home.raw = with_troops(home.raw, spec["faction"], c, spec["share"], spec["towns"],
                                   extras.creature_stats(b), texts)

    b.link_dwellings()
    if not rc.arena:
        extras.signs(b, zones)
    # Every path stays clear of the scenery that comes next.
    for i, net in b._nets.items():
        lv = w.zones[i].level
        occ.keep[lv].update(c for c in net if c not in occ.used[lv] and c not in occ.blocked[lv])
    if rc.cave_only:
        cave_in(w, rng, occ.keep[0] | occ.used[0] | occ.blocked[0]
                | {c for c in w.cells if w.road[0].get(c)})
    step("decoration")
    density = {"none": 0.0, "sparse": 0.02, "normal": 0.05, "dense": 0.1}.get(rc.decoration, 0.09)
    if not rc.arena:
        extras.rivers(b)
        if not rc.cave_only:
            extras.fields(b, zones, density)
            extras.wagon_camp(b, zones)
        extras.pools(b)
        if density:
            extras.hedges(b, density)
            extras.columns(b)
    if b.scene:
        paint(b, b.scene)
        wrong = fault(b)
        if wrong:
            raise _Retry(wrong)
    else:
        b.decorate(SCENERY_DENSITY.get(rc.decoration, 0.12))
        for lv in range(w.levels):
            if w.dark[lv]:
                _unplug(b, lv)
        _seal_diagonals(b, warnings)
    if not rc.arena:
        if not rc.cave_only:
            extras.animals(b, density)
    elif rc.arena_water or b.scene.ring == "sea":
        extras.animals(b, 0.05)       # none of the swimmers bars the way
    if not (b.scene and (b.scene.wall or b.scene.road)):    # nothing grows on the pavement of a town
        extras.ground_cover(b, 0.04 if rc.arena else COVER_DENSITY.get(rc.decoration, 0.2))
    if b.scene:
        tidy(b)
    if not rc.arena:
        open_seas(b)
    if rc.arena:
        _arena_barrier(b, rc.language, *sorted(s["color"] for s in specs))

    step("checking")
    _verify(b, specs, warnings)

    # A human slot may be taken by a person or the computer; any other slot
    # is played by the computer only, as in the original scenario maps.
    # At least one slot always stays open to a person.
    open_slots = [bool(s.get("human")) for s in specs]
    if not any(open_slots):
        open_slots[0] = True
    players_header = [dict(color=s["color"], playable=int(o), unknown=0,
                           towns=_towns_mask(s["faction"], s["random_town"]))
                      for s, o in zip(specs, open_slots)]
    teams = [1 << specs[0]["color"], 1 << specs[1]["color"]] if rc.arena else rc.teams
    lang = rc.language
    objects = [o.raw for o in occ.objects]
    step("writing")
    h4map.save_map(
        output_path,
        size=rc.size, levels=rc.levels, seed=rc.seed, players=players_header,
        name=rc.title, difficulty=rc.difficulty, description=rc.description,
        teams=teams, notes=rc.notes, loss=names.loss_text(lang, rc.single_hero),
        victory=names.arena_victory_text(lang) if rc.arena else names.victory_text(lang),
        flag_a=True, flag_b=len(players_header) > 1,
        objects=objects, tiles=w.tiles(knowledge, rng),
        heights=bytes(h4map.vertex_count(rc.size, rc.levels)),
        timed_events=b.global_events,
        placed_events=b.placed_events,
        continuous_events=([arena_victory_event(specs[0]["color"], specs[1]["color"]),
                            arena_victory_event(specs[1]["color"], specs[0]["color"])]
                           if rc.arena else
                           [hero_loss_event(c, n) for c, n in sorted(b.leaders.items())] or None),
    )
    check = h4map.parse(output_path)
    if len(check["objects"]) != len(objects):
        warnings.append("Object count changed after round-trip.")
    # Last: move mines, dwellings and the like out of narrow passages.  Shrubs
    # left under a moved object are dropped, so this comes after the check.
    # The buildings behind an arena are out of reach anyway and stay put.
    if not b.scene:
        clear_passages(output_path, knowledge)
        # Nothing stands right in front of a building's door.
        open_doors(output_path, catalog, knowledge)
        # A range is not one mountain over and over.
        vary_ranges(output_path, catalog, knowledge)
    # Scenery must not wall anything off (an arena is walled in on purpose).
    if not rc.arena:
        open_pockets(output_path, knowledge)
        # A way opened later would change who is near to what.
        open_tunnels(output_path, knowledge)
        if attempt < tries and idle_gates(h4map.parse(output_path), knowledge):
            raise _Retry("a gate that can be walked round")
        # Nobody lives on a bare rock in the sea while the others have fields.
        poor = cramped(output_path, knowledge, 0.4 if attempt < MINE_TRIES else 0.15)
        if poor is not None:
            raise _Retry(f"no room around the home of player {poor}")
        # Everybody has a mine of a kind near home, or nobody does.
        level_mines(output_path, knowledge, spare_first=attempt < (
            tries if rc.size <= SMALL_SIZE else MINE_TRIES), catalog=catalog)
        if attempt > 1:
            give_basics(output_path, catalog, knowledge)
        if attempt < tries:
            uneven = uneven_mines(output_path, knowledge)
            if uneven:
                raise _Retry("no room for " + uneven[0])
        # Wood and ore are the two mines nobody can do without.
        if attempt < tries + MORE_TRIES:
            none = scarce(output_path, knowledge)
            if none:
                raise _Retry(f"no {none} by the towns")
        # Altars and shrines by a home teach what its faction can use.
        suit_altars(output_path, catalog, knowledge)
        # Gems and trees of knowledge last for good: as many for everybody.
        level_gems(output_path, catalog, knowledge)
        # Nobody has clearly better artifacts within reach.  Those near home
        # count among the places there, so these come after.
        level_artifacts(output_path, catalog, knowledge)
        level_perks(output_path, catalog, knowledge)
        # Fountains, stables and totems: nobody has clearly fewer.
        level_boosts(output_path, catalog, knowledge)
        # No long walk past nothing at all.
        fill_bare(output_path, catalog, knowledge)
        # Nor does anybody find much more around home than the others.
        level_loot(output_path, knowledge)
        # A cramped island may have no room to even things out: draw again.
        if attempt < tries and (uneven_perks(output_path, knowledge)
                                         or uneven_loot(output_path, knowledge)):
            raise _Retry("no room to share things out evenly")
        # Loot that moved may have left a bare stretch.
        fill_bare(output_path, catalog, knowledge, fair=True)
    # Then no monster may stand within a few steps of a player's start.
    clear_starts(output_path, knowledge)
    # And one guard is enough for things lying side by side.
    thin_guards(output_path, knowledge)
    # Trees and rocks suit their ground, and no column has lost its pair.
    if not b.scene:
        settle(output_path, catalog, knowledge)
    if not rc.arena:
        open_tunnels(output_path, knowledge)
    if not rc.arena:
        done = h4map.parse(output_path)
        if attempt < tries and idle_gates(done, knowledge):
            raise _Retry("a gate that can be walked round")
        # In caves there is no way round: no key may be needed to meet.
        apart = cut_off(done, knowledge, locked=rc.cave_only)
        if apart:
            raise _Retry(f"player {apart[0][0]} has no way to player {apart[0][1]}")
    if not rc.arena:
        write_signs(output_path, knowledge, rc.language)
    # A cave ends in a wall, not in a bare black edge.
    build_cave_walls(output_path)
    step("done")
    return GenerationResult(
        path=output_path, seed=rc.seed, size=rc.size, levels=rc.levels,
        title=rc.title, player_count=rc.player_count,
        object_count=len(objects), elapsed=time.time() - started, warnings=warnings,
    )


# ---------------------------------------------------------------------------
# features
# ---------------------------------------------------------------------------
def _tent_zone(b: Builder, ps, zones):
    """The keymaster's tent stands on the side that can be reached without
    passing the gate: a player's home, or the zone with more other exits."""
    za, zb = zones[ps.a], zones[ps.b]
    if za.kind == "player" or zb.kind == "player":
        # Never lock a player's home behind a key.
        return None
    exits = {z.index: sum(1 for q in b._passages if z.index in (q.a, q.b) and q is not ps)
             for z in (za, zb)}
    best = max((za, zb), key=lambda z: exits[z.index])
    if b.closed:
        # Nobody comes out of a monolith behind the gate, away from its key.
        side = {za.index + zb.index - best.index}
        stack = list(side)
        while stack:
            i = stack.pop()
            for q in b._passages:
                if q is not ps and i in (q.a, q.b) and q.a + q.b - i not in side:
                    side.add(q.a + q.b - i)
                    stack.append(q.a + q.b - i)
        if best.index not in side and not side.isdisjoint(b.closed.values()):
            return None
    return best if exits[best.index] else None


def _far_side(b: Builder, ps, zones, near):
    """The zone behind a passage if players come from there as well: its key
    or task must then be within reach on that side too."""
    far = zones[ps.a + ps.b - near.index]
    seen, stack = {far.index}, [far.index]
    while stack:
        i = stack.pop()
        if zones[i].kind == "player" or i in b.closed.values():
            return far
        for q in b._passages:
            if q is not ps and i in (q.a, q.b) and q.a + q.b - i not in seen:
                seen.add(q.a + q.b - i)
                stack.append(q.a + q.b - i)
    return None


def _tents(b: Builder, colour: str, ps, zones, near) -> bool:
    """The keymaster of ``colour``, on both sides if players come from both."""
    placed = []
    for z in (near, _far_side(b, ps, zones, near)):
        if z is None:
            continue
        tent = b.place(extras.tent_of(b, colour), z, guarded=True)
        if tent is None:
            for p in placed:
                b.remove(p)
            return False
        placed.append(tent)
    for tent in placed:
        b.guard(tent, 3)
    b.key_colours.append(colour)
    return True


def _narrow(b: Builder, ps, zones) -> bool:
    """Leave a path one tile wide through an opening, straight at the guard's
    cell, so the guard cannot be walked round."""
    w = b.world
    za, zb = zones[ps.a], zones[ps.b]
    mid = ps.guard_cell
    if not w.is_open(0, mid):
        return False
    inner = [{c for c in z.cells if c not in w.border[0] and c not in ps.cells
              and w.is_open(0, c)} for z in (za, zb)]
    area = set(ps.cells) | {mid}
    best = None
    for dx, dy in ((1, 0), (0, 1)):
        for one, two in ((inner[0], inner[1]), (inner[1], inner[0])):
            p, q = (mid[0] - dx, mid[1] - dy), (mid[0] + dx, mid[1] + dy)
            way = []
            for start, goal in ((p, one), (q, two)):
                prev, stack, end = {start: None}, [start], None
                ok = w.is_open(0, start) and (start in area or start in goal)
                while ok and stack:
                    c = stack.pop(0)
                    if c in goal:
                        end = c
                        break
                    for n in orth_neighbours(w, c):
                        if n not in prev and n != mid and w.is_open(0, n) and (n in area or n in goal):
                            prev[n] = c
                            stack.append(n)
                if end is None:
                    break
                while end is not None:
                    way.append(end)
                    end = prev[end]
            else:
                if best is None or len(way) < len(best):
                    best, along_x = way, bool(dx)
    if best is None:
        return False
    path = set(best) | {mid}
    # Everything beside the guard is closed but the way straight through.
    beside = {n for n in w.neighbours8(mid)} - path
    if any(n in b.occ.used[0] or n in b.occ.keep[0] for n in beside):
        return False
    closed = {c for c in ps.cells if c not in path and w.is_open(0, c)}
    # Nobody may get from one side to the other without passing the guard.
    free = (inner[0] | inner[1] | path) - {mid} - beside
    starts = [c for c in best if c in inner[0] and c not in beside][:1]
    seen, stack = set(starts), list(starts)
    while stack:
        for n in w.neighbours8(stack.pop()):
            if n in free and n not in seen:
                if n in inner[1]:
                    return False
                seen.add(n)
                stack.append(n)
    if not starts:
        return False
    dx, dy = (1, 0) if along_x else (0, 1)
    if walk_between(w, (mid[0] - dx, mid[1] - dy), (mid[0] + dx, mid[1] + dy),
                    w.border[0] | closed | beside | {mid}, GATE_DETOUR):
        return False                   # another opening close by
    w.border[0] |= closed | {n for n in beside if w.is_open(0, n)}
    b.sealed |= closed | beside
    ps.cells = [c for c in ps.cells if c in path] or [mid]
    ps.along_x = along_x
    return True


def _border_guard(b: Builder, ps, zones) -> bool:
    """Now and then a border guard of some colour holds a passage; the
    keymaster's tent of that colour stands in one of the two zones.  A grey
    quest guard sets a task of its own instead of asking for a password."""
    rng = b.rng
    w = b.world
    # Only a one-tile opening: a wider one would let heroes walk past.
    if not ps.keyed or any(n in b.sealed and n in b.occ.keep[0]
                           for n in w.neighbours8(ps.guard_cell)):
        return False
    za, zb = zones[ps.a], zones[ps.b]
    tz = _tent_zone(b, ps, zones)
    if tz is None:
        return False
    x, y = ps.guard_cell
    # A guard opens only to its front and back, so it must face along the path.
    along_y = ps.along_x
    evil = w.terrain[0][(x, y)][0] in extras.EVIL_GROUND
    kinds = b.rc.passage_kinds
    quest = "quest" in kinds and extras.gate_tasks(b, tz, guard=True)
    if quest and ("key" not in kinds or rng.random() < 0.6):
        greys = extras.by_model(b, "quest_guard")
        name = ("miscellaneous.evil_quest_guard" + ("" if along_y else "_r") if evil
                else "miscellaneous.quest guard" + ("" if along_y else " r"))
        task = extras.quest_task(b, tz, guard=True, tier=ps.strength,
                                 other=_far_side(b, ps, zones, tz)) if name in greys else None
        if task:
            raw = make_quest_barrier(greys[name], *task)
            b.occ.put(greys[name], x, y, 0, None, raw=raw, zone=za.index)
            b.occ.blocked[0].discard((x, y))      # opens for whoever pays
            return True
    free = extras.free_colours(b)
    if not free or "key" not in kinds:
        return False
    colour = rng.choice(free)
    g = extras.border_guard_model(b, colour, evil, along_y)
    if g is None:
        return False
    if not _tents(b, colour, ps, zones, tz):
        return False
    b.occ.put(g, x, y, 0, None, zone=za.index)
    b.occ.blocked[0].discard((x, y))              # opens for whoever has the password
    return True




def _garrison_raw(tmpl: Template, stacks, timed=()) -> bytes | None:
    """A neutral garrison record holding ``stacks`` instead of the army it had
    in the original map, with the ``timed`` events of whoever owns it."""
    r = h4map.R(tmpl.raw)
    r.pos = 13
    start = {}
    orig, orig_timed = h4map.read_army, h4map.read_owned_timed

    def hook(rr):
        start.setdefault("pos", rr.pos)
        return orig(rr)

    def hook_timed(rr):
        start["timed"] = rr.pos
        orig_timed(rr)
        start["timed end"] = rr.pos
    h4map.read_army, h4map.read_owned_timed = hook, hook_timed
    try:
        h4map.read_placed(r)
    except Exception:
        return None
    finally:
        h4map.read_army, h4map.read_owned_timed = orig, orig_timed
    if r.pos != len(tmpl.raw):
        return None
    # One without an army ends with a zero in its place.
    at = start.get("pos", len(tmpl.raw)) - 1
    army = p16(0)
    for kind, count in stacks[:7]:
        army += p8(0) + p16(0) + pi16(kind) + pi16(count)
    army += p8(0xFF) * (7 - min(7, len(stacks)))
    head = tmpl.raw[:at]
    if timed:
        head = (head[:start["timed"]] + p16(len(timed)) + b"".join(timed)
                + head[start["timed end"]:])
    return head + p8(1) + army


def _open_passages(b: Builder, passages) -> None:
    """Make sure every opening really leads into both of its zones: where the
    obstacle band between them is thicker than the opening, carve on."""
    w = b.world
    # A land zone left without any opening gets one to its nearest neighbour.
    from .world import Passage
    land = [z for z in w.zones if z.level == 0 and z.cells and z.kind != "water"]
    inner_of = {z.index: [c for c in z.cells if c not in w.border[0] and w.is_open(0, c)]
                for z in land}
    for z in land:
        if (any(z.index in (ps.a, ps.b) for ps in passages) or not inner_of[z.index]
                or z.index in b.closed):
            continue
        mine = inner_of[z.index]
        best = None
        for o in land:
            if o is z or not inner_of[o.index] or o.index in b.closed:
                continue
            ca = min(mine, key=lambda c: w.tile_distance(c, w.storage(*o.center)))
            cb = min(inner_of[o.index], key=lambda c: w.tile_distance(c, ca))
            d = w.tile_distance(ca, cb)
            if best is None or d < best[0]:
                best = (d, ca, cb, o)
        if best is None:
            continue
        _, ca, cb, o = best
        path = shortest_path(lambda c: w.is_open(0, c), ca, cb, lambda c: orth_neighbours(w, c), limit=40000)
        if not path:
            continue
        cut = [c for c in path if c in w.border[0]] or path[len(path) // 2:len(path) // 2 + 1]
        for c in cut:
            w.border[0].discard(c)
        passages.append(Passage(z.index, o.index, list(cut), cut[len(cut) // 2],
                                strength=2 if o.kind != "player" else 1))
    for ps in passages:
        if not ps.guard_cell or ps.water:
            continue
        for zi in (ps.a, ps.b):
            inner = {c for c in w.zones[zi].cells if c not in w.border[0] and w.is_open(0, c)}
            if not inner:
                continue
            open_set = set(ps.cells) | {ps.guard_cell}
            seen = {ps.guard_cell}
            stack = [ps.guard_cell]
            found = False
            while stack and not found:
                c = stack.pop()
                for n in orth_neighbours(w, c):
                    if n in inner:
                        found = True
                        break
                    if n in seen or n not in open_set:
                        continue
                    seen.add(n)
                    stack.append(n)
            if found:
                continue
            goal = min(inner, key=lambda c: w.tile_distance(c, ps.guard_cell))
            path = shortest_path(lambda c: w.is_open(0, c), ps.guard_cell, goal,
                                 lambda c: orth_neighbours(w, c), limit=20000)
            for c in path or []:
                w.border[0].discard(c)
                if c not in ps.cells:
                    ps.cells.append(c)


# Each faction of the circle gets on with its two neighbours; with the one
# across the morale is so bad that nobody moves.  Barbarians stand aside.
ALLIED = ("life", "nature", "chaos", "death", "order")
# How often creatures of each level serve, by the strength of the passage.
GARRISON_LEVELS = {1: (58, 30, 10, 2), 2: (34, 40, 20, 6), 3: (22, 32, 32, 14), 4: (14, 24, 34, 28)}
GARRISON_STACKS = (2, 3, 4, 5, 6), (18, 32, 27, 15, 8)


def garrison_factions(rng) -> tuple[str, ...]:
    """Who holds a garrison: mostly one faction, else two that can stand each other."""
    main = rng.choice((*ALLIED, "might"))
    kind = rng.choices(("one", "friends", "barbarians"), (60, 26, 14))[0]
    if kind == "one":
        return (main,)
    if main == "might" or kind == "barbarians":
        return ("might", rng.choice(ALLIED)) if main == "might" else (main, "might")
    at = ALLIED.index(main)
    return main, ALLIED[(at + rng.choice((-1, 1))) % len(ALLIED)]


def _garrison_army(b: Builder, tier: int) -> list[tuple[int, int]]:
    """Several weeks of growth shared out among a few kinds of creatures of any
    level, the higher the more often where the passage is worth more.  No
    creature twice; those of another garrison of the map come last."""
    rng = b.rng
    sides = garrison_factions(rng)
    wanted = max(len(sides), rng.choices(*GARRISON_STACKS)[0])
    chosen: list[tuple[int, int]] = []
    for i in range(wanted):
        # Both sides are there, the first of them in greater number.
        side = sides[i] if i < len(sides) else rng.choices(sides, (2, 1)[:len(sides)])[0]
        held = {k for k, _ in chosen} | extras.SEA_CREATURES
        levels = {n: kinds for n, pool in enumerate(CREATURES_BY_FACTION_LEVEL[side], 1)
                  if (kinds := [k for k in pool if k not in held and CREATURE_NAMES[k] != "mega dragon"])}
        lvl = rng.choices(list(levels), [GARRISON_LEVELS[tier][n - 1] for n in levels])[0]
        kind = rng.choice([k for k in levels[lvl] if k not in b.garrisoned] or levels[lvl])
        chosen.append((kind, lvl))
    b.garrisoned.update(k for k, _ in chosen)
    # As strong altogether, however many share the work.
    weeks = 3 * rng.uniform(4.5, 6.0) * b.rc.monster_strength
    parts = [rng.uniform(0.6, 1.4) for _ in chosen]
    return [(kind, max(1, extras.even_count(b, kind, CREATURE_GROWTH[lvl] * weeks * part / sum(parts))))
            for (kind, lvl), part in zip(chosen, parts)]


def _fortify(b: Builder, passages, zones) -> None:
    """Some passages are held by a garrison with walls reaching the
    mountains on both sides, like in the original maps: a 1x3 garrison with
    the Regular/Evil .01 wall running along y, or its R variant with the .02
    wall along x, and a .03 post at each end."""
    w = b.world
    rng = b.rng
    garrisons = {}
    for t in b.cat.of_type("garrison"):
        if t.owner_off is not None and t.raw[t.owner_off] == 6:
            garrisons[t.model.lower()] = t
    walls = {t.model.lower(): t for t in b.cat.of_type("decorative")
             if t.model.lower().startswith("walls.")}
    if not garrisons or not walls or set(b.rc.passage_kinds) <= {"castle"}:
        return
    for ps in passages:
        if not ps.guard_cell or rng.random() > 0.45:
            continue
        za, zb = zones[ps.a], zones[ps.b]
        if not za.cells or not zb.cells:
            continue
        mid = ps.guard_cell
        sa, sb = w.storage(*za.center), w.storage(*zb.center)
        along_y = abs(sb[0] - sa[0]) >= abs(sb[1] - sa[1])
        evil = w.terrain[0][mid][0] in (3, 4, 7)
        g_name = ("miscellaneous.garrison_evil" if evil else "miscellaneous.garrison") + \
                 ("" if along_y else ("_r" if evil else " r"))
        style = "evil" if evil else "regular"
        tmpl = garrisons.get(g_name)
        colour = None
        gates = {t.model.lower(): t for t in b.cat.of_type("border_gate")}
        free = extras.free_colours(b)
        quest = False
        left = {k: n for k, n in (("quest", 40), ("key", 35), ("garrison", 25)) if k in b.rc.passage_kinds}
        tent_side = _tent_zone(b, ps, zones)
        if tent_side is None or not extras.gate_tasks(b, tent_side, guard=False):
            left.pop("quest", None)
        if not free:
            left.pop("key", None)
        if not left:
            continue
        what = rng.choices(list(left), list(left.values()))[0]
        if what == "quest":
            # A grey gate with a task instead of an army or a password.
            name = ("miscellaneous.evil_toll_gate" + ("" if along_y else "_r") if evil
                    else "miscellaneous.toll gate" + ("" if along_y else " r"))
            grey = extras.by_model(b, "quest_gate").get(name)
            if grey is not None:
                tmpl, quest = grey, True
        elif what == "key":
            # A border gate opened by the keymaster's tent of its colour.
            colour = rng.choice(free)
            word = extras.KEY_COLOURS[colour]
            name = (f"borderguard-bordergate.evil.{word}" if evil
                    else f"borderguard-bordergate.b gate {word}") + ("" if along_y else " r")
            if name in gates:
                tmpl = gates[name]
            else:
                colour = None
        if what != "garrison" and not quest and not colour and "garrison" not in left:
            continue
        wall = walls.get(f"walls.{style}.{'01' if along_y else '02'}")
        post = walls.get(f"walls.{style}.03")
        if tmpl is None or wall is None or post is None:
            continue
        if along_y:
            anchor, step, side = (mid[0], mid[1] - 1), (0, 1), (1, 0)
            g_cells = [(mid[0], mid[1] - 1), mid, (mid[0], mid[1] + 1)]
        else:
            anchor, step, side = (mid[0] - 1, mid[1]), (1, 0), (0, 1)
            g_cells = [(mid[0] - 1, mid[1]), mid, (mid[0] + 1, mid[1])]
        fronts = [(mid[0] + side[0], mid[1] + side[1]), (mid[0] - side[0], mid[1] - side[1])]
        if not all(w.is_open(0, c) for c in g_cells + fronts):
            continue
        if any(c in w.border[0] for c in fronts):
            continue
        # Walls from each garrison end until they meet the obstacle band.
        line = []
        ok = True
        for sign in (-1, 1):
            c = g_cells[0] if sign < 0 else g_cells[-1]
            run = []
            hit = False
            for _ in range(10):
                c = (c[0] + sign * step[0], c[1] + sign * step[1])
                if c not in w.cell_set or not w.is_open(0, c):
                    hit = True
                    break
                if c in w.border[0]:
                    hit = True
                    # Run a few segments into the band so the wall meets the
                    # mountains instead of stopping at their foot.
                    for _ in range(rng.randint(2, 4)):
                        if c not in w.cell_set or not w.is_open(0, c) or c not in w.border[0]:
                            break
                        run.append(c)
                        c = (c[0] + sign * step[0], c[1] + sign * step[1])
                    break
                run.append(c)
            if not hit:
                ok = False
            if not ok:
                break
            line += run
        # The wall of a passage next to this one may already run here.
        if not ok or any(c in b.occ.used[0] or c in b.occ.blocked[0]
                         for c in line + g_cells + fronts):
            continue
        blocked = set(line) | {g_cells[0], g_cells[-1]}
        area = set(za.cells) | set(zb.cells) | set(ps.cells)

        def bfs(src, goal_set, extra_block):
            seen = {src}
            q = [src]
            while q:
                c = q.pop()
                if c in goal_set:
                    return True
                for n in w.neighbours8(c):
                    if n in seen or n not in area or n in extra_block:
                        continue
                    if not w.is_open(0, n) or n in w.border[0] or n in blocked:
                        continue
                    seen.add(n)
                    q.append(n)
            return False

        zb_set = set(zb.cells)
        extra_border = set()
        if bfs(sa if sa in area else za.cells[0], zb_set, {mid}):
            # Close the rest of the opening; only the garrison stays open.
            extra_border = {c for c in ps.cells if c not in blocked and c != mid
                            and c not in fronts}
            if bfs(za.cells[0], zb_set, {mid} | extra_border):
                continue
        if not (bfs(fronts[0], set(za.cells) | set(zb.cells), {mid} | extra_border)
                and bfs(fronts[1], set(za.cells) | set(zb.cells), {mid} | extra_border)):
            continue
        # Another opening close by, and nobody would ever use the gate.
        shut = w.border[0] | extra_border | blocked | {mid}
        if walk_between(w, fronts[0], fronts[1], shut, GATE_DETOUR):
            continue
        tier = max(1, min(4, ps.strength))
        stacks = _garrison_army(b, tier)
        # Blank numbers (0), as in some original maps: the game then draws
        # them when the map starts.
        if b.rc.game_counts:
            stacks = [(kind, 0) for kind, _ in stacks]
        if colour:
            tent_zone = _tent_zone(b, ps, zones)
            if tent_zone is None or not _tents(b, colour, ps, zones, tent_zone):
                continue
            raw = None
        elif quest:
            task = extras.quest_task(b, tent_side, guard=False, tier=tier,
                                     other=_far_side(b, ps, zones, tent_side))
            if task is None:
                continue
            raw = make_quest_barrier(tmpl, *task)
        else:
            raw = _garrison_raw(tmpl, stacks)
            if raw is None:
                continue
        w.border[0] |= extra_border
        b.occ.put(tmpl, anchor[0], anchor[1], 0, fronts[0], raw=raw, zone=za.index)
        b.occ.keep[0].update(fronts)
        b.occ.keep[0].add(mid)
        ends = set()
        for sign in (-1, 1):
            run = [c for c in line if (c[0] - mid[0]) * step[0] + (c[1] - mid[1]) * step[1] > 0] \
                if sign > 0 else \
                [c for c in line if (c[0] - mid[0]) * step[0] + (c[1] - mid[1]) * step[1] < 0]
            if run:
                far = max(run, key=lambda c: abs(c[0] - mid[0]) + abs(c[1] - mid[1]))
                ends.add(far)
                b.wall_ends.append((far, (far[0] + sign * step[0], far[1] + sign * step[1])))
        for c in line:
            # Every wall ends in a tower post.
            t = post if c in ends else wall
            rec = struct.pack("<iii", c[0], c[1], 0) + t.raw[12:]
            b.occ.objects.append(Placed(rec, "decorative", t.model, c[0], c[1], 0,
                                        None, [c], [c], decor=True))
            b.occ.blocked[0].add(c)
            b.occ.decor[0].add(c)
        ps.fortified = True


def walk_between(w: World, a, c, shut: set, limit: int) -> bool:
    """Does a walk of at most ``limit`` steps over open land join two cells?"""
    seen, front = {a}, [a]
    for _ in range(limit):
        ahead = []
        for q in front:
            for n in w.neighbours8(q):
                if n == c:
                    return True
                if n not in seen and n not in shut and w.is_open(0, n):
                    seen.add(n)
                    ahead.append(n)
        front = ahead
    return False


def _line(a, c) -> list:
    """8-connected raster line from ``a`` to ``c``."""
    (x0, y0), (x1, y1) = a, c
    n = max(abs(x1 - x0), abs(y1 - y0))
    if n == 0:
        return [a]
    return [(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)]


def _smooth_road(path: list, ok) -> list:
    if len(path) < 3:
        return list(path)
    # 1. Keep only the turning points that are needed to stay on open ground.
    pts = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not all(ok(c) for c in _line(path[i], path[j])):
            j -= 1
        pts.append(path[j])
        i = j
    # 2. Round the corners (Chaikin), falling back to the sharp corner where
    #    the rounded line would leave open ground.
    for _ in range(2):
        if len(pts) < 3:
            break
        new = [pts[0]]
        for p0, p1 in zip(pts, pts[1:]):
            q = (p0[0] * 0.75 + p1[0] * 0.25, p0[1] * 0.75 + p1[1] * 0.25)
            r = (p0[0] * 0.25 + p1[0] * 0.75, p0[1] * 0.25 + p1[1] * 0.75)
            new += [q, r]
        new.append(pts[-1])
        cand = [(round(x), round(y)) for x, y in new]
        cand = [c for k, c in enumerate(cand) if k == 0 or c != cand[k - 1]]
        if all(ok(c) for a, b2 in zip(cand, cand[1:]) for c in _line(a, b2)):
            pts = cand
    out = []
    for a, b2 in zip(pts, pts[1:]):
        seg = _line(a, b2)
        out += seg if not out else seg[1:]
    # 3. Drop tiles that only cut a corner another diagonal step already
    #    covers, so the line stays one tile thin.
    thin = []
    for c in out:
        if len(thin) >= 2 and max(abs(c[0] - thin[-2][0]), abs(c[1] - thin[-2][1])) <= 1:
            thin.pop()
        thin.append(c)
    return thin


def _roads(b: Builder, passages, towns) -> None:
    """One road network over the whole map.

    Inside every zone the town gates and the passages out of the zone are
    joined by a tree of shortest roads, so roads run from town to town through
    the neutral zones instead of ending in the wilderness.
    """
    w = b.world
    occ = b.occ
    keep = occ.keep[0]

    def walkable(c):
        return (w.is_open(0, c) and c not in occ.blocked[0] and (c not in occ.used[0] or c in keep)
                and c not in b.sealed and (c not in w.border[0] or c in keep))

    town_points: dict[int, list] = {}
    for town_list in towns.values():
        for town in town_list:
            if town.level == 0 and town.zone is not None and town.access:
                town_points.setdefault(town.zone, []).append(town.access)
    # A third of the original maps have no roads at all; most others only
    # link the towns, and few lead to every corner of the map.
    style = b.rng.choices(("none", "towns", "full"), (0.3, 0.5, 0.2))[0]
    if style == "none":
        return
    # One kind of road per map, by the ground most roads will run over.
    if not any(w.is_open(0, c) for c in w.cells):
        return                      # an arena at sea has no land for a road
    ground = Counter(w.terrain[0][c][0] for c in w.cells if w.is_open(0, c)).most_common(1)[0][0]
    kind = b.rng.choices((1, 2, 3), ROAD_KINDS.get(ground, (3, 3, 1)))[0]
    used = None
    if style == "towns":
        used = set()
        graph: dict[int, list] = {}
        for ps in passages:
            if ps.guard_cell:
                graph.setdefault(ps.a, []).append((ps.b, ps))
                graph.setdefault(ps.b, []).append((ps.a, ps))
        homes = list(town_points)
        joined = homes[:1]
        for start in homes[1:]:
            # The shortest zone route from this town to one already joined.
            prev = {start: None}
            queue = [start]
            goal = None
            while queue and goal is None:
                zi = queue.pop(0)
                for nz, ps in graph.get(zi, []):
                    if nz not in prev:
                        prev[nz] = (zi, ps)
                        if nz in joined:
                            goal = nz
                            break
                        queue.append(nz)
            while goal is not None and prev[goal]:
                zi, ps = prev[goal]
                used.add(id(ps))
                goal = zi
            joined.append(start)
    for z in w.zones:
        if z.level != 0 or not z.cells or z.kind == "water":
            continue
        exits = [ps for ps in passages if z.index in (ps.a, ps.b) and ps.guard_cell
                 and (used is None or id(ps) in used)]
        points = list(town_points.get(z.index, []))
        for ps in exits:
            if ps.fortified:
                # The road runs up to the garrison gate on this zone's side.
                gx, gy = ps.guard_cell
                side = [c for c in ((gx + 1, gy), (gx - 1, gy), (gx, gy + 1), (gx, gy - 1))
                        if c in keep and w.zone_of[0].get(c) == z.index]
                points.append(side[0] if side else ps.guard_cell)
            else:
                points.append(ps.guard_cell)
        if len(points) < 2:
            continue
        area = set(z.cells)
        for ps in exits:
            area |= set(ps.cells)
            area.add(ps.guard_cell)
        # Prim's tree over straight-line distance, each edge a shortest road.
        joined = [points[0]]
        rest = points[1:]
        while rest:
            a, c0 = min(((p, q) for p in joined for q in rest),
                        key=lambda pq: w.tile_distance(pq[0], pq[1]))
            rest.remove(c0)
            joined.append(c0)
            path = shortest_path(lambda c: c in area and walkable(c), a, c0,
                                 lambda c: _road_steps(w, c, walkable), limit=60000)
            if not path:
                continue
            # The original maps draw roads as thin 8-connected lines (two
            # road neighbours per tile) running in long straight or gently
            # curving stretches; the raw shortest path zigzags.
            cells = _smooth_road(path, lambda c: c in area and walkable(c))
            for c in cells:
                if c in occ.used[0] and c not in keep:
                    continue
                w.road[0][c] = kind
                keep.add(c)
            # Beside every diagonal step one corner stays open, so no tree
            # or rock pinches the road shut where it turns.
            for p, q in zip(cells, cells[1:]):
                if p[0] != q[0] and p[1] != q[1]:
                    corners = [c for c in ((q[0], p[1]), (p[0], q[1])) if walkable(c)]
                    if corners and not any(c in keep for c in corners):
                        keep.add(corners[0])


def _road_steps(w: World, c, walkable):
    """Neighbours a road may step to: no diagonal between two closed corners."""
    x, y = c
    for n in w.neighbours8(c):
        dx, dy = n[0] - x, n[1] - y
        if dx and dy and not walkable((x + dx, y)) and not walkable((x, y + dy)):
            continue
        yield n


def _unplug(b: Builder, lv: int) -> int:
    """No tunnel filled up with scenery.  Where some lies right across the
    way it is cleared; beside a guard, who would then be passed by, the place
    becomes solid rock instead.  Returns how many were found."""
    w, occ = b.world, b.occ
    guards = [(x, y) for x, y, level in b.guard_spots if level == lv == 0]
    kinds = Counter(k for k in w.rock[lv].values() if k)
    kind = kinds.most_common(1)[0][0] if kinds else 1
    found = 0
    for _ in range(6):
        by_cell: dict = {}
        for p in occ.objects:
            if p.decor and p.level == lv:
                for c in p.blocked:
                    by_cell.setdefault(c, []).append(p)
        free = {c for c in w.cells if w.is_open(lv, c) and c not in occ.blocked[lv]}
        again, gone = 0, set()
        for lump in _components({c for c in by_cell if w.is_open(lv, c)}):
            ring = {n for c in lump for n in w.neighbours8(c)} & free
            near = {n for c in ring for n in w.neighbours8(c)} & free | ring
            sides = [g for g in _components(near) if len(g) >= 3 and g & ring]
            if len(sides) < 2:
                continue
            pieces = {id(p): p for c in lump for p in by_cell[c]}
            if any(p.model.lower().startswith(CHAIN_ONLY) for p in pieces.values()):
                continue                    # built on purpose
            again += 1
            shut = any(abs(x - c[0]) <= 3 and abs(y - c[1]) <= 3 for x, y in guards for c in lump)
            if not shut:
                # The shortest way through the lump from one side to another.
                back = {c: None for c in lump if any(n in sides[0] for n in w.neighbours8(c))}
                todo, end = deque(back), None
                while todo:
                    c = todo.popleft()
                    if any(n in g for g in sides[1:] for n in w.neighbours8(c)):
                        end = c
                        break
                    for n in w.neighbours8(c):
                        if n in lump and n not in back:
                            back[n] = c
                            todo.append(n)
                way = set()
                while end is not None:
                    way.add(end)
                    end = back[end]
                pieces = {id(p): p for c in way for p in by_cell[c]}
            else:
                for c in lump:
                    if c not in occ.keep[lv] and c not in occ.used[lv]:
                        w.rock[lv][c] = kind
            gone |= set(pieces)
        found += again
        if not again:
            break
        lost = [p for p in occ.objects if id(p) in gone]
        occ.objects[:] = [p for p in occ.objects if id(p) not in gone]
        for p in lost:
            occ.blocked[lv] -= set(p.blocked)
            occ.decor[lv] -= set(p.cells)
    return found


def _seal_diagonals(b: Builder, warnings) -> None:
    """Close every diagonal gap that leads from one area into another."""
    w = b.world
    occ = b.occ
    left = 0
    for lv in range(w.levels):
        pools = b.decor_pools(w.dark[lv])
        singles = {key: [p for p in pool if len(p[1].blocked) == 1] for key, pool in pools.items()}
        anywhere = [p for pool in singles.values() for p in pool]
        free = {c for c in w.cells if w.is_open(lv, c) and c not in occ.blocked[lv]}
        barrier = set()
        for p in occ.objects:
            if p.level == lv and (p.type in ("random_monster", "random_random_monster",
                                             "border_guard", "quest_guard")
                                  or (len(p.raw) > 12 and p.raw[12])):
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        barrier.add((p.x + dx, p.y + dy))
        protected = occ.keep[lv] | occ.used[lv] | {c for c in w.cells if w.road[lv].get(c)}
        cells, unresolved = diagonal_seals(free, barrier, protected)
        if lv == 0:                    # nothing stays open beside a quest guard
            cells = list(cells) + [c for c in b.sealed if c in free and c not in protected
                                   and c not in cells]
        left += unresolved
        for c in cells:
            t, sub = w.terrain[lv][c]
            suited = [p for p in anywhere if scenery_suits(p[0].model, t, w.dark[lv])]
            pool = singles.get(f"{t}.{sub}") or suited or anywhere
            if w.row(c) < TOP_ROWS:    # a trunk covers the edge better than half a stone
                pool = [p for p in pool if p[0].model.lower().startswith("trees.")] or pool
            if not pool:
                left += 1
                continue
            tmpl, shape, _ = b.rng.choices(pool, [p[2] for p in pool])[0]
            bx, by = shape.blocked[0]
            x, y = c[0] - bx, c[1] - by
            if (x, y) not in w.cell_set:
                fitting = [p for p in suited or anywhere if p[1].blocked[0] == (0, 0)]
                if not fitting:
                    left += 1
                    continue
                tmpl, shape, _ = b.rng.choice(fitting)
                x, y = c
            raw = struct.pack("<iii", x, y, lv) + tmpl.raw[12:]
            cells_ = [(x + dx, y + dy) for dx in range(shape.width) for dy in range(shape.height)]
            occ.objects.append(Placed(raw, "decorative", tmpl.model, x, y, lv,
                                      None, cells_, [c], decor=True))
            occ.blocked[lv].add(c)
            occ.decor[lv] |= set(cells_)
    # The few gaps left are where blocking either end would cut a path in
    # two; they stay open rather than strand an object.
    b.unsealed = left


def _extra_towns(b: Builder, zones, specs, player_zone, towns) -> None:
    """Additional player towns and the neutral town in the centre.

    Neutral zones are handed out round-robin, each player taking the free
    zone nearest to home, so the towns alternate around the map like clock
    positions.
    """
    rc = b.rc
    rng = b.rng
    neutral = [z for z in zones if z.kind == "neutral" and z.cells and z.richness < 3]
    assigned: list[tuple] = []
    taken: set[int] = set()
    def reach(z, home) -> tuple:
        """Land by somebody else's home comes last, then the nearest one."""
        mine = math.dist(z.center, home.center)
        return mine > min((math.dist(z.center, q.center) for q in player_zone.values()
                           if q is not home), default=9), mine

    for turn in range(1, max(s["towns"] for s in specs)):
        free = [z for z in neutral if z.index not in taken]
        order = [s for s in specs if s["towns"] > turn]
        rng.shuffle(order)
        if len(free) >= len(order):
            for spec in order:
                home = player_zone[spec["color"]]
                free = [z for z in neutral if z.index not in taken]
                z = min(free, key=lambda q: reach(q, home))
                taken.add(z.index)
                assigned.append((z, spec))
        else:
            # Not enough free land for everyone: every player gets this
            # town in the home zone, so the counts stay equal.
            for spec in order:
                assigned.append((player_zone[spec["color"]], spec))
    gap = b.town_gap()
    for z, spec in assigned:
        home = player_zone[spec["color"]]
        far, near = ([round(gap * k / 10) for k in ks] for ks in ((10, 9, 8), (7, 6, 5, 4)))
        town = (b.place_town(z, spec, spec["color"], gaps=far)
                or b.place_town(home, spec, spec["color"], gaps=far)
                or b.place_town(z, spec, spec["color"], gaps=near)
                or b.place_town(z, spec, spec["color"], far_from=towns[spec["color"]][0].access))
        if town is None and z is not home:
            town = b.place_town(home, spec, spec["color"], far_from=towns[spec["color"]][0].access)
        if town is None:
            town = b.place_town(home, spec, spec["color"])
        # On a small map any land on the player's own side will do.
        for q in sorted(neutral, key=lambda q: reach(q, home)) if town is None else ():
            if not reach(q, home)[0]:
                town = town or b.place_town(q, spec, spec["color"])
        if town is None:
            b.warn.append("Could not place an additional town.")
            continue
        towns[spec["color"]].append(town)
        if not rc.single_hero:
            b.place_hero(spec, town.access)
    for wanted in sorted({s["towns"] for s in specs}):
        # Equal towns for all who should have as many: drop the extra towns
        # (and their heroes) of those who got more than the others.
        alike = [s["color"] for s in specs if s["towns"] == wanted]
        keep_n = min(len(towns[c]) for c in alike)
        if keep_n == wanted:
            continue
        for color in alike:
            lst = towns[color]
            for t in lst[keep_n:]:
                b.remove(t)
                hero = next((o for o in b.occ.objects if o.type == "__army__"
                             and (o.x, o.y, o.level) == (t.access[0], t.access[1], t.level)),
                            None)
                if hero is not None:
                    b.occ.objects.remove(hero)
                    b.occ.used[t.level].discard((hero.x, hero.y))
                    b.heroes[color] = [h for h in b.heroes.get(color, [])
                                       if h != (hero.x, hero.y, hero.level)]
            del lst[keep_n:]
        b.warn.append(f"Not enough room: {keep_n} instead of {wanted} towns.")
    _allied_towns(b, zones, specs, player_zone, towns, taken)
    centre = [z for z in zones if z.kind == "neutral" and z.richness >= 3 and z.cells]
    if centre and rc.size >= 152:
        town = _neutral_town(b, centre[0])
        b.place_town(centre[0], town, 6, gaps=(round(gap * 0.6),)) or b.place_town(centre[0], town, 6)
    if rc.size >= 228 and neutral:
        spare = [z for z in neutral if z.index not in taken]
        if spare and rng.random() < 0.7:
            z = rng.choice(spare)
            b.place_town(z, _neutral_town(b, z), 6, gaps=(round(gap * 0.6),))


def _allied_towns(b: Builder, zones, specs, player_zone, towns, taken: set) -> None:
    """The towns of missing allies, each with its hero: in the player's own
    land, or in the nearest free zone, but always far from every other town."""
    gap = b.town_gap()
    for turn in range(max((s["spare"] for s in specs), default=0)):
        for spec in specs:
            if turn >= spec["spare"]:
                continue
            c = spec["color"]
            home = player_zone[c]
            free = [z for z in zones if z.kind == "neutral" and z.cells and z.richness < 3
                    and z.index not in taken]
            # Nearer to home than to anybody else, if there is such a zone.
            free.sort(key=lambda z: (math.dist(z.center, home.center) > min(
                (math.dist(z.center, q.center) for d, q in player_zone.items() if d != c),
                default=9), math.dist(z.center, home.center)))
            town = None
            for apart in (gap, round(gap * 0.8)):
                for z in [home, *free]:
                    town = b.place_town(z, spec, c, gaps=(apart,))
                    if town is not None:
                        taken.add(z.index)
                        break
                if town is not None:
                    break
            if town is None:
                raise _Retry(f"no room for the towns of the missing allies of player {c}")
            towns[c].append(town)
            b.place_hero(spec, town.access)


def _cave_towns(b: Builder, caves) -> None:
    """Neutral towns underground, more on larger maps, the first one in the
    middle of the caves.  None is much nearer to one player than to others."""
    halls = [z for z in caves if z.cells]
    halls.sort(key=lambda z: math.dist(z.center, (0.5, 0.5)))
    halls = halls[:1] + b.rng.sample(halls[1:], len(halls[1:]))
    wanted = 1 + b.rc.size // 100
    for z in halls:
        if not wanted:
            return
        town = b.place_town(z, _neutral_town(b, z), 6, gaps=(round(b.town_gap() * 0.6),))
        if town is None:
            continue
        if not b.fair(town, 20) or not b.link(z, town.access):
            del b.town_owners[id(town)]
            b.remove(town)
            continue
        wanted -= 1


def _neutral_town(b: Builder, zone) -> dict:
    """A random town, or a village or fort of a faction at home in the zone."""
    fitting = [f for f, biomes in FACTION_BIOMES.items() if zone.biome in biomes]
    if fitting and b.rng.random() < 0.65:
        # A faction with few homelands comes first there.
        weights = [1 / len(FACTION_BIOMES[f]) for f in fitting]
        return dict(faction=b.rng.choices(fitting, weights)[0], any_size=True)
    return dict(faction=b.rng.choice(FACTION_KEYS), random_town=True)


PORT = 2            # tiles from the walls to where a ship may appear


def _moorings(b: Builder, cells: set, level: int, access, reach: int = PORT) -> set | None:
    """Tiles to keep free round a building that makes ships: the water they may
    appear on and the shore to board them from.  ``None`` away from the open
    sea; empty where some ship would lie out of everybody's reach."""
    if level:
        return None
    w, occ = b.world, b.occ
    if b.ocean is None:
        b.ocean = _largest_water_body(w, 0)
    sea = {(x + dx, y + dy) for x, y in cells for dx in range(-reach, reach + 1)
           for dy in range(-reach, reach + 1)} & b.ocean
    if not sea:
        return None
    round_ = {(x + dx, y + dy) for x, y in cells for dx in range(-reach - 1, reach + 2)
              for dy in range(-reach - 1, reach + 2)} - cells
    land = {c for c in round_ if c in w.cell_set and w.is_open(0, c) and c not in w.border[0]
            and c not in occ.used[0] and c not in occ.blocked[0]}
    home, todo = {access}, [access]
    while todo:
        for n in w.neighbours8(todo.pop()):
            if n in land and n not in home:
                home.add(n)
                todo.append(n)
    for c in sea:
        near = list(w.neighbours8(c))
        if not any(n in home for n in near) and any(n in cells or w.is_open(0, n) for n in near):
            return set()
    shore = {c for c in home if any(max(abs(c[0] - x), abs(c[1] - y)) <= 2 for x, y in sea)}
    return sea | shore


def _largest_water_body(w: World, level: int, min_size: int = 120) -> set:
    """Cells of the map's largest sea a ship can sail.

    A shipyard must open onto this body, not onto a pond or a cove behind a
    channel so narrow that its shores close it.
    """
    bodies = seas({c for c in w.cells if w.is_water(level, c)})
    return bodies[0] if bodies and len(bodies[0]) >= min_size else set()


def _shipyards(b: Builder, zones, rc, warnings, towns) -> None:
    """Shipyards only where a player needs one: the home zone touches water
    worth sailing (a sea with treasures or other islands) and none of the
    player's towns there stands on the coast."""
    w = b.world
    rng = b.rng
    if rc.water not in ("normal", "islands") or rc.water_percent <= 0:
        return
    yards = b.cat.of_type("shipyard")
    if not yards:
        return
    ocean = _largest_water_body(w, 0)
    if not ocean:
        return
    for z in zones:
        if z.kind != "player" or not z.cells:
            continue
        coast = [c for c in z.cells
                 if any(w.is_water(0, n) and n in ocean for n in w.neighbours8(c))]
        if not coast and rc.water != "islands":
            continue
        own = [t for t in towns.get(z.owner, []) if t.zone == z.index]
        if any(id(t) in b.ports for t in own):
            continue
        placed = None
        anchor = own[0].access if own else z.core
        coast.sort(key=lambda c: w.tile_distance(c, anchor) + rng.random() * 4)
        # First where every ship can be boarded, then where a bit of new shore
        # makes it so, and at last where some of them can.
        for strict in ("shore", "quay", ""):
            for c in coast[:300]:
                for tmpl in rng.sample(yards, len(yards)):
                    placed = placed or _place_shipyard(b, tmpl, c, z, ocean=ocean, strict=strict)
                if placed:
                    break
            if placed:
                break
        if placed is None and rc.water == "islands":
            others = [q for q in zones if q is not z and q.cells and q.kind != "water"]
            if others:
                near = min(others, key=lambda q: math.dist(q.center, z.center))
                b.teleport_network([z, near], two_way=True, number=rng.randint(1, 6),
                                   only_way=True)


def _link_passages(b: Builder, passages, towns) -> None:
    """Reserve the walkways through each zone before it is filled.

    Every passage opening and every town gate is tied into its zone's path
    network first, so no object placed later can wall off a zone.
    """
    # The passage guards come later; their cells count as guarded already so
    # no object guard ends up right beside them.
    for ps in passages:
        if ps.guard_cell and not ps.fortified:
            b.guard_spots.append((ps.guard_cell[0], ps.guard_cell[1], 0))
    w = b.world
    for ps in passages:
        if not ps.guard_cell:
            continue
        for zi in (ps.a, ps.b):
            z = w.zones[zi]
            allowed = b._zone_sets.setdefault(zi, set(z.cells))
            allowed.update(ps.cells)
            allowed.add(ps.guard_cell)
            b.link(z, ps.guard_cell)
    for town_list in towns.values():
        for t in town_list:
            if t.zone is not None and t.access:
                b.link(w.zones[t.zone], t.access)


def _gates(b: Builder, zones, caves, warnings) -> None:
    """Subterranean gates: every gate down stands exactly above its gate up.

    Both levels get the same number of gates, each pair on the same cell.
    Where no cavern lies under a good surface spot, a small chamber is carved
    there and joined to the nearest cavern.
    """
    rng = b.rng
    w = b.world
    open_caves = [z for z in caves if z.cells]
    gates = b.cat.of_type("subterranean_gate")
    styles = []
    for evil in (False, True):
        d = [t for t in gates if t.major == "down" and ("evil" in t.model.lower()) == evil]
        u = [t for t in gates if t.major == "up" and ("evil" in t.model.lower()) == evil]
        if d and u:
            styles.append((d[0], u[0]))
    if not (styles and open_caves):
        return
    land = [z for z in zones if z.cells and z.kind != "water"]
    neutral = [z for z in land if z.kind == "neutral"]
    players = len([z for z in land if z.kind == "player"])
    order = neutral[:] or land[:]
    rng.shuffle(order)
    rest = [z for z in land if z not in order]
    rng.shuffle(rest)
    order += rest
    wanted = max(2, min(len(open_caves), max(1, len(neutral)), players))
    used_caves: dict[int, int] = {}
    made = 0
    for za in order:
        if made >= wanted:
            break
        down, up = rng.choice(styles)
        cells = [c for c in b.zone_cells(za) if 4 <= w.tile_distance(c, za.core) <= 30]
        rng.shuffle(cells)
        cells.sort(key=lambda c: (used_caves.get(w.zone_of[1].get(c), 0),
                                  0 if w.is_open(1, c) else 1,
                                  w.tile_distance(c, za.core) // 4))
        for c in cells[:500]:
            if _gate_at(b, za, c, down, up):
                made += 1
                zi = w.zone_of[1].get(c)
                used_caves[zi] = used_caves.get(zi, 0) + 1
                break
    if not made:
        warnings.append("Could not place a subterranean gate.")


def _gate_at(b: Builder, za, c, down: Template, up: Template) -> bool:
    w = b.world
    occ = b.occ
    x, y = c
    acc0 = occ.fits(down, x, y, 0)
    if acc0 is None or b.safe_area(acc0, 0) or b.near_guard(acc0, 0):
        return False
    carved = []
    acc1 = occ.fits(up, x, y, 1)
    if acc1 is None:
        carved = _carve_chamber(b, c)
        if carved is None:
            return False
        acc1 = occ.fits(up, x, y, 1)
        if acc1 is None:
            _uncarve(b, carved)
            return False
    zb = b.world.zones[w.zone_of[1][acc1]] if w.zone_of[1].get(acc1) is not None else None
    if zb is None:
        _uncarve(b, carved)
        return False
    p0 = occ.put(down, x, y, 0, acc0, zone=za.index)
    if not b.link(za, acc0):
        b.remove(p0)
        _uncarve(b, carved)
        return False
    p1 = occ.put(up, x, y, 1, acc1, zone=zb.index)
    if not b.link(zb, acc1):
        b.remove(p1)
        b.remove(p0)
        _uncarve(b, carved)
        return False
    # One guard for the way down and up, on the surface, as in the originals.
    b.guard(p0, b.way_guard)
    return True


def _carve_chamber(b: Builder, c):
    """Open a 6x6 chamber under ``c`` and a tunnel to the nearest cavern."""
    w = b.world
    room = [(c[0] + dx, c[1] + dy) for dx in range(-2, 4) for dy in range(-2, 4)]
    if not all(r in w.cell_set and r not in w.border[1] for r in room):
        return None
    caves = [z for z in w.zones if z.level == 1 and z.cells]
    best = None
    for z in caves:
        for q in z.cells[::3]:
            d = w.tile_distance(q, c)
            if best is None or d < best[0]:
                best = (d, q, z)
    if best is None or best[0] > 24:
        return None
    _, target, zone = best
    path = [q for x, y, _ in curve(c, target, b.rng, 0.15) for q in disc(w, x, y, 1.5)]
    cells = [q for q in dict.fromkeys(room + path) if q in w.cell_set and w.rock[1][q]
             and q not in w.border[1]]
    terrain = w.terrain[1][target]
    changed = []
    for q in cells:
        changed.append((q, w.rock[1][q], w.terrain[1][q], w.zone_of[1].get(q)))
        w.rock[1][q] = 0
        w.terrain[1][q] = terrain
        w.zone_of[1][q] = zone.index
        zone.cells.append(q)
        b._zone_sets.get(zone.index, set()).add(q)
    return changed


def _uncarve(b: Builder, changed) -> None:
    w = b.world
    for q, rock, terrain, zi in changed or ():
        z = w.zones[w.zone_of[1][q]]
        if q in z.cells:
            z.cells.remove(q)
        b._zone_sets.get(z.index, set()).discard(q)
        w.rock[1][q] = rock
        w.terrain[1][q] = terrain
        if zi is None:
            w.zone_of[1].pop(q, None)
        else:
            w.zone_of[1][q] = zi


def _quay(b: Builder, cells: list, harbour: list, zone) -> dict | None:
    """Water to fill up round a shipyard, all but its harbour side, so that
    there is a shore by every tile of the harbour; ``None`` where that would
    take too much or close the sea."""
    w, occ = b.world, b.occ
    across = harbour[0][0] == harbour[-1][0]       # the harbour lies along +x
    line = harbour[0][0] if across else harbour[0][1]
    near = {(x + dx, y + dy) for x, y in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - set(cells)
    fill = {c for c in near if (c[0] if across else c[1]) != line and (c not in w.cell_set or w.is_water(0, c))}
    if len(fill) > 6 or any(c not in w.cell_set or c in w.rim or c in occ.used[0] or c in occ.keep[0] for c in fill):
        return None
    left = seas({c for c in w.cells if w.is_water(0, c)} - fill)
    if fill and (not left or len(left[0]) < len(b.ocean) - 12 or not set(harbour) <= left[0]):
        return None
    return dict.fromkeys(fill, w.terrain[0][cells[0]] if not w.is_water(0, cells[0]) else w.terrain[0][zone.core])


def _place_shipyard(b: Builder, tmpl: Template, coast_cell, zone,
                    ocean: set | None = None, strict: str = "shore") -> Placed | None:
    """Shipyard on land with open ocean on its harbour side.

    In the original maps the plain model has its harbour on the +x side and
    is entered from +y; the "R" model is the mirror image.  The harbour water
    must belong to the map's main sea, not a small isolated water patch.
    """
    w = b.world
    occ = b.occ
    mirrored = tmpl.model.lower().endswith(" r")
    shape = b.k.shape(tmpl.model)
    for ax in range(-4, 2):
        for ay in range(-4, 2):
            x, y = coast_cell[0] + ax, coast_cell[1] + ay
            if mirrored:
                harbour = [(x + dx, y + shape.height) for dx in range(shape.width)]
                access = (x + shape.width, y + shape.height - 2)
            else:
                harbour = [(x + shape.width, y + dy) for dy in range(shape.height)]
                access = (x + shape.width - 2, y + shape.height)
            cells = [(x + dx, y + dy) for dx in range(shape.width) for dy in range(shape.height)]
            if not all(c in w.cell_set and w.is_open(0, c) and c not in occ.used[0]
                       and c not in occ.keep[0] and c not in occ.blocked[0]
                       and c not in w.border[0] and c not in occ.decor[0] for c in cells):
                continue
            if not all(c in w.cell_set and w.is_water(0, c) and c not in occ.used[0] for c in harbour):
                continue
            if ocean is not None and not all(c in ocean for c in harbour):
                continue
            if not (w.is_open(0, access) and access not in occ.blocked[0]
                    and access not in occ.used[0]):
                continue
            quay = _quay(b, cells, harbour, zone) if strict == "quay" else {}
            if quay is None:
                continue
            was = {c: w.terrain[0][c] for c in quay}
            w.terrain[0].update(quay)
            if quay:
                b.ocean -= quay.keys()
            # The ship lies in the harbour: some shore beside it has to be free.
            shore = [n for c in harbour for n in w.neighbours8(c)
                     if w.is_open(0, n) and n not in cells and n not in w.border[0]
                     and n not in occ.used[0] and n not in occ.blocked[0]]
            moor = _moorings(b, set(cells), 0, access, reach=1)
            if not shore or strict and not moor:
                w.terrain[0].update(was)
                b.ocean |= quay.keys()
                continue
            p = occ.put(tmpl, x, y, 0, access, zone=zone.index)
            if not b.link(zone, access) or not any([b.link(zone, c) for c in dict.fromkeys(shore)]):
                b.remove(p)
                w.terrain[0].update(was)
                b.ocean |= quay.keys()
                continue
            occ.keep[0].update(shore, moor or ())
            for c in quay:
                w.zone_of[0][c] = zone.index
                zone.cells.append(c)
                for n in w.neighbours8(c):     # as shallow as by any flat shore
                    if w.is_water(0, n):
                        w.terrain[0][n] = WATER
            for c in harbour:
                occ.keep[0].add(c)
            return p
    return None


def _transport(b: Builder, zones, caves, rc, warnings) -> None:
    """Teleport links between neutral zones."""
    rng = b.rng
    land = [z for z in zones if z.cells and z.kind != "water"]
    neutral = [z for z in land if z.kind == "neutral"]
    if len(neutral) >= 2:
        b.teleport_network(rng.sample(neutral, 2), two_way=True, number=rng.randint(1, 6))
    if len(neutral) >= 3 and rng.random() < 0.6:
        group = rng.sample(neutral, min(len(neutral), rng.choice((2, 3))))
        b.teleport_network(group, two_way=False, number=rng.randint(1, 6))


def _missions(b: Builder, zones, rc) -> None:
    """Huts near every player, more on larger maps: guards inside to beat or a
    task to do once.  Huts of one player never repeat a mission or a reward.
    One more hut near everybody has creatures for hire."""
    if not rc.mission_huts:
        return
    w, rng = b.world, b.rng
    homes = [z for z in zones if z.kind == "player" and z.core]
    near: dict[int, list] = {z.index: [] for z in homes}
    for z in zones:
        if homes and z.kind == "neutral" and z.cells:
            near[min(homes, key=lambda h: math.dist(h.core, z.core)).index].append(z)
    used: set = set()
    seen: dict[int, set] = {h.index: set() for h in homes}
    rounds = [False] * max(1, rc.size // 100)
    if "once" in rc.hire_kinds:
        rounds.insert(1, True)             # before there is no room or no look of a hut left
    for hire in rounds:
        for home in homes:
            b.hut_seen = seen[home.index]
            _hut_near(b, home, near[home.index], used, hire)


def _hut_near(b: Builder, home, near: list, used: set, hire: bool = False) -> None:
    """One more hut for the player of ``home``, unlike the ones already there."""
    w, rng, occ = b.world, b.rng, b.occ
    if not hire and set(b.rc.hut_kinds) <= b.hut_seen:
        return
    # A player with no neutral land nearby gets the hut at home.
    spots = [*rng.sample(near, len(near)), home]
    # Another look of the hut may fit better; a home alone is crowded.
    for z in spots * (4 if near else 20):
        ground = w.terrain[z.level][z.core][0]
        if w.dark[z.level] and ground == 7:
            ground = 8                     # no farm on the bare earth of a cave
        tmpl = choose_mission_hut(b.cat, ground, rng, exclude=used)
        if tmpl is None:
            return
        before = len(occ.objects)
        raw, level = extras.hire_hut(b, tmpl) if hire else (extras.mission_hut(b, tmpl, z), 0)
        p = b.place(tmpl, z, raw=raw, guarded=hire) if raw else None
        if p:
            used.add(tmpl.model)
            if hire:
                b.guard(p, level, value=1.5)
            else:
                b.hut_seen |= b.hut_holds
            return
        for band in occ.objects[before:]:  # the prey of a hut that found no room
            b.remove(band)


def _steady_hut(b: Builder, zones, caves) -> None:
    """One cave for everybody where mega dragons are for hire again and again:
    below the ground, or where the ways from all homes are most alike."""
    rng = b.rng
    tmpl = next((t for t in b.cat.of_type("seers_hut") if t.model.lower() == "seer's hut.cave"), None)
    homes = [z.core for z in zones if z.kind == "player" and z.core]
    if tmpl is None:
        return
    halls = [z for z in caves if z.cells]
    land = [z for z in zones if z.kind == "neutral" and z.cells and z.core
            and b.world.terrain[z.level][z.core][0] in MISSION_HUT_TERRAINS["cave"]]
    ways = {z.index: [math.dist(z.core, h) for h in homes] or [0] for z in land}
    for z in [*rng.sample(halls, len(halls)), *sorted(land, key=lambda z: max(ways[z.index]) - min(ways[z.index]))]:
        raw, level = extras.hire_hut(b, tmpl, steady=True)
        p = b.place(tmpl, z, raw=raw, guarded=True)
        if p:
            b.guard(p, level, value=1.5)
            b.steady_hut = True
            return


def _obelisks(b: Builder, zones) -> None:
    """Obelisks of one colour pointing at a single dig site (the X marker)."""
    rng = b.rng
    colours: dict = {}
    for t in b.cat.of_type("obelisk"):
        colours.setdefault(t.major, [None, None])[0] = t
    for t in b.cat.of_type("obelisk_marker"):
        if t.major in colours:
            colours[t.major][1] = t
    colours = {k: v for k, v in colours.items() if v[0] and v[1]}
    neutral = [z for z in zones if z.kind == "neutral" and z.cells]
    if not colours or len(neutral) < 3 or b.rc.size < 152:
        return
    obelisk, marker = colours[rng.choice(sorted(colours))]
    treasure_zone = max(neutral, key=lambda z: z.richness)
    others = [z for z in neutral if z is not treasure_zone]
    placed = sum(1 for z in rng.sample(others, min(len(others), rng.randint(2, 4)))
                 if b.place(obelisk, z))
    if not placed:
        return
    cells = [c for c in b.zone_cells(treasure_zone)
             if c not in b.occ.used[0] and c not in b.occ.blocked[0]]
    if not cells:
        for p in [o for o in b.occ.objects if o.type == "obelisk"]:
            b.remove(p)
    else:
        c = rng.choice(cells)
        raw = struct.pack("<iii", c[0], c[1], 0) + marker.raw[12:]
        b.occ.put_raw(raw, "obelisk_marker", marker.model, c[0], c[1], 0,
                      blocking=False, keep=True)


def _arena_barrier(b: Builder, language: str, first: int, second: int) -> None:
    """Mark every wall decoration for removal when the ``second`` player begins
    day 1: by then the ``first`` one has already set up the army."""
    name = "Arena"
    w = b.world
    marks = []
    for p in b.occ.objects:
        if p.decor and p.level == 0 and any(c in w.border[0] for c in p.blocked):
            # The original maps put the marker on the object's own position;
            # the blocked cells get one too so nothing of the wall remains.
            for c in dict.fromkeys([(p.x, p.y), *p.blocked]):
                marks.append(Placed(bomb_marker(c[0], c[1], 0, name), "deletion_marker",
                                    "Editor.Bomb", c[0], c[1], 0))
    b.occ.objects.extend(marks)
    if marks:
        text = ("Bariera rozdzielająca bohaterów została wysadzona."
                if language == "pl" else "The barrier between the heroes has been blown up.")
        b.global_events += [timed_detonation(1, name, text, second),
                            timed_detonation(2, f"{name} news", text, first, blow=False)]


def _verify(b: Builder, specs, warnings) -> None:
    """Every visitable object on a hero's level must be reachable on foot."""
    w = b.world
    occ = b.occ
    if b.rc.arena or b.rc.water == "islands":
        return
    for spec in specs:
        starts = b.heroes.get(spec["color"], [])
        if not starts:
            continue
        x, y, lv = starts[0]
        reach = occ.reachable(lv, (x, y))
        todo = list(reach)
        while todo:                    # a hero also steps diagonally
            c = todo.pop()
            jumps = [n for ends in b.gateways if lv == 0 and c in ends for n in ends]
            for n in (*w.neighbours8(c), *jumps):
                if n not in reach and w.is_open(lv, n) and n not in occ.blocked[lv]:
                    reach.add(n)
                    todo.append(n)
        missing = [p for p in occ.objects if p.access and p.level == lv
                   and p.access not in reach and not w.is_water(lv, p.access)]
        if missing:
            warnings.append(f"Player {spec['color']}: {len(missing)} objects cannot be reached on foot: "
                            + ", ".join(sorted({p.model for p in missing})[:6]))
