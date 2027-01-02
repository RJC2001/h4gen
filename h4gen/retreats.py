"""Places nobody walks to: only a monolith leads there.

A ring of mountains, a yard behind walls with towers at its corners, an islet
or a hole in the rock of the caves.  Inside lies something worth the way.  A
two-way monolith leads there and back, or a one-way one leads in and another
of its own colour leads out again.
"""

from __future__ import annotations

import math
import struct

from . import extras
from .placement import TOP_ROWS, Placed
from .sailing import seas
from .world import DEEP_WATER, WATER, Zone, _components

# How many there are to look for, by the size of the map.
RETREATS = {76: (0, 1), 152: (1, 3), 228: (2, 4), 304: (3, 5)}
FROM_HOME = 22          # tiles between one of them and the start of any player
ONE_WAY = 0.4           # how often two one-way pairs lead there and back


def retreats(b, zones, caves) -> int:
    rng, w = b.rng, b.world
    lands = [z for z in zones if z.cells and z.kind == "neutral"]
    holes = [z for z in caves if z.cells]
    if not lands and not holes:
        return 0
    wanted = rng.randint(*RETREATS.get(b.rc.size, (1, 3)))
    kinds = ["mountains", "walls"] if lands else []
    if lands and not w.dark[0] and b.rc.water in ("normal", "islands") and b.rc.water_percent > 0:
        kinds.append("islet")
    if holes:
        kinds.append("cave")
    made, turn = 0, []
    for _ in range(wanted * 4):
        if made >= wanted:
            break
        turn = turn or rng.sample(kinds, len(kinds))       # all kinds before one comes again
        if _retreat(b, turn.pop(), lands, holes):
            made += 1
    return made


def _far(b, c, level: int) -> bool:
    return all(lv != level or b.world.tile_distance(c, (x, y)) >= FROM_HOME for x, y, lv in b.starts)


def _blob(b, c, size: float) -> set:
    turn = b.rng.uniform(0, 2 * math.pi)
    return {(c[0] + dx, c[1] + dy) for dx in range(-8, 9) for dy in range(-8, 9)
            if math.hypot(dx, dy) <= size * (1 + 0.16 * math.sin(2 * math.atan2(dy, dx) + turn))}


def _round(cells: set, steps: int) -> set:
    return {(x + dx, y + dy) for x, y in cells for dx in range(-steps, steps + 1)
            for dy in range(-steps, steps + 1)} - cells


def _spot(b, kind: str, lands, holes):
    """``(level, inside, ring, zone it is cut out of)``."""
    w, occ, rng = b.world, b.occ, b.rng
    if kind == "cave":
        rock = w.rock[1]
        pool = [c for c in w.cells if rock[c] and c not in w.rim]
        for c in rng.sample(pool, min(250, len(pool))):
            inside = _blob(b, c, rng.uniform(3.6, 4.8))
            if all(q in w.cell_set and rock[q] and q not in w.rim for q in inside | _round(inside, 2)):
                return 1, inside, set(), None
        return None
    if kind == "islet":
        sea = seas({c for c in w.cells if w.is_water(0, c)})
        pool = sorted(sea[0]) if sea else []
        for c in rng.sample(pool, min(250, len(pool))):
            inside = _blob(b, c, rng.uniform(3.4, 4.4))
            if all(q in sea[0] and q not in w.rim and w.row(q) >= TOP_ROWS and q not in occ.used[0]
                   and q not in occ.keep[0] for q in inside | _round(inside, 3)) and _far(b, c, 0):
                return 0, inside, set(), None
        return None
    for z in rng.sample(lands, len(lands)):
        cells = set(b.zone_cells(z))
        free = {c for c in cells if w.is_open(0, c) and w.is_firm(0, c) and c not in w.rim and w.row(c) >= TOP_ROWS
                and c not in occ.used[0] and c not in occ.keep[0] and c not in occ.blocked[0]
                and c not in b.sealed}
        if len(free) < 220:
            continue
        rest = {c for c in cells if w.is_open(0, c) and c not in occ.blocked[0]}
        whole = len(_components(rest))
        for c in rng.sample(sorted(free), min(60, len(free))):
            if kind == "walls":
                a, d = rng.randint(6, 8), rng.randint(6, 8)
                inside = {(c[0] + i, c[1] + j) for i in range(a) for j in range(d)}
                ring = _round(inside, 1)
            else:
                inside = _blob(b, c, rng.uniform(3.4, 4.4))
                ring = _round(inside, 2)
            if (not inside | ring <= free or not _far(b, c, 0)
                    or len(inside | ring) > 0.45 * len(rest)
                    or len(_components(rest - inside - ring)) > whole):
                continue
            return 0, inside, ring, z
    return None


