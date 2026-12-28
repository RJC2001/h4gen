"""Last look at the map: scenery walls nothing off.

Scenery fills the borders between zones and caverns, and now and then it closes
the only way to one of them or to a sign in the woods.  The fewest pieces that
open the way again are taken off the finished map.
"""
from __future__ import annotations

import heapq
import struct

from . import h4map
from .passages import N8, PICKUPS, _Shapes, _is_army, _is_bridge, _terrain
from .startsafety import MONSTER_TYPES

BARRIERS = ("border_gate", "border_guard", "quest_gate", "quest_guard")


def _spread(ground: set, seeds) -> set:
    seen = {c for c in seeds if c in ground}
    todo = list(seen)
    while todo:
        x, y = todo.pop()
        for dx, dy in N8:
            n = (x + dx, y + dy)
            if n in ground and n not in seen:
                seen.add(n)
                todo.append(n)
    return seen


def _breach(walk: set, solid: dict, scenery: set, home: set, target: set) -> set:
    """Scenery on the cheapest way from ``target`` to ``home``."""
    cost = {c: 0 for c in target}
    back: dict = {}
    heap = [(0, c) for c in target]
    heapq.heapify(heap)
    while heap:
        k, c = heapq.heappop(heap)
        if k > cost[c]:
            continue
        if c in home:
            gone = set()
            while c in back:
                gone |= solid.get(c, set())
                c = back[c]
            return gone
        for dx, dy in N8:
            n = (c[0] + dx, c[1] + dy)
            if n not in walk:
                continue
            here = solid.get(n, set())
            if not here <= scenery:
                continue               # only scenery may go
            step = k + 1 + 1000 * len(here)
            if step < cost.get(n, 1 << 60):
                cost[n] = step
                back[n] = c
                heapq.heappush(heap, (step, n))
    return set()


def _cut_off(m, sh, level: int) -> set[int]:
    """Scenery on ``level`` to remove so everything there can be reached."""
    objs = m["objects"]
    walk = _terrain(m, sh)[0][level]
    solid: dict = {}
    scenery = set()
    starts, doors = [], []
    for i, o in enumerate(objs):
        if o["level"] != level or _is_army(o) or o["type"] in MONSTER_TYPES or _is_bridge(o):
            continue
        x, y = o["x"], o["y"]
        if o["type"] in PICKUPS or o["type"] in BARRIERS:
            doors.append((x, y))
            continue
        full = sh.full(o, x, y)
        # Whoever beats a garrison walks through: what lies behind is no pocket.
        gate = full[1] if o["type"] == "garrison" and len(full) == 3 else None
        for c in sh.blocked(o, x, y):
            if c != gate:
                solid.setdefault(c, set()).add(i)
        if gate:
            doors.append(gate)
            continue
        if o["type"] == "decorative":
            scenery.add(i)
            continue
        ways = [tuple(c) for c in sh.entrances(o, x, y)]
        doors.extend(ways)
        if o["type"] == "event_trigger":
            doors.append((x, y))
        if (o["type"] in ("subterranean_gate", "gateway", "teleporter_exit", "ferry")
                or (level == 0 and o["type"] in ("town", "random_town")
                    and o.get("owner") not in (None, 6))):
            starts.extend(ways)
    ground = {c for c in walk if not solid.get(c)}
    home = _spread(ground, starts)
    if not home:
        return set()
    gone: set[int] = set()
    given_up: set = set()
    for door in doors:
        if door not in ground or door in home or door in given_up:
            continue
        room = _spread(ground, [door])
        pieces = _breach(walk, solid, scenery, home, room)
        if not pieces:
            given_up |= room           # beyond water or solid rock
            continue
        gone |= pieces
        for c, here in solid.items():
            if here & pieces:
                here -= pieces
                if not here and c in walk:
                    ground.add(c)
        home = _spread(ground, home)
    return gone


def _pieces(cells: set) -> list[set]:
    left, out = set(cells), []
    while left:
        out.append(_spread(left, [next(iter(left))]))
        left -= out[-1]
    return out


def open_tunnels(path: str, knowledge) -> int:
    """No scenery right across a tunnel of a finished map, but for what stands
    beside a monster and keeps heroes from passing it by; returns the number of
    pieces removed."""
    m = h4map.parse(path)
    data, objs, sh = m["data"], m["objects"], _Shapes(knowledge)
    gone: set[int] = set()
    for level in range(m["levels"]):
        if not h4map.is_dark(m, level):
            continue
        walk = _terrain(m, sh)[0][level]
        solid: dict = {}
        armies = []
        for i, o in enumerate(objs):
            if o["level"] != level:
                continue
            if _is_army(o) or o["type"] in MONSTER_TYPES:
                armies.append((o["x"], o["y"]))
            elif o["type"] not in PICKUPS and not _is_bridge(o):
                for c in sh.blocked(o, o["x"], o["y"]):
                    solid.setdefault(c, set()).add(i)
        ground = {c for c in walk if c not in solid}
        shut = {c for c in solid if c in walk
                and all(objs[i]["type"] in ("decorative", "nothing")
                        and not objs[i]["model"].lower().startswith("walls.") for i in solid[c])}
        for lump in _pieces({c for c in solid if c in walk}):
            # Only the first level has passages with a guard to be passed by.
            if not lump <= shut or level == 0 and any(max(abs(x - a), abs(y - b)) <= 3 for x, y in lump for a, b in armies):
                continue
            ring = {(x + a, y + b) for x, y in lump for a, b in N8} & ground
            near = {(x + a, y + b) for x, y in ring for a, b in N8} & ground | ring
            sides = [g for g in _pieces(near) if len(g) >= 3 and g & ring]
            if len(sides) > 1:
                gone |= _breach(lump | near, solid, {i for c in lump for i in solid[c]}, sides[1], sides[0])
    if gone:
        kept = [bytes(data[o["start"]:o["end"]]) for i, o in enumerate(objs) if i not in gone]
        payload = (bytes(data[:m["objects_start"]]) + struct.pack("<I", len(kept))
                   + b"".join(kept) + bytes(data[m["body_end"]:]))
        with open(path, "wb") as f:
            f.write(h4map.wrap_gzip(payload))
    return len(gone)


def open_pockets(path: str, knowledge) -> int:
    """Open every walled-off place with something in it; returns the number
    of pieces of scenery removed."""
    m = h4map.parse(path)
    data, objs, sh = m["data"], m["objects"], _Shapes(knowledge)
    gone = set().union(*(_cut_off(m, sh, level) for level in range(m["levels"])))
    if gone:
        kept = [bytes(data[o["start"]:o["end"]]) for i, o in enumerate(objs) if i not in gone]
        payload = (bytes(data[:m["objects_start"]]) + struct.pack("<I", len(kept))
                   + b"".join(kept) + bytes(data[m["body_end"]:]))
        with open(path, "wb") as f:
            f.write(h4map.wrap_gzip(payload))
    return len(gone)
