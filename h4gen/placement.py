"""Object placement on a :class:`world.World`.

Rules (all learned from the game data, see :mod:`knowledge`):

* an object occupies its full footprint (``adv_object`` width x height) with
  the anchor in the top-left cell; only the blocked cells stop movement;
* every visitable object keeps the cell in front of it (the editor's yellow
  access side) free, and no other object's footprint touches its own;
* land objects stand on land, water objects on water, nothing on cave rock;
* after the visitable objects of a zone are placed, a path from each access
  cell to the zone centre is reserved, so decorations can never wall anything
  in.
"""

from __future__ import annotations

import random
import struct
from collections import deque
from dataclasses import dataclass, field

from .biomes import climate, suits
from .data import Template
from .objects import patch_owner, patch_position
from .world import ORTHO, World, shortest_path


def orth_neighbours(world: World, c):
    """The four edge-adjacent cells of ``c`` that lie on the map."""
    x, y = c
    for dx, dy in ORTHO:
        n = (x + dx, y + dy)
        if n in world.cell_set:
            yield n


@dataclass
class Placed:
    raw: bytes
    type: str
    model: str
    x: int
    y: int
    level: int
    access: tuple[int, int] | None = None
    cells: list = field(default_factory=list)
    blocked: list = field(default_factory=list)
    zone: int | None = None
    guarded: bool = False
    decor: bool = False


WATER_TYPES = {
    "buoy", "dolphin_school", "kelp_beds", "oyster", "ship", "whirlpool",
    "flotsam", "ocean_bottle", "sea_monster", "shipwreck_survivor",
}
WATER_MODEL_PREFIXES = ("water objects", "rocks.water", "water.", "boats.")
# Water objects whose model name does not say so: the original maps have
# every one of them on open water.
WATER_MODELS = {
    "shroud removers.cartographer", "creature generators.pirates cove",
    "seer's hut.houseboat", "miscellaneous.quest guard water",
}
COAST_TYPES = {"shipyard"}
# Rows at the top of the map where a thing would stick out of the picture.
TOP_ROWS = 2


def sticks_out(w, model: str, cells) -> bool:
    """Whether scenery on ``cells`` would stand half above the top of the map.
    Trees may come a row closer than bushes and rocks, and mountains cover the
    edge as in the original maps, as long as their foot is on the board."""
    rows = [w.row(c) for c in cells]
    kind = model.lower().split(".")[0]
    if kind == "mountains":
        return max(rows) < TOP_ROWS
    return min(rows) < (TOP_ROWS - 1 if kind == "trees" else TOP_ROWS)


def is_water_model(tmpl: Template) -> bool:
    model = (tmpl.model or "").lower()
    if tmpl.type in WATER_TYPES or model in WATER_MODELS:
        return True
    if tmpl.type == "border_guard" and model.endswith(" water"):
        return True
    if tmpl.type == "creature_bank" and any(k in model for k in ("shipwreck", "derelict", "pirate islands")):
        return True
    return model.startswith(WATER_MODEL_PREFIXES)


