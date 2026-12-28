"""Can every side get to every enemy?

A finished map is only playable when each player can walk, sail or use a
portal to every town and hero of the other teams.  Ships need a shipyard,
a ship or an own town by the open sea, and water wide enough to sail
(see :mod:`h4gen.sailing`).  Monsters, gates with a key and garrisons count as
passable: they cost a fight or a visit, not the game.
"""

from __future__ import annotations

from . import h4map
from .passages import N8, PICKUPS, _distances, _is_army, _is_bridge, _Shapes, _terrain
from .sailing import seas
from .startsafety import MONSTER_TYPES

TOWNS = ("town", "random_town")
LOCKS = {"border_gate", "border_guard", "quest_guard", "quest_gate"}
OPENED = LOCKS | {"garrison", "deletion_marker", "ferry", "ship"}
GATE_DETOUR = 45       # a gate that a shorter walk leads round closes nothing


def idle_gates(m: dict, knowledge) -> list[tuple[int, int, int]]:
    """Gates and garrisons nobody needs: something stands right in the way
    through, or a short walk leads round without passing another gate."""
    sh = _Shapes(knowledge)
    walk = _terrain(m, sh)[0]
    free = [set(w) for w in walk]
    gates = []
    for o in m["objects"]:
        if o["type"] in LOCKS or o["type"] == "garrison":
            gates.append(o)
            free[o["level"]].difference_update(sh.full(o, o["x"], o["y"]))
        elif not (_is_army(o) or o["type"] in MONSTER_TYPES or o["type"] in PICKUPS or _is_bridge(o)):
            free[o["level"]].difference_update(sh.blocked(o, o["x"], o["y"]))
    idle = []
    for o in gates:
        lv, full = o["level"], sorted(sh.full(o, o["x"], o["y"]))
        x, y = full[len(full) // 2]
        if (x, y) not in walk[lv] or len(full) not in (1, 3):
            continue                       # a chain at sea; the dark castle
        if len(full) == 3:
            dx, dy = (1, 0) if full[0][0] == x else (0, 1)
            sides = [(x + dx, y + dy), (x - dx, y - dy)]
        else:                              # a guard: whatever is open around it
            sides = [(x + i, y + j) for i, j in N8 if (x + i, y + j) in free[lv]]
        if not all(c in free[lv] for c in sides):
            idle.append((lv, x, y))
            continue
        around = _distances(free[lv], sides[0], GATE_DETOUR, sides[1:]) if sides else {}
        if len(sides) > 1 and all(c in around for c in sides[1:]):
            idle.append((lv, x, y))
    return idle


def cut_off(m: dict, knowledge, town_ports: bool = True, *, locked: bool = False) -> list[tuple[int, int, str]]:
    """``(colour, enemy colour, what)`` for every enemy a player cannot get to.

    ``town_ports`` lets a town within two tiles of the sea build ships.
    ``locked``: gates with a key or a task stay shut, and allies count too.
    """
    opened = OPENED - LOCKS if locked else OPENED
    sh = _Shapes(knowledge)
    walk, kind = _terrain(m, sh)
    levels = range(m["levels"])
    water = [{(x, y) for (lv, x, y), t in kind.items() if lv == level and t == h4map.WATER_TERRAIN}
             for level in levels]
    colours = [p["color"] for p in m["players"]]
    team = {c: 1 << c if locked else next(t for t in m["teams"] if t >> c & 1) for c in colours}
    towns, heroes, yards, portals = [], [], [], []
    for o in m["objects"]:
        lv, x, y = o["level"], o["x"], o["y"]
        if _is_army(o):
            if o.get("owner") in colours:
                heroes.append(o)
            continue
        if o["type"] in TOWNS:
            towns.append(o)
        elif o["type"] in ("shipyard", "ship"):
            yards.append(o)
        elif o["type"] in ("gateway", "teleporter_entrance", "teleporter_exit", "subterranean_gate"):
            portals.append(o)
        if o["type"] in MONSTER_TYPES or o["type"] in PICKUPS or o["type"] in opened or _is_bridge(o):
            continue
        blocked = sh.blocked(o, x, y)
        walk[lv].difference_update(blocked)
        water[lv].difference_update(blocked)
    doors = {id(o): [(o["level"],) + c for c in sh.entrances(o, o["x"], o["y"])]
             for o in towns + portals}
    for o in heroes:
        walk[o["level"]].add((o["x"], o["y"]))
    sea = [s for s in seas(water[0])]

    def ports(o, reach: int) -> list[int]:
        near = {(x + dx, y + dy) for x, y in sh.full(o, o["x"], o["y"])
                for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)}
        return [i for i, s in enumerate(sea) if not near.isdisjoint(s)]

    links = []
    for a in portals:
        for b in portals:
            if a is b:
                continue
            if a["type"] == "subterranean_gate":
                ok = b["type"] == a["type"] and b["level"] != a["level"] and max(
                    abs(a["x"] - b["x"]), abs(a["y"] - b["y"])) <= 2
            else:
                ok = a.get("major") == b.get("major") and (a["type"], b["type"]) in (
                    ("gateway", "gateway"), ("teleporter_entrance", "teleporter_exit"))
            if ok:
                links.append((doors[id(a)], doors[id(b)]))
    docks = [([(o["level"], x + dx, y + dy) for x, y in sh.full(o, o["x"], o["y"])
               for dx in (-1, 0, 1) for dy in (-1, 0, 1)], ports(o, 1))
             for o in yards if o["level"] == 0]
    if town_ports:
        docks += [(doors[id(o)], ports(o, 2)) for o in towns if o["level"] == 0]

    def reach(starts):
        seen, stack, sailed = set(), [], set()

        def add(c):
            if c not in seen and c[1:] in walk[c[0]]:
                seen.add(c)
                stack.append(c)
        for c in starts:
            seen.add(c)
            stack.append(c)
        while True:
            while stack:
                lv, x, y = stack.pop()
                for dx, dy in N8:
                    if dx and dy and (x + dx, y) not in walk[lv] and (x, y + dy) not in walk[lv]:
                        continue
                    add((lv, x + dx, y + dy))
            for a, b in links:
                if any(c in seen for c in a):
                    for c in b:
                        add(c)
            for land, bodies in docks:
                if any(c in seen for c in land):
                    for i in bodies:
                        if i not in sailed:
                            sailed.add(i)
                            for x, y in sea[i]:
                                for dx, dy in N8:
                                    add((0, x + dx, y + dy))
            if not stack:
                return seen

    out = []
    for c in colours:
        own = [(o["level"], o["x"], o["y"]) for o in heroes if o["owner"] == c][:1]
        own = own or [d for o in towns if o.get("owner") == c for d in doors[id(o)]]
        seen = reach(own)
        for o in towns + heroes:
            e = o.get("owner")
            if e not in team or team[e] == team[c]:
                continue
            spots = doors[id(o)] if o["type"] in TOWNS else [(o["level"], o["x"], o["y"])]
            if not any(s in seen for s in spots):
                out.append((c, e, f"{'town' if o['type'] in TOWNS else 'hero'} at {o['x']},{o['y']}"))
    return out
