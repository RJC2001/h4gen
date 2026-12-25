"""Give every player the same chance at mines.

Wood, ore, gold and a rare material decide how fast a player grows, so either
everybody has such a mine near home or nobody does.  :func:`level_mines`
counts the steps on foot from every player's town to the mines of a finished
map.  Where one player has a mine near and another has none, the far mine
comes closer (or a new one is put up) together with its guard; a mine that
only few have beyond their first one goes further out instead.  Nothing is
put where it would close a way or open one through a wall.
"""

from __future__ import annotations

import statistics
from collections import defaultdict, deque

from . import h4map
from .biomes import suits
from .doors import SCENERY, _near, _write, door_sides, has_door
from .guards import _splits
from .objects import patch_position
from .passages import N8, PICKUPS, _is_army, _is_bridge, _Shapes, _distances, _terrain, is_field
from .reach import OPENED, TOWNS
from .startsafety import MONSTER_TYPES, SAFE_STEPS
from .world import RIM

NEAR = 30           # a mine this many steps from a town is near
GAP = 15            # how much further than the luckiest player's it may be
LEAST = 20          # up to here nobody minds the difference
AWAY = (35, 65)     # where a mine goes that others lack
SHARED = 5          # a mine about as near to two players may be either one's
TRIES = 40          # places tried for one mine
LONGER = 8          # no walk to a building may grow by more
KINDS = {"sawmill": "wood", "ore pit": "ore", "gold": "gold", "gem": "rare",
         "crystal": "rare", "sulfur": "rare", "alchemists lab": "rare"}
FAR = 10 ** 6


def mine_kind(o: dict) -> str | None:
    if o["type"] != "mine":
        return None
    name = (o.get("model") or "").lower().removeprefix("mine.").removesuffix(" r")
    return KINDS.get(name)


