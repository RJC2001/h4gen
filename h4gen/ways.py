"""The same way to the middle for every player.

The middle of a map is guarded against everybody or against nobody.
:func:`level_ways` follows every player's walk from home to the place all of
them reach soonest, or to a neutral town close to it, and counts the monsters
whose reach the walk has to cross.  Where one player walks in freely and
another has to fight, a guard like the other's is put in the narrowest place
of the free way; if there is no such place, guards of the others step aside.
"""

from __future__ import annotations

import heapq
from collections import defaultdict

from . import h4map
from .doors import _write
from .mines import FAR, _Field
from .objects import patch_position
from .passages import N8
from .reach import TOWNS
from .world import RIM

ROUND = 20          # a guard is no obstacle if so many more steps lead round it
MIDDLE = 4          # who stands so close to the middle guards it against all alike
UNLIKE = 1.8        # starts so much further than others have no common middle
APART = 2           # no guard this close to another
MOST = 2            # guards put up for one player at the most


class _Ways(_Field):
    def update(self) -> None:
        super().update()
        self.jumps = defaultdict(list)
        ways = [o for o in self.objs if o["type"] in ("gateway", "teleporter_entrance",
                                                      "teleporter_exit", "subterranean_gate")]
        for a in ways:
            for b in ways:
                if a is not b and self._linked(a, b):
                    for c in self.doors(a):
                        self.jumps[c] += self.doors(b)
        self.reach = {at: self._steps([at], {}, 1) for at in self.guards}

    def middle(self) -> tuple | None:
        """Where all players meet soonest, unless their walks there differ much."""
        dists = [self.dist[c] for c in self.colours]
        if len(dists) < 2 or not all(dists):
            return None
        common = set(dists[0]).intersection(*dists[1:])
        if not common:
            return None
        spot = min(common, key=lambda c: (max(d[c] for d in dists), sum(d[c] for d in dists), c))
        towns = [e for o in self.objs if o["type"] in TOWNS and o.get("owner") not in self.colours
                 for e in self.doors(o) if e in common]
        for town in sorted(towns, key=lambda c: (max(d[c] for d in dists), c))[:1]:
            if max(d[town] for d in dists) <= 1.3 * max(d[spot] for d in dists):
                spot = town
        def unlike(c):
            return max(d[c] for d in dists) / max(1, min(d[c] for d in dists))

        if unlike(spot) > UNLIKE:       # a place a little further may be fairer
            most = 1.25 * max(d[spot] for d in dists)
            spot = min((c for c in common if max(d[c] for d in dists) <= most),
                       key=lambda c: (unlike(c), c))
        return spot if unlike(spot) <= UNLIKE else None

    def routes(self, spot: tuple) -> dict:
        """``{colour: (cells from home to the spot, guards on the way)}``."""
        core = self._steps([spot], {}, MIDDLE)
        zones = defaultdict(set)
        for at, cells in self.reach.items():
            if at not in core:
                for c in cells:
                    zones[c].add(at)
        none: set = set()
        out = {}
        for colour in self.colours:
            starts = [c for c, d in self.dist[colour].items() if d == 0]
            cost, came = dict.fromkeys(starts, 0), {}
            queue = [(0, c) for c in starts]
            heapq.heapify(queue)
            while queue:
                spent, c = heapq.heappop(queue)
                if c == spot:
                    break
                if spent > cost[c]:
                    continue
                lv, x, y = c
                ground, here = self.ground[lv], zones.get(c, none)
                ahead = [(lv, x + dx, y + dy) for dx, dy in N8 if (x + dx, y + dy) in ground
                         and not (dx and dy and (x + dx, y) not in ground and (x, y + dy) not in ground)]
                for n in ahead + self.jumps.get(c, []):
                    total = spent + 1 + ROUND * len(zones.get(n, none) - here)
                    if total < cost.get(n, FAR):
                        cost[n], came[n] = total, c
                        heapq.heappush(queue, (total, n))
            route, met = [spot], set()
            while route[-1] in came:
                route.append(came[route[-1]])
            for c in route:
                met |= zones.get(c, none)
            out[colour] = route[::-1], met
        return out

    def posts(self, route: list, spot: tuple) -> list[tuple]:
        """Places on a route for a guard, the narrowest first."""
        out = []
        core = self._steps([spot], {}, MIDDLE + 1)
        for i, c in enumerate(route):
            lv, x, y = c
            if (c in self.safe or c in core or (x, y) in self.busy[lv] or (x, y) in self.front[lv]
                    or any((x + a, y + b) not in self.board for a in (-RIM, 0, RIM) for b in (-RIM, 0, RIM))
                    or any(g == lv and max(abs(a - x), abs(b - y)) <= APART for g, a, b in self.guards)):
                continue
            width = len(self._steps([c], {}, 3))
            out.append((width, abs(i - 0.65 * len(route)), c))
        return [c for _, _, c in sorted(out)]


    def shifts(self, route: list, spot: tuple) -> list[tuple]:
        """``(guard, place)`` for guards by a route who can step onto it and
        still keep what they keep."""
        out, way = [], set(route)
        core = self._steps([spot], {}, MIDDLE + 1)
        for at, guard in self.guards.items():
            near = self._steps([at], {}, 4)
            spots = [c for c in near if c in way and near[c]]
            if at in core or not spots or not self.reach[at].keys().isdisjoint(way):
                continue
            kept = self.kept(guard, guard)
            for c in sorted(spots, key=lambda c: (near[c], c))[:3]:
                lv, x, y = c
                if (c in self.safe or c in core or (x, y) in self.busy[lv] or (x, y) in self.front[lv]
                        or any((x + a, y + b) not in self.board for a in (-RIM, 0, RIM) for b in (-RIM, 0, RIM))
                        or any(g == lv and (g, a, b) != at and max(abs(a - x), abs(b - y)) <= APART
                               for g, a, b in self.guards)):
                    continue
                if all(self._by(o, dict(guard, x=x, y=y), 3) for o in kept):
                    out.append((guard, c))
        return out


