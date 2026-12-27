"""One guard for one place.

A wandering stack attacks whoever comes near, so a single one keeps
everything around it.  Where several were put side by side, one for every
chest, :func:`thin_guards` leaves the strongest: a weaker one goes when all it
watches lies within reach of another that stays.  A guard in a passage stays
unless the other one holds the same passage.
"""

from __future__ import annotations

from . import h4map
from .doors import SCENERY, _near, _solid, _write, door_sides, has_door
from .passages import MONSTERS, _distances, _is_army, _Shapes, _terrain, roams

CLOSE = 3           # guards at most this many steps apart share their work
WATCH = 2           # what a guard stands by
WAYS = ("subterranean_gate", "gateway", "teleporter_entrance")
REACH = 4           # how far a guard that stays keeps an eye


def _zone(c) -> set:
    return {(c[0] + dx, c[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}


def _splits(ground: set, at: tuple, holder: tuple) -> bool:
    """Whether ``holder`` keeps apart the places that ``at`` keeps apart."""
    ring = {(at[0] + a, at[1] + b) for a in range(-2, 3) for b in range(-2, 3)} & ground
    groups = _near(ring - _zone(at), ground - _zone(at))
    if len(groups) < 2:
        return True
    if at == holder:          # asked whether it holds a passage at all
        return False
    without = ground - _zone(holder)
    points = [min(g & without, default=None) for g in groups]
    if None in points:
        return False
    return len(_near(points, without)) == len(groups)


def _strength(o: dict) -> int:
    model = o.get("model") or ""
    return int(model[-1]) if model[-1:].isdigit() else 2


def thin_guards(path: str, knowledge) -> int:
    """Take the surplus guards off a finished map; returns how many."""
    m = h4map.parse(path)
    objs, sh = m["objects"], _Shapes(knowledge)
    walk = _terrain(m, sh)[0]
    solid = _solid(m, sh)
    ground = [{c for c in w if not s.get(c)} for w, s in zip(walk, solid)]
    armies = [i for i, o in enumerate(objs) if _is_army(o) and o.get("owner") in (None, 6)
              and not roams(o)]
    prizes: list = []
    for o in objs:
        if (o["type"] in SCENERY or _is_army(o)
                or o["type"] in ("system_object", "deletion_marker", "event_trigger")):
            continue
        spots = {c for side in door_sides(o, sh) for c in side} if has_door(o) else {(o["x"], o["y"])}
        prizes.append((o["level"], spots & walk[o["level"]]))
    # Who stands in the door of a gate or a monolith stays there.
    doors = {(o["level"], x, y) for o in objs if o["type"] in WAYS
             for x, y in sh.entrances(o, o["x"], o["y"])}
    stays = set(armies)
    gone = set()
    for i in sorted((i for i in armies if objs[i]["type"] in MONSTERS and objs[i].get("model")
                     and (objs[i]["level"], objs[i]["x"], objs[i]["y"]) not in doors),
                    key=lambda i: (_strength(objs[i]), i)):
        o = objs[i]
        lv, at = o["level"], (o["x"], o["y"])
        near = _distances(ground[lv], at, CLOSE)
        others = [j for j in stays if j != i and objs[j]["level"] == lv
                  and (objs[j]["x"], objs[j]["y"]) in near]
        if not others:
            continue
        close = {c for c, d in near.items() if d <= WATCH}
        kept = [spots for level, spots in prizes if level == lv and spots & close]
        for j in others:
            there = (objs[j]["x"], objs[j]["y"])
            seen = set(_distances(ground[lv], there, REACH))
            if all(spots & seen for spots in kept) and (
                    _splits(ground[lv], at, at) or _splits(ground[lv], at, there)):
                stays.discard(i)
                gone.add(i)
                break
    if gone:
        _write(path, m, [bytes(m["data"][o["start"]:o["end"]]) for i, o in enumerate(objs)
                         if i not in gone])
    return len(gone)
