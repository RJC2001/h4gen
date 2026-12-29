"""Give every player the same chance at mines.

Wood, ore, gold and a rare material decide how fast a player grows, so either
everybody has such a mine near home or nobody does.  :func:`level_mines`
counts the steps on foot from every player's town to the mines of a finished
map.  Where one player has a mine near and another has none, the far mine
comes closer (or a new one is put up) together with its guard, if need be in
the place of something less important; a mine that only few have beyond their
first one goes further out instead.  What cannot be given to somebody is taken
from everybody.  Nothing is put where it would close a way or open one through
a wall.
"""

from __future__ import annotations

import statistics
from collections import defaultdict, deque
from heapq import heappop, heappush

from . import h4map
from .biomes import suits
from .doors import BUILT, LEAK, SCENERY, _near, _write, door_sides, has_door
from .guards import _splits
from .objects import patch_position
from .passages import N8, PICKUPS, _is_army, _is_bridge, _Shapes, _distances, _terrain, is_field, roams
from .reach import LOCKS, OPENED, TOWNS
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
# A woodcutter or a guild of miners pays by the week, about as much.
WEEKLY = {"woodcutters_cottage": "wood", "miners_guild": "ore"}
# So do these for the rare materials, which nobody has to have by a town.
WEEKLY_RARE = {"imp_pit", "apprentices_lab", "leprechaun", "crystal_garden"}
FAR = 10 ** 6
# How much longer a step takes by the ground (from the manual of the game);
# an army is not slowed on the ground its faction calls home.
SLOW = {2: 1.25, 3: 2, 4: 1.25, 5: 1.75, 6: 1.5}
NATIVE = {"life": 1, "nature": 1, "might": 2, "chaos": 3, "death": 4, "order": 5}
# What gives way to a mine when a home is too crowded.
MINOR = PICKUPS - {"pandoras_box"} | {
    "sign", "shrine", "random_shrine", "school", "teacher", "random_teacher", "fountain",
    "mana_recharger", "movement_booster", "idol_of_fortune", "windmill", "faerie_ring",
    "weekly_material_generator", "random_weekly_material_generator", "clover_field",
    "sacred_grove", "medicine_wagon", "rainbow", "vein", "temple", "random_temple",
    "blattner_stone", "trading_post", "creature_bank", "arena", "coliseum", "sanctuary",
    "pathfinder", "training_grounds", "tree_of_knowledge", "tower",
}


