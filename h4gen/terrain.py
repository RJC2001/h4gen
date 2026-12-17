"""Procedural terrain.

Maps are stored as an isometric grid: row ``x`` only contains columns in the
interval returned by :func:`h4map.row_ranges`.  Orthogonal neighbours in this
storage grid are the real game neighbours (verified against the installed
maps), so all generation happens directly in storage coordinates.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .h4map import WATER_TERRAIN, default_tile, row_ranges, tile_count, vertex_count

LAND_TERRAINS = (1, 2, 3, 4, 5, 6, 7, 8)

# The map editor stores one mask per terrain edge in a tile.  The masks live
# in ``transition.Transitions.h4d``; every mask set has the same 93 codes in
# the same order, so the position of a code is the id written to the map.
# Verified against the file in the retail game data.
TRANSITION_CODES = (
    33, 201, 30, 3333, 1233, 300, 3000, 1010, 212, 103, 1203, 1030, 3300,
    3102, 3023, 2310, 3, 312, 1003, 2, 2000, 21, 330, 3003, 20, 200, 121,
    3103, 3123, 2020, 31, 210, 2101, 2121, 1000, 2010, 2021, 230, 1002, 1,
    310, 302, 1200, 120, 12, 2301, 3330, 233, 1210, 3020, 23, 1012, 10,
    3303, 3310, 1202, 1230, 2031, 1212, 3120, 3012, 3033, 2001, 1033, 102,
    333, 3030, 2100, 100, 3302, 2300, 2030, 202, 3100, 3002, 123, 301, 203,
    2120, 1020, 101, 2331, 331, 303, 1023, 2330, 231, 3010, 3312, 400, 4000,
    40, 4,
)
TRANSITION_INDEX = {code: i for i, code in enumerate(TRANSITION_CODES)}

# Mask set numbers stored in maps, grouped by the kind of border:
# ``water_to_land`` (water painted over a land tile), ``land_to_water``
# (land painted over water) and ``land`` (one land terrain over another).
# Swamp, river and ice tiles use the land_to_water families even when they are
# the base, matching the installed maps.
WATER_OVER_LAND_SETS = (0, 1, 2, 3, 4)
LAND_OVER_WATER_SETS = (5, 6, 7, 8, 9)
LAND_OVER_LAND_SETS = (15, 16, 17, 18, 19)
WET_BASE_TERRAINS = (3, 9, 11)  # swamp, river, ice

# Storage-grid neighbours of a tile in the order the transition corner code
# expects: north, north-east, east, south-east, south, south-west, west,
# north-west.  The mask file numbers the corners east, south, west, north;
# the diagonal neighbours therefore sit on the matching corner and the four
# straight neighbours on the edge between two corners.  Verified against the
# transitions stored in the installed maps.
_NEIGHBOUR_OFFSETS = (
    (-1, -1), (-1, 0), (-1, 1), (0, 1),
    (1, 1), (1, 0), (1, -1), (0, -1),
)

# Drawing order at borders: a higher-priority terrain is painted over the edge
# of a lower one, exactly as the game's transition calculator evaluates them.
TERRAIN_PRIORITY = {
    0: 0,   # water
    1: 1,   # grass
    2: 2,   # rough
    3: 3,   # swamp
    4: 4,   # volcanic
    5: 5,   # snow
    6: 6,   # sand
    7: 7,   # dirt
    8: 8,   # subterranean
    9: 0,   # river behaves like water
    10: 4,  # lava is a volcanic variant
    11: 5,  # ice is a snow variant
}


def _is_waterish(terrain: int) -> bool:
    return TERRAIN_PRIORITY.get(terrain, 0) == 0

# Which surface terrain looks natural for each faction.  Derived from the
# town/terrain co-occurrence statistics of the 110 installed maps.
FACTION_TERRAIN = {
    "life": 1,      # grass
    "nature": 1,    # grass
    "order": 6,     # sand (order cities often sit on sand/grass)
    "death": 4,     # volcanic
    "chaos": 4,     # volcanic
    "might": 2,     # rough
}
UNDERGROUND_TERRAINS = (7, 8)  # subterranean, dirt


def _smooth(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


class ValueNoise:
    """Cheap deterministic 2-D value noise with a few octaves."""

    def __init__(self, rng: random.Random, size: int, step: int | None = None):
        self.step = step or max(4, size // 14)
        self.grid = max(4, size // self.step + 3)
        self.lattice = [
            [rng.random() for _ in range(self.grid)]
            for _ in range(self.grid)
        ]

    def _at(self, ix: int, iy: int) -> float:
        return self.lattice[ix % self.grid][iy % self.grid]

    def __call__(self, x: float, y: float) -> float:
        gx = x / self.step
        gy = y / self.step
        ix, iy = int(math.floor(gx)), int(math.floor(gy))
        fx, fy = _smooth(gx - ix), _smooth(gy - iy)
        a = self._at(ix, iy)
        b = self._at(ix + 1, iy)
        c = self._at(ix, iy + 1)
        d = self._at(ix + 1, iy + 1)
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _corner_code(nb: dict[str, bool]) -> int:
    """Corner code of a transition mask (east, south, west, north digits)."""
    def digit(before: bool, after: bool, diagonal: bool) -> int:
        if before and after:
            return 3
        if before:
            return 1
        if after:
            return 2
        return 4 if diagonal else 0

    east = digit(nb["ne"], nb["se"], nb["e"])
    south = digit(nb["se"], nb["sw"], nb["s"])
    west = digit(nb["sw"], nb["nw"], nb["w"])
    north = digit(nb["nw"], nb["ne"], nb["n"])
    return east * 1000 + south * 100 + west * 10 + north


def _mask_ids(code: int) -> list[int]:
    """Mask ids that together paint ``code``.

    Every mask set contains the same 93 codes, so the exact code is normally
    available.  When it is not, the editor stores one mask per covered corner;
    do the same.  Digit 4 (a diagonal-only corner) is a real code and must not
    be folded into 0, otherwise the corner is left unpainted.
    """
    index = TRANSITION_INDEX.get(code)
    if index is not None:
        return [index]
    ids = []
    for place in (1000, 100, 10, 1):
        digit = code // place % 10
        if not digit:
            continue
        corner = TRANSITION_INDEX.get(digit * place)
        if corner is not None:
            ids.append(corner)
    return ids


def _tile_hash(x: int, y: int, terrain: int) -> int:
    return (x * 73856093 ^ y * 19349663 ^ terrain * 83492791) & 0xFFFFFFFF


def _tile_transitions(grid: "TerrainMap", x: int, y: int, level: int) -> list[tuple[int, int, int, int]]:
    """Transitions the editor would store for one tile.

    A terrain is painted over this tile's edge through a mask when it has a
    higher priority than the tile's own terrain.  At a coastline both sides are
    stored: the land spills onto the water tile and the water spills onto the
    land tile, which gives the soft two-sided shore of the hand-made maps.
    Lower-priority land terrains are left to the neighbouring tile, so a border
    is stored once instead of twice.
    """
    base = grid.get(x, y, level)
    if base is None:
        return []
    base_priority = TERRAIN_PRIORITY.get(base, 0)
    covers: set[int] = set()
    for (dx, dy) in _NEIGHBOUR_OFFSETS:
        if not grid.in_bounds(x + dx, y + dy):
            continue
        other = grid.get(x + dx, y + dy, level)
        if other is None or other == base:
            continue
        if (_is_waterish(base) or _is_waterish(other)
                or TERRAIN_PRIORITY.get(other, 0) > base_priority):
            covers.add(other)
    if not covers:
        return []

    neighbours = {}
    for (dx, dy), key in zip(_NEIGHBOUR_OFFSETS, (
            "n", "ne", "e", "se", "s", "sw", "w", "nw")):
        neighbours[key] = (
            grid.get(x + dx, y + dy, level)
            if grid.in_bounds(x + dx, y + dy) else None)

    result: list[tuple[int, int, int, int]] = []
    # Lowest priority first, so the strongest terrain edge ends up on top.
    for cover in sorted(covers, key=lambda t: (TERRAIN_PRIORITY.get(t, 0), t)):
        nb = {key: value == cover for key, value in neighbours.items()}
        code = _corner_code(nb)
        if code == 0:
            continue
        if _is_waterish(base) and not _is_waterish(cover):
            group = LAND_OVER_WATER_SETS
        elif _is_waterish(cover):
            group = (LAND_OVER_WATER_SETS if base in WET_BASE_TERRAINS
                     else WATER_OVER_LAND_SETS)
        else:
            group = LAND_OVER_LAND_SETS
        for mask in _mask_ids(code):
            mask_set = group[_tile_hash(x, y, cover) % len(group)]
            result.append((cover, 0, mask, mask_set))
    return result


@dataclass
class TerrainMap:
    size: int
    levels: int
    rows: list[tuple[int, int]]
    cells: list[dict[tuple[int, int], int]] = field(default_factory=list)
    start_positions: list[tuple[int, int]] = field(default_factory=list)

    def __post_init__(self):
        if not self.cells:
            self.cells = [dict() for _ in range(self.levels)]

    # -- basic access ------------------------------------------------------
    def in_bounds(self, x: int, y: int) -> bool:
        if not (0 <= x < self.size):
            return False
        s, e = self.rows[x]
        return s <= y < e

    def get(self, x: int, y: int, level: int = 0) -> int | None:
        return self.cells[level].get((x, y))

    def set(self, x: int, y: int, level: int, terrain: int) -> None:
        if self.in_bounds(x, y):
            self.cells[level][(x, y)] = terrain

    def iter_cells(self, level: int = 0):
        for x, (s, e) in enumerate(self.rows):
            for y in range(s, e):
                yield x, y

    def is_land(self, x: int, y: int, level: int = 0) -> bool:
        t = self.get(x, y, level)
        return t is not None and t != WATER_TERRAIN

    def neighbours(self, x: int, y: int):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if self.in_bounds(x + dx, y + dy):
                yield x + dx, y + dy

    def land_cells(self, level: int = 0) -> list[tuple[int, int]]:
        return [p for p in self.iter_cells(level) if self.cells[level][p] != WATER_TERRAIN]

    # -- bulk output -------------------------------------------------------
    def ordered_tiles(self) -> list[dict]:
        out = []
        for level in range(self.levels):
            for x, (s, e) in enumerate(self.rows):
                for y in range(s, e):
                    terrain = self.cells[level].get((x, y), WATER_TERRAIN)
                    tile = default_tile(terrain)
                    tile["transitions"] = _tile_transitions(self, x, y, level)
                    out.append(tile)
        return out

    def flat_heights(self) -> bytes:
        return bytes(vertex_count(self.size, self.levels))

    def counts(self) -> dict[int, int]:
        result: dict[int, int] = {}
        for level in range(self.levels):
            for t in self.cells[level].values():
                result[t] = result.get(t, 0) + 1
        return result


def _keep_largest_component(grid: TerrainMap, level: int, rng: random.Random,
                            keep_ratio: float = 0.02) -> None:
    """Convert tiny detached land fragments to water, keeping the main mass.

    A few deliberate islands are nice; hundreds of one-tile specks are not.
    """
    land = set(grid.land_cells(level))
    if not land:
        return
    seen: set[tuple[int, int]] = set()
    components: list[list[tuple[int, int]]] = []
    for start in land:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        comp = []
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for nx, ny in grid.neighbours(x, y):
                if (nx, ny) in land and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        components.append(comp)
    components.sort(key=len, reverse=True)
    if not components:
        return
    largest = len(components[0])
    for comp in components[1:]:
        # Keep sizeable islands; turn specks and fragments into water.
        if len(comp) < max(6, largest * keep_ratio):
            for p in comp:
                grid.cells[level][p] = WATER_TERRAIN


def _prune_components(grid: TerrainMap, level: int,
                      min_size: int, keep_ratio: float) -> None:
    """Turn detached land components below a threshold into water."""
    land = set(grid.land_cells(level))
    if not land:
        return
    seen: set[tuple[int, int]] = set()
    components: list[list[tuple[int, int]]] = []
    for start in land:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        comp = []
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for nx, ny in grid.neighbours(x, y):
                if (nx, ny) in land and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        components.append(comp)
    components.sort(key=len, reverse=True)
    if not components:
        return
    largest = len(components[0])
    for comp in components[1:]:
        if len(comp) < max(min_size, largest * keep_ratio):
            for p in comp:
                grid.cells[level][p] = WATER_TERRAIN


def _clean_water(grid: TerrainMap, level: int, min_lake: int) -> None:
    """Fill tiny inland water puddles with the surrounding land terrain.

    Ocean water touches the diamond edge and is kept; only lakes smaller than
    ``min_lake`` that sit completely inside the land are removed.  One- and
    two-cell specks are always removed, even against the coast.
    """
    cells = grid.cells[level]
    water = {p for p, t in cells.items() if t == WATER_TERRAIN}
    if not water:
        return
    offsets = ((-1, -1), (-1, 0), (-1, 1), (0, -1),
               (0, 1), (1, -1), (1, 0), (1, 1))
    seen: set[tuple[int, int]] = set()
    components: list[tuple[list[tuple[int, int]], bool]] = []
    for start in water:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        comp = []
        touches_edge = False
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for dx, dy in offsets:
                if not grid.in_bounds(x + dx, y + dy):
                    touches_edge = True
                q = (x + dx, y + dy)
                if q in water and q not in seen:
                    seen.add(q)
                    stack.append(q)
        components.append((comp, touches_edge))

    for comp, touches_edge in components:
        if len(comp) <= 2 or (not touches_edge and len(comp) < min_lake):
            counts: dict[int, int] = {}
            for x, y in comp:
                for dx, dy in offsets:
                    nx, ny = x + dx, y + dy
                    t = grid.get(nx, ny, level)
                    if t is not None and t != WATER_TERRAIN:
                        counts[t] = counts.get(t, 0) + 1
            fill = max(counts, key=counts.get) if counts else 1
            for p in comp:
                cells[p] = fill


def generate_terrain(
    *,
    size: int,
    levels: int,
    water_percent: int,
    seed: int,
    water_mode: str = "normal",
    caves: bool = True,
    min_land_cells: int = 0,
) -> TerrainMap:
    """Create a connected land mass (surface) and optional cave levels.

    ``normal`` keeps one main continent; ``islands`` deliberately keeps
    several sizeable archipelagos; ``none`` forces a full land map.
    ``min_land_cells`` guarantees room for the requested towns and heroes.
    """
    rng = random.Random(seed ^ 0x5A17C3)
    rows = row_ranges(size)
    grid = TerrainMap(size=size, levels=levels, rows=rows)

    c = (size - 1) / 2.0
    radius = max(1.0, (size - 1) / 2.0)
    islands = water_mode == "islands"
    if water_mode == "none":
        water_percent = 0
    elif islands:
        # An archipelago needs enough water to separate its lobes; a 10 %
        # setting would just be one continent with a bay.
        water_percent = max(32, water_percent)

    for level in range(levels):
        cells = grid.cells[level]
        if level == 0:
            # Water is decided by low-frequency fields only.  A fine-grained
            # field here produces isolated water specks inland, which look like
            # a chequerboard once the terrain is rendered.
            base_step = max(7, size // (6 if not islands else 7))
            noise = ValueNoise(rng, size, base_step)
            noise2 = ValueNoise(rng, size, max(5, size // 12))
            values = []
            # Archipelago centres: four lobes towards the visible map corners
            # and, on wetter maps, an extra one in the middle.  Cells close to
            # a centre become land, which leaves real channels between islands
            # instead of one continent with a few lakes.
            spread = size * 0.30
            centers = []
            for base in ((c - spread, c), (c + spread, c),
                         (c, c - spread), (c, c + spread)):
                centers.append((base[0] + rng.uniform(-0.07, 0.07) * size,
                                base[1] + rng.uniform(-0.07, 0.07) * size))
            island_radius = size * rng.uniform(0.15, 0.19)
            for x, y in grid.iter_cells(level):
                a = (x - c) / radius
                b = (y - c) / radius
                edge = abs(a) + abs(b)
                if islands:
                    dists = sorted(math.hypot(x - cx, y - cy)
                                   for cx, cy in centers)
                    d1 = dists[0]
                    d2 = dists[1] if len(dists) > 1 else d1 + size
                    wobble = 0.16 * size * (noise(x, y) - 0.5)
                    channel = size * 0.10 * (0.65 + 0.6 * noise2(x, y))
                    # Land needs to be inside an island lobe and clear of the
                    # Voronoi seam between two lobes.  The seam becomes a
                    # winding channel instead of a straight cut.
                    v = min(island_radius - (d1 + wobble),
                            (d2 - d1) - channel)
                    v -= 0.10 * size * max(0.0, edge - 0.72)
                else:
                    n = 0.75 * noise(x, y) + 0.25 * noise2(x, y)
                    # Water gathers along the diamond coast.  The exponent is
                    # soft enough to keep broad bays instead of a thin border.
                    v = n - 0.55 * (edge ** 2)
                values.append((v, x, y))
            values.sort(key=lambda item: item[0])
            water_count = int(round(len(values) * max(0, min(100, water_percent)) / 100.0))
            # Keep enough land for starting towns, heroes and the object
            # network even when the percentage is set very high.  A little
            # extra is kept back because pruning removes detached fragments.
            keep = max(200, int(min_land_cells * 1.2))
            water_count = min(water_count, max(0, len(values) - keep))
            water: set[tuple[int, int]] = set()
            for _, x, y in values:
                if len(water) >= water_count:
                    break
                water.add((x, y))
            for x, y in grid.iter_cells(level):
                cells[(x, y)] = WATER_TERRAIN if (x, y) in water else 1
            # Fill tiny inland puddles so the land stays one readable surface.
            _clean_water(grid, level, min_lake=max(8, size // 10))
            if islands:
                _prune_components(grid, level, min_size=12, keep_ratio=0.0)
            else:
                _prune_components(grid, level, min_size=0, keep_ratio=2.0)
            # Pruning can remove more than planned on a very wet map.  Turn
            # the most land-like water cells back into land until the map can
            # hold the required towns and heroes.
            land_count = len(grid.land_cells(level))
            for _, x, y in reversed(values):
                if land_count >= min_land_cells:
                    break
                if cells.get((x, y)) == WATER_TERRAIN:
                    cells[(x, y)] = 1
                    land_count += 1
        else:
            # Underground: mostly open cavern, with some dirt patches.  There
            # is no meaningful "water" underground, so water terrain is used
            # only as uncarved rock/void.
            noise = ValueNoise(rng, size, max(5, size // 10))
            values = []
            for x, y in grid.iter_cells(level):
                a = (x - c) / radius
                b = (y - c) / radius
                edge = abs(a) + abs(b)
                n = noise(x, y)
                v = n - 0.85 * (edge ** 1.6)
                values.append((v, x, y))
            values.sort(key=lambda item: item[0])
            water_count = int(round(len(values) * 0.10))
            water = {(x, y) for _, x, y in values[:water_count]}
            for x, y in grid.iter_cells(level):
                if (x, y) in water:
                    cells[(x, y)] = WATER_TERRAIN
                else:
                    cells[(x, y)] = 7 if rng.random() < 0.72 else 8
            _keep_largest_component(grid, level, rng, keep_ratio=0.02)
            # Keep cave detail, but remove single-tile dirt specks.
            _smooth_biomes(grid, level, passes=2)
            _remove_isolated(grid, level, passes=4)
    return grid


def _biome_neighbours(grid: TerrainMap, x: int, y: int, level: int) -> list[int]:
    """Land terrain of all eight surrounding cells (Moore neighbourhood)."""
    out = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            if not grid.in_bounds(x + dx, y + dy):
                continue
            t = grid.get(x + dx, y + dy, level)
            if t is not None and t != WATER_TERRAIN:
                out.append(t)
    return out


def _smooth_biomes(grid: TerrainMap, level: int = 0, passes: int = 2) -> None:
    """Trim thin biome fringes with a majority filter.

    A border cell normally has three or four neighbours of its own kind, so a
    threshold of two removes one-tile tongues and specks without eroding the
    body of a region.
    """
    cells = grid.cells[level]
    for _ in range(passes):
        changes = {}
        for (x, y), terrain in list(cells.items()):
            if terrain == WATER_TERRAIN:
                continue
            neighbours = _biome_neighbours(grid, x, y, level)
            if len(neighbours) < 2:
                continue
            same = sum(1 for t in neighbours if t == terrain)
            if same <= 2:
                counts = {}
                for t in neighbours:
                    counts[t] = counts.get(t, 0) + 1
                best = max(counts, key=lambda t: (counts[t], -t))
                if best != terrain:
                    changes[(x, y)] = best
        if not changes:
            break
        cells.update(changes)


def _merge_small_biomes(grid: TerrainMap, level: int = 0, min_size: int = 10) -> None:
    """Recolour tiny connected biome patches to the surrounding terrain."""
    cells = grid.cells[level]
    land = set(grid.land_cells(level))
    seen: set[tuple[int, int]] = set()
    components: list[list[tuple[int, int]]] = []
    for start in land:
        if start in seen:
            continue
        terrain = cells[start]
        stack = [start]
        seen.add(start)
        comp = []
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for nx, ny in grid.neighbours(x, y):
                if (nx, ny) in land and (nx, ny) not in seen and cells[(nx, ny)] == terrain:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        components.append(comp)
    for comp in components:
        if len(comp) >= min_size:
            continue
        counts = {}
        for x, y in comp:
            for t in _biome_neighbours(grid, x, y, level):
                if t != cells[(x, y)]:
                    counts[t] = counts.get(t, 0) + 1
        if counts:
            best = max(counts, key=lambda t: counts[t])
            for p in comp:
                cells[p] = best


def _remove_isolated(grid: TerrainMap, level: int = 0, passes: int = 4) -> None:
    """Final pass: no land tile may differ from every orthogonal neighbour."""
    cells = grid.cells[level]
    for _ in range(passes):
        changes = {}
        for (x, y), terrain in cells.items():
            if terrain == WATER_TERRAIN:
                continue
            neighbours = _biome_neighbours(grid, x, y, level)
            if not neighbours or any(t == terrain for t in neighbours):
                continue
            counts: dict[int, int] = {}
            for t in neighbours:
                counts[t] = counts.get(t, 0) + 1
            changes[(x, y)] = max(counts, key=lambda t: (counts[t], -t))
        if not changes:
            break
        cells.update(changes)


# Surface terrain types used for the organic biome field.  Grass dominates;
# the remaining types grow as irregular blobs instead of wedges.  Terrain 8
# (subterranean) and 9/12 (river/special) are not surface ground and would
# render as black or broken ground on an outdoor map.
BIOME_TYPES = (1, 2, 3, 4, 5, 6, 7, 11)
BIOME_BIAS = {1: 0.20, 2: 0.06, 3: -0.05, 4: -0.10, 5: -0.07, 6: -0.02, 7: 0.04, 11: -0.12}

# Terrains that can touch without a hard seam.  When two regions meet, the
# border is sprinkled with the partner type, which is how hand-made maps avoid
# a single-pixel colour line between climates.
BIOME_COMPATIBLE = {
    1: (1, 2, 7),
    2: (2, 1, 5, 7),
    3: (3, 1, 7),
    4: (4, 7, 2),
    5: (5, 11, 2),
    6: (6, 2, 1),
    7: (7, 1, 2, 6),
    11: (11, 5),
}


def _compatible_terrain(terrain: int, value: float) -> int:
    options = BIOME_COMPATIBLE.get(terrain)
    if not options or len(options) == 1:
        return terrain
    index = int(value * len(options)) % len(options)
    return options[index]


def paint_biomes(
    grid: TerrainMap,
    *,
    player_terrains: dict[int, int],
    start_positions: dict[int, tuple[int, int]],
    seed: int,
    level: int = 0,
) -> None:
    """Assign land terrain using overlapping coherent noise fields.

    Every terrain type owns one low-frequency field; the strongest field wins
    each cell.  Because each field is smooth, regions are organic blobs with
    interlocking edges rather than straight sectors.  A majority filter then
    removes thin fringes, and a player's faction terrain is blended around its
    start with a noise-warped radius.
    """
    rng = random.Random(seed ^ 0xB10E5)
    cells = grid.cells[level]
    land = grid.land_cells(level)
    if not land:
        return

    size = grid.size
    # Each map emphasises a different set of terrains, so consecutive maps do
    # not all look like the same three biomes.  Grass stays common, and every
    # map uses at least six of the eight surface terrains.
    active = [1] + rng.sample([t for t in BIOME_TYPES if t != 1],
                              rng.randint(5, len(BIOME_TYPES) - 1))
    biases = {t: rng.uniform(-0.16, 0.16) for t in BIOME_TYPES}
    biases[1] = biases.get(1, 0.0) + 0.18
    # Big, calm fields.  Fine steps give many tiny border lobes, which read as
    # a chequerboard once the map is rendered; hand-made maps use broad regions.
    step = max(9, size // rng.randint(4, 6))
    fields = {t: ValueNoise(rng, size, step) for t in active}
    detail = ValueNoise(rng, size, max(5, size // 14))
    variant = ValueNoise(rng, size, max(7, size // 6))
    warp = ValueNoise(rng, size, max(8, size // 6))

    for x, y in land:
        best_terrain = 1
        best_score = -1e9
        for terrain in active:
            score = fields[terrain](x, y) + biases.get(terrain, 0.0)
            score += 0.05 * detail(x + terrain * 17, y - terrain * 11)
            if score > best_score:
                best_score = score
                best_terrain = terrain
        cells[(x, y)] = best_terrain

    # Player faction terrain: one solid, warped patch around each start.  Near
    # the rim a single compatible terrain may take over in broad lobes, so the
    # border blends without turning into per-cell noise.
    for color, terrain in player_terrains.items():
        pos = start_positions.get(color)
        if not pos:
            continue
        sx, sy = float(pos[0]), float(pos[1])
        radius = size * 0.18
        for x, y in land:
            d = math.hypot(x - sx, y - sy)
            local = radius * (0.70 + 0.60 * warp(x, y))
            if d < local:
                if d > local * 0.62:
                    variant_terrain = _compatible_terrain(terrain, variant(x, y))
                    cells[(x, y)] = variant_terrain
                else:
                    cells[(x, y)] = terrain

    _smooth_biomes(grid, level, passes=4)
    _merge_small_biomes(grid, level, min_size=max(20, len(land) // 150))
    _smooth_biomes(grid, level, passes=3)
    _remove_isolated(grid, level, passes=6)
