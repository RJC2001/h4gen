"""Give every player the same start.

Towns start with the same buildings (:data:`objects.START_BUILT`), armies are
equally strong (:func:`even_army`), and :func:`level_loot` shares out the
piles and chests around the homes of a finished map: where one player
has clearly more within reach than another, some of it moves over.
:func:`level_artifacts` weakens artifacts that lie clearly nearer to one player.
:func:`level_gems` counts exactly: gems and trees of knowledge make heroes
stronger for good, so everybody has as many of each kind on their land.  Mines
are the business of :mod:`mines`.
"""

from __future__ import annotations

import random
from math import exp

from . import h4map
from .biomes import suits
from .altars import _nearest, put
from .doors import SCENERY, _write, door_sides, has_door
from .guards import WAYS, _splits
from .mines import _Field
from .objects import patch_position
from .passages import N8, _is_army
from .placement import is_water_model
from .reach import TOWNS
from .world import RIM

RINGS = ((0, 15), (16, 60))     # steps from the town, on slow ground fewer
NEARER = 8          # who has no land in the far ring gets things this far from home
LOOT = {"material_pile": 1, "random_material_pile": 1, "campfire": 1, "treasure": 2,
        "random_potion": 1}
SPREAD = 0.25       # the poorest may lack this part of what the richest has
AIM = 0.2           # aimed at, for what the later steps still change
SMALL = 3           # and this much is never worth a change
APART = 5           # things this close lie together
HEAP = 2            # with more than so many others it is a heap
GUARDED = 2         # loot this close to a monster is guarded
LAND = 998          # further than this from everybody lies across the sea
CLOSE = 30          # gems this close are taken in the first days
OUT = 60            # none is put further out
ROOM = 20           # the land this many steps around a town is its home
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


def _shares(way: dict) -> dict:
    """Who is how likely to be the first at a thing so many steps away."""
    best = min(way.values())
    ahead = max(AHEAD[0], best / AHEAD[1])
    share = {c: exp((best - s) / ahead) for c, s in way.items()}
    whole = sum(share.values())
    return {c: v / whole for c, v in share.items()}


def _sums(field: _Field, loot: dict, colours) -> list[dict]:
    """What everybody has near home, and what all told; there a thing about
    as far from two belongs to both.  More near home is no gain for one who
    has so much less further out."""
    near = {c: _worth(loot[0, c]) for c in colours}
    far = dict.fromkeys(colours, 0.0)
    for c in colours:
        for o in loot[1, c]:
            cell = (o["level"], o["x"], o["y"])
            share = _shares({q: field.dist[q].get(cell, 999) for q in field.colours})
            for q in colours:
                far[q] += LOOT[o["type"]] * share[q]
    least, most = min(near.values()), max(far.values())
    return [{c: round(max(least, near[c] - (most - far[c])), 1) for c in colours},
            {c: round(near[c] + far[c], 1) for c in colours}]


def _guarded(field: _Field, o: dict, reach: int) -> bool:
    return any(g == o["level"] and max(abs(x - o["x"]), abs(y - o["y"])) <= reach
               for g, x, y in field.guards)


def _on_top(field: _Field, x: int, y: int) -> bool:
    """Whether a thing there would stick out above the top of the map."""
    return (x - RIM, y) not in field.board or (x, y - RIM) not in field.board


def _place(field: _Field, o: dict, colour: int, low: int, high: int, rng) -> tuple | None:
    """A clear spot for ``o`` that many steps from the home of ``colour``."""
    spots, tight = [], []
    for cell, far in field.dist[colour].items():
        lv, x, y = cell
        if not max(low, 4) <= far <= high or (x, y) not in field.ground[lv] or _on_top(field, x, y):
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
    # In the open if there is room, else beside a tree or another pile, and
    # where the fewest other things lie: no heaps.
    lying = [(q["level"], q["x"], q["y"]) for q in field.objs if q["type"] in LOOT and q is not o]

    def crowd(cell: tuple) -> int:
        lv, x, y = cell
        return sum(level == lv and max(abs(a - x), abs(b - y)) <= APART for level, a, b in lying)

    few: list = []
    for cells in (spots, tight):
        if cells and not few:
            some = rng.sample(sorted(cells), min(len(cells), 60))
            crowds = {cell: crowd(cell) for cell in some}
            least = min(crowds.values())
            if least <= HEAP or cells is tight or not tight:
                few = [cell for cell in some if crowds[cell] == least]
    return rng.choice(few) if few else None