def mine_kind(o: dict) -> str | None:
    if o["type"] == "weekly_material_generator":
        major = o.get("major")
        return "rare" if major in WEEKLY_RARE else WEEKLY.get(major)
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

    def firm(self, lv: int, x: int, y: int) -> bool:
        """See :meth:`World.is_firm`."""
        dry = {(i, j): self.kind.get((lv, x + i, y + j)) != 0 for i in (-1, 0, 1) for j in (-1, 0, 1)}
        return any(dry[0, 0] and dry[i, 0] and dry[0, j] and dry[i, j] for i in (-1, 1) for j in (-1, 1))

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
        # Built scenery stays: nothing new stands on a crop or a wall.
        self.built = [{(o["x"], o["y"]) for o in self.objs if o["level"] == lv
                       and (o.get("model") or "").lower().startswith(BUILT)} for lv in levels]
        self.guards = {}
        towns, heroes, ways = defaultdict(list), defaultdict(list), []
        for o in self.objs:
            lv, x, y = o["level"], o["x"], o["y"]
            if _is_army(o) or o["type"] in MONSTER_TYPES:
                self.busy[lv].add((x, y))
                if b"H4Gen" in o["raw"]:
                    continue               # the prey of a mission stays where it is
                if roams(o):
                    continue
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
            if o["type"] in LOCKS or o["type"] == "garrison":
                # Whoever opens a gate walks on through it.
                self.front[lv].update((a + i, b + j) for a, b in self.sh.full(o, x, y)
                                      for i in range(-2, 3) for j in range(-2, 3))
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
        self.links = jumps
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

    def march(self) -> dict:
        """Like :attr:`dist`, but in steps on easy ground: snow or a swamp
        takes longer to cross, unless it is native to the player's faction.
        A road is easy ground.  Nobody knows the faction of a random town."""
        out = {}
        for c, steps in self.dist.items():
            home = next((NATIVE.get(o.get("major")) for o in self.objs
                         if o["type"] == "town" and o.get("owner") == c), None)
            cost = {k: 1 if k[1:] in self.roads[k[0]] or g == home else SLOW.get(g, 1)
                    for k, g in self.kind.items()}
            seen: dict = {}
            queue = [(0, cell) for cell, n in steps.items() if n == 0]
            while queue:
                n, cell = heappop(queue)
                if cell in seen:
                    continue
                seen[cell] = n
                lv, x, y = cell
                ground = self.ground[lv]
                for dx, dy in N8:
                    to = (lv, x + dx, y + dy)
                    if (to not in seen and to[1:] in ground and not (
                            dx and dy and (x + dx, y) not in ground and (x, y + dy) not in ground)):
                        heappush(queue, (n + cost[to], to))
                for to in self.links.get(cell, []):
                    if to not in seen:
                        heappush(queue, (n + 1, to))
            out[c] = {cell: round(n) for cell, n in seen.items()}
        return out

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
            if ((lv, *c) in self.safe or c in self.busy[lv] | self.front[lv] | self.origins[lv]
                    or any((c[0] + i, c[1] + j) not in self.board
                           for i in (-RIM, 0, RIM) for j in (-RIM, 0, RIM))):
                continue
            there = dict(guard, x=c[0], y=c[1], raw=patch_position(guard["raw"], *c, lv))
            if not self._by(mine, there, 3) and all(self._by(o, there, 3) for o in kept):
                return there
        return None

    def lone_guard(self, o: dict, but: set = frozenset()) -> dict | None:
        """The guard of ``o`` if it keeps nothing else, apart from ``but``."""
        guard = self.guard(o)
        return guard if guard is not None and all(
            id(k) in but for k in self.kept(guard, o)) else None

    def minor(self, colour: int, reach: int, mines: dict) -> list[dict]:
        """What may give way to a mine near the home of ``colour``."""
        spare = {id(o) for of in mines.values() for near in of.values() for _, o in near[2:]}
        near = {c for c, d in self.dist[colour].items() if d <= reach + 4}
        return [o for o in self.objs
                if (o["type"] in MINOR and mine_kind(o) is None or id(o) in spare) and b"H4Gen" not in o["raw"]
                and any((o["level"], *c) in near
                        for c in [e[1:] for e in self.doors(o)] + [(o["x"], o["y"])])]

    def overlap(self, o: dict, mine: dict, door: tuple) -> bool:
        """Whether ``o`` cannot stay where ``mine`` is to stand."""
        if o["level"] != mine["level"]:
            return False
        full = set(self.sh.full(mine, mine["x"], mine["y"]))
        sides = {c for side in door_sides(mine, self.sh) for c in side}
        body = set(self.sh.full(o, o["x"], o["y"])) | {(o["x"], o["y"])}
        fronts = {c for side in door_sides(o, self.sh) for c in side} if has_door(o) else set()
        return bool(body & (full | sides | {door}) or fronts & full)

    def removable(self, mine: dict) -> bool:
        """Whether the ways around stay as they are without ``mine``."""
        lv, x, y = mine["level"], mine["x"], mine["y"]
        freed = {c for c in self.sh.blocked(mine, x, y) if self.solid[lv].get(c) == {id(mine)}}
        before, after = self.ground[lv], self.ground[lv] | (freed & self.walk[lv])
        ring = {(a + i, b + j) for a, b in freed for i in (-1, 0, 1) for j in (-1, 0, 1)} & before
        if sorted(map(sorted, _near(ring, before))) == sorted(map(sorted, _near(ring, after))):
            return True
        # A shorter way round the corner does no harm, a hole in a wall does.
        return ring <= set(_distances(before, min(ring), LEAK))

    def plugs(self, mine: dict) -> list[dict] | None:
        """Trees or rocks to put where ``mine`` was, so that no wall gets a
        hole; None when the map has none that suit the ground."""
        if self.removable(mine):
            return []
        lv, out = mine["level"], []
        small = {}
        for o in self.objs:
            if o["type"] in SCENERY and not is_field(o) and o["level"] == lv:
                at = (o["x"], o["y"])
                model = o.get("model") or ""
                if (not model.lower().startswith(BUILT)
                        and "column" not in model.lower()
                        and list(self.sh.blocked(o, *at)) == [at] == list(self.sh.full(o, *at))):
                    small.setdefault(model, o)
        for x, y in sorted(self.sh.blocked(mine, mine["x"], mine["y"])):
            if self.solid[lv].get((x, y)) != {id(mine)} or (x, y) not in self.walk[lv]:
                continue
            fit = [o for k, o in sorted(small.items()) if suits(k, self.kind[(lv, x, y)])]
            if not fit:
                return None
            o = fit[(x * 7 + y * 3) % len(fit)]
            out.append(dict(o, x=x, y=y, raw=patch_position(o["raw"], x, y, lv)))
        return out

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
                   and not (o.get("model") or "").lower().startswith(BUILT)}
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
        if (x, y) in self.origins[lv] and (x, y) not in full:
            return None
        there = dict(mine, x=x, y=y, level=lv)
        sides = {c for side in door_sides(there, self.sh) for c in side}
        need = full | sides
        if any((a + i, b + j) not in self.board for a, b in full
               for i in (-RIM, 0, RIM) for j in (-RIM, 0, RIM)):
            return None
        if not all(self.firm(lv, *c) for c in full) or not need <= self.walk[lv] or need & self.roads[lv] & full:
            return None
        if full & self.built[lv] or full & self.front[lv] or need & self.busy[lv]:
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