def _put(field: _Ways, model: dict, at: tuple, instead: dict | None = None) -> None:
    lv, x, y = at
    field.objs = [o for o in field.objs if o is not instead] + [
        dict(model, x=x, y=y, level=lv, raw=patch_position(model["raw"], x, y, lv))]
    field.update()


def _raise(field: _Ways, spot: tuple, colour: int, wish: int, models: list) -> int:
    """Guards for a player whose way is too free; how many, 0 if none helped."""
    before, others = field.objs, {c: len(m) for c, (_, m) in field.routes(spot).items()}
    for n in range(1, MOST + 1):
        route, met = field.routes(spot)[colour]
        model, best, objs = models[min(len(met), len(models) - 1)], None, field.objs
        moves = [(g, c, g) for g, c in field.shifts(route, spot)]
        for who, at, gone in moves + [(model, at, None) for at in field.posts(route, spot)]:
            _put(field, who, at, gone)
            now = field.routes(spot)
            field.objs = objs
            if any(len(now[c][1]) > max(others[c], wish) for c in now):
                continue
            # Closed for good is best, then whatever makes the way longer.
            score = (min(len(now[colour][1]), wish), len(now[colour][0]))
            if best is None or score > best[0]:
                best = score, (who, at, gone)
        field.update()
        if best is None or best[0] <= (len(met), len(route)):
            break
        _put(field, *best[1])
        if len(field.routes(spot)[colour][1]) >= wish:
            return n
    field.objs = before
    field.update()
    return 0