class Occupancy:
    def __init__(self, world: World, knowledge, rng: random.Random):
        self.world = world
        self.k = knowledge
        self.rng = rng
        L = world.levels
        self.blocked = [set() for _ in range(L)]     # impassable object cells
        self.used = [set() for _ in range(L)]        # footprints of visitables
        self.keep = [set() for _ in range(L)]        # must stay walkable
        self.decor = [set() for _ in range(L)]       # decoration footprints
        self.objects: list[Placed] = []

    # -- tests ----------------------------------------------------------------
    def walkable(self, level: int, c) -> bool:
        return self.world.is_open(level, c) and c not in self.blocked[level]

    def _cells(self, model: str, x: int, y: int):
        s = self.k.shape(model)
        cells = [(x + dx, y + dy) for dx in range(s.width) for dy in range(s.height)]
        blocked = [(x + dx, y + dy) for dx, dy in s.blocked]
        return s, cells, blocked

    def fits(self, tmpl: Template, x: int, y: int, level: int, *,
             water: bool = False, allow_border: bool = False,
             spacing: int = 1) -> tuple[int, int] | None:
        """Access cell if ``tmpl`` can stand at ``(x, y)``, else ``None``."""
        w = self.world
        s, cells, blocked = self._cells(tmpl.model, x, y)
        coast = tmpl.type in COAST_TYPES
        if not water and climate(tmpl.model) is not None and not all(
                suits(tmpl.model, w.terrain[level].get(c, (0, 0))[0]) for c in cells):
            return None
        for c in cells:
            if c not in w.cell_set or w.row(c) < TOP_ROWS:
                return None
            if w.rock[level][c]:
                return None
            if water and not w.is_water(level, c):
                return None
            if not water and not coast and not w.is_firm(level, c):
                return None
            if c in self.used[level] or c in self.keep[level] or c in self.blocked[level]:
                return None
            if c in self.decor[level]:
                return None
            if not allow_border and c in w.border[level]:
                return None
        if coast:
            # A shipyard stands on the shore with water right in front.
            land = sum(1 for c in cells if not w.is_water(level, c))
            if land < len(cells) - 1:
                return None
        # Keep a gap between visitable objects.
        if spacing:
            cellset = set(cells)
            for c in cells:
                for dx in range(-spacing, spacing + 1):
                    for dy in range(-spacing, spacing + 1):
                        n = (c[0] + dx, c[1] + dy)
                        if n not in cellset and n in self.used[level]:
                            return None
        # Access side.
        for dx, dy in s.entrance_cells():
            e = (x + dx, y + dy)
            if e not in w.cell_set or e in self.blocked[level] or e in self.used[level]:
                continue
            if e in w.rim:
                continue               # visitors and guards stay on the board
            if e in self.decor[level]:
                continue
            if water:
                if not w.is_water(level, e):
                    continue
            elif coast:
                if not w.is_water(level, e) and not w.is_open(level, e):
                    continue
            elif not w.is_open(level, e) or not w.is_firm(level, e):
                continue
            if not allow_border and e in w.border[level]:
                continue
            return e
        return None

    # -- placing --------------------------------------------------------------
    def put(self, tmpl: Template, x: int, y: int, level: int, access, *,
            owner: int | None = None, raw: bytes | None = None,
            zone: int | None = None) -> Placed:
        s, cells, blocked = self._cells(tmpl.model, x, y)
        data = patch_position(raw if raw is not None else tmpl.raw, x, y, level)
        if owner is not None and raw is None:
            if (tmpl.type in ("mine", "garrison") and tmpl.owner_off is not None
                    and data[tmpl.owner_off] == 6 and owner != 6):
                # An owned mine or garrison carries one more byte after the
                # owner (1 in most of the original maps).
                o = tmpl.owner_off
                data = data[:o] + bytes((owner & 0xFF, 1)) + data[o + 1:]
            else:
                data = patch_owner(data, tmpl.owner_off, owner)
        p = Placed(data, tmpl.type, tmpl.model, x, y, level, access, cells, blocked, zone)
        self.used[level] |= set(cells)
        self.blocked[level] |= set(blocked)
        if access:
            self.keep[level].add(access)
        if tmpl.type == "random_conservatory":     # any of these may be its door
            self.keep[level].update(c for dx, dy in s.entrance_cells()
                                    if (c := (x + dx, y + dy)) not in self.used[level]
                                    and self.walkable(level, c))
        self.objects.append(p)
        return p

    def put_raw(self, raw: bytes, type_: str, model: str, x: int, y: int, level: int,
                *, blocking: bool = True, keep: bool = False) -> Placed:
        p = Placed(raw, type_, model, x, y, level, None, [(x, y)],
                   [(x, y)] if blocking else [])
        self.used[level].add((x, y))
        if blocking:
            self.blocked[level].add((x, y))
        if keep:
            self.keep[level].add((x, y))
        self.objects.append(p)
        return p

    def place_in(self, tmpl: Template, cells: list, level: int, *, near=None,
                 max_dist: int | None = None, min_dist: int = 0, water: bool = False,
                 owner: int | None = None, raw: bytes | None = None,
                 zone: int | None = None, tries: int = 400,
                 allow_border: bool = False, spacing: int = 2) -> Placed | None:
        """Place ``tmpl`` with its anchor somewhere in ``cells``."""
        w = self.world
        pool = cells
        if near is not None:
            pool = [c for c in cells
                    if min_dist <= w.tile_distance(c, near) <= (max_dist if max_dist is not None else 10 ** 6)]
            # Closest band first, but with variety.
            self.rng.shuffle(pool)
            pool.sort(key=lambda c: w.tile_distance(c, near) // 3)
        else:
            pool = list(pool)
            self.rng.shuffle(pool)
        for c in pool[:tries]:
            acc = self.fits(tmpl, c[0], c[1], level, water=water, allow_border=allow_border,
                            spacing=spacing)
            if acc is not None:
                return self.put(tmpl, c[0], c[1], level, acc, owner=owner, raw=raw, zone=zone)
        return None

    # -- paths ----------------------------------------------------------------
    def reserve_path(self, level: int, a, b, *, allowed=None) -> list | None:
        """Reserve a walkable path from ``a`` to ``b`` (decorations avoid it)."""
        w = self.world

        def passable(c):
            if not w.is_open(level, c) or c in self.blocked[level]:
                return False
            if c in self.used[level] and c not in self.keep[level]:
                return False
            if allowed is not None and c not in allowed:
                return False
            return True

        path = shortest_path(passable, a, b,
                             lambda c: orth_neighbours(w, c))
        if path:
            for c in path:
                if c not in self.used[level] or c in self.keep[level]:
                    self.keep[level].add(c)
        return path

    def connect(self, level: int, start, net: set, *, allowed=None, limit: int = 60000):
        """Shortest walkable path from ``start`` to any cell of ``net``.

        ``net`` is a set of cells already linked to the zone centre; the new
        path is reserved and added to it.  Breadth-first, so the search stops
        at the nearest already connected cell.
        """
        w = self.world
        if start in net:
            return [start]
        blocked = self.blocked[level]
        used = self.used[level]
        keep = self.keep[level]
        prev = {start: None}
        q = deque([start])
        hit = None
        steps = 0
        while q and steps < limit:
            c = q.popleft()
            steps += 1
            for n in orth_neighbours(w, c):
                if n in prev:
                    continue
                if allowed is not None and n not in allowed:
                    continue
                if not w.is_open(level, n) or n in blocked:
                    continue
                if n in used and n not in keep:
                    continue
                prev[n] = c
                if n in net:
                    hit = n
                    q.clear()
                    break
                q.append(n)
        if hit is None:
            return None
        path = []
        c = hit
        while c is not None:
            path.append(c)
            c = prev[c]
        for c in path:
            if c not in used or c in keep:
                keep.add(c)
            net.add(c)
        return path[::-1]

    def reachable(self, level: int, start, *, through_guards: bool = True) -> set:
        w = self.world
        # Heroes must be able to walk from the access cell to their town
        # without squeezing diagonally between two blocked cells.  Using the
        # four edge directions for connectivity and reserved paths keeps an
        # open land corridor that decoration cannot close off.
        seen = {start}
        stack = [start]
        while stack:
            c = stack.pop()
            for n in orth_neighbours(w, c):
                if n in seen:
                    continue
                if not w.is_open(level, n) or n in self.blocked[level]:
                    continue
                seen.add(n)
                stack.append(n)
        return seen


DIAGONALS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def diagonal_seals(free: set, barrier: set, protected: set) -> tuple[list, int]:
    """Cells to block so no hero can slip diagonally between two areas.

    The game lets a hero step diagonally between two obstacles that touch
    only at their corners (dozens of mines and other objects in the original
    maps can be reached only that way), so such a gap in a wall of trees or
    rocks is a way past the guards.  ``free`` are the walkable cells,
    ``barrier`` the cells a hero cannot pass without a fight (the cells
    around a guard) and ``protected`` the cells that must stay walkable
    (roads, reserved paths).  Areas are the four-connected pieces of
    ``free - barrier``; a diagonal step between two different areas whose
    both corner cells are closed is sealed by blocking one end of it,
    unless that would split the end's own area.  Returns the cells to block
    and the number of gaps that could not be sealed.
    """
    walk = set(free)
    open_ = walk - set(barrier)
    area: dict = {}
    for start in open_:
        if start in area:
            continue
        area[start] = start
        stack = [start]
        while stack:
            x, y = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n in open_ and n not in area:
                    area[n] = start
                    stack.append(n)

    def splits(c) -> bool:
        # Blocking ``c`` must not cut its open neighbours apart.
        x, y = c
        # Guarded cells count too: a path may lead on through a guard.
        nbs = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
               if (x + dx, y + dy) in walk]
        if len(nbs) <= 1:
            return False
        seen = {nbs[0]}
        stack = [nbs[0]]
        while stack:
            cx, cy = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (cx + dx, cy + dy)
                if n != c and n in walk and n not in seen:
                    seen.add(n)
                    stack.append(n)
                    if len(seen) > 60 and all(m in seen for m in nbs):
                        return False
        return not all(n in seen for n in nbs)

    out, unresolved = [], 0
    for c in sorted(open_):
        if c not in open_:
            continue
        for dx, dy in DIAGONALS:
            d = (c[0] + dx, c[1] + dy)
            if (d not in open_ or area[d] == area[c]
                    or (c[0] + dx, c[1]) in open_ or (c[0], c[1] + dy) in open_):
                continue
            ends = sorted((e for e in (c, d) if e not in protected),
                          key=lambda e: sum((e[0] + ox, e[1] + oy) in open_
                                            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
            for e in ends:
                if not splits(e):
                    open_.discard(e)
                    walk.discard(e)
                    out.append(e)
                    break
            else:
                unresolved += 1
            if c not in open_:
                break
    return out, unresolved


def random_monster_raw(tmpl: Template, *, count: tuple[int, int] | None = None) -> bytes:
    """A random monster record, optionally with an explicit army size;
    ``(0, 0)`` leaves it to the game."""
    raw = bytearray(tmpl.raw)
    if count and len(raw) >= 8:
        lo, hi = max(0, int(count[0])), max(0, int(count[1]))
        struct.pack_into("<ii", raw, len(raw) - 8, min(lo, hi), max(lo, hi))
    return bytes(raw)