def _lacks(mines: dict):
    """``(kind, rank, steps, limit, lacking)`` of everything uneven."""
    for rank in (0, 1):
        for kind, of in mines.items():
            steps = {c: near[rank][0] if len(near) > rank else FAR for c, near in of.items()}
            best = min(steps.values())
            limit = max(LEAST, best + GAP)
            lacking = [c for c, d in steps.items() if d > limit]
            if best <= NEAR and lacking:         # else nobody has one near
                yield kind, rank, steps, limit, lacking


def _uneven(field: _Field, skip: set, spare_first: bool):
    """The next thing to put right: ``(mines, kind, rank, colour, what, wish,
    limit)``, where ``what`` is "bring", "away" or "drop"."""
    mines = field.mines()
    for kind, rank, steps, limit, lacking in _lacks(mines):
        having = [c for c in steps if c not in lacking]
        first = rank == 0 and kind in ("wood", "ore")
        nearest = min(having, key=steps.get)
        # Nobody loses the first sawmill or ore pit for being in the minority.
        if (len(having) < len(lacking) + rank and not first
                and (kind, rank, nearest, "away") not in skip):
            return mines, kind, rank, nearest, "away", 0, 0
        wish = round(statistics.median(steps[c] for c in having))
        for c in sorted(lacking, key=steps.get, reverse=True):
            if (kind, rank, c, "bring") not in skip and (kind, rank) not in skip:
                return mines, kind, rank, c, "bring", wish, limit
        if first and spare_first:
            continue
        # There is no room for somebody, so the others do without as well,
        # unless one of them has to keep it anyway.
        if (kind, rank) not in skip and not all(
                field.plugs(o) is not None for of in mines[kind].values() for d, o in of[rank:rank + 1]
                if d <= limit):
            continue
        for c in sorted(having, key=steps.get):
            for what in ("away", "drop"):
                if (kind, rank, c, what) not in skip:
                    return mines, kind, rank, c, what, 0, 0
    return None


