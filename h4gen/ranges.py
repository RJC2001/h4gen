"""Mountain ranges of many different mountains.

A barrier built of one small mountain repeated over and over looks like a
fence.  In the maps shipped with the game hardly one mountain in twenty stands
next to its twin.  :func:`vary_ranges` takes the repeated ones out of a
finished map and fills the same tiles with other mountains of the same ground,
with a tree or a rock here and there.  Where there is open room beside the
barrier it may grow a tile thicker, so that larger mountains fit in; it never
grows towards a passage, a road or an object, and no tile that was shut opens.
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict

from . import h4map
from .doors import SCENERY, _pieces, _solid, _write, door_sides, has_door
from .objects import patch_position
from .passages import N8, _is_army, _Shapes, _terrain, is_field

ROOM = 3            # open tiles kept between a thicker barrier and the next obstacle
OTHER = 0.12        # share of trees and rocks among the pieces
FIT = 0.04          # least share of a mountain's places on this ground
# Mountains by the ground they are painted for: a green foot looks wrong in snow.
FAMILIES = {
    1: ("grass", "grass rough"), 2: ("rough",), 3: ("grass", "grass rough"), 4: ("lava",),
    5: ("snow",), 6: ("desert",), 7: ("grass rough", "rough", "subterranean"),
    8: ("subterranean", "rough"),
}
_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _suits(model: str, terrain: int, subtype: int, knowledge) -> bool:
    family = model.lower().split(".")[1]
    return (family in FAMILIES.get(terrain, (family,))
            and knowledge.terrain_fit(model, f"{terrain}.{subtype}") >= FIT)


def _joined(cells: set) -> bool:
    if not cells:
        return True
    seen = {min(cells)}
    todo = list(seen)
    while todo:
        x, y = todo.pop()
        for dx, dy in _STEPS:
            c = (x + dx, y + dy)
            if c in cells and c not in seen:
                seen.add(c)
                todo.append(c)
    return len(seen) == len(cells)


def _repeated(objs: list, sh: _Shapes) -> tuple[set, dict]:
    """Mountains standing next to their twin, and who touches whom."""
    at = defaultdict(set)
    hills = [i for i, o in enumerate(objs) if o["type"] == "decorative"
             and (o.get("model") or "").lower().startswith("mountains.")]
    for i in hills:
        for x, y in sh.blocked(objs[i], objs[i]["x"], objs[i]["y"]):
            at[(objs[i]["level"], x, y)].add(i)
    touch = defaultdict(set)
    for (lv, x, y), who in at.items():
        for dx, dy in ((0, 0), *N8):
            for i in who:
                touch[i] |= at.get((lv, x + dx, y + dy), set()) - {i}
    twins = {i for i in hills if any(objs[j]["model"] == objs[i]["model"] for j in touch[i])}
    return twins, touch


def _thicker(pool: set, ground: set, shut: set, free) -> set:
    """Open tiles beside ``pool`` that it may grow over."""
    grown: set = set()
    for c in sorted({(x + dx, y + dy) for x, y in pool for dx, dy in _STEPS} - pool):
        if c not in ground or not free(c):
            continue
        x, y = c
        ring = {(x + dx, y + dy) for dx, dy in N8}
        if not _joined((ring & ground) - grown):
            continue
        # Nothing else that is shut may be close: that would pinch a passage.
        window = {(x + a, y + b) for a in range(-ROOM, ROOM + 1) for b in range(-ROOM, ROOM + 1)}
        walls = {q for q in window if q in shut or q in grown or q not in ground} | {c}
        seen, todo = {c}, [c]
        while todo:
            a, b = todo.pop()
            for dx, dy in N8:
                q = (a + dx, b + dy)
                if q in walls and q not in seen:
                    seen.add(q)
                    todo.append(q)
        if len(seen) == len(walls):
            grown.add(c)
    return grown


def vary_ranges(path: str, catalog, knowledge) -> tuple[int, int]:
    """``(mountains taken out, pieces put in)`` on the finished map at ``path``."""
    m = h4map.parse(path)
    objs, sh = m["objects"], _Shapes(knowledge)
    twins, touch = _repeated(objs, sh)
    solid = _solid(m, sh)
    walk, kind = _terrain(m, sh)
    # The smallest mountains on foreign ground go with them.
    twins |= {i for i in touch if len(sh.blocked(objs[i], 0, 0)) == 1
              and objs[i]["model"].lower().split(".")[1] not in FAMILIES.get(
                  kind.get((objs[i]["level"], objs[i]["x"], objs[i]["y"])),
                  (objs[i]["model"].lower().split(".")[1],))}
    if not twins:
        return 0, 0
    cells = [(x, y) for x, (s, e) in enumerate(h4map.row_ranges(m["size"])) for y in range(s, e)]
    pieces = {shape: [t for t in ts if t.model.lower().startswith("mountains.")]
              for shape, ts in _pieces(catalog, knowledge).items()}
    shapes = [s for s, ts in pieces.items() if ts]
    small = [t for t in _pieces(catalog, knowledge).get(((0, 0),), ())
             if t.model.lower().startswith(("rocks.", "trees."))]
    raws = [bytes(m["data"][o["start"]:o["end"]]) for o in objs]
    gone, new = set(), []
    for lv in range(m["levels"]):
        mine = {i for i in twins if objs[i]["level"] == lv}
        if not mine:
            continue
        tiles = dict(zip(cells, m["tiles"][lv * len(cells):]))
        rng = random.Random(len(objs) * 7 + lv)
        ground = {c for c in walk[lv] if not solid[lv].get(c)}
        shut = {c for c, who in solid[lv].items() if who}
        held = {c for c, who in solid[lv].items() if who & mine}
        need = {c for c in held if not solid[lv][c] - mine}
        busy, near = set(), set()           # objects; and the tiles around them
        for i, o in enumerate(objs):
            if o["level"] != lv or i in mine:
                continue
            if _is_army(o):
                near.add((o["x"], o["y"]))
            elif o["type"] not in SCENERY or is_field(o):
                busy.update(sh.full(o, o["x"], o["y"]))
                if has_door(o):
                    near.update(c for side in door_sides(o, sh) for c in side)
        near |= busy | {c for c, t in tiles.items() if t["road"]}
        near |= {(x + dx, y + dy) for x, y in near for dx, dy in N8}
        spare = _thicker(held, ground, shut, lambda c: c not in near)
        room = need | spare | (held - need)
        # What stands where already, to keep twins apart.
        there: dict = {}
        for i, o in enumerate(objs):
            if o["level"] == lv and i not in mine and o["type"] == "decorative":
                for c in sh.blocked(o, o["x"], o["y"]):
                    there[c] = o["model"].lower()
        used: Counter = Counter()
        left = set(need)
        order = sorted(left)
        rng.shuffle(order)
        fits: dict = {}
        for c in order:
            if c not in left:
                continue
            here = f"{tiles[c]['terrain']}.{tiles[c]['subtype']}"
            options = []
            for shape in shapes:
                if here not in fits:
                    fits[here] = {s: [t for t in pieces[s]
                                      if _suits(t.model, tiles[c]["terrain"],
                                                tiles[c]["subtype"], knowledge)] for s in shapes}
                if not fits[here][shape]:
                    continue
                for ax, ay in shape:
                    x, y = c[0] - ax, c[1] - ay
                    spot = {(x + a, y + b) for a, b in shape}
                    if (x, y) in tiles and spot <= room:
                        options.append((len(spot & left) - 0.5 * len(spot - left), shape, x, y, spot))
            rng.shuffle(options)
            options.sort(key=lambda p: -p[0])
            choice = None
            if rng.random() >= OTHER:
                for _v, shape, x, y, spot in options[:60]:
                    around = {there.get((a + dx, b + dy)) for a, b in spot for dx, dy in N8}
                    fresh = [t for t in fits[here][shape] if t.model.lower() not in around]
                    fresh = [t for t in fresh if not busy & {
                        (x + a, y + b) for a in range(knowledge.shapes[t.model.lower()].width)
                        for b in range(knowledge.shapes[t.model.lower()].height)}]
                    if fresh:
                        t = min(fresh, key=lambda t: (used[t.model], rng.random()))
                        choice = t, x, y, spot
                        break
            if choice is None:
                around = {there.get((c[0] + dx, c[1] + dy)) for dx, dy in N8}
                pool = [t for t in small if knowledge.terrain_fit(t.model, here) >= 0.1]
                pool = [t for t in pool if t.model.lower() not in around] or pool
                if not pool:
                    pool = [t for t in catalog.of_type("decorative")
                            if t.model == objs[min(solid[lv][c] & mine)]["model"]
                            and len(knowledge.shapes[t.model.lower()].blocked) == 1]
                if not pool:
                    break
                choice = min(pool, key=lambda t: (used[t.model], rng.random())), c[0], c[1], {c}
            t, x, y, spot = choice
            used[t.model] += 1
            left -= spot
            room -= spot
            there.update(dict.fromkeys(spot, t.model.lower()))
            new.append(patch_position(t.raw, x, y, lv))
        if left:                    # this ground has nothing to offer: leave the map alone
            return 0, 0
        gone |= mine
    _write(path, m, [r for i, r in enumerate(raws) if i not in gone] + new)
    return len(gone), len(new)