class _Field:
    """A finished map with the walk of every player from home."""

    def __init__(self, m: dict, knowledge):
        self.m, self.sh = m, _Shapes(knowledge)
        self.walk, self.kind = _terrain(m, self.sh)
        self.board = {(x, y) for lv, x, y in self.kind if lv == 0}
        self.objs = [dict(o) for o in m["objects"]]
        for o in self.objs:
            o["raw"] = bytes(m["data"][o["start"]:o["end"]])
        self.roads = [set() for _ in range(m["levels"])]
        for (lv, x, y), t in zip(self.kind, m["tiles"]):
            if t.get("road"):
                self.roads[lv].add((x, y))
        self.colours = [p["color"] for p in m["players"]]
        self.update()

    def monster(self, o: dict) -> bool:
        return (_is_army(o) or o["type"] in MONSTER_TYPES) and o.get("owner") in (None, 6)

    def doors(self, o: dict) -> list[tuple]:
        return [(o["level"], x, y) for x, y in self.sh.entrances(o, o["x"], o["y"])]

    def update(self) -> None:
        levels = range(self.m["levels"])
        self.solid = [defaultdict(set) for _ in levels]
        self.busy = [set() for _ in levels]
        self.front = [set() for _ in levels]
        self.origins = [{(o["x"], o["y"]) for o in self.objs if o["level"] == lv} for lv in levels]
        self.guards = {}
        towns, heroes, ways = defaultdict(list), defaultdict(list), []
        for o in self.objs:
            lv, x, y = o["level"], o["x"], o["y"]
            if _is_army(o) or o["type"] in MONSTER_TYPES:
                self.busy[lv].add((x, y))
                if b"H4Gen" in o["raw"]:
                    continue               # the prey of a mission stays where it is
                if self.monster(o):
                    self.guards[(lv, x, y)] = o
                else:
                    heroes[o["owner"]].append((lv, x, y))
                continue
            if o["type"] == "event_trigger" or o["type"] in PICKUPS or _is_bridge(o):
                self.busy[lv].update(self.sh.full(o, x, y))
                continue
            if o["type"] in ("system_object", "deletion_marker"):
                continue
            if has_door(o):
                for side in door_sides(o, self.sh):
                    self.front[lv].update(side)
                self.busy[lv].update(self.sh.full(o, x, y))
            if o["type"] in TOWNS:
                towns[o.get("owner")] += self.doors(o)
            if o["type"] in ("gateway", "teleporter_entrance", "teleporter_exit",
                             "subterranean_gate"):
                ways.append(o)
            for c in self.sh.blocked(o, x, y):
                self.solid[lv][c].add(id(o))
        opened = {id(o) for o in self.objs if o["type"] in OPENED}
        self.ground = [{c for c in self.walk[lv] if not self.solid[lv].get(c, set()) - opened}
                       for lv in levels]
        jumps = defaultdict(list)
        for a in ways:
            for b in ways:
                if a is not b and self._linked(a, b):
                    for c in self.doors(a):
                        jumps[c] += self.doors(b)
        self.dist = {c: self._steps(towns.get(c) or heroes.get(c, []), jumps)
                     for c in self.colours}
        # Too close to a start for a monster.
        self.safe = set()
        for c in self.colours:
            near = self._steps(towns.get(c, []) + heroes.get(c, []), {}, SAFE_STEPS)
            self.safe.update(near)

    @staticmethod
    def _linked(a: dict, b: dict) -> bool:
        if a["type"] == "subterranean_gate":
            return (b["type"] == a["type"] and b["level"] != a["level"]
                    and max(abs(a["x"] - b["x"]), abs(a["y"] - b["y"])) <= 2)
        return a.get("major") == b.get("major") and (a["type"], b["type"]) in (
            ("gateway", "gateway"), ("teleporter_entrance", "teleporter_exit"))

    def _steps(self, starts: list, jumps: dict, limit: int = FAR) -> dict:
        seen, q = dict.fromkeys(starts, 0), deque(starts)
        while q:
            c = q.popleft()
            lv, x, y = c
            if seen[c] >= limit:
                break
            ground = self.ground[lv]
            ahead = [(lv, x + dx, y + dy) for dx, dy in N8 if (x + dx, y + dy) in ground
                     and not (dx and dy and (x + dx, y) not in ground and (x, y + dy) not in ground)]
            for n in ahead + jumps.get(c, []):
                if n not in seen:
                    seen[n] = seen[c] + 1
                    q.append(n)
        return seen

    def mines(self) -> dict:
        """``{kind: {colour: [(steps, mine), ...]}}``, nearest first.  A mine
        belongs to whoever has the shortest way to it; of neighbours with much
        the same way, to the one with fewer such mines so far."""
        out = {k: {c: [] for c in self.colours} for k in ("wood", "ore", "gold", "rare")}
        found = []
        for i, o in enumerate(self.objs):
            kind = mine_kind(o)
            if kind is None:
                continue
            steps = {c: min((d[e] for e in self.doors(o) if e in d), default=FAR)
                     for c, d in self.dist.items()}
            if min(steps.values()) < FAR:
                found.append((min(steps.values()), i, kind, steps))
        for best, i, kind, steps in sorted(found, key=lambda f: f[:2]):
            c = min((c for c, d in steps.items() if d <= best + SHARED),
                    key=lambda c: (len(out[kind][c]), steps[c]))
            out[kind][c].append((steps[c], self.objs[i]))
        for of in out.values():
            for near in of.values():
                near.sort(key=lambda n: n[0])
        return out

    def walks(self) -> dict:
        """The steps of every player to every building."""
        return {(c, id(o)): min((d[e] for e in self.doors(o) if e in d), default=FAR)
                for o in self.objs if has_door(o) for c, d in self.dist.items()}

    def _by(self, o: dict, monster: dict, steps: int) -> bool:
        """Whether ``monster`` is that few steps from the way in to ``o``."""
        if o["level"] != monster["level"]:
            return False
        at = (monster["x"], monster["y"])
        spots = [(x, y) for _, x, y in self.doors(o)] if has_door(o) else [(o["x"], o["y"])]
        spots = [c for c in spots if max(abs(c[0] - at[0]), abs(c[1] - at[1])) <= steps]
        return bool(spots) and not set(spots).isdisjoint(
            _distances(self.ground[o["level"]] | set(spots), at, steps))

    def guard(self, mine: dict) -> dict | None:
        return next((g for g in self.guards.values() if self._by(mine, g, 2)), None)

    def kept(self, guard: dict, mine: dict) -> list[dict]:
        """What ``guard`` keeps besides ``mine``."""
        armies = {id(g) for g in self.guards.values()}
        return [o for o in self.objs if o is not mine and id(o) not in armies
                and (has_door(o) or o["type"] in PICKUPS) and self._by(o, guard, 3)]

    def aside(self, guard: dict, mine: dict) -> dict | None:
        """``guard`` moved a little, still by all else it keeps."""
        lv, at = guard["level"], (guard["x"], guard["y"])
        kept = self.kept(guard, mine)
        near = _distances(self.ground[lv], at, 6)
        for c in sorted(near, key=lambda c: (near[c], c)):
            if ((lv, *c) in self.safe or c in self.busy[lv] or c in self.front[lv]
                    or any((c[0] + i, c[1] + j) not in self.board
                           for i in (-RIM, 0, RIM) for j in (-RIM, 0, RIM))):
                continue
            there = dict(guard, x=c[0], y=c[1], raw=patch_position(guard["raw"], *c, lv))
            if not self._by(mine, there, 3) and all(self._by(o, there, 3) for o in kept):
                return there
        return None

    # -- a new place ------------------------------------------------------
    def spots(self, mine: dict, colour: int, low: int, high: int, wish: int, clear: bool):
        """``(x, y, level, door, scenery to take away)`` for ``mine``, best first."""
        shape = self.sh.get(mine)
        if shape is None:
            return
        mine_dist, others = self.dist[colour], [d for c, d in self.dist.items() if c != colour]
        cells = []
        for c, d in mine_dist.items():
            if low <= d <= high:
                lead = min((o.get(c, FAR) for o in others), default=FAR)
                if lead > min(d + SHARED, AWAY[0]):
                    cells.append((abs(d - wish), c))
                elif lead >= d and high < AWAY[1]:     # on the border of a neighbour
                    cells.append((abs(d - wish) + AWAY[0], c))
        scenery = {id(o): o for o in self.objs if o["type"] in SCENERY and not is_field(o)
                   and not (o.get("model") or "").lower().startswith(("walls.", "farms.", "internal."))}
        for _, (lv, cx, cy) in sorted(cells):
            for dx, dy in shape.entrance_cells():
                x, y = cx - dx, cy - dy
                found = self._fits(mine, x, y, lv, (cx, cy), scenery, clear)
                if found is not None:
                    yield x, y, lv, (cx, cy), found

    def _fits(self, mine, x, y, lv, door, scenery, clear):
        own = id(mine)
        if door in self.origins[lv]:
            return None
        full = set(self.sh.full(mine, x, y))
        there = dict(mine, x=x, y=y, level=lv)
        sides = {c for side in door_sides(there, self.sh) for c in side}
        need = full | sides
        if any((a + i, b + j) not in self.board for a, b in full
               for i in (-RIM, 0, RIM) for j in (-RIM, 0, RIM)):
            return None
        if not need <= self.walk[lv] or need & self.roads[lv] & full:
            return None
        if full & self.front[lv] or need & self.busy[lv]:
            return None
        if any(max(abs(a - door[0]), abs(b - door[1])) <= 3 for g, a, b in self.guards if g == lv):
            return None
        if not all(suits(mine.get("model") or "", self.kind[(lv, a, b)]) for a, b in full):
            return None
        stands = set().union(*(self.solid[lv].get(c, set()) for c in need)) - {own}
        if stands and (not clear or len(stands) > 6 or not stands <= set(scenery)):
            return None
        freed = set()
        for s in stands:
            o = scenery[s]
            freed.update(c for c in self.sh.blocked(o, o["x"], o["y"])
                         if self.solid[lv].get(c) and self.solid[lv][c] <= stands)
        before = self.ground[lv]
        after = (before | (freed & self.walk[lv])) - set(self.sh.blocked(mine, x, y))
        area = full | freed | sides
        ring = {(a + i, b + j) for a, b in area for i in (-1, 0, 1) for j in (-1, 0, 1)} - full
        ring &= before & after
        if door not in after or not ring:
            return None
        # The places around stay just as near or far from each other.
        if sorted(map(sorted, _near(ring, before))) != sorted(map(sorted, _near(ring, after))):
            return None
        # Flowers and the like under the mine go as well.
        under = {i for i, o in scenery.items() if o["level"] == lv and (o["x"], o["y"]) in full}
        if under and not clear:
            return None
        return [scenery[s] for s in stands | under]


