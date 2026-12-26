"""Scenery of a finished map that suits the ground it stands on.

A snowy pine in the desert is swapped for a tree of the desert that blocks
exactly the same tiles, or for several small ones, so no way opens or closes.  Columns that
frame nothing give way to a rock and stand by the nearest door, road or guard.
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from types import SimpleNamespace

from . import h4map
from .biomes import climate, scenery_suits
from .doors import _solid, _write, door_sides, has_door
from .extras import HEDGE, front_pairs, grounds_of
from .objects import patch_position
from .passages import PICKUPS, _is_army, _Shapes, _terrain
from .placement import is_water_model

WET = (0, 9)
KINDS = ("mountains", "trees", "rocks")
# Of a certain place or a part of something bigger: never put in as a stand-in.
SPECIAL = ("columns.", "animals.", "water falls.", "walls.", "farms.", "burned", "skeletons", HEDGE,
           "gardens", "geysers")


def misfits(m: dict, knowledge) -> list[tuple[int, int]]:
    """``(object, terrain)`` for scenery most of which stands on ground that
    does not suit it."""
    sh, kind = _Shapes(knowledge), _terrain(m, _Shapes(knowledge))[1]
    dark = [h4map.is_dark(m, lv) for lv in range(m["levels"])]
    out = []
    for i, o in enumerate(m["objects"]):
        if o["type"] not in ("decorative", "nothing") or climate(o["model"]) is None:
            continue
        s = sh.get(o)
        cells = sh.blocked(o, o["x"], o["y"]) if s and s.blocked else sh.full(o, o["x"], o["y"])
        ground = Counter(kind.get((o["level"], *c)) for c in cells)
        for wet in (*WET, None):
            ground.pop(wet, None)
        total = sum(ground.values())
        if 2 * sum(n for t, n in ground.items() if scenery_suits(o["model"], t, dark[o["level"]])) < total:
            out.append((i, ground.most_common(1)[0][0]))
    return out


def _across(dx: int, dy: int) -> bool:
    return 0 < max(abs(dx), abs(dy)) <= 6 and (not dx or not dy or abs(dx) == abs(dy))


class _Site:
    """What a map has standing and running where, for the columns."""

    def __init__(self, m: dict, knowledge):
        self.m, self.sh = m, _Shapes(knowledge)
        self.walk, self.kind = _terrain(m, self.sh)
        self.solid = _solid(m, self.sh)
        tiles = zip(((lv, x, y) for lv in range(m["levels"])
                     for x, (a, b) in enumerate(h4map.row_ranges(m["size"])) for y in range(a, b)),
                    m["tiles"])
        self.road = {c for c, t in tiles if t["road"]}
        self.things: dict = {}            # tile -> what stands there, scenery aside
        self.taken, self.doors, self.armies = set(), {}, set()
        self.fronts: set = set()          # pairs of tiles that frame a building
        for i, o in enumerate(m["objects"]):
            if o["type"] in ("system_object", "deletion_marker", "event_trigger"):
                continue
            lv = o["level"]
            cells = [(lv, *c) for c in self.sh.full(o, o["x"], o["y"])]
            self.taken.update(cells)
            if o["type"] in ("decorative", "nothing"):
                continue
            self.things.update(dict.fromkeys(cells, i))
            if _is_army(o):
                self.armies.add((lv, o["x"], o["y"]))
            s = self.sh.get(o)
            if s and (has_door(o) or o["type"] in PICKUPS):
                self.fronts.update(tuple((lv, *c) for c in pair)
                                   for pair in front_pairs(o["x"], o["y"], s.width, s.height))
            if has_door(o):
                for side in door_sides(o, self.sh):
                    self.doors.update({(lv, *c): i for c in side})

    def ground(self, c) -> bool:
        lv, x, y = c
        return (x, y) in self.walk[lv] and not self.solid[lv].get((x, y))

    def framed(self, a: tuple, b: tuple) -> bool:
        """Whether two columns frame a building or stand in the only gap in a
        wall.  A monster or a road between them is not enough: anybody could
        just walk round."""
        if (a, b) in self.fronts or (b, a) in self.fronts:
            return True
        lv, dx, dy = a[0], b[1] - a[1], b[2] - a[2]
        n = max(abs(dx), abs(dy))
        dx, dy = dx // n, dy // n
        between = [(lv, a[1] + i * dx, a[2] + i * dy) for i in range(1, n)]
        if not between or not all(map(self.ground, between)):
            return False
        return (not self.ground((lv, a[1] - dx, a[2] - dy))
                and not self.ground((lv, b[1] + dx, b[2] + dy)))

    def closes(self, c: tuple) -> bool:
        """Whether something on ``c`` would come between the tiles round it."""
        lv, x, y = c
        left = {(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
                if (a or b) and self.ground((lv, x + a, y + b))}
        if not left:
            return True
        todo, seen = [next(iter(left))], set()
        while todo:
            q = todo.pop()
            if q in left and q not in seen:
                seen.add(q)
                todo += [(q[0] + a, q[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        return seen != left

    def frame(self, near: tuple, far_from: list) -> tuple | None:
        """The place for a pair nearest to ``near``."""
        lv, nx, ny = near
        spots = [pair for pair in self.fronts if pair[0][0] == lv]
        spots += [((lv, x - gap * dx, y - gap * dy), (lv, x + gap * dx, y + gap * dy))
                  for _, x, y in (c for c in (*self.armies, *self.road) if c[0] == lv)
                  for gap in (1, 2) for dx, dy in ((1, 0), (0, 1))]
        spots.sort(key=lambda p: (max(abs(p[0][1] - nx), abs(p[0][2] - ny)), p))
        for a, b in spots:
            if any(p[0] == lv and max(abs(p[1] - a[1]), abs(p[2] - a[2])) < 8 for p in far_from):
                continue
            if (all(self.ground(q) and q not in self.taken and q not in self.doors
                    and q not in self.road and not self.closes(q)
                    and not any(q[0] == g[0] and abs(q[1] - g[1]) <= 1 and abs(q[2] - g[2]) <= 1
                                for g in self.armies) for q in (a, b))
                    and self.framed(a, b)):
                return a, b
        return None


def stray_columns(m: dict, knowledge, site: _Site | None = None) -> list[int]:
    """Columns that frame nothing, with a like one or on their own."""
    cols = [(i, o) for i, o in enumerate(m["objects"])
            if (o.get("model") or "").lower().startswith("columns.")]
    if not cols:
        return []
    site = site or _Site(m, knowledge)

    def at(o):
        return o["level"], o["x"], o["y"]

    return [i for i, o in cols
            if not any(i != j and p["model"] == o["model"] and p["level"] == o["level"]
                       and _across(p["x"] - o["x"], p["y"] - o["y"]) and site.framed(at(o), at(p))
                       for j, p in cols)]


def stray_hedges(m: dict, knowledge) -> list[int]:
    """Hedges whose building has been moved away."""
    sh = _Shapes(knowledge)
    homes = {(o["level"], x + i, y + j) for o in m["objects"] if has_door(o)
             for x, y in sh.full(o, o["x"], o["y"]) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    return [i for i, o in enumerate(m["objects"]) if (o.get("model") or "").lower().startswith(HEDGE)
            and not any((o["level"], *c) in homes for c in sh.full(o, o["x"], o["y"]))]


def _stand_ins(catalog, knowledge) -> dict:
    """``(shape, terrain, underground)`` -> ``[(template, weight)]``."""
    b = SimpleNamespace(k=knowledge, kin_affinity=None)
    out = defaultdict(lambda: defaultdict(float))
    by_name = {}
    for t in catalog.of_type("decorative", "nothing"):
        model = t.model.lower()
        s = knowledge.shapes.get(model)
        if s is None or is_water_model(t) or model.startswith(SPECIAL):
            continue
        by_name[model] = t
        shape = (tuple(sorted(s.blocked)), None if s.blocked else (s.width, s.height))
        for level in (0, 1):
            for key, n in grounds_of(b, model, level):
                out[shape, int(key.split(".")[0]), level][model] += n
    return {k: [(by_name[m], n ** 0.5) for m, n in v.items()] for k, v in out.items()}


def settle(path: str, catalog, knowledge) -> tuple[int, int]:
    """Put the scenery of a map right; ``(swapped, columns seen to)``."""
    m = h4map.parse(path)
    objs, sh = m["objects"], _Shapes(knowledge)
    raws: list = [bytes(m["data"][o["start"]:o["end"]]) for o in objs]
    wrong, stray = misfits(m, knowledge), stray_columns(m, knowledge)
    loose = stray_hedges(m, knowledge)
    if not wrong and not stray and not loose:
        return 0, 0
    rng = random.Random(len(objs))
    dark = [int(h4map.is_dark(m, lv)) for lv in range(m["levels"])]
    walk, kind = _terrain(m, sh)
    stand_ins = _stand_ins(catalog, knowledge)
    swapped = 0
    anchors = Counter((o["level"], o["x"], o["y"]) for o in objs)

    def swap(i: int, terrain: int) -> bool:
        o = objs[i]
        s = sh.get(o)
        blocked = tuple(sorted(s.blocked)) if s else ((0, 0),)
        shape = (blocked, None if blocked else (s.width, s.height))
        pool = stand_ins.get((shape, terrain, dark[o["level"]]), [])
        if not pool:                      # mixed ground: whatever suits it
            pool = [p for (sp, _t, lv), ps in stand_ins.items()
                    if sp == shape and lv == dark[o["level"]] for p in ps
                    if climate(p[0].model) and scenery_suits(p[0].model, terrain, lv)]
        name = o["model"].lower().split(".")[0]
        order = (name, *KINDS) if name != "columns" else ("rocks", "trees")
        for wanted in order:
            same = [p for p in pool if p[0].model.lower().startswith(wanted)]
            if same:
                t = rng.choices([p[0] for p in same], [p[1] for p in same])[0]
                raws[i] = patch_position(t.raw, o["x"], o["y"], o["level"])
                return True
        if not blocked:
            raws[i] = None                # walked over anyway: simply gone
            return True
        return False

    def pieces(i: int, terrain: int) -> bool:
        """Several smaller ones on exactly the same tiles."""
        o = objs[i]
        lv = o["level"]
        name = o["model"].lower().split(".")[0]
        left, new = set(sh.blocked(o, o["x"], o["y"])), []
        fits = {sp[0]: ps for (sp, t, low), ps in stand_ins.items()
                if t == terrain and low == dark[lv] and sp[0]}
        while left:
            c, best = min(left), None
            for shape, ps in fits.items():
                for ax, ay in shape:
                    x, y = c[0] - ax, c[1] - ay
                    if not {(x + a, y + b) for a, b in shape} <= left or (lv, x, y) not in kind \
                            or (lv, x, y) in anchors and (x, y) != (o["x"], o["y"]):
                        continue
                    for rank, wanted in enumerate((name, *KINDS)):
                        same = [p for p in ps if p[0].model.lower().startswith(wanted)]
                        if same:
                            point = (len(shape), -rank)
                            if best is None or point > best[0]:
                                best = point, same, shape, x, y
                            break
            if best is None:
                return False
            _, same, shape, x, y = best
            t = rng.choices([p[0] for p in same], [p[1] for p in same])[0]
            new.append((x, y, patch_position(t.raw, x, y, lv)))
            left -= {(x + a, y + b) for a, b in shape}
        anchors.update((lv, x, y) for x, y, _ in new)
        raws[i] = new[0][2]
        raws.extend(raw for *_, raw in new[1:])
        return True

    for i, terrain in wrong:
        swapped += swap(i, terrain) or pieces(i, terrain)
    if stray:
        site = _Site(m, knowledge)
        pairs = [(o["level"], o["x"], o["y"]) for i, o in enumerate(objs)
                 if (o.get("model") or "").lower().startswith("columns.") and i not in stray]
        done: set = set()
        for i in stray:
            o = objs[i]
            here = (o["level"], o["x"], o["y"])
            swap(i, kind[here])            # a rock or a tree keeps its tile shut
            if i in done:
                continue
            # The two of a pair move together.
            done.update(j for j in stray if objs[j]["model"] == o["model"]
                        and objs[j]["level"] == o["level"]
                        and _across(objs[j]["x"] - o["x"], objs[j]["y"] - o["y"]))
            spot = site.frame(here, pairs)
            for lv, x, y in spot or ():
                raws.append(patch_position(bytes(m["data"][o["start"]:o["end"]]), x, y, lv))
                site.solid[lv][(x, y)].add(-1)
                site.taken.add((lv, x, y))
                pairs.append((lv, x, y))
    for i in loose:
        raws[i] = None
    _write(path, m, [r for r in raws if r is not None])
    return swapped, len(stray)