def _kept(field: _Field, lv: int) -> dict:
    """Where the things on a level that may have a guard are taken: ``id -> cells``."""
    known = field.__dict__.setdefault("kept", {})
    if lv not in known:
        known[lv] = {}
        for q in field.objs:
            if (q["level"] != lv or q["type"] in SCENERY or q["type"] in LOOT or _is_army(q)
                    or field.monster(q)
                    or q["type"] in ("system_object", "deletion_marker", "event_trigger")):
                continue
            spots = ({c for side in door_sides(q, field.sh) for c in side} if has_door(q)
                     else {(q["x"], q["y"])})
            if q["type"] in WAYS:
                spots |= {(x, y) for _lv, x, y in field.doors(q)}
            known[lv][id(q)] = spots
    return known[lv]


def _keepers(field: _Field, o: dict) -> list[dict]:
    """The monsters by ``o`` that keep nothing else, neither a thing nor a way."""
    at = _kept(field, o["level"]).get(id(o)) or {(o["x"], o["y"])}
    lv, out = o["level"], []
    for (level, x, y), guard in field.guards.items():
        def by(a: int, b: int) -> bool:
            return max(abs(x - a), abs(y - b)) <= GUARDED
        if level != lv or not any(by(*c) for c in at):
            continue
        if (any(by(*c) for i, spots in _kept(field, lv).items() if i != id(o) for c in spots)
                or any(q is not o and q["type"] in LOOT and q["level"] == lv and by(q["x"], q["y"])
                       for q in field.objs)):
            continue
        if _splits(field.ground[lv], (x, y), (x, y)):
            out.append(guard)
    return out


def _beside(field: _Field, spot: tuple, taken: set, rng) -> tuple | None:
    """Room for a monster right by ``spot``."""
    lv, x, y = spot
    cells = [(lv, x + i, y + j) for i, j in N8 if (x + i, y + j) in field.ground[lv]
             and (x + i, y + j) not in field.busy[lv] | field.front[lv] | field.roads[lv]
             and (x + i, y + j) not in field.origins[lv] and not _on_top(field, x + i, y + j)
             and (lv, x + i, y + j) not in field.safe | taken]
    return rng.choice(cells) if cells else None


def _carry(field: _Field, o: dict, colour: int, low: int, high: int, rng) -> bool | None:
    """Move ``o`` over to ``colour`` with the monsters that keep only it.
    ``None`` if there is no room for ``o``, ``False`` if only for its guards."""
    guards = _keepers(field, o)
    for _ in range(8 if guards else 1):
        spot = _place(field, o, colour, low, high, rng)
        if spot is None:
            return None
        places: dict = {}
        for g in guards:
            at = _beside(field, spot, set(places), rng)
            if at is None:
                break
            places[at] = g
        if len(places) == len(guards):
            _move(field, o, spot)
            for at, g in places.items():
                del field.guards[g["level"], g["x"], g["y"]]
                _move(field, g, at)
                field.guards[at] = g
            return True
    return False


def _even(sums: dict, spread: float = SPREAD) -> bool:
    gap = max(sums.values()) - min(sums.values())
    return gap <= max(SMALL, spread * max(sums.values()))


def level_loot(path: str, knowledge, colours=None) -> int:
    """Share out the loot around the homes; tells how many things moved or went.

    ``colours`` are the players to compare, all of them by default.
    """
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if field.dist[c] and (colours is None or c in colours)]
    if len(colours) < 2:
        return 0
    field.dist = field.march()
    rng, moved = random.Random(field.m["seed"]), 0
    for ring in range(len(RINGS)):
        full, stuck, refused = set(), set(), set()  # no room, nothing to give, what fits not where
        for _ in range(300):
            loot = _loot(field, colours)
            sums = _sums(field, loot, colours)[ring]
            if _even(sums, AIM):
                break
            givers = [c for c in colours if c not in stuck]
            takers = [c for c in colours if c not in full]
            if not givers or not takers:
                break
            rich, poor = max(givers, key=sums.get), min(takers, key=sums.get)
            gap = sums[rich] - sums[poor]
            if gap < 2:
                break
            things = [o for o in loot[ring, rich] if LOOT[o["type"]] < gap
                      and b"H4Gen" not in o["raw"]]
            fit = [o for o in things if not refused & {(poor, id(o)), (poor, o["model"])}]
            if not fit:
                (full if things else stuck).add(poor if things else rich)
                continue
            o = rng.choice(fit)
            low, high = RINGS[ring]
            done = _carry(field, o, poor, low, high, rng)
            if done is None and ring:
                done = _carry(field, o, poor, NEARER, high, rng)
            if done:
                moved += 1
            else:
                refused.add((poor, o["model"] if done is None else id(o)))
    # Where a poor one has no room for more, the others go without.
    for ring in range(len(RINGS)):
        for _ in range(300):
            loot = _loot(field, colours)
            sums = _sums(field, loot, colours)[ring]
            if _even(sums, AIM):
                break
            rich = max(sums, key=sums.get)
            gap = sums[rich] - min(sums.values())
            things = [o for o in loot[ring, rich] if b"H4Gen" not in o["raw"]]
            things = [o for o in things if LOOT[o["type"]] <= gap] or things
            if not things:
                break
            o = rng.choice(things)
            gone = [o, *_keepers(field, o)]
            for q in gone:
                field.guards.pop((q["level"], q["x"], q["y"]), None)
                field.busy[q["level"]].discard((q["x"], q["y"]))
            field.objs = [q for q in field.objs if not any(q is g for g in gone)]
            moved += 1
    if moved:
        _write(path, field.m, [o["raw"] for o in field.objs])
    return moved


