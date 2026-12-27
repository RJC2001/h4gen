"""Keep visitable objects out of narrow passages.

A passage is a narrow strip of walkable ground that joins two open areas:
the gap in a wall of trees between two zones, a ford between lakes, a
mountain pass.  A mine, dwelling or shrine standing in such a strip, or right
at its mouth, blocks or squeezes the way through, which looks wrong and plays
badly.  :func:`clear_passages` finds those objects in a finished map and moves
each one, with the monsters guarding it, to the nearest free spot beside the
passage.

Ways are the shortest walks between town gates, bridges, border gates,
garrisons, teleporters and the middles of passages.  An object on a way at
a passage's mouth is moved; one on a way out in the open only when getting
round it costs a real detour.  The new spot must stay off every way and
passage, must not lengthen the walk between nearby doors, and must leave
the object's door open with room in front of it.  To make room, small
scenery that is not part of a wall may be cleared and a loose pickup may be
nudged a few steps aside.

Open ground is every walkable cell at least three steps away from water, cave
rock and impassable objects.  Cells that are not open ground but lie on the
shortest way between two different open areas form the passages.  Movable
objects themselves are ignored while finding them, so an object that already
plugs a passage does not hide it.
"""

from __future__ import annotations

import heapq
import struct
from collections import defaultdict, deque

from . import h4map
from .biomes import suits
from .data import _army_hero_info
from .world import RIM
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
    "border_guard", "quest_guard", "quest_gate", "garrison", "teleporter_entrance", "teleporter_exit",
    "shipyard", "subterranean_gate", "two_way_monolith",
    "one_way_monolith_entrance", "one_way_monolith_exit", "whirlpool", "ship",
    "buoy", "lighthouse",
}
WATER_MODELS = ("water objects", "rocks.water", "boats.")
# Ways run between these.
WAY_ENDS = {
    "town", "random_town", "border_gate", "border_guard", "quest_guard", "quest_gate", "garrison",
    "teleporter_entrance", "teleporter_exit", "subterranean_gate",
    "two_way_monolith", "one_way_monolith_entrance", "one_way_monolith_exit",
    "shipyard",
}

OPEN_CLEARANCE = 3      # open ground: this many steps from any obstacle
MIN_OPEN_AREA = 12      # smaller open patches do not count as areas
MIN_POCKET = 25         # smaller dead ends may be closed off
MAX_SHIFT = 8           # preferred largest move, in cells
FAR_SHIFT = 12          # fallback when nothing closer fits
WAY_REACH = 70          # places further apart are not joined by a way
ROUTE_RADIUS = 16       # doors this close to a moved object are checked
ROUTE_LIMIT = 60        # longest walk followed when checking them
BLOCKING_DETOUR = 4     # extra steps round an object that count as blocking


def roams(o: dict) -> bool:
    """Monsters told to wander: they guard nothing."""
    return (o.get("patrol") or (0,))[0] == 1


def _is_army(o: dict) -> bool:
    return bool(o.get("is_army")) or o["type"] in MONSTERS


def _is_bridge(o: dict) -> bool:
    return "bridge" in (o.get("model") or "").lower()


def _obstacle(o: dict) -> bool:
    """Stands in the way for good: everything but armies, pickups, bridges
    and the objects this module may move."""
    return not (_is_army(o) or o["type"] in PICKUPS or _is_bridge(o) or movable(o))


def is_field(o: dict) -> bool:
    """Crops: walked through like grass, but one piece with their fence."""
    return (o.get("model") or "").lower().startswith("farms.")


def movable(o: dict) -> bool:
    if _is_army(o) or o["type"] in PICKUPS or o["type"] in FIXED:
        return False
    model = (o.get("model") or "").lower()
    return "bridge" not in model and "water wheel" not in model and not model.startswith(WATER_MODELS)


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