def _uneven(field: _Field, skip: set):
    """The next thing to put right: ``(kind, rank, colour, bring)``."""
    mines = field.mines()
    for rank in (0, 1):
        for kind, of in mines.items():
            steps = {c: near[rank][0] if len(near) > rank else FAR for c, near in of.items()}
            best = min(steps.values())
            if best > NEAR:
                continue             # nobody has one near
            limit = max(LEAST, best + GAP)
            lacking = [c for c, d in steps.items() if d > limit]
            having = [c for c in steps if c not in lacking]
            if not lacking:
                continue
            # Nobody loses the first sawmill or ore pit.
            if len(having) < len(lacking) + rank and (rank or kind in ("gold", "rare")):
                c = min(having, key=steps.get)
                if (kind, rank, c, False) not in skip:
                    return mines, kind, rank, c, False, 0, 0
            wish = round(statistics.median(steps[c] for c in having))
            for c in sorted(lacking, key=steps.get, reverse=True):
                if (kind, rank, c, True) not in skip:
                    return mines, kind, rank, c, True, wish, limit
    return None


def level_mines(path: str, knowledge, clear: bool = True) -> list[str]:
    """Even out the mines of a finished map; tells what was done.

    With ``clear`` a few trees or rocks may give way to a mine.
    """
    field = _Field(h4map.parse(path), knowledge)
    skip, log = set(), []
    if len(field.colours) < 2:
        return log
    for _ in range(60):
        found = _uneven(field, skip)
        if found is None:
            break
        mines, kind, rank, colour, bring, wish, limit = found
        of = mines[kind]
        key = (kind, rank, colour, bring)
        skip.add(key)                       # tried once, whatever comes of it
        own = of[colour][rank][1] if len(of[colour]) > rank else None
        peers = [near[rank][1] for c, near in of.items()
                 if c != colour and len(near) > rank and near[rank][0] <= limit]
        if bring and own is None:
            # What another player has twice near home comes first.
            spare = [n for c, near in of.items() if c != colour for n in near[rank + 1:]
                     if n[0] <= NEAR]
            own = min(spare, key=lambda n: n[0])[1] if spare else None
        mine = own or min((near[rank] for near in of.values() if len(near) > rank),
                          key=lambda n: n[0])[1]
        guard = field.guard(mine)
        if bring:
            guarded = sum(field.guard(p) is not None for p in peers) * 2 >= len(peers)
            low = max(SAFE_STEPS + 1 if guarded else 5, wish - 6)
            high = max(limit, low + 4)
            model = guard or next((g for g in map(field.guard, peers) if g), None)
        else:
            guarded, model, (low, high) = guard is not None, guard, AWAY
            wish = low + 5
        gone = set()
        if own is not None:
            gone.add(id(own))
            if guard is not None and not field.kept(guard, own):
                gone.add(id(guard))
        was = next((d for c, near in of.items() for d, o in near if o is own), "-")
        objs, walks = field.objs, field.walks()
        tiers = [(False, high)] + [(True, high)] * clear
        if bring and rank == 0:
            tiers.append((clear, max(high, NEAR + GAP // 2)))   # better far than none
        # Another model may suit the ground better; the first one comes first.
        looks = {o.get("model"): o for near in of.values() for _, o in near}
        looks = [mine] + [o for k, o in looks.items() if k != mine.get("model")] * bring
        for free, high, mine in [(*t, o) for t in tiers for o in looks]:
            tried: list = []
            for x, y, lv, door, stands in field.spots(mine, colour, low, high, wish, free):
                if any(max(abs(x - a), abs(y - b)) <= 1 for a, b in tried):
                    continue
                if len(tried) == TRIES:
                    break
                tried.append((x, y))
                if guarded and (lv, *door) in field.safe:
                    continue
                new = dict(mine, x=x, y=y, level=lv, raw=patch_position(mine["raw"], x, y, lv))
                added = [new]
                if guarded and model is not None:
                    added.append(dict(model, x=door[0], y=door[1], level=lv,
                                      raw=patch_position(model["raw"], *door, lv)))
                taken = gone | {id(o) for o in stands}
                field.objs = [o for o in objs if id(o) not in taken] + added
                field.update()
                after = field.walks()
                now = after[colour, id(new)]
                if (min(low, 4) if bring else low) <= now <= high and all(after.get(k, 0) <= d + LONGER
                                              for k, d in walks.items() if d < FAR):
                    break
                field.objs = objs
                field.update()
            if field.objs is not objs:
                break
        else:
            log.append(f"no room: {kind} {rank + 1} of player {colour}")
            continue
        log.append(f"{kind} {rank + 1} of player {colour}: {was} -> {now} steps"
                   + ("" if own is not None else ", new")
                   + (f", scenery taken: {len(stands)}" if stands else ""))
    log += _even_guards(field)
    if any(not line.startswith("no room") for line in log):
        _write(path, field.m, [o["raw"] for o in field.objs])
    return log


def _even_guards(field: _Field) -> list[str]:
    """The first mine near home is guarded for everybody or for nobody.

    A monster may not stand close to a start, so where a mine is that close
    the others lose their guards; otherwise the free ones get one.
    """
    log = []
    for kind, of in field.mines().items():
        first = {c: near[0] for c, near in of.items() if near and near[0][0] <= max(NEAR, LEAST)}
        guards = {c: field.guard(o) for c, (_, o) in first.items()}
        free = [c for c, g in guards.items() if g is None]
        if len(first) < 2 or not free or len(free) == len(first):
            continue
        model = next(g for g in guards.values() if g)
        doors = {c: min((e for e in field.doors(first[c][1]) if e in field.dist[c]),
                        key=lambda e: (e[1:] in field.origins[e[0]], field.dist[c][e]))
                 for c in free}
        if field.safe.isdisjoint(doors.values()):
            for c in free:
                lv, x, y = doors[c]
                field.objs.append(dict(model, x=x, y=y, level=lv,
                                       raw=patch_position(model["raw"], x, y, lv)))
            log.append(f"{kind}: guards added for {free}")
        else:
            for c, g in guards.items():
                if g is None:
                    continue
                at = (g["x"], g["y"])
                there = None
                if field.kept(g, first[c][1]):
                    there = field.aside(g, first[c][1])
                    if there is None:
                        log.append(f"no room: {kind} guard of player {c} keeps more")
                        continue
                elif not _splits(field.ground[g["level"]], at, at):
                    log.append(f"no room: {kind} guard of player {c} holds a way")
                    continue
                field.objs = [o for o in field.objs if o is not g] + ([there] if there else [])
                log.append(f"{kind}: guard {'moved' if there else 'taken'} from player {c}")
                field.update()
        field.update()
    return log


def uneven_mines(path: str, knowledge) -> list[str]:
    """What is still uneven, for checks."""
    field, skip, out = _Field(h4map.parse(path), knowledge), set(), []
    while (found := _uneven(field, skip)) is not None:
        skip.add((found[1], found[2], found[3], found[4]))
        out.append(f"{found[1]} {found[2] + 1} of player {found[3]}")
    return out
