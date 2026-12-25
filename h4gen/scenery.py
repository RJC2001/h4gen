"""Scenery of a finished map that suits the ground it stands on.

A snowy pine in the desert is swapped for a tree of the desert that blocks
exactly the same tiles, or for several small ones, so no way opens or closes.  A column without its pair
gets one, or gives way to a rock.
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from types import SimpleNamespace

from . import h4map
from .biomes import climate, scenery_suits
from .doors import _solid, _write, door_sides, has_door
from .extras import grounds_of
from .objects import patch_position
from .passages import _is_army, _Shapes, _terrain
from .placement import is_water_model

WET = (0, 9)
KINDS = ("mountains", "trees", "rocks")
# Of a certain place or a part of something bigger: never put in as a stand-in.
SPECIAL = ("columns.", "animals.", "water falls.", "walls.", "farms.", "burned", "skeletons",
           "gardens", "geysers")


def misfits(m: dict, knowledge) -> list[tuple[int, int]]:
    """``(object, terrain)`` for scenery most of which stands on ground that
    does not suit it."""
    sh, kind = _Shapes(knowledge), _terrain(m, _Shapes(knowledge))[1]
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
        if 2 * sum(n for t, n in ground.items() if scenery_suits(o["model"], t, o["level"])) < total:
            out.append((i, ground.most_common(1)[0][0]))
    return out


def _across(dx: int, dy: int) -> bool:
    return 0 < max(abs(dx), abs(dy)) <= 6 and (not dx or not dy or abs(dx) == abs(dy))


def lone_columns(m: dict) -> list[int]:
    """Columns with no like one within six steps in a straight or slanting line."""
    cols = [(i, o) for i, o in enumerate(m["objects"])
            if (o.get("model") or "").lower().startswith("columns.")]
    out = []
    for i, o in cols:
        if not any(p["model"] == o["model"] and p["level"] == o["level"] and i != j
                   and _across(p["x"] - o["x"], p["y"] - o["y"])
                   for j, p in cols):
            out.append(i)
    return out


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


def _partner(m, sh, ground, taken, doors, o) -> tuple[int, int] | None:
    """Where the other column of a pair goes: across an entrance, a monster
    or a free tile, without closing any way."""
    lv, x, y = o["level"], o["x"], o["y"]
    armies = {(p["x"], p["y"]) for p in m["objects"] if _is_army(p) and p["level"] == lv}
    best = None
    for gap in (2, 3, 4):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c = (x + gap * dx, y + gap * dy)
            between = [(x + i * dx, y + i * dy) for i in range(1, gap)]
            if c not in ground or c in taken or c in doors or not all(q in ground for q in between):
                continue
            around = {(c[0] + a, c[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} - {c}
            left = around & ground
            if around & armies:
                continue
            # The free tiles round it stay in one piece.
            todo, seen = [next(iter(left))], set()
            while todo:
                q = todo.pop()
                if q in seen:
                    continue
                seen.add(q)
                todo += [n for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                         if (n := (q[0] + a, q[1] + b)) in left]
            if seen != left:
                continue
            point = (-bool(set(between) & (doors | armies)), gap, dx, dy)
            if best is None or point < best[0]:
                best = point, c
    return best[1] if best else None


def settle(path: str, catalog, knowledge, pair: bool = True) -> tuple[int, int]:
    """Put the scenery of a map right; ``(swapped, columns seen to)``."""
    m = h4map.parse(path)
    objs, sh = m["objects"], _Shapes(knowledge)
    raws: list = [bytes(m["data"][o["start"]:o["end"]]) for o in objs]
    wrong, lonely = misfits(m, knowledge), lone_columns(m)
    if not wrong and not lonely:
        return 0, 0
    rng = random.Random(len(objs))
    walk, kind = _terrain(m, sh)
    stand_ins = _stand_ins(catalog, knowledge)
    swapped = 0
    anchors = Counter((o["level"], o["x"], o["y"]) for o in objs)

    def swap(i: int, terrain: int) -> bool:
        o = objs[i]
        s = sh.get(o)
        blocked = tuple(sorted(s.blocked)) if s else ((0, 0),)
        shape = (blocked, None if blocked else (s.width, s.height))
        pool = stand_ins.get((shape, terrain, min(1, o["level"])), [])
        if not pool:                      # mixed ground: whatever suits it
            pool = [p for (sp, _t, lv), ps in stand_ins.items()
                    if sp == shape and lv == min(1, o["level"]) for p in ps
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
                if t == terrain and low == min(1, lv) and sp[0]}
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
    if lonely:
        solid = _solid(m, sh)
        taken = [set() for _ in walk]
        doors = [set() for _ in walk]
        for o in objs:
            if o["type"] in ("system_object", "deletion_marker"):
                continue
            taken[o["level"]].update(sh.full(o, o["x"], o["y"]))
            if has_door(o):
                for side in door_sides(o, sh):
                    doors[o["level"]].update(side)
        for i in lonely:
            o = objs[i]
            lv = o["level"]
            ground = {c for c in walk[lv] if not solid[lv].get(c)}
            c = _partner(m, sh, ground, taken[lv], doors[lv], o) if pair else None
            if c:
                raws.append(patch_position(raws[i], *c, lv))
                solid[lv][c].add(-1)
                taken[lv].add(c)
            else:
                swap(i, kind[(lv, o["x"], o["y"])])
    _write(path, m, [r for r in raws if r is not None])
    return swapped, len(lonely)
