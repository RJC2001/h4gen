"""Keep the way in to every building clear.

A building opens on its +x side, its +y side or both.  Scenery standing right
there hides the door and shuts the building from that side.  :func:`open_doors`
takes such scenery off the door tiles of a finished map.  The rest of the
piece, which may be part of a wall, is filled again with smaller pieces of
the same kind.  Where a freed tile would open a way through a wall, the wall
is mended one tile further on.  A building whose door cannot be freed that
way, or that stands in front of another one, moves a few tiles to a clear
spot together with its guards.
"""

from __future__ import annotations

import random
import struct
from collections import defaultdict

from . import h4map
from .objects import patch_position
from .biomes import scenery_suits, suits
from .passages import (N8, PICKUPS, _distances, _is_army, _is_bridge, _Shapes, _terrain, is_field,
                       movable)

SCENERY = ("decorative", "nothing")
# Not entered from a side, or not entered at all.
NO_DOOR = {"decorative", "nothing", "system_object", "deletion_marker", "event_trigger",
           "obelisk_marker", "bridge", "ship", "buoy", "whirlpool", "corpse", "ferry"}
# Built on purpose: walls, fences and the crops inside them.
BUILT = ("walls.", "farms.", "internal.")
MOVE = 9            # the furthest a building moves
LEAK = 14           # a freed tile may not shorten a walk by more than this


def has_door(o: dict) -> bool:
    return bool(o.get("model")) and not (o["type"] in NO_DOOR or o["type"] in PICKUPS
                                         or _is_army(o) or _is_bridge(o))


def door_sides(o: dict, sh: _Shapes) -> list[list[tuple[int, int]]]:
    """The tiles along each side a building opens on."""
    s = sh.get(o)
    if s is None:
        return []
    x, y = o["x"], o["y"]
    sides = []
    if s.side_b or not s.side_a:
        sides.append([(x + s.width, y + d) for d in range(s.height)])
    if s.side_a or not s.side_b:
        sides.append([(x + d, y + s.height) for d in range(s.width)])
    return sides


def _solid(m: dict, sh: _Shapes) -> list[dict]:
    out = [defaultdict(set) for _ in range(m["levels"])]
    for i, o in enumerate(m["objects"]):
        if (o["type"] in ("system_object", "deletion_marker", "event_trigger")
                or _is_army(o) or o["type"] in PICKUPS or _is_bridge(o)):
            continue
        for c in sh.blocked(o, o["x"], o["y"]):
            out[o["level"]][c].add(i)
    return out


def shut_doors(m: dict, knowledge) -> list[tuple[int, list, set]]:
    """``(building, shut tiles, what stands there)`` for every side of a
    building with something in front of it."""
    sh = _Shapes(knowledge)
    walk = _terrain(m, sh)[0]
    solid = _solid(m, sh)
    out = []
    for i, o in enumerate(m["objects"]):
        if not has_door(o):
            continue
        lv = o["level"]
        for side in door_sides(o, sh):
            shut = [c for c in side if c in walk[lv] and solid[lv].get(c, set()) - {i}]
            if shut:
                out.append((i, shut, set().union(*(solid[lv][c] for c in shut)) - {i}))
    return out


def _near(cells, ground: set) -> list[set]:
    """``cells`` grouped by whether a short walk joins them."""
    left, groups = set(cells), []
    while left:
        start = min(left)
        group = left & set(_distances(ground, start, LEAK, left))
        groups.append(group)
        left -= group
    return groups


def _plugs(ground: set, cell: tuple, doors: set, busy: set) -> set | None:
    """Tiles to fill so that opening ``cell`` joins no places that are far
    apart now, or None when that cannot be done."""
    groups = _near([c for c in ((cell[0] + dx, cell[1] + dy) for dx, dy in N8) if c in ground],
                   ground)
    if len(groups) < 2:
        return set()
    # The building belongs to the side its other door tiles are on.
    groups.sort(key=lambda g: (len(g & doors), len(g)), reverse=True)
    plugs = set().union(*groups[1:])
    if len(plugs) > 5 or plugs & (doors | busy):
        return None
    after = ground - plugs
    for p in plugs:                 # the far side must not be cut up either
        around = [c for c in ((p[0] + dx, p[1] + dy) for dx, dy in N8) if c in after]
        old = _near(around, ground)
        if len(_near(around, after)) > len(old):
            return None
    return plugs