def _retreat(b, kind: str, lands, holes) -> bool:
    w, occ, rng = b.world, b.occ, b.rng
    found = _spot(b, kind, lands, holes)
    if found is None:
        return False
    lv, inside, ring, host = found
    middle = min(inside, key=lambda c: (sum(w.tile_distance(c, q) for q in inside), c))
    near = host or min(holes if lv else lands,
                       key=lambda z: w.tile_distance(z.core or z.cells[0], middle))
    before = {c: (w.terrain[lv][c], w.rock[lv][c], w.zone_of[lv].get(c)) for c in inside | ring}
    ground = w.terrain[lv][near.core or near.cells[0]]
    for c in inside:
        w.zone_of[lv][c] = len(w.zones)
        if kind in ("cave", "islet"):
            w.rock[lv][c] = 0
            w.terrain[lv][c] = ground
    shallow = {}
    if kind == "islet":
        for c in _round(inside, 2):
            shallow[c] = w.terrain[0][c]
            w.terrain[0][c] = WATER if min(math.dist(c, q) for q in inside) < 2.6 else DEEP_WATER
    if kind == "mountains":
        w.border[lv] |= ring
    gone = inside | ring
    if host is not None:
        host.cells = [c for c in host.cells if c not in gone]
        b._zone_sets.pop(host.index, None)
    zone = Zone(len(w.zones), lv, "retreat", w.visual[middle], biome=near.biome, richness=3,
                cells=sorted(inside), core=middle)
    w.zones.append(zone)
    built = _walls(b, ring, lv) if kind == "walls" else []      # first, or a monolith opens on the wall
    if _way_in(b, zone, holes if lv else lands):
        _fill(b, zone)
        return True
    # No room for the monoliths: as if nothing had been there.
    if built:
        gone_walls = {id(p) for p in built}
        occ.objects[:] = [p for p in occ.objects if id(p) not in gone_walls]
        occ.blocked[lv] -= ring
        occ.decor[lv] -= ring
    w.zones.pop()
    b._nets.pop(zone.index, None)
    b._zone_sets.pop(zone.index, None)
    w.border[lv] -= ring if kind == "mountains" else set()
    for c, (terrain, rock, owner) in before.items():
        w.terrain[lv][c], w.rock[lv][c] = terrain, rock
        occ.keep[lv].discard(c)
        if owner is None:
            w.zone_of[lv].pop(c, None)
        else:
            w.zone_of[lv][c] = owner
    w.terrain[0].update(shallow)
    if host is not None:
        host.cells = [*host.cells, *sorted(gone)]
        b._zone_sets.pop(host.index, None)
    return False