def level_mines(path: str, knowledge, clear: bool = True, spare_first: bool = True,
                catalog=None) -> list[str]:
    """Even out the mines of a finished map; tells what was done.

    With ``clear`` a few trees or rocks, or else a lesser building, may give
    way to a mine.  With ``spare_first`` nobody loses the first sawmill or ore
    pit because somebody else has no room for one.  With a ``catalog`` a
    woodcutter or a guild of miners comes where nothing bigger fits.
    """
    field = _Field(h4map.parse(path), knowledge)
    skip, log = set(), []
    if len(field.colours) < 2:
        return log
    for _ in range(120):
        found = _uneven(field, skip, spare_first)
        if found is None:
            break
        mines, kind, rank, colour, what, wish, limit = found
        bring = what == "bring"
        of = mines[kind]
        key = (kind, rank, colour, what)
        skip.add(key)                       # tried once, whatever comes of it
        own = of[colour][rank][1] if len(of[colour]) > rank else None
        if what == "drop":
            plugs = field.plugs(own)
            if plugs is None:
                log.append(f"must stay: {kind} {rank + 1} of player {colour}")
                continue
            guard = field.lone_guard(own)
            field.objs = [o for o in field.objs if o is not own and o is not guard] + plugs
            field.update()
            skip -= {(kind, rank, colour, "away"), key}       # the next one moves up
            skip.add((kind, rank))         # given up, so nobody gets a new one
            log.append(f"{kind} {rank + 1} of player {colour}: taken away")
            continue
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
        objs, walks, done = field.objs, field.walks(), False
        minor = field.minor(colour, high, mines) if bring and clear else []
        minor = [o for o in minor if id(o) not in gone and o is not own]
        lesser = {id(o) for o in minor}
        lesser |= {id(g) for o in minor if (g := field.lone_guard(o, lesser)) is not None}
        tiers = [(False, high, False)] + [(True, high, False)] * clear
        tiers += [(True, high, True)] * bool(lesser)
        if bring and rank == 0 and kind not in ("wood", "ore"):
            tiers.append((clear, max(high, NEAR + GAP // 2), False))   # better far than none
        # Another model may suit the ground better; the first one comes first.
        looks = {o.get("model"): o for near in of.values() for _, o in near}
        looks = [mine] + [o for k, o in looks.items() if k != mine.get("model")] * bring
        if bring and rank == 0 and catalog is not None and kind in WEEKLY.values():
            looks += [dict(type=t.type, model=t.model, major=t.major, minor=t.minor, owner=None,
                           x=0, y=0, level=0, raw=t.raw)
                      for t in catalog.of_type("weekly_material_generator")
                      if WEEKLY.get(t.major) == kind and all(o.get("model") != t.model for o in looks)]
        for free, high, crowded, mine in [(*t, o) for t in tiers for o in looks]:
            tried: list = []
            base = [o for o in objs if not (crowded and id(o) in lesser)]
            if crowded or field.objs is not objs:
                field.objs = base
                field.update()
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
                if crowded:
                    out = {id(o) for o in objs if id(o) in lesser and field.overlap(o, new, door)}
                    out |= {id(g) for o in objs if id(o) in out
                            if (g := field.guard(o)) is not None and id(g) in lesser}
                    taken |= out
                field.objs = [o for o in objs if id(o) not in taken] + added
                field.update()
                after = field.walks()
                now = after[colour, id(new)]
                if (min(low, 4) if bring else low) <= now <= high and all(after.get(k, 0) <= d + LONGER
                                              for k, d in walks.items() if d < FAR):
                    done = True
                    break
                field.objs = base
                field.update()
            if done:
                break
        else:
            field.objs = objs
            field.update()
            log.append(f"no room: {kind} {rank + 1} of player {colour}")
            continue
        log.append(f"{kind} {rank + 1} of player {colour}: {was} -> {now} steps"
                   + ("" if own is not None else ", new")
                   + (f", scenery taken: {len(stands)}" if stands else ""))
    log += _same_firsts(field)
    log += _even_guards(field)
    if any(not line.startswith("no room") for line in log):
        _write(path, field.m, [o["raw"] for o in field.objs])
    return log


def _same_firsts(field: _Field) -> list[str]:
    """Where somebody starts by a woodcutter or a guild of miners, so does
    everybody: they are smaller, so they fit where a sawmill stood."""
    log = []
    for kind in WEEKLY.values():
        first = {c: near[0] for c, near in field.mines()[kind].items()
                 if near and near[0][0] <= NEAR}
        weekly = next((o for _, o in first.values() if o["type"] != "mine"), None)
        if weekly is None:
            continue
        for c, (steps, mine) in first.items():
            if mine["type"] != "mine":
                continue
            new = _instead(field, mine, weekly, c, steps)
            log.append(f"{kind} of player {c}: {'by the week' if new else 'no room: stays a mine'}")
    return log


def _instead(field: _Field, mine: dict, model: dict, colour: int, steps: int) -> bool:
    """Put one like ``model`` on the ground of ``mine``; ``False`` if it would
    open a way or stand further from the player or the guard."""
    if field.plugs(mine) != []:
        return False
    objs, lv, guarded = field.objs, mine["level"], field.guard(mine) is not None
    ground, walks = set(field.sh.full(mine, mine["x"], mine["y"])), field.walks()
    for x, y in sorted(ground):
        new = dict(model, x=x, y=y, level=lv, raw=patch_position(model["raw"], x, y, lv))
        full = set(field.sh.full(new, x, y))
        if not full <= ground or not all(suits(new["model"], field.kind[lv, *c]) for c in full):
            continue
        field.objs = [new if o is mine else o for o in objs]
        field.update()
        after = field.walks()
        if (after[colour, id(new)] <= steps + 3 and (field.guard(new) is not None) == guarded
                and all(after.get(k, 0) <= d for k, d in walks.items() if d < FAR and k[1] != id(mine))):
            return True
    field.objs = objs
    field.update()
    return False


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
                # Not on top of a bush.
                field.objs = [o for o in field.objs if o["type"] not in SCENERY
                              or (o["level"], o["x"], o["y"]) != (lv, x, y)]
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


def scarce(path: str, knowledge) -> str | None:
    """Wood or ore, if somebody has none within reach of home."""
    mines = _Field(h4map.parse(path), knowledge).mines()
    return next((kind for kind in WEEKLY.values() for near in mines[kind].values()
                 if not near or near[0][0] > NEAR + GAP), None)


def uneven_mines(path: str, knowledge) -> list[str]:
    """What is uneven, for checks."""
    field = _Field(h4map.parse(path), knowledge)
    return [f"{kind} {rank + 1} of player {c}"
            for kind, rank, _, _, lacking in _lacks(field.mines()) for c in lacking]