def _fill(cells: set, model: str, terrain: str, pieces: dict, knowledge, rng, board) -> list | None:
    """Smaller scenery covering exactly ``cells``: ``[(template, x, y)]``."""
    family = ".".join(model.lower().split(".")[:2]).rstrip("0123456789 ")
    kinds = (family, model.lower().split(".")[0] + ".", "rocks.")
    left, out = set(cells), []
    while left:
        x, y = min(left)
        best = None
        for shape, templates in pieces.items():
            if best and len(shape) < best[0]:
                continue
            for ax, ay in shape:
                spot = {(x - ax + a, y - ay + b) for a, b in shape}
                if not spot <= left or (x - ax, y - ay) not in board:
                    continue
                for rank, kind in enumerate(kinds):
                    fits = [t for t in templates if t.model.lower().startswith(kind)
                            and knowledge.terrain_fit(t.model, terrain) >= 0.1
                            and scenery_suits(t.model, int(terrain.split(".")[0]))]
                    if fits:
                        if best is None or (len(shape), -rank) > best[:2]:
                            best = (len(shape), -rank, fits, x - ax, y - ay, spot)
                        break
        if best is None:
            return None
        out.append((rng.choice(best[2]), best[3], best[4]))
        left -= best[5]
    return out


def _pieces(catalog, knowledge) -> dict:
    """Scenery templates by the tiles they block, largest first."""
    pieces = defaultdict(list)
    for t in catalog.of_type("decorative"):
        model = t.model.lower()
        s = knowledge.shapes.get(model)
        if (s and s.blocked and model.startswith(("rocks.", "mountains.", "trees.", "shrubs"))
                and not model.startswith("rocks.water")):
            pieces[tuple(sorted(s.blocked))].append(t)
    return dict(sorted(pieces.items(), key=lambda p: -len(p[0])))


def _write(path: str, m: dict, raws: list[bytes]) -> None:
    data = m["data"]
    payload = (bytes(data[:m["objects_start"]]) + struct.pack("<I", len(raws))
               + b"".join(raws) + bytes(data[m["body_end"]:]))
    with open(path, "wb") as f:
        f.write(h4map.wrap_gzip(payload))


