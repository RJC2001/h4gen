"""Keep visitable objects out of narrow passages.

A passage is a narrow strip of walkable ground that joins two open areas:
the gap in a wall of trees between two zones, a ford between lakes, a
mountain pass.  A mine, dwelling or shrine standing in such a strip, or right
at its mouth, blocks or squeezes the way through, which looks wrong and plays
badly.  :func:`clear_passages` finds those objects in a finished map and moves
each one, with the monsters guarding it, to the nearest free spot beside the
passage.

Open ground is every walkable cell at least three steps away from water, cave
rock and impassable objects.  Cells that are not open ground but lie on the
shortest way between two different open areas form the passages.  Movable
objects themselves are ignored while finding them, so an object that already
plugs a passage does not hide it.
"""

from __future__ import annotations

import struct
from collections import defaultdict, deque

from . import h4map
from .data import _army_hero_info
from .objects import patch_position
from .terrain import TerrainMap

N8 = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))

MONSTERS = {"random_monster", "monster", "random_random_monster"}
# Picked up or used up on the first visit: they never stay in the way.
PICKUPS = {
    "random_potion", "potion", "material_pile", "random_material_pile",
    "treasure", "random_artifact", "artifact", "magic_gem", "random_resource",
    "resource", "pandoras_box", "scroll", "spell_scroll", "campfire",
}
# Never moved: scenery, towns, and objects whose place is their purpose.
FIXED = {
    "decorative", "nothing", "town", "random_town", "border_gate",
    "border_guard", "garrison", "teleporter_entrance", "teleporter_exit",
    "shipyard", "subterranean_gate", "two_way_monolith",
    "one_way_monolith_entrance", "one_way_monolith_exit", "whirlpool", "ship",
    "buoy",
}
WATER_MODELS = ("water objects", "rocks.water", "boats.")

OPEN_CLEARANCE = 3      # open ground: this many steps from any obstacle
MIN_OPEN_AREA = 12      # smaller open patches do not count as areas
MIN_POCKET = 25         # smaller dead ends may be closed off
MAX_SHIFT = 8           # preferred largest move, in cells
FAR_SHIFT = 12          # fallback when nothing closer fits


def _is_army(o: dict) -> bool:
    return bool(o.get("is_army")) or o["type"] in MONSTERS


def movable(o: dict) -> bool:
    if _is_army(o) or o["type"] in PICKUPS or o["type"] in FIXED:
        return False
    model = (o.get("model") or "").lower()
    return "bridge" not in model and not model.startswith(WATER_MODELS)


def _components(cells: set) -> tuple[dict, list[int]]:
    comp: dict = {}
    sizes: list[int] = []
    for start in cells:
        if start in comp:
            continue
        k = len(sizes)
        comp[start] = k
        stack = [start]
        n = 0
        while stack:
            c = stack.pop()
            n += 1
            for dx, dy in N8:
                q = (c[0] + dx, c[1] + dy)
                if q in cells and q not in comp:
                    comp[q] = k
                    stack.append(q)
        sizes.append(n)
    return comp, sizes


def _clearance(walk: set) -> dict:
    """Steps from every walkable cell to the nearest non-walkable one."""
    d: dict = {}
    q: deque = deque()
    for c in walk:
        if any((c[0] + dx, c[1] + dy) not in walk for dx, dy in N8):
            d[c] = 1
            q.append(c)
    while q:
        c = q.popleft()
        for dx, dy in N8:
            n = (c[0] + dx, c[1] + dy)
            if n in walk and n not in d:
                d[n] = d[c] + 1
                q.append(n)
    return d


def _detour(ring: list, walk: set, limit: int = 20) -> int:
    """Largest extra walk between two cells around a blocked patch."""
    worst = 0
    for i, a in enumerate(ring):
        dist = {a: 0}
        q = deque([a])
        while q:
            c = q.popleft()
            if dist[c] >= limit:
                continue
            for dx, dy in N8:
                n = (c[0] + dx, c[1] + dy)
                if n in walk and n not in dist:
                    dist[n] = dist[c] + 1
                    q.append(n)
        for b in ring[i + 1:]:
            direct = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
            worst = max(worst, dist.get(b, limit + 5) - direct)
    return worst