def _distances(walk: set, start, limit: int, targets=()) -> dict:
    """Steps from ``start`` to every cell within ``limit``.  With ``targets``
    the search ends as soon as all of them have been reached."""
    dist = {start: 0}
    left = set(targets)
    left.discard(start)
    if targets and not left:
        return dist
    front = [start]
    for d in range(1, limit + 1):
        ahead = []
        for x, y in front:
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1),
                      (x + 1, y + 1), (x + 1, y - 1), (x - 1, y + 1), (x - 1, y - 1)):
                if n in walk and n not in dist:
                    dist[n] = d
                    ahead.append(n)
        if not ahead:
            break
        if left:
            left.difference_update(ahead)
            if not left:
                break
        front = ahead
    return dist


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


# Rivers of water, lava and ice are crossed by a bridge only.
RIVERS = (9, 10, 11)


def _terrain(m: dict, sh: "_Shapes"):
    grid = TerrainMap(size=m["size"], levels=m["levels"], rows=h4map.row_ranges(m["size"]))
    per = sum(e - s for s, e in grid.rows)
    walk = [set() for _ in range(m["levels"])]
    kind = {}
    for level in range(m["levels"]):
        for i, (x, y) in enumerate(grid.iter_cells(level)):
            t = m["tiles"][level * per + i]
            kind[(level, x, y)] = t["terrain"]
            if t["terrain"] not in (h4map.WATER_TERRAIN, *RIVERS) and not t["rock"]:
                walk[level].add((x, y))
    # A bridge is a way across the water.
    for o in m["objects"]:
        if "bridge" in (o.get("model") or "").lower():
            walk[o["level"]].update(sh.full(o, o["x"], o["y"]))
    return walk, kind


def _ways(ground: set, keys: list, drawn: set) -> set:
    """Cells of the natural ways between important places.

    The shortest walk (a step across costs 14, a step along 10, so the walk
    runs straight) between every two places at most ``WAY_REACH`` steps
    apart, plus every drawn road.  Movable objects are not in ``ground``, so
    a way runs where a hero would walk if nothing stood in it.
    """
    keys = [k for k in dict.fromkeys(keys) if k in ground]
    trees = []
    for k in keys:
        dist = {k: 0}
        par = {k: None}
        heap = [(0, k)]
        while heap:
            d, c = heapq.heappop(heap)
            if d > dist[c] or d > WAY_REACH * 10:
                continue
            for dx, dy in N8:
                n = (c[0] + dx, c[1] + dy)
                if n not in ground:
                    continue
                nd = d + (14 if dx and dy else 10)
                if nd < dist.get(n, 1 << 30):
                    dist[n] = nd
                    par[n] = c
                    heapq.heappush(heap, (nd, n))
        trees.append(par)
    out = set(drawn)
    for i, par in enumerate(trees):
        for b in keys[i + 1:]:
            c = b if b in par else None
            while c is not None:
                out.add(c)
                c = par[c]
    return out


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
    # The first meeting of two areas is their shortest link: that is the
    # passage.  Later meetings run along walls and through scattered scenery.
    out = set()
    linked = set()
    for pair in meets:
        key = tuple(sorted((label[pair[0]], label[pair[1]])))
        if key in linked:
            continue
        linked.add(key)
        for c in pair:
            while c is not None and c not in wide:
                out.add(c)
                c = parent[c]
    return out


def _crossing_detour(free: set, cells: list, way: set) -> int:
    """Extra steps a way needs to get round ``cells`` (taken out of ``free``)."""
    after = free - set(cells)
    ring = {(a + p, b + q) for a, b in cells for p in range(-2, 3) for q in range(-2, 3)} - set(cells)
    ends = [c for c in ring if c in way and c in after]
    worst = 0
    for i, a in enumerate(ends):
        rest = ends[i + 1:]              # the way back is as long
        if not rest:
            break
        d0 = _distances(free, a, 40, rest)
        d1 = _distances(after, a, 60, rest)
        for b in rest:
            if b in d0:
                worst = max(worst, d1.get(b, 99) - d0[b])
    return worst