def _clear_scenery(path: str, catalog, knowledge) -> tuple[int, int]:
    """Take scenery off the doors; ``(sides cleared, sides still shut)``."""
    m = h4map.parse(path)
    data, objs, sh = m["data"], m["objects"], _Shapes(knowledge)
    before = shut_doors(m, knowledge)
    if not before:
        return 0, 0
    walk = _terrain(m, sh)[0]
    solid = _solid(m, sh)
    cells = [(x, y) for x, (s, e) in enumerate(h4map.row_ranges(m["size"])) for y in range(s, e)]
    index = {c: i for i, c in enumerate(cells)}
    # Never filled: roads and the tiles armies, pickups and markers stand on.
    busy = [set() for _ in range(m["levels"])]
    for i, t in enumerate(m["tiles"]):
        if t["road"]:
            busy[i // len(cells)].add(cells[i % len(cells)])
    for o in objs:
        if o["type"] not in SCENERY:
            busy[o["level"]].update(sh.full(o, o["x"], o["y"]))
    keep_free = [set() for _ in range(m["levels"])]
    for o in objs:
        if has_door(o):
            keep_free[o["level"]].update(c for side in door_sides(o, sh) for c in side)
    pieces = _pieces(catalog, knowledge)
    rng = random.Random(m["size"] * 6007 + len(objs))
    ground = [{c for c in walk[lv] if not solid[lv].get(c)} for lv in range(m["levels"])]
    gone, new = set(), []
    for piece in sorted(set().union(*(who for _i, _shut, who in before))):
        o = objs[piece]
        model = o.get("model") or ""
        if o["type"] not in SCENERY or model.lower().startswith(BUILT):
            continue
        lv = o["level"]
        own = set(sh.blocked(o, o["x"], o["y"]))
        alone = {c for c in own if solid[lv][c] == {piece}}
        free, plugs = set(), set()
        for c in sorted(alone & keep_free[lv] & walk[lv]):
            stop = _plugs(ground[lv], c, keep_free[lv], busy[lv] | free)
            if stop is not None:
                free.add(c)
                plugs |= stop
                ground[lv].add(c)
                ground[lv] -= stop
        # Two pieces on one tile: this one goes, the other gets its own turn.
        shared = (own - alone) & keep_free[lv]
        if not free and not shared:
            continue
        rest = {c for c in alone - free if c in index}
        tile = m["tiles"][lv * len(cells) + index.get((o["x"], o["y"]), index[min(own & index.keys())])]
        filled = _fill(rest | plugs, model, f"{tile['terrain']}.{tile['subtype']}", pieces,
                       knowledge, rng, index)
        if filled is None:
            ground[lv] -= free
            ground[lv] |= plugs
            continue
        gone.add(piece)
        for c in own:
            solid[lv][c].discard(piece)
        for t, x, y in filled:
            new.append(patch_position(t.raw, x, y, lv))
        for c in rest | plugs:
            solid[lv][c].add(-1)
    if gone:
        kept = [bytes(data[o["start"]:o["end"]]) for i, o in enumerate(objs) if i not in gone] + new
        _write(path, m, kept)
    left = shut_doors(h4map.parse(path), knowledge) if gone else before
    return len(before) - len(left), len(left)


def _move_one(path: str, catalog, knowledge, given_up: set) -> bool:
    """Move one building that cannot be entered from every side it should."""
    m = h4map.parse(path)
    objs, sh = m["objects"], _Shapes(knowledge)
    todo = [(i, who) for i, _shut, who in shut_doors(m, knowledge)]
    if not todo:
        return False
    walk = _terrain(m, sh)[0]
    solid = _solid(m, sh)
    cells = [(x, y) for x, (s, e) in enumerate(h4map.row_ranges(m["size"])) for y in range(s, e)]
    tiles = [dict(zip(cells, m["tiles"][lv * len(cells):])) for lv in range(m["levels"])]
    raws = [bytes(m["data"][o["start"]:o["end"]]) for o in objs]
    taken = [defaultdict(set) for _ in range(m["levels"])]      # tiles anything stands on
    doors = [defaultdict(set) for _ in range(m["levels"])]
    for i, o in enumerate(objs):
        if o["type"] not in SCENERY or is_field(o):
            for c in sh.full(o, o["x"], o["y"]):
                taken[o["level"]][c].add(i)
        for c in sh.blocked(o, o["x"], o["y"]):
            taken[o["level"]][c].add(i)
        if has_door(o):
            for c in (c for side in door_sides(o, sh) for c in side):
                doors[o["level"]][c].add(i)
    for i, who in todo:
        key = (objs[i].get("model"), objs[i]["x"], objs[i]["y"])
        if key in given_up:
            continue
        options = []
        for j in [i, *(q for q in who if has_door(objs[q]))]:
            o = objs[j]
            if not movable(o) or o.get("owner") not in (None, 6):
                continue
            lv, x, y = o["level"], o["x"], o["y"]
            ground = {c for c in walk[lv] if not solid[lv].get(c)}
            home = [c for side in door_sides(o, sh) for c in side if c in ground]
            home = home or [c for c in sh.entrances(o, x, y) if c in ground]
            if not home:
                continue
            near = _distances(ground, home[0], 3 * MOVE)
            fronts = [c for side in door_sides(o, sh) for c in side]
            guards = [g for g, q in enumerate(objs) if _is_army(q) and q["level"] == lv
                      and q.get("owner") in (None, 6)
                      and min((max(abs(q["x"] - a), abs(q["y"] - b)) for a, b in fronts),
                              default=9) <= 1]
            mine = {j, *guards}
            s = sh.get(o)
            for dx in range(-MOVE, MOVE + 1):
                for dy in range(-MOVE, MOVE + 1):
                    if not (dx or dy):
                        continue
                    nx, ny = x + dx, y + dy
                    foot = {(nx + a, ny + b) for a in range(s.width) for b in range(s.height)}
                    ring = {(a + p, b + q) for a, b in foot for p, q in N8} - foot
                    if not all(c in walk[lv] and not taken[lv].get(c, set()) - mine
                               and not doors[lv].get(c, set()) - {j} and not tiles[lv][c]["road"]
                               for c in foot):
                        continue
                    clear = {c for c in ring if c in walk[lv] and not solid[lv].get(c, set()) - {j}}
                    front = {(c[0] + dx, c[1] + dy) for c in fronts}
                    if not front | {(nx + s.width, ny + s.height)} <= clear:
                        continue
                    # Beside a wall is fine, across a passage is not.
                    if clear != ring:
                        open_now = clear & ground
                        if len(_near(open_now, ground - foot)) > len(_near(open_now, ground)):
                            continue
                    if not any(c in near for c in ring):
                        continue
                    if not all(suits(o["model"], tiles[lv][c]["terrain"])
                               or tiles[lv][c]["terrain"] == tiles[lv][(x, y)]["terrain"] for c in foot):
                        continue
                    # The guards keep their place in front, or the nearest free one to it.
                    room = {(a + p, b + q) for a, b in front for p, q in ((0, 0), *N8)} - foot
                    room = {c for c in room if c in walk[lv] and not taken[lv].get(c, set()) - mine}
                    posts = []
                    for g in guards:
                        a, b = objs[g]["x"] + dx, objs[g]["y"] + dy
                        if not room:
                            break
                        c = min(room, key=lambda c: (max(abs(c[0] - a), abs(c[1] - b)), c))
                        room.discard(c)
                        posts.append((g, c))
                    if len(posts) < len(guards):
                        continue
                    options.append((max(abs(dx), abs(dy)), abs(dx) + abs(dy), j, dx, dy, posts, ground))
        for _d, _s, j, dx, dy, posts, ground in sorted(options, key=lambda p: p[:5]):
            o = objs[j]
            lv, x, y = o["level"], o["x"], o["y"]
            # Where it stood in a wall, scenery closes the gap.
            old = {c for c in sh.blocked(o, x, y) if solid[lv][c] == {j}}
            now = set(sh.full(o, x + dx, y + dy))
            around = {(a + p, b + q) for a, b in old for p, q in N8} & (ground - now)
            extra = []
            if len(_near(around, ground)) > 1:
                tile = tiles[lv][(x, y)]
                keep = {c for c, who_ in doors[lv].items() if who_ - {j}} | now | {c for _g, c in posts}
                keep |= {c for side in door_sides(dict(o, x=x + dx, y=y + dy), sh) for c in side}
                if old & keep:
                    continue
                filled = _fill(old, "rocks.", f"{tile['terrain']}.{tile['subtype']}",
                               _pieces(catalog, knowledge), knowledge,
                               random.Random(x * 1009 + y), tiles[lv])
                if filled is None:
                    continue
                extra = [patch_position(t.raw, a, b, lv) for t, a, b in filled]
            raws[j] = patch_position(raws[j], x + dx, y + dy, lv)
            for g, (a, b) in posts:
                raws[g] = patch_position(raws[g], a, b, lv)
            _write(path, m, raws + extra)
            return True
        given_up.add(key)
    return False


def open_doors(path: str, catalog, knowledge) -> tuple[int, int]:
    """Clear the doors of a finished map; ``(sides cleared, sides still shut)``."""
    before = len(shut_doors(h4map.parse(path), knowledge))
    if not before:
        return 0, 0
    _clear_scenery(path, catalog, knowledge)
    given_up: set = set()
    for _ in range(before):
        if not _move_one(path, catalog, knowledge, given_up):
            break
    left = len(shut_doors(h4map.parse(path), knowledge))
    return before - left, left