def _way_in(b, zone, lands) -> bool:
    """The monoliths outside and inside; whatever stands outside is guarded."""
    rng, done = b.rng, []

    def out(tmpl, guarded: bool):
        for z in rng.sample(lands, len(lands))[:4]:
            p = b.place(tmpl, z, guarded=guarded)
            if p and extras._by_home(b, p):
                b.remove(p)
                p = None
            if p:
                done.append(p)
                return p
        return None

    def inside(tmpl):
        p = b.place(tmpl, zone)
        if p:
            done.append(p)
        return p

    def models(type_, n):
        return [t for t in b.cat.of_type(type_) if (t.major or "") == str(n)]

    def both_ways():
        for n in rng.sample(range(1, 7), 6):
            pool = models("gateway", n)
            if pool and (True, n) not in b.networks:
                a, c = out(pool[0], True), inside(pool[0])
                if a and c:
                    b.networks.add((True, n))
                    b.gateways.append({p.access for p in (a, c) if p.level == 0})
                    b.guard(a, b.way_guard)
                    return True
                return False
        return False

    def one_way():
        free = [n for n in range(1, 7) if (False, n) not in b.networks
                and models("teleporter_entrance", n) and models("teleporter_exit", n)]
        if len(free) < 2:
            return False
        n, m = rng.sample(free, 2)
        enter, leave = (rng.choice(models("teleporter_entrance", k)) for k in (n, m))
        end, back = (rng.choice(models("teleporter_exit", k)) for k in (n, m))
        a, c, d, e = out(enter, True), inside(end), inside(leave), out(back, False)
        if not (a and c and d and e):
            return False
        b.networks |= {(False, n), (False, m)}
        if zone.level == 0:
            b.gateways += [{a.access, c.access}, {d.access, e.access}]
        b.guard(a, b.way_guard)
        return True

    for way in ((one_way, both_ways) if rng.random() < ONE_WAY else (both_ways, one_way)):
        if way():
            return True
        for p in done:
            b.remove(p)
        done.clear()
    return False


def _walls(b, ring: set, lv: int) -> list:
    """A wall all round with a tower at every corner; the pieces of it."""
    built = []
    w, occ = b.world, b.occ
    walls = {t.model.lower(): t for t in b.cat.of_type("decorative") if t.model.lower().startswith("walls.")}
    c = min(ring)
    style = "evil" if w.terrain[lv][c][0] in extras.EVIL_GROUND else "regular"
    xs, ys = [x for x, _ in ring], [y for _, y in ring]
    for c in sorted(ring):
        side, end = c[0] in (min(xs), max(xs)), c[1] in (min(ys), max(ys))
        t = walls[f"walls.{style}.{'03' if side and end else '01' if side else '02'}"]
        built.append(Placed(struct.pack("<iii", *c, lv) + t.raw[12:], "decorative", t.model,
                                  *c, lv, None, [c], [c], decor=True))
        occ.blocked[lv].add(c)
        occ.decor[lv].add(c)
    occ.objects += built
    return built


def _fill(b, zone) -> None:
    """One thing worth the way, held by somebody, and smaller ones around it."""
    rng = b.rng

    def lay(tmpl, level: int = 0, value: float = 1.0):
        p = b.place(tmpl, zone) if tmpl is not None else None
        if p and level:
            b.guard(p, level, value=value)
        return p

    prizes = ["artifact", "artifact", "bank", "dwelling"]
    rng.shuffle(prizes)
    for prize in prizes:
        if prize == "artifact":
            grade = rng.choices(("minor", "major", "relic"), (4, 5, 1))[0]
            tmpl = b.artifact(grade)
            raw = extras.with_spell(b, tmpl) if tmpl is not None and tmpl.type == "artifact" else None
            p = b.place(tmpl, zone, raw=raw)
            if p:
                b.guard(p, 3)
        elif prize == "bank":
            p = lay(b.pick(("creature_bank",), zone=zone))
        else:
            level = rng.choice((3, 4))
            p = lay(b.dwelling(level, random_kind=False, zone=zone), level)
        if p:
            break
    todo = [("treasure",), ("treasure",), ("material_pile", "random_material_pile"),
            ("material_pile", "random_material_pile"), tuple(b.visitables)]
    for types in rng.sample(todo, rng.randint(3, 5)):
        lay(b.pick(types, zone=zone))