class _Shapes:
    def __init__(self, knowledge):
        self.k = knowledge

    def get(self, o):
        return self.k.shapes.get((o.get("model") or "").lower())

    def full(self, o, x, y):
        s = self.get(o)
        w, h = (s.width, s.height) if s else (1, 1)
        return [(x + dx, y + dy) for dx in range(w) for dy in range(h)]

    def blocked(self, o, x, y):
        s = self.get(o)
        return [(x + dx, y + dy) for dx, dy in (s.blocked if s else [(0, 0)])]

    def entrances(self, o, x, y):
        s = self.get(o)
        if not s:
            return [(x + 1, y + 1)]
        return [(x + dx, y + dy) for dx, dy in s.entrance_cells()]


def _terrain(m: dict):
    grid = TerrainMap(size=m["size"], levels=m["levels"], rows=h4map.row_ranges(m["size"]))
    per = sum(e - s for s, e in grid.rows)
    walk = [set() for _ in range(m["levels"])]
    kind = {}
    for level in range(m["levels"]):
        for i, (x, y) in enumerate(grid.iter_cells(level)):
            t = m["tiles"][level * per + i]
            kind[(level, x, y)] = t["terrain"]
            if t["terrain"] not in (h4map.WATER_TERRAIN, 9) and not t["rock"]:
                walk[level].add((x, y))
    return walk, kind


def _passages(ground: set) -> set:
    """Cells of the narrow strips that join two different open areas."""
    clear = _clearance(ground)
    wide = {c for c, v in clear.items() if v >= OPEN_CLEARANCE}
    comp, sizes = _components(wide)
    label: dict = {}
    parent: dict = {}
    q: deque = deque()
    for c in wide:
        if sizes[comp[c]] >= MIN_OPEN_AREA:
            label[c] = comp[c]
            parent[c] = None
            q.append(c)
    meets = []
    while q:
        c = q.popleft()
        for dx, dy in N8:
            n = (c[0] + dx, c[1] + dy)
            if n not in ground:
                continue
            if n in label:
                if label[n] != label[c] and not (c in wide and n in wide):
                    meets.append((c, n))
                continue
            if n in wide:
                continue
            label[n] = label[c]
            parent[n] = c
            q.append(n)
    out = set()
    for pair in meets:
        for c in pair:
            while c is not None and c not in wide:
                out.add(c)
                c = parent[c]
    return out


