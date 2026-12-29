"""Fountains, stables, totems and the like for everybody, and no bare stretches.

Such places make luck, morale, speed or strength better for a while.
:func:`level_boosts` counts them around the homes of a finished map and gives
more to those who have clearly fewer; nobody loses any.  :func:`fill_bare`
puts a pile, a chest or a campfire where a hero could walk a long way past
nothing at all.
"""

from __future__ import annotations

import random
from collections import Counter, deque

from . import h4map
from .altars import _nearest, _stand, put
from .biomes import suits
from .doors import _write
from .mines import FAR, LONGER, NEAR, WEEKLY, _even_guards, _Field, _same_firsts
from .passages import N8, RIVERS, _is_army
from .startsafety import MONSTER_TYPES
from .starts import AIM, LAND, LOOT, _even, _guarded, _loot, _on_top, _sums

# Places counted by PERKS (temples, magic wells) are shared out in altars.
BOOSTS = ("fountain", "movement_booster", "idol_of_fortune", "blattner_stone", "faerie_ring",
          "clover_field", "rainbow", "sanctuary")
GIVEN = BOOSTS[:-2]                 # a rainbow or a sanctuary is no small addition
REACH = 45          # steps from a town within which they count
SPREAD, SMALL = 0.35, 3
MOST = 6            # places one player may get
BARE = 8            # a hero who walks further than this past nothing is bored
TRIES = 25          # places tried for one woodcutter
LEAST = 4           # so few bare tiles are not worth a pile
FILLS = ("random_material_pile", "campfire", "treasure")
NOTHING = {"decorative", "nothing", "system_object", "event_trigger", "deletion_marker", "bridge"}
BEFORE = ((1, 0), (0, 1), (1, 1), (1, 2), (2, 1), (2, 2))   # a tree or a rock here hides a pile,
WALLED = ((2, 3), (3, 2), (3, 3))                           # as does the wall of a cave here


def _boosts(field: _Field, colours) -> dict[int, list]:
    out = {c: [] for c in colours}
    for o in field.objs:
        if o["type"] in BOOSTS:
            steps, c = _nearest(field, o)
            if steps <= REACH and c in out:
                out[c].append(o)
    return out


def _alike(near: dict) -> bool:
    many = [len(v) for v in near.values()]
    return max(many) - min(many) <= max(SMALL, SPREAD * max(many))


def uneven_boosts(path: str, knowledge, colours=None) -> dict | None:
    """How many such places everybody has near home if that is uneven."""
    field = _Field(h4map.parse(path), knowledge)
    near = _boosts(field, [c for c in field.colours if colours is None or c in colours])
    return None if len(near) < 2 or _alike(near) else {c: len(v) for c, v in near.items()}


def level_boosts(path: str, catalog, knowledge, colours=None) -> int:
    """Give such places to those who have clearly fewer; tells how many."""
    field = _Field(h4map.parse(path), knowledge)
    colours = [c for c in field.colours if field.dist[c] and (colours is None or c in colours)]
    if len(colours) < 2:
        return 0
    rng, pool = random.Random(field.m["seed"]), catalog.of_type(*GIVEN)
    got, full, near = Counter(), set(), _boosts(field, colours)
    while pool and not _alike(near):
        poor = [c for c in colours if c not in full and got[c] < MOST]
        c = min(poor, key=lambda c: len(near[c]), default=None)
        if c is None or _alike({0: max(near.values(), key=len), 1: near[c]}):
            break
        # First what this player has least of.
        have = Counter((o["type"], o.get("major")) for o in near[c])
        kinds = sorted(pool, key=lambda t: (have[t.type, t.major], rng.random()))
        for t in kinds[:3]:
            new = _stand(t, 0, 0, 0)
            if put(field, new, c, rng.randint(12, 32), REACH - 5,
                   lambda x, y, lv, new=new: _seen(field, field.sh.full(new, x, y), lv)):
                got[c] += 1
                near = _boosts(field, colours)
                break
        else:
            full.add(c)
    if got:
        _write(path, field.m, [o["raw"] for o in field.objs])
    return sum(got.values())


def _rock(field: _Field, cell: tuple) -> bool:
    return cell[1:] not in field.walk[cell[0]] and field.kind.get(cell, 0) not in (0, *RIVERS)


def _seen(field: _Field, cells, lv: int) -> bool:
    """Whether nothing on the screen hides what stands on ``cells``."""
    own, solid = set(cells), field.solid[lv]

    def before(offsets):
        return {(x + i, y + j) for x, y in own for i, j in offsets} - own

    return (not any(solid.get(c) for c in before(BEFORE))
            and not any(_rock(field, (lv, *c)) for c in before(BEFORE + WALLED)))


def give_basics(path: str, catalog, knowledge) -> int:
    """On islands with no room for a sawmill or an ore pit and its guard, put
    a woodcutter or a guild of miners closer to the towns that have none.
    Trees and small finds give way.  Everybody gets one or nobody does."""
    field, made = _Field(h4map.parse(path), knowledge), 0
    small = {WEEKLY[t.major]: [t] for t in catalog.of_type("weekly_material_generator")
             if t.major in WEEKLY}
    # A cottage does not suit snow or sand; there a sawmill has to fit.
    for kind, major in (("wood", "sawmill"), ("ore", "ore_pit")):
        small[kind] = small.get(kind, []) + [t for t in catalog.of_type("mine") if t.major == major]
    for kind, pool in small.items():
        for c, near in field.mines()[kind].items():
            if near and near[0][0] <= NEAR:
                continue
            if not _squeeze(field, pool, c):
                return 0
            made += 1
    if made:
        _same_firsts(field)
        _even_guards(field)
        _write(path, field.m, [o["raw"] for o in field.objs])
    return made