def cramped(path: str, knowledge, least: float) -> int | None:
    """A player who has less than this part of the widest home's room, if any."""
    field = _Field(h4map.parse(path), knowledge)
    room = {}
    for c, way in field.dist.items():
        # Around one town of each: some may have more towns than others.
        towns = [doors for o in field.objs if o["type"] in TOWNS and o.get("owner") == c
                 and (doors := field.doors(o))]
        ways = [field._steps(doors, field.links, ROOM) for doors in towns] if len(towns) > 1 else [way]
        room[c] = sum(n <= ROOM for w in ways for n in w.values()) / len(ways)
    poor = min(room, key=room.get)
    return poor if room[poor] < least * max(room.values()) else None


def uneven_loot(path: str, knowledge, colours=None) -> list[str]:
    """What is uneven, for checks."""
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if colours is None or c in colours]
    field.dist = field.march()
    loot = _loot(field, colours)
    out = []
    for (_low, high), sums in zip(RINGS, _sums(field, loot, colours)):
        if len(sums) > 1 and not _even(sums):
            out.append(f"loot up to {high} steps from home: {sums}")
    return out


# -- gems and trees of knowledge ----------------------------------------------
def _lasting(field: _Field, colours) -> dict:
    """Kind -> colour -> ``(steps, thing)`` of what lies on each player's land."""
    out: dict = {}
    for o in field.objs:
        if o["type"] not in ("magic_gem", "tree_of_knowledge") or b"H4Gen" in o["raw"]:
            continue
        steps, c = _nearest(field, o)
        if steps <= LAND and c in colours:
            kind = o["major"] if o["type"] == "magic_gem" else "tree"
            out.setdefault(kind, {q: [] for q in colours})[c].append((steps, o))
    return out


def _move(field: _Field, o: dict, spot: tuple) -> None:
    """Lay a pickup down elsewhere; nothing has to walk round it."""
    field.busy[o["level"]].discard((o["x"], o["y"]))
    field.origins[o["level"]].discard((o["x"], o["y"]))
    lv, x, y = spot
    o.update(level=lv, x=x, y=y, raw=patch_position(o["raw"], x, y, lv))
    field.busy[lv].add((x, y))
    field.origins[lv].add((x, y))


def _become(o: dict, tmpl) -> None:
    o.update(type=tmpl.type, model=tmpl.model, major=tmpl.major, minor=tmpl.minor,
             raw=patch_position(tmpl.raw, o["x"], o["y"], o["level"]))


def _share(total: int, most: int, players: int, tree: bool) -> int:
    """How many everybody gets."""
    if tree:
        return min(most, 2)
    return max(1, round(total / players))


