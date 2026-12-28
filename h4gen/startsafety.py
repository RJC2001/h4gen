"""Keep wandering monsters away from where the players start.

A neutral stack attacks an army it can see, about five or six steps away.
One standing next to a player's town or starting hero attacks on the very
first turn, before the player can move.  :func:`clear_starts` finds every
monster that can walk to a player's hero or town gate in fewer than
:data:`SAFE_STEPS` steps and moves it out to the nearest free cell that is
far enough.  A potion, chest or other pickup it was guarding goes with it,
so the reward stays guarded; a mine or dwelling it was guarding stays where
it is, free to take, like the mines next to a town in the original maps.
A monster with no free cell far enough within reach (a cramped cave round a
town) is removed.

Distances are counted in steps on foot round water, rock and objects, so a
monster behind a wall or across a river is left where it is.
"""

from __future__ import annotations

import struct
from collections import deque

from . import h4map
from .data import _army_hero_info
from .world import RIM
from .objects import patch_position
from .passages import N8, PICKUPS, _Shapes, _is_army, _is_bridge, _terrain

SAFE_STEPS = 9          # same as the generator's safe area around a start
SEARCH_STEPS = 30       # how far a monster may be moved
GUARD_GAP = 2           # no two monsters closer than this after a move

MONSTER_TYPES = {"random_monster", "monster"}

# Monsters the last call found near a start: (x, y, level, moved).
LAST_REPORT: list = []


def _steps(walk: set, starts: list, limit: int) -> dict:
    dist = {}
    q = deque()
    for c in starts:
        if c not in dist:
            dist[c] = 0
            q.append(c)
    while q:
        c = q.popleft()
        if dist[c] >= limit:
            continue
        for dx, dy in N8:
            n = (c[0] + dx, c[1] + dy)
            if n in walk and n not in dist:
                dist[n] = dist[c] + 1
                q.append(n)
    return dist


def clear_starts(path: str, knowledge) -> int:
    """Move monsters out of every player's start area.

    Returns how many were moved or removed.
    """
    m = h4map.parse(path)
    data = m["data"]
    objs = m["objects"]
    sh = _Shapes(knowledge)
    walk, kind = _terrain(m, sh)
    board = {(x, y) for lv, x, y in kind if lv == 0}
    raws = [bytes(data[o["start"]:o["end"]]) for o in objs]
    colors = {p["color"] for p in m["players"]}

    monsters = []
    starts = [[] for _ in range(m["levels"])]
    ground = [set(w) for w in walk]          # where an army can stand or pass
    busy = [set() for _ in range(m["levels"])]
    doors = [set() for _ in range(m["levels"])]
    for i, o in enumerate(objs):
        lv, x, y = o["level"], o["x"], o["y"]
        if _is_army(o) or o["type"] in MONSTER_TYPES:
            hero = _army_hero_info(raws[i]) if _is_army(o) else None
            if hero and o.get("owner") in colors:
                starts[lv].append((x, y))
            elif not hero:
                monsters.append(i)
            busy[lv].add((x, y))
            continue
        if _is_bridge(o):
            busy[lv].update(sh.full(o, x, y))      # crossed, not camped on
            continue
        full = sh.full(o, x, y)
        busy[lv].update(full)
        if o["type"] not in PICKUPS:
            ground[lv].difference_update(sh.blocked(o, x, y))
            doors[lv].update(sh.entrances(o, x, y))
        if o["type"] in ("town", "random_town") and o.get("owner") in colors:
            starts[lv].extend(c for c in sh.entrances(o, x, y)[:1])

    near_start = [_steps(ground[lv] | set(starts[lv]), starts[lv], SAFE_STEPS)
                  for lv in range(m["levels"])]
    monster_at = {(objs[i]["level"], objs[i]["x"], objs[i]["y"]): i for i in monsters}
    moved = 0
    gone: set[int] = set()
    LAST_REPORT.clear()
    for i in monsters:
        o = objs[i]
        lv, x0, y0 = o["level"], o["x"], o["y"]
        if (x0, y0) not in near_start[lv]:
            continue
        # The pickup this monster guards, if any: it moves along.
        loot = [j for j, g in enumerate(objs)
                if g["type"] in PICKUPS and g["level"] == lv
                and len(sh.full(g, g["x"], g["y"])) == 1
                and max(abs(g["x"] - x0), abs(g["y"] - y0)) <= 1]
        loot = loot[:1]
        others = {(a, b) for (l2, a, b), j in monster_at.items() if l2 == lv and j != i}

        def free(c):
            if any((c[0] + dx, c[1] + dy) not in board for dx in (-RIM, 0, RIM) for dy in (-RIM, 0, RIM)):
                return False           # not half off the edge of the map
            return (c in ground[lv] and c not in busy[lv] and c not in doors[lv]
                    and c not in near_start[lv]
                    and not any(max(abs(c[0] - a), abs(c[1] - b)) <= GUARD_GAP for a, b in others))

        reach = _steps(ground[lv], [(x0, y0)], SEARCH_STEPS)
        target = None
        loot_cell = None
        for c in sorted(reach, key=lambda c: (reach[c], c)):
            if not free(c):
                continue
            if loot:
                # The pickup goes right behind the monster, away from the start.
                spots = [(c[0] + dx, c[1] + dy) for dx, dy in N8]
                spots = [s for s in spots if s in ground[lv] and s not in busy[lv]
                         and (s[0] - RIM, s[1]) in board and (s[0], s[1] - RIM) in board
                         and s not in doors[lv] and s not in near_start[lv]]
                if not spots:
                    continue
                loot_cell = spots[0]
            target = c
            break
        LAST_REPORT.append((x0, y0, lv, target is not None))
        if target is None:
            gone.add(i)
            busy[lv].discard((x0, y0))
            del monster_at[(lv, x0, y0)]
            moved += 1
            continue
        busy[lv].discard((x0, y0))
        busy[lv].add(target)
        raws[i] = patch_position(raws[i], target[0], target[1], lv)
        del monster_at[(lv, x0, y0)]
        monster_at[(lv,) + target] = i
        if loot and loot_cell:
            j = loot[0]
            g = objs[j]
            busy[lv].discard((g["x"], g["y"]))
            busy[lv].add(loot_cell)
            raws[j] = patch_position(raws[j], loot_cell[0], loot_cell[1], lv)
        moved += 1

    if moved:
        kept = [r for j, r in enumerate(raws) if j not in gone]
        payload = (bytes(data[:m["objects_start"]]) + struct.pack("<I", len(kept))
                   + b"".join(kept) + bytes(data[m["body_end"]:]))
        with open(path, "wb") as f:
            f.write(h4map.wrap_gzip(payload))
    return moved