def _lower(field: _Ways, count, wish: int) -> bool:
    """One guard fewer on a way: it steps aside from it.  ``count`` tells the
    guards on the way.  It goes on keeping all it kept, or at least a part."""
    objs, met = field.objs, sorted(count())
    was = len(met)

    def works(new: list) -> bool:
        field.objs = new
        field.update()
        if was > len(count()) >= wish:
            return True
        field.objs = objs
        field.update()
        return False

    for whole in (True, False):
        for at in met:
            guard = field.guards[at]
            kept, near = field.kept(guard, guard), field._steps([at], {}, 9)
            places = []
            for c, d in near.items():
                lv, x, y = c
                if (d < 2 or c in field.safe or (x, y) in field.busy[lv] or (x, y) in field.front[lv]
                        or any((x + a, y + b) not in field.board
                               for a in (-RIM, 0, RIM) for b in (-RIM, 0, RIM))):
                    continue
                left = sum(field._by(o, dict(guard, x=x, y=y), 3) for o in kept)
                if left == len(kept) or (left and not whole):
                    places.append((-left, d, c))
            for _, _, (lv, x, y) in sorted(places):
                there = dict(guard, x=x, y=y, raw=patch_position(guard["raw"], x, y, lv))
                if works([there if o is guard else o for o in objs]):
                    return True
            if not kept and works([o for o in objs if o is not guard]):
                return True              # it kept nothing but the way
    return False


def _alike(field: _Ways, spot: tuple) -> int:
    """Make the guards on all ways as strong as each other; how many changed."""
    def level(g):
        end = (g.get("model") or "")[-1:]
        return int(end) if end.isdigit() else 0        # 0: any level at all

    changed = 0
    for _ in range(2):                    # a guard on two ways may need a second look
        lines = {c: sorted((field.guards[at] for at in met), key=level)
                 for c, (_, met) in field.routes(spot).items()}
        if len({len(line) for line in lines.values()}) != 1:
            return changed
        done: set = set()
        for rank in zip(*lines.values()):
            wish = sorted(map(level, rank))[len(rank) // 2]
            like = next(g for g in rank if level(g) == wish)
            for g in rank:
                if level(g) != wish and id(g) not in done:
                    new = dict(like, x=g["x"], y=g["y"], level=g["level"],
                               raw=patch_position(like["raw"], g["x"], g["y"], g["level"]))
                    field.objs = [new if o is g else o for o in field.objs]
                    changed += 1
                done.add(id(g))
        field.update()
    return changed


def ways_in(path: str, knowledge) -> dict | None:
    """Guards on every player's way to the middle, for checks: ``{colour: (guards, steps)}``."""
    field = _Ways(h4map.parse(path), knowledge)
    spot = field.middle()
    return None if spot is None else {
        c: (len(met), len(route) - 1) for c, (route, met) in field.routes(spot).items()}


def level_ways(path: str, knowledge) -> list[str]:
    """Even out the ways to the middle of a finished map; tells what was done."""
    field, log = _Ways(h4map.parse(path), knowledge), []
    spot = field.middle()
    if spot is None:
        return log
    start = field.objs
    routes = field.routes(spot)
    count = {c: len(met) for c, (_, met) in routes.items()}
    most, least = max(count.values()), min(count.values())
    if most == least:
        n = _alike(field, spot) if most else 0
        if n:
            log.append(f"guards made as strong as the others: {n}")
            _write(path, field.m, [o["raw"] for o in field.objs])
        return log
    hard = next(c for c in count if count[c] == most)
    models = [field.guards[at] for c in routes[hard][0] for at in sorted(routes[hard][1])
              if c in field.reach[at]]
    models = list({id(m): m for m in models}.values())
    # Everybody fights as often as the one who has to most often...
    for wish in range(most, least - 1, -1):
        field.objs, log = start, []
        field.update()
        for c in sorted(count, key=lambda c: count[c]):
            for _ in range(most):
                now = len(field.routes(spot)[c][1])
                if now == wish:
                    break
                if now < wish:
                    n = _raise(field, spot, c, wish, models)
                    log += [f"player {c}: {now} -> {wish}, guards put up or moved: {n}"] * bool(n)
                else:         # ... or, for want of room, less often
                    n = _lower(field, lambda: field.routes(spot)[c][1], wish)
                    log += [f"player {c}: a guard stepped aside"] * n
                if not n:
                    break
        if len({len(met) for _, met in field.routes(spot).values()}) == 1:
            break
    else:
        return [f"no place: {count}"]
    n = _alike(field, spot)
    log += [f"guards made as strong as the others: {n}"] * bool(n)
    _write(path, field.m, [o["raw"] for o in field.objs])
    return log
