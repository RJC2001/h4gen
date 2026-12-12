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
                    out.append(default_tile(terrain))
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


def generate_terrain(
    *,
    size: int,
    levels: int,
    water_percent: int,
    seed: int,
    caves: bool = True,
) -> TerrainMap:
    """Create a connected land mass (surface) and optional cave levels."""
    rng = random.Random(seed ^ 0x5A17C3)
    rows = row_ranges(size)
    grid = TerrainMap(size=size, levels=levels, rows=rows)

    c = (size - 1) / 2.0
    radius = max(1.0, (size - 1) / 2.0)

    for level in range(levels):
        cells = grid.cells[level]
        if level == 0:
            noise = ValueNoise(rng, size, max(4, size // 12))
            noise2 = ValueNoise(rng, size, max(2, size // 32))
            values = []
            for x, y in grid.iter_cells(level):
                a = (x - c) / radius
                b = (y - c) / radius
                edge = abs(a) + abs(b)
                n = 0.72 * noise(x, y) + 0.28 * noise2(x, y)
                # Lower near the diamond edge, but let some land reach it.
                v = n - 0.45 * (edge ** 2)
                values.append((v, x, y))
            values.sort(key=lambda item: item[0])
            water_count = int(round(len(values) * max(0, min(100, water_percent)) / 100.0))
            water = set()
            for _, x, y in values[:water_count]:
                water.add((x, y))
            for x, y in grid.iter_cells(level):
                cells[(x, y)] = WATER_TERRAIN if (x, y) in water else 1
            _keep_largest_component(grid, level, rng, keep_ratio=0.015)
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
    """Remove single-tile biome specks with a majority filter."""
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
            if same <= 1:
                counts = {}
                for t in neighbours:
                    counts[t] = counts.get(t, 0) + 1
                best = max(counts, key=lambda t: (counts[t], -t))
                if best != terrain:
                    changes[(x, y)] = best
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
# the remaining types grow as irregular blobs instead of wedges.
BIOME_TYPES = (1, 2, 3, 4, 5, 6, 8)
BIOME_BIAS = {1: 0.20, 2: 0.06, 3: -0.05, 4: -0.10, 5: -0.07, 6: -0.02, 8: 0.0}

# Terrains that can touch without a hard seam.  When two regions meet, the
# border is sprinkled with the partner type, which is how hand-made maps avoid
# a single-pixel colour line between climates.
BIOME_COMPATIBLE = {
    1: (1, 2, 8),
    2: (2, 1, 5, 8),
    3: (3, 8, 1),
    4: (4, 8, 2),
    5: (5, 2, 1),
    6: (6, 2, 1),
    8: (8, 1, 2),
}


def _compatible_terrain(terrain: int, value: float) -> int:
    options = BIOME_COMPATIBLE.get(terrain)
    if not options or len(options) == 1:
        return terrain
    index = int(value * len(options)) % len(options)
    return options[index]


def _blend_biome_edges(grid: TerrainMap, level: int, mix: ValueNoise,
                       passes: int = 2) -> None:
    """Mix compatible terrains across region borders."""
    cells = grid.cells[level]
    for _ in range(passes):
        changes = {}
        for (x, y), terrain in list(cells.items()):
            if terrain == WATER_TERRAIN:
                continue
            partners = set(BIOME_COMPATIBLE.get(terrain, (terrain,))) - {terrain}
            if not partners:
                continue
            neighbour_counts: dict[int, int] = {}
            for t in _biome_neighbours(grid, x, y, level):
                if t in partners:
                    neighbour_counts[t] = neighbour_counts.get(t, 0) + 1
            if not neighbour_counts or mix(x, y) < 0.58:
                continue
            best = max(neighbour_counts, key=lambda t: neighbour_counts[t])
            if neighbour_counts[best] >= 2:
                changes[(x, y)] = best
        if not changes:
            break
        cells.update(changes)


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
    interlocking edges rather than straight sectors.  Compatible neighbours
    are then mixed along the borders, and a player's faction terrain is
    blended around its start with a noise-warped radius.
    """
    rng = random.Random(seed ^ 0xB10E5)
    cells = grid.cells[level]
    land = grid.land_cells(level)
    if not land:
        return

    size = grid.size
    step = max(6, size // 7)
    fields = {t: ValueNoise(rng, size, step) for t in BIOME_TYPES}
    detail = ValueNoise(rng, size, max(3, size // 20))
    mix = ValueNoise(rng, size, max(3, size // 18))
    warp = ValueNoise(rng, size, max(8, size // 6))

    for x, y in land:
        best_terrain = 1
        best_score = -1e9
        for terrain in BIOME_TYPES:
            score = fields[terrain](x, y) + BIOME_BIAS.get(terrain, 0.0)
            score += 0.06 * detail(x + terrain * 17, y - terrain * 11)
            if score > best_score:
                best_score = score
                best_terrain = terrain
        cells[(x, y)] = best_terrain

    # Player faction terrain: a soft, warped patch around each start.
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
                variant = _compatible_terrain(terrain, mix(x, y))
                cells[(x, y)] = variant if d > local * 0.62 else terrain

    _blend_biome_edges(grid, level, mix, passes=2)
    _smooth_biomes(grid, level, passes=3)
    _merge_small_biomes(grid, level, min_size=max(12, len(land) // 300))
    _smooth_biomes(grid, level, passes=2)
    _remove_isolated(grid, level, passes=6)