def _squeeze(field: _Field, pool: list, colour: int) -> bool:
    """Stand one of ``pool`` near the home of ``colour``, if need be in the
    place of trees, or of piles and lesser places."""
    objs, walks = field.objs, field.walks()
    minor = {id(o) for o in field.minor(colour, NEAR, field.mines())}
    minor |= {id(g) for o in objs if id(o) in minor
              and (g := field.lone_guard(o, minor)) is not None}
    for clear, crowded in ((False, False), (True, False), (True, True)):
        field.objs = [o for o in objs if not (crowded and id(o) in minor)]
        field.update()
        base = field.objs
        for t in pool:
            new = _stand(t, 0, 0, 0)
            for n, (x, y, lv, door, stands) in enumerate(field.spots(new, colour, 4, NEAR, 9, clear)):
                if n >= TRIES:
                    break
                there = _stand(t, x, y, lv)
                gone = set(map(id, stands))
                if crowded:
                    out = {id(o) for o in objs if id(o) in minor and field.overlap(o, there, door)}
                    gone |= out | {id(g) for o in objs if id(o) in out
                                   and (g := field.guard(o)) is not None and id(g) in minor}
                field.objs = [o for o in objs if id(o) not in gone] + [there]
                field.update()
                after = field.walks()
                if after[colour, id(there)] <= NEAR and all(
                        after.get(k, 0) <= d + LONGER for k, d in walks.items() if d < FAR):
                    return True
                field.objs = base
                field.update()
    field.objs = objs
    field.update()
    return False


def _walked(field: _Field, start, most: int) -> dict:
    """Steps from the cells of ``start``, no further than ``most``."""
    seen = dict.fromkeys(start, 0)
    queue = deque(seen)
    while queue:
        cell = queue.popleft()
        if seen[cell] >= most:
            continue
        lv, x, y = cell
        for i, j in N8:
            to = (lv, x + i, y + j)
            if to not in seen and to[1:] in field.ground[lv]:
                seen[to] = seen[cell] + 1
                queue.append(to)
    return seen


def _bare(field: _Field) -> set:
    """Land a player can reach with nothing to take or visit nearby."""
    things = set()
    for o in field.objs:
        if o["type"] in NOTHING or o["type"] in MONSTER_TYPES or _is_army(o):
            continue
        things.add((o["level"], o["x"], o["y"]))
        things.update((o["level"], *c) for c in field.sh.full(o, o["x"], o["y"]))
        things.update(field.doors(o))
    seen = _walked(field, things, BARE)
    return {c for way in field.dist.values() for c, n in way.items()
            if n < LAND and c not in seen and field.kind.get(c) not in (0, None)}


def bare(m: dict, knowledge) -> int:
    """How many tiles lie bare, for checks."""
    return len(_bare(_Field(m, knowledge)))


def fill_bare(path: str, catalog, knowledge, fair: bool = False) -> int:
    """Put something where a hero would walk past nothing for long; with
    ``fair`` only where the loot around the homes stays shared out evenly."""
    field = _Field(h4map.parse(path), knowledge)
    empty = _bare(field)
    if len(empty) < LEAST:
        return 0
    rng = random.Random(field.m["seed"])
    pool = [t for t in catalog.of_type(*FILLS) if not t.model.lower().startswith("water")]
    if fair:
        field.dist = field.march()
        colours = [c for c in field.colours if field.dist[c]]
        have = _sums(field, _loot(field, colours), colours)

    def free(cell: tuple) -> bool:
        lv, x, y = cell
        ground = field.ground[lv]
        return ((x, y) in ground and field.kind.get(cell) not in (0, None)
                and (x, y) not in field.busy[lv] | field.front[lv] | field.roads[lv]
                and (x, y) not in field.origins[lv] and not _on_top(field, x, y)
                and _seen(field, [(x, y)], lv)
                and sum((x + i, y + j) in ground for i, j in N8) >= 6
                and not _guarded(field, dict(level=lv, x=x, y=y), 3))

    def even(cell: tuple, worth: int) -> bool:
        steps, c = min((field.dist[c].get(cell, 999), c) for c in colours)
        ring = 0 if steps <= 15 else 1
        if steps > 60:
            return True
        return _even({**have[1], c: have[1][c] + worth}, AIM) and (
            ring or _even({**have[0], c: have[0][c] + worth}, AIM))

    made, last, tried = 0, None, set()
    while len(empty - tried) >= LEAST:
        middle = rng.choice(sorted(empty - tried))
        around = _walked(field, [middle], BARE)
        tmpl = rng.choice([t for t in pool if t.type != last])
        # Out of a few spots the one that fills most.
        spots = [c for c, n in around.items() if n <= BARE - 2 and free(c)
                 and suits(tmpl.model, field.kind[c]) and (not fair or even(c, LOOT[tmpl.type]))]
        spots = rng.sample(sorted(spots), min(8, len(spots)))
        filled = {c: empty & _walked(field, [c], BARE).keys() for c in spots}
        best = max(spots, key=lambda c: len(filled[c]), default=None)
        if best is None or len(filled[best]) < LEAST:
            tried |= empty & around.keys()
            continue
        lv, x, y = best
        field.objs.append(_stand(tmpl, x, y, lv))
        field.busy[lv].add((x, y))
        field.origins[lv].add((x, y))
        if fair:
            steps, c = min((field.dist[c].get(best, 999), c) for c in colours)
            for ring in (0, 1):
                if steps <= (15, 60)[ring]:
                    have[ring][c] += LOOT[tmpl.type]
        empty -= filled[best]
        made, last = made + 1, tmpl.type
    if made:
        _write(path, field.m, [o["raw"] for o in field.objs])
    return made