def level_gems(path: str, catalog, knowledge, colours=None, gems: bool = True) -> int:
    """As many gems of each kind and trees of knowledge for every player.

    What somebody has too many of turns into a kind they lack, moves to
    another player or, under a guard, becomes a chest.  What is still missing
    is added; where there is no room for it, the others give theirs up.
    """
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if field.dist[c] and (colours is None or c in colours)]
    chests = [t for t in catalog.of_type("treasure") if not is_water_model(t)]
    if len(colours) < 2 or not chests:
        return 0
    rng, changed = random.Random(field.m["seed"] ^ 0x6E6), 0
    kinds = {t.major: t for t in catalog.of_type("magic_gem")}

    def close(c) -> int:
        return sum(n <= CLOSE for k, by in _lasting(field, colours).items() if k != "tree"
                   for n, _o in by[c])

    def lay(o: dict, c: int) -> bool:
        mean = sum(map(close, colours)) / len(colours)
        rings = [(8, CLOSE), (CLOSE + 1, OUT)]
        for low, high in rings if close(c) < mean + 0.5 else rings[::-1]:
            spot = _place(field, o, c, low, high, rng)
            if spot is not None:
                _move(field, o, spot)
                return True
        return False

    have = _lasting(field, colours)
    if gems:
        want = {k: _share(sum(map(len, by.values())), 0, len(colours), False)
                for k, by in have.items() if k != "tree"}
        extra = []
        for c in colours:
            over = [n for k in want for n in sorted(have[k][c], key=lambda n: (
                _guarded(field, n[1], GUARDED), n[0]))[::-1][:max(0, len(have[k][c]) - want[k])]]
            lack = [k for k in want for _ in range(want[k] - len(have[k][c]))]
            for (_n, o), k in zip(over, lack):
                _become(o, kinds[k])
                changed += 1
            extra += [o for _n, o in over[len(lack):]]
        have = _lasting(field, colours)
        for c in colours:
            for k in want:
                for _ in range(want[k] - len(have[k][c])):
                    free = next((o for o in extra if not _guarded(field, o, GUARDED)), None)
                    if free is not None:
                        _become(free, kinds[k])
                        if lay(free, c):
                            extra = [o for o in extra if o is not free]
                            changed += 1
                        continue
                    t = kinds[k]
                    new = dict(type=t.type, model=t.model, major=t.major, minor=t.minor, owner=None,
                               level=0, x=-1, y=-1, raw=t.raw)
                    if lay(new, c):
                        field.objs.append(new)
                        changed += 1
        for o in extra:
            _become(o, rng.choice(chests))
            changed += 1
    trees = have.get("tree")
    if trees:
        want_trees = _share(0, max(map(len, trees.values())), len(colours), True)
        model = next(o for by in trees.values() for _n, o in by)
        wish = min(CLOSE, min(n for by in trees.values() for n, _o in by))
        field.update()
        for c in colours:
            for _ in range(want_trees - len(trees[c])):
                changed += put(field, dict(model), c, max(8, wish), OUT)
    # Nobody keeps what another one could not get.
    for kind, by in _lasting(field, colours).items():
        if kind != "tree" and not gems:
            continue
        least = min(map(len, by.values()))
        for things in by.values():
            for _n, o in sorted(things, key=lambda n: n[0])[least:]:
                _become(o, rng.choice(chests))
                changed += 1
    # As many of them close to home, as far as they lie unguarded.
    for _ in range(40 if gems else 0):
        count = {c: close(c) for c in colours}
        rich, poor = max(count, key=count.get), min(count, key=count.get)
        if count[rich] - count[poor] <= 1:
            break
        for c, near, (low, high) in ((poor, False, (8, CLOSE)), (rich, True, (CLOSE + 1, OUT))):
            things = [o for k, by in _lasting(field, colours).items() if k != "tree"
                      for n, o in by[c] if (n <= CLOSE) == near and not _guarded(field, o, GUARDED)]
            spot = _place(field, things[0], c, low, high, rng) if things else None
            if spot is not None:
                _move(field, things[0], spot)
                changed += 1
                break
        else:
            break
    if changed:
        _write(path, field.m, [o["raw"] for o in field.objs])
    return changed


def uneven_gems(path: str, knowledge, colours=None) -> list[str]:
    """Kinds of gems, and trees, that one player has more of, for checks."""
    field = _Field(h4map.parse(path), knowledge)
    have = _lasting(field, [c for c in field.colours if colours is None or c in colours])
    return [f"{kind}: { {c: len(v) for c, v in by.items()} }" for kind, by in have.items()
            if len({len(v) for v in by.values()}) > 1]


# -- artifacts ----------------------------------------------------------------
ARTIFACTS = {"item": 0.5, "treasure": 1, "minor": 2, "major": 4, "relic": 6}
FOUND = {"random_artifact": None, "artifact": "major", "random_staff": "major",
         "random_tome": "relic", "shipwreck_survivor": "minor"}
AHEAD = 10, 3       # so many steps more, or this part of the way if that is longer,
                    # and a player is first there about a third as often
