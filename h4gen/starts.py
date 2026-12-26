"""Give every player the same start.

Towns start with the same buildings (:data:`objects.START_BUILT`), armies are
equally strong (:func:`even_army`), and :func:`level_loot` shares out the
piles, chests and gems around the homes of a finished map: where one player
has clearly more within reach than another, some of it moves over.  Mines are
the business of :mod:`mines`.
"""

from __future__ import annotations

import random

from . import h4map
from .biomes import suits
from .doors import _write
from .mines import _Field
from .objects import patch_position
from .passages import N8

RINGS = ((0, 15), (16, 30))     # steps from the town
LOOT = {"material_pile": 1, "random_material_pile": 1, "campfire": 1, "treasure": 2,
        "magic_gem": 1, "random_potion": 1}
SPREAD = 0.25       # the poorest may lack this part of what the richest has
SMALL = 3           # and this much is never worth a change
GUARDED = 2         # loot this close to a monster is guarded and stays
ARMY = 2000         # power of a starting army


def even_army(stacks: list, stats: dict, names, power: float = ARMY) -> list:
    """``stacks`` of a weak and a stronger creature with counts that add up to
    ``power``; unchanged where the strength of a creature is unknown."""
    worth = [stats.get(names[kind], {}).get("power") for kind, _count in stacks]
    if len(stacks) != 2 or not all(worth):
        return stacks
    strong = 0 if worth[0] > worth[1] else 1
    weak = 1 - strong
    count = [0, 0]
    count[strong] = max(1, round(0.7 * power / worth[strong]))
    count[weak] = max(1, round((power - count[strong] * worth[strong]) / worth[weak]))
    return [(kind, n) for (kind, _old), n in zip(stacks, count)]


def _loot(field: _Field, colours) -> dict:
    """``(ring, colour) -> loot`` that lies nearest to that player's home."""
    out = {(r, c): [] for r in range(len(RINGS)) for c in colours}
    for o in field.objs:
        if o["type"] not in LOOT:
            continue
        cell = (o["level"], o["x"], o["y"])
        far, c = min(((field.dist[c].get(cell, 999), c) for c in field.colours))
        for r, (low, high) in enumerate(RINGS):
            if low <= far <= high and c in colours:
                out[r, c].append(o)
    return out


def _worth(things: list) -> int:
    return sum(LOOT[o["type"]] for o in things)


def _guarded(field: _Field, o: dict, reach: int) -> bool:
    return any(g == o["level"] and max(abs(x - o["x"]), abs(y - o["y"])) <= reach
               for g, x, y in field.guards)


def _place(field: _Field, o: dict, colour: int, ring: int, rng) -> tuple | None:
    """A clear spot for ``o`` in the ring around the home of ``colour``."""
    low, high = RINGS[ring]
    spots, tight = [], []
    for cell, far in field.dist[colour].items():
        lv, x, y = cell
        if not max(low, 4) <= far <= high or (x, y) not in field.ground[lv]:
            continue
        if any(field.dist[c].get(cell, 999) <= far for c in field.colours if c != colour):
            continue
        around = {(x + i, y + j) for i, j in N8}
        if ((x, y) in field.busy[lv]
                or (x, y) in field.front[lv] or (x, y) in field.roads[lv]
                or (x, y) in field.origins[lv]
                or not suits(o.get("model") or "", field.kind[cell])
                or _guarded(field, dict(level=lv, x=x, y=y), 3)):
            continue
        if around <= field.ground[lv] and not around & field.busy[lv]:
            spots.append(cell)
        elif len(around & field.ground[lv]) >= 5:
            tight.append(cell)
    # In the open if there is room, else beside a tree or another pile.
    return rng.choice(sorted(spots or tight)) if spots or tight else None


def _even(sums: dict) -> bool:
    gap = max(sums.values()) - min(sums.values())
    return gap <= max(SMALL, SPREAD * max(sums.values()))


def level_loot(path: str, knowledge, colours=None) -> int:
    """Share out the loot around the homes; tells how many things moved.

    ``colours`` are the players to compare, all of them by default.
    """
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if field.dist[c] and (colours is None or c in colours)]
    if len(colours) < 2:
        return 0
    rng, moved = random.Random(field.m["seed"]), 0
    for ring in range(len(RINGS)):
        full, stuck = set(), set()      # no room for more, nothing left to give
        for _ in range(200):
            loot = _loot(field, colours)
            sums = {c: _worth(loot[ring, c]) for c in colours}
            if _even(sums):
                break
            givers = [c for c in colours if c not in stuck]
            takers = [c for c in colours if c not in full]
            if not givers or not takers:
                break
            rich, poor = max(givers, key=sums.get), min(takers, key=sums.get)
            gap = sums[rich] - sums[poor]
            things = [o for o in loot[ring, rich] if LOOT[o["type"]] < gap
                      and b"H4Gen" not in o["raw"] and not _guarded(field, o, GUARDED)]
            if gap < 2:
                break
            if not things:
                stuck.add(rich)
                continue
            o = rng.choice(things)
            spot = _place(field, o, poor, ring, rng)
            if spot is None:
                full.add(poor)
                continue
            lv, x, y = spot
            o.update(level=lv, x=x, y=y, raw=patch_position(o["raw"], x, y, lv))
            field.update()
            moved += 1
    if moved:
        _write(path, field.m, [o["raw"] for o in field.objs])
    return moved


def uneven_loot(path: str, knowledge, colours=None) -> list[str]:
    """What is uneven, for checks."""
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if colours is None or c in colours]
    loot = _loot(field, colours)
    out = []
    for ring, (low, high) in enumerate(RINGS):
        sums = {c: _worth(loot[ring, c]) for c in colours}
        if len(sums) > 1 and not _even(sums):
            out.append(f"loot {low}-{high} steps from home: {sums}")
    return out