def clear_passages(path: str, knowledge) -> int:
    """Move objects out of narrow passages; rewrite ``path`` if any moved.

    Returns the number of objects moved.
    """
    m = h4map.parse(path)
    data = m["data"]
    objs = m["objects"]
    sh = _Shapes(knowledge)
    walk, kind = _terrain(m)
    raws = [bytes(data[o["start"]:o["end"]]) for o in objs]
    pos = [(o["x"], o["y"], o["level"]) for o in objs]

    passages = []
    for level in range(m["levels"]):
        ground = set(walk[level])
        for o in objs:
            if o["level"] == level and not _is_army(o) and o["type"] not in PICKUPS and not movable(o):
                ground.difference_update(sh.blocked(o, o["x"], o["y"]))
        passages.append(_passages(ground))

    def in_passage(level, cells):
        near = {(x + dx, y + dy) for x, y in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        return bool(near & passages[level])

    def occupancy(skip):
        busy = defaultdict(set)      # footprints of everything but scenery
        solid = defaultdict(set)     # cells nobody can walk through
        big = defaultdict(set)       # footprints of lasting objects
        for j, o in enumerate(objs):
            if j in skip or j in dropped:
                continue
            x, y, level = pos[j]
            if _is_army(o):
                busy[level].add((x, y))
                big[level].add((x, y))
                continue
            cells = sh.full(o, x, y)
            if o["type"] != "decorative":
                busy[level].update(cells)
                if o["type"] not in PICKUPS:
                    big[level].update(cells)
            solid[level].update(sh.blocked(o, x, y))
        return busy, solid, big

    def soft(j):
        # Scenery anyone can walk through, such as shrubs and grass tufts:
        # it may disappear under an object that is moved onto it.
        g = objs[j]
        return g["type"] == "decorative" and not sh.get(g).blocked if sh.get(g) else False

    moved = 0
    dropped: set[int] = set()
    for i, o in enumerate(objs):
        if not movable(o):
            continue
        x0, y0, level = pos[i]
        if not in_passage(level, [c for c in sh.blocked(o, x0, y0) if c in walk[level]]):
            continue
        around = sh.full(o, x0, y0) + sh.entrances(o, x0, y0)
        guards = [j for j, g in enumerate(objs)
                  if pos[j][2] == level and _is_army(g) and not _army_hero_info(raws[j])
                  and min(max(abs(pos[j][0] - a), abs(pos[j][1] - b)) for a, b in around) <= 1]
        busy, solid, big = occupancy({i, *guards})
        free = walk[level] - solid[level]
        comp, sizes = _components(free)
        home = {comp[c] for c in sh.entrances(o, x0, y0) if c in comp and sizes[comp[c]] >= MIN_POCKET}
        if not home and comp:
            home = {max(range(len(sizes)), key=sizes.__getitem__)}
        anchors = {(a, b) for j, (a, b, lv) in enumerate(pos)
                   if lv == level and j != i and j not in dropped and not soft(j)}
        t0 = kind.get((level, x0, y0))
        best = None
        for r in range(1, FAR_SHIFT + 1):
            if r > MAX_SHIFT and best:
                break
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    x, y = x0 + dx, y0 + dy
                    if (x, y) in anchors:
                        continue
                    cells = sh.full(o, x, y)
                    if any(c not in walk[level] or c in busy[level] or c in solid[level] for c in cells):
                        continue
                    ring = {(a + p, b + q) for a, b in cells for p in (-1, 0, 1) for q in (-1, 0, 1)} - set(cells)
                    if ring & big[level]:
                        continue
                    blk = sh.blocked(o, x, y)
                    if in_passage(level, blk):
                        continue
                    ent = [c for c in sh.entrances(o, x, y)
                           if c in free and c not in busy[level] and c not in blk and comp.get(c) in home]
                    if not ent:
                        continue
                    left = free - set(blk)
                    lcomp, lsizes = _components({c for c in left
                                                 if max(abs(c[0] - x), abs(c[1] - y)) <= 24})
                    edge = sorted({(a + p, b + q) for a, b in blk for p, q in N8} - set(blk))
                    edge = [c for c in edge if c in lcomp and lsizes[lcomp[c]] >= 3]
                    if _detour(edge, left) >= 6:
                        continue
                    terr = {kind.get((level,) + c) for c in cells}
                    score = r + (0 if terr == {t0} else 3 if t0 in terr else 6) + (4 if r > MAX_SHIFT else 0)
                    if best is None or score < best[0]:
                        best = (score, x, y, ent[0])
            if best and best[0] <= r:
                break
        if not best:
            continue
        _, x, y, door = best
        pos[i] = (x, y, level)
        raws[i] = patch_position(raws[i], x, y, level)
        moved += 1
        under = set(sh.full(o, x, y))
        dropped.update(j for j, (a, b, lv) in enumerate(pos)
                       if lv == level and j != i and (a, b) in under and soft(j))
        busy, solid, _ = occupancy(set(guards))
        taken = {(a, b) for j, (a, b, lv) in enumerate(pos) if lv == level and j not in dropped}
        new_cells = set(sh.full(o, x, y))
        for j in guards:
            gx, gy, _ = pos[j]

            def ok(c):
                return (c in walk[level] and c not in taken and c not in busy[level]
                        and c not in solid[level] and c not in new_cells)

            target = (gx + x - x0, gy + y - y0)
            if not ok(target):
                near = sorted((c for c in ((door[0] + a, door[1] + b) for a in range(-2, 3) for b in range(-2, 3)) if ok(c)),
                              key=lambda c: max(abs(c[0] - door[0]), abs(c[1] - door[1])))
                if not near:
                    continue
                target = near[0]
            pos[j] = (target[0], target[1], level)
            raws[j] = patch_position(raws[j], target[0], target[1], level)
            taken.add(target)
            busy[level].add(target)

    if moved:
        kept = [r for j, r in enumerate(raws) if j not in dropped]
        payload = (bytes(data[:m["objects_start"]]) + struct.pack("<I", len(kept))
                   + b"".join(kept) + bytes(data[m["body_end"]:]))
        with open(path, "wb") as f:
            f.write(h4map.wrap_gzip(payload))
    return moved