def _find_ways(m: dict, sh: "_Shapes", walk: list) -> tuple[list, list]:
    objs = m["objects"]
    passages = []
    for level in range(m["levels"]):
        ground = set(walk[level])
        for o in objs:
            if o["level"] == level and _obstacle(o):
                ground.difference_update(sh.blocked(o, o["x"], o["y"]))
        passages.append(_passages(ground))

    # Ways: from every town gate, bridge, gate and garrison to every other
    # and to the middle of every passage, plus the roads drawn on the map.
    per = sum(e - s for s, e in h4map.row_ranges(m["size"]))
    grid_cells = [c for x, (s0, e0) in enumerate(h4map.row_ranges(m["size"])) for c in ((x, y) for y in range(s0, e0))]
    ways = []
    ends = []
    for level in range(m["levels"]):
        ground = set(walk[level])
        for o in objs:
            if o["level"] == level and _obstacle(o):
                ground.difference_update(sh.blocked(o, o["x"], o["y"]))
        keys = []
        for o in objs:
            if o["level"] != level or _is_army(o):
                continue
            if "bridge" in (o.get("model") or "").lower():
                keys.append((o["x"], o["y"]))
            elif o["type"] in WAY_ENDS:
                keys += [c for c in sh.entrances(o, o["x"], o["y"]) if c in ground][:1]
        pc, psz = _components(passages[level])
        middles = {}
        for c, k in pc.items():
            middles.setdefault(k, []).append(c)
        for cells in middles.values():
            cells.sort()
            keys.append(cells[len(cells) // 2])
        drawn = {c for i, c in enumerate(grid_cells) if m["tiles"][level * per + i]["road"]}
        ways.append(_ways(ground, keys, drawn))
        ends.append([k for k in keys if k in ground])
    return passages, ways, ends


# Objects the last call could not move anywhere better (for reports).
LAST_STUCK: list = []
LAST_DEBUG: dict = {}


def clear_passages(path: str, knowledge, rounds: int = 4) -> int:
    """Move objects out of passages and ways; rewrite ``path`` if any moved.

    The passages and ways are found once, on the map as it comes in, and
    kept for every round: clearing a few trees must not send a way through
    a spot just taken.  Rounds repeat until nothing moves (an object put
    down early may stand where a later one wants to go).  Returns the number
    of moves made.
    """
    total = 0
    plan: dict = {}
    for _ in range(rounds):
        n = _clear_once(path, knowledge, plan)
        total += n
        if not n:
            break
    return total


def walks_round(lock, free: set, limit: int = 24) -> bool:
    """Can a hero get from one side of a guard to the other without it?"""
    x, y = lock
    sides = [(x + p, y + q) for p, q in N8 if (x + p, y + q) in free]
    if len(sides) < 2:
        return False
    around = _distances({c for c in free if c != lock}, sides[0], limit, sides[1:])
    return all(c in around for c in sides[1:])


def _clear_once(path: str, knowledge, plan: dict) -> int:
    m = h4map.parse(path)
    data = m["data"]
    objs = m["objects"]
    sh = _Shapes(knowledge)
    walk, kind = _terrain(m, sh)
    raws = [bytes(data[o["start"]:o["end"]]) for o in objs]
    pos = [(o["x"], o["y"], o["level"]) for o in objs]

    if plan:
        passages, ways, ends = plan["passages"], plan["ways"], plan["ends"]
    else:
        passages, ways, ends = _find_ways(m, sh, walk)
        plan.update(passages=passages, ways=ways, ends=ends)

    def on_way(level, cells, margin=1):
        near = {(x + dx, y + dy) for x, y in cells
                for dx in range(-margin, margin + 1) for dy in range(-margin, margin + 1)}
        return bool(near & ways[level])

    def in_passage(level, cells, margin=1):
        near = {(x + dx, y + dy) for x, y in cells
                for dx in range(-margin, margin + 1) for dy in range(-margin, margin + 1)}
        return bool(near & passages[level])

    # Places the ways between must not get longer: town gates, bridges and
    # the doors of every lasting object.
    def doors(level, skip):
        out = set()
        for j, g in enumerate(objs):
            if j in skip or j in dropped or pos[j][2] != level:
                continue
            mo = (g.get("model") or "").lower()
            if "bridge" in mo:
                out.update(sh.full(g, pos[j][0], pos[j][1]))
            elif not _is_army(g) and g["type"] not in PICKUPS and g["type"] != "decorative":
                out.update(c for c in sh.entrances(g, pos[j][0], pos[j][1])[:1])
        return out

    def routes_kept(level, before, after, x, y, keys):
        near = [c for c in keys if c in before and max(abs(c[0] - x), abs(c[1] - y)) <= ROUTE_RADIUS]
        for i, a in enumerate(near):
            rest = near[i + 1:] if a in after else near
            if not rest:
                continue
            d0 = _distances(before, a, ROUTE_LIMIT, rest)
            d1 = _distances(after, a, ROUTE_LIMIT, rest) if a in after else {}
            for b in rest:
                if b in d0 and d1.get(b, ROUTE_LIMIT * 2) > d0[b] + 2:
                    return False
        return True

    wall_cache: dict = {}
    locks = defaultdict(list)
    for g in objs:
        if g["type"] in ("border_guard", "quest_guard", "border_gate", "quest_gate"):
            locks[g["level"]].append((g["x"], g["y"]))

    def clearable(j, free_now):
        """Scenery that may go to make room: not part of a wall."""
        if j in wall_cache:
            return wall_cache[j]
        g = objs[j]
        ok = False
        if g["type"] == "decorative" and j not in dropped:
            blk = set(sh.blocked(g, pos[j][0], pos[j][1]))
            # What stands by a border or quest guard keeps the way shut.
            if any(max(abs(a - p), abs(c - q)) <= 4 for a, c in blk for p, q in locks[pos[j][2]]):
                wall_cache[j] = False
                return False
            if blk and len(blk) <= 12 and not in_passage(pos[j][2], blk, 1):
                edge = sorted({(a + p, b + q) for a, b in blk for p, q in N8} - blk)
                edge = [c for c in edge if c in free_now]
                ok = _detour(edge, free_now) < 4
        wall_cache[j] = ok
        return ok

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
            if o["type"] != "decorative" or is_field(o):
                busy[level].update(cells)
                if o["type"] not in PICKUPS:
                    big[level].update(cells)
            if not _is_bridge(o):
                solid[level].update(sh.blocked(o, x, y))
        return busy, solid, big

    def soft(j):
        # Scenery anyone can walk through, such as shrubs and grass tufts:
        # it may disappear under an object that is moved onto it.
        g = objs[j]
        if is_field(g):
            return False
        return g["type"] == "decorative" and not sh.get(g).blocked if sh.get(g) else False

    board = {(x, y) for lv, x, y in kind if lv == 0}
    rim = {(x, y) for x, y in board
           if any((x + a, y + b) not in board for a in (-RIM, 0, RIM) for b in (-RIM, 0, RIM))}
    moved = 0
    stuck: list = []
    dropped: set[int] = set()
    for i, o in enumerate(objs):
        if not movable(o):
            continue
        x0, y0, level = pos[i]
        here = [c for c in sh.blocked(o, x0, y0) if c in walk[level]]
        if not here:
            continue
        # In a passage itself, or on a way at a passage's mouth: blocking.
        # On a way out in the open: blocking only if going round it is a
        # real detour.  Next to a passage but off every way: left alone.
        narrow = in_passage(level, here, 0) or (on_way(level, here, 0) and in_passage(level, here, 1))
        if not narrow and not on_way(level, here, 0):
            continue
        wall_cache.clear()
        around = sh.full(o, x0, y0) + sh.entrances(o, x0, y0)
        guards = [j for j, g in enumerate(objs)
                  if pos[j][2] == level and _is_army(g) and not _army_hero_info(raws[j])
                  and min(max(abs(pos[j][0] - a), abs(pos[j][1] - b)) for a, b in around) <= 1]
        busy, solid, big = occupancy({i, *guards})
        free = walk[level] - solid[level]
        keys = doors(level, {i, *guards}) | set(ends[level])
        if not narrow and _crossing_detour(free, here, ways[level]) < BLOCKING_DETOUR:
            continue
        comp, sizes = _components(free)
        home = {comp[c] for c in sh.entrances(o, x0, y0) if c in comp and sizes[comp[c]] >= MIN_POCKET}
        if not home and comp:
            home = {max(range(len(sizes)), key=sizes.__getitem__)}
        anchors = {(a, b) for j, (a, b, lv) in enumerate(pos)
                   if lv == level and j != i and j not in dropped and not soft(j)}
        t0 = kind.get((level, x0, y0))
        deco_at = {}
        for j, g in enumerate(objs):
            if g["type"] == "decorative" and pos[j][2] == level and j not in dropped:
                for c in sh.blocked(g, pos[j][0], pos[j][1]):
                    deco_at.setdefault(c, set()).add(j)
        # Loose one-cell pickups (a potion, a pile of wood) with no monster
        # by them may be nudged aside to make room.
        armies = {(a, b) for j, (a, b, lv) in enumerate(pos)
                  if lv == level and _is_army(objs[j]) and j not in dropped}
        pick_at = {}
        for j, g in enumerate(objs):
            if (g["type"] in PICKUPS and pos[j][2] == level and j not in dropped
                    and len(sh.full(g, pos[j][0], pos[j][1])) == 1):
                a, b = pos[j][0], pos[j][1]
                if not any((a + p, b + q) in armies for p in (-1, 0, 1) for q in (-1, 0, 1)):
                    pick_at[(a, b)] = j

        def spot_for_pickup(c, avoid, taken_now):
            """Nearest free cell for a nudged pickup, off every way."""
            best_c = None
            for r in range(1, 5):
                for p in range(-r, r + 1):
                    for q in range(-r, r + 1):
                        n = (c[0] + p, c[1] + q)
                        if (max(abs(p), abs(q)) == r and n in walk[level] and n not in busy[level]
                                and n not in anchors
                                and n not in solid[level] and n not in avoid and n not in taken_now
                                and n not in ways[level] and n not in passages[level]):
                            best_c = n
                            break
                    if best_c:
                        return best_c
            return None

        def search(clear_scenery, shove=False):
            best = None
            for r in range(1, FAR_SHIFT + 1):
                if r > MAX_SHIFT and best:
                    break
                for dx in range(-r, r + 1):
                    for dy in range(-r, r + 1):
                        if max(abs(dx), abs(dy)) != r:
                            continue
                        x, y = x0 + dx, y0 + dy
                        cells = sh.full(o, x, y)
                        if (x, y) in anchors and not (shove and (x, y) in pick_at):
                            continue
                        pushed = {}
                        for c in cells:
                            if c not in walk[level] or (c in busy[level] and not (shove and c in pick_at)):
                                pushed = None
                                break
                            if c in busy[level]:
                                pushed[pick_at[c]] = c
                        if pushed is None:
                            continue
                        if pushed:
                            spots = {}
                            for j, c in pushed.items():
                                n = spot_for_pickup(c, set(cells), set(spots.values()))
                                if not n:
                                    break
                                spots[j] = n
                            if len(spots) < len(pushed):
                                continue
                            pushed = spots
                        gone = set()
                        hard = False
                        for c in cells:
                            if c in solid[level] and not (c in pick_at and pick_at[c] in pushed):
                                js = deco_at.get(c)
                                if not clear_scenery or not js or not all(clearable(j, free) for j in js):
                                    hard = True
                                    break
                                gone |= js
                        if hard:
                            continue
                        if clear_scenery:
                            # Scenery right in front of the door may go too,
                            # so the new spot can be reached.
                            d = sh.entrances(o, x, y)[0]
                            for c in [d] + [(d[0] + p, d[1] + q) for p, q in N8]:
                                js = deco_at.get(c)
                                if c in solid[level] and c not in cells and js and all(clearable(j, free) for j in js):
                                    gone |= js
                        ring = {(a + p, b + q) for a, b in cells for p in (-1, 0, 1) for q in (-1, 0, 1)} - set(cells)
                        if ring & big[level]:
                            continue
                        blk = sh.blocked(o, x, y)
                        if in_passage(level, blk, 2) or on_way(level, blk, 0):
                            continue
                        opened = {(pos[j][0], pos[j][1]) for j in pushed}
                        for j in gone:
                            opened.update(sh.blocked(objs[j], pos[j][0], pos[j][1]))
                        base = free | opened
                        def open_cell(c):
                            return (c in base and c not in busy[level] and c not in blk
                                    and (comp.get(c) in home or c in opened))
                        doors_here = sh.entrances(o, x, y)
                        ent = [c for c in doors_here if open_cell(c)]
                        # The usual door must be open, with room in front of
                        # it, and so must at least half of the other ones.
                        main = doors_here[0]
                        if not open_cell(main) or len(ent) * 2 < len(doors_here):
                            continue
                        if sum(1 for p, q in N8 if open_cell((main[0] + p, main[1] + q))) < 3:
                            continue
                        left = base - set(blk)
                        lcomp, lsizes = _components({c for c in left
                                                     if max(abs(c[0] - x), abs(c[1] - y)) <= 24})
                        edge = sorted({(a + p, b + q) for a, b in blk for p, q in N8} - set(blk))
                        edge = [c for c in edge if c in lcomp and lsizes[lcomp[c]] >= 3]
                        if _detour(edge, left) >= 6:
                            continue
                        terr = {kind.get((level,) + c) for c in cells}
                        # Never off its own climate, unless it stood there already.
                        if (not all(suits(o.get("model") or "", t) for t in terr if t is not None)
                                and suits(o.get("model") or "", t0 or 0)):
                            continue
                        # Its guards stand at the door: keep that off the edge of the map.
                        if guards and ent[0] in rim:
                            continue
                        score = (r + (0 if terr == {t0} else 3 if t0 in terr else 6)
                                 + (4 if r > MAX_SHIFT else 0) + len(gone) + 2 * len(pushed)
                                 + (8 if on_way(level, blk, 1) else 0))
                        if best is not None and score >= best[0]:
                            continue
                        if not routes_kept(level, free, left, x, y, keys):
                            continue
                        best = (score, x, y, ent[0], gone, pushed)
                if best and best[0] <= r:
                    break
            return best

        def stays_shut(found):
            """No border or quest guard can be walked round after the move."""
            _, x, y, _, gone, pushed = found
            after = free | set(here)
            for j in gone:
                after.update(sh.blocked(objs[j], pos[j][0], pos[j][1]))
            after = (after & walk[level]) - set(sh.blocked(o, x, y))
            now = free - set(here)
            return all(walks_round(c, now) or not walks_round(c, after) for c in locks[level])

        best = None
        for way in ((False,), (True,), (True, True)):
            best = search(*way)
            if best and stays_shut(best):
                break
            best = None
        if not best:
            stuck.append((o["type"], o.get("model"), x0, y0, level))
            continue
        _, x, y, door, gone, pushed = best
        dropped.update(gone)
        for j, (a, b) in pushed.items():
            pos[j] = (a, b, level)
            raws[j] = patch_position(raws[j], a, b, level)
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
                return (c in walk[level] and c not in rim and c not in taken and c not in busy[level]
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

    LAST_STUCK[:] = stuck
    LAST_DEBUG.update(passages=passages, ways=ways)
    if moved:
        kept = [r for j, r in enumerate(raws) if j not in dropped]
        payload = (bytes(data[:m["objects_start"]]) + struct.pack("<I", len(kept))
                   + b"".join(kept) + bytes(data[m["body_end"]:]))
        with open(path, "wb") as f:
            f.write(h4map.wrap_gzip(payload))
    return moved