MARGIN = 3          # a difference up to this, about one minor artifact and a half, stays


def _artifacts(field: _Field, catalog, colours) -> list[tuple]:
    """``(level, {colour: chance to be the first there}, thing)`` of every artifact on the map."""
    levels = {t.major: (t.artifact_level or "").lower() for t in catalog.of_type("artifact")}
    homes = {c: [(o["level"], o["x"], o["y"]) for o in field.objs
                 if o["type"] in ("town", "random_town") and o["owner"] == c] for c in field.colours}
    out = []
    for o in field.objs:
        if o["type"] not in FOUND or b"H4Gen" in o["raw"]:
            continue
        level = levels.get(o["major"]) if o["type"] == "artifact" else o["major"]
        if level not in ARTIFACTS:
            level = FOUND[o["type"]] or "major"
        cells = [(o["level"], o["x"], o["y"]), *field.doors(o)]
        way = {}
        for c in field.colours:
            steps = min(field.dist[c].get(cell, LAND + 1) for cell in cells)
            if steps > LAND:        # by ship: as the crow flies
                steps = min((max(abs(o["x"] - x), abs(o["y"] - y)) + 30 * (lv != o["level"])
                             for lv, x, y in homes[c]), default=LAND)
            way[c] = steps
        share = _shares(way)
        out.append((level, {c: share[c] for c in colours}, o))
    return out


def _riches(things: list, colours) -> dict:
    return {c: round(sum(ARTIFACTS[level] * share[c] for level, share, _o in things), 1)
            for c in colours}


def _fair(sums: dict) -> bool:
    gap = max(sums.values()) - min(sums.values())
    return gap <= max(MARGIN, SPREAD * max(sums.values()))


def level_artifacts(path: str, catalog, knowledge, colours=None) -> int:
    """Even out the artifacts within the players' reach.

    What lies nearer to a rich player goes down a level (a treasure turns
    into a chest) and, as long as something was taken, a thing of a poor one
    goes up a level, once each.  Places and guards stay.  Certain artifacts
    may be what a hut asks for, so of these only relics change.  Tells how
    many steps were made.
    """
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if colours is None or c in colours]
    kinds = {t.major: t for t in catalog.of_type("random_artifact")}
    chest = next((t for t in catalog.of_type("treasure") if not is_water_model(t)), None)
    down = {"relic": kinds.get("major"), "major": kinds.get("minor"),
            "minor": kinds.get("treasure"), "treasure": chest}
    up = {"item": kinds.get("treasure"), "treasure": kinds.get("minor"), "minor": kinds.get("major")}
    things, touched = _artifacts(field, catalog, colours), set()
    taken = changed = 0

    def unevenness(sums: dict) -> float:
        mean = sum(sums.values()) / len(sums)
        return sum((v - mean) ** 2 for v in sums.values())

    def best(steps: dict, raising: bool):
        """The step after which everybody is the most even, if any helps."""
        now, out = unevenness(sums) - 0.01, None
        for i, (level, share, o) in enumerate(things):
            tmpl = steps.get(level)
            if tmpl is None or raising and (id(o) in touched or o["type"] != "random_artifact"):
                continue
            if o["type"] == "shipwreck_survivor" or o["type"] == "artifact" and level != "relic":
                continue
            more = ARTIFACTS.get(tmpl.major, 0) - ARTIFACTS[level]
            left = unevenness({c: sums[c] + more * share[c] for c in colours})
            if left < now:
                now, out = left, (i, tmpl, more)
        return out

    while len(colours) > 1:
        sums = {c: sum(ARTIFACTS[level] * share[c] for level, share, _o in things) for c in colours}
        if _fair(sums):
            break
        step = (best(up, True) if taken > 0 else None) or best(down, False)
        if step is None:
            break
        i, tmpl, more = step
        _level, share, o = things.pop(i)
        touched.add(id(o))
        _become(o, tmpl)
        if tmpl.type == "random_artifact":
            things.append((tmpl.major, share, o))
        taken -= more
        changed += 1
    if changed:
        _write(path, field.m, [o["raw"] for o in field.objs])
    return changed


def uneven_artifacts(path: str, catalog, knowledge, colours=None) -> dict | None:
    """What the artifacts within everybody's reach are worth if that is uneven, for checks."""
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if colours is None or c in colours]
    sums = _riches(_artifacts(field, catalog, colours), colours)
    return None if len(sums) < 2 or _fair(sums) else sums
