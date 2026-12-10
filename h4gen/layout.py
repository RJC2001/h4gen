"""Start-position templates.

Positions are chosen on the actual land mass, so a template only decides the
*desired* anchor points; the final tile is snapped to the nearest walkable
cell.  Distances use the isometric storage plane, which matches how the game
lays the map out.
"""

from __future__ import annotations

import math
import random

from .terrain import TerrainMap


def _nearest_land(grid: TerrainMap, x: float, y: float,
                  occupied: list[tuple[int, int]], min_dist: float,
                  level: int = 0) -> tuple[int, int] | None:
    land = set(grid.land_cells(level))
    if not land:
        return None
    candidates = sorted(
        land,
        key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2,
    )
    for p in candidates[: max(400, len(candidates) // 4)]:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= min_dist ** 2 for q in occupied):
            return p
    return None


def _spread_on_land(grid: TerrainMap, count: int, rng: random.Random,
                    min_dist: float, level: int = 0) -> list[tuple[int, int]]:
    land = grid.land_cells(level)
    if not land:
        return []
    # Prefer a few random anchors, then greedily extend for good separation.
    result: list[tuple[int, int]] = []
    attempts = 0
    while len(result) < count and attempts < len(land) * 3:
        attempts += 1
        p = rng.choice(land)
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= min_dist ** 2 for q in result):
            result.append(p)
    if len(result) < count:
        # Relax the constraint rather than failing outright.
        for p in land:
            if p not in result:
                result.append(p)
            if len(result) >= count:
                break
    return result[:count]


def choose_start_positions(
    grid: TerrainMap,
    count: int,
    *,
    template: str,
    seed: int,
    custom: list[tuple[int, int]] | None = None,
    min_distance: int | None = None,
    level: int = 0,
) -> list[tuple[int, int]]:
    if count <= 0:
        return []
    if custom:
        result = []
        for x, y in custom[:count]:
            p = _nearest_land(grid, x, y, result,
                              min_distance or max(6, grid.size // 12), level)
            if p:
                result.append(p)
        while len(result) < count:
            extra = _spread_on_land(grid, count - len(result), random.Random(seed + len(result)),
                                    min_distance or max(6, grid.size // 12), level)
            result.extend(extra)
        return result[:count]

    rng = random.Random(seed ^ 0xA11A7)
    c = (grid.size - 1) / 2.0
    radius = (grid.size - 1) / 2.0
    if min_distance is None:
        # Keep starts at least a couple of turns apart.  On a 76 map this is
        # roughly 13 tiles; larger maps scale up.
        min_distance = max(10, int(grid.size * 0.17))
    min_distance = int(min_distance)

    if template == "scattered":
        return _spread_on_land(grid, count, rng, min_distance, level)

    anchors: list[tuple[float, float]] = []
    if template in ("corners", "diagonals"):
        # corners = diamond vertices; diagonals = the other 45-degree axes.
        offset = math.pi / 4 if template == "corners" else 0.0
        ring = radius * 0.78
        for i in range(count):
            a = offset + (2 * math.pi * i / count)
            # The diamond is an L1 ball; convert a direction to its edge.
            ux, uy = math.cos(a), math.sin(a)
            scale = ring / max(abs(ux) + abs(uy), 1e-6)
            anchors.append((c + ux * scale, c + uy * scale))
    elif template == "plus":
        # Four side positions, or evenly spaced points for other counts.
        ring = radius * 0.60
        for i in range(count):
            a = (2 * math.pi * i / count) + math.pi / 4
            ux, uy = math.cos(a), math.sin(a)
            scale = ring / max(abs(ux) + abs(uy), 1e-6)
            anchors.append((c + ux * scale, c + uy * scale))
    elif template == "circle":
        ring = radius * 0.56
        for i in range(count):
            a = (2 * math.pi * i / count) + math.pi / 8
            anchors.append((c + math.cos(a) * ring, c + math.sin(a) * ring))
    else:  # symmetric_random and any unknown value
        base = max(1, (count + 1) // 2)
        for i in range(base):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(radius * 0.35, radius * 0.80)
            anchors.append((c + math.cos(a) * r, c + math.sin(a) * r))
        # Mirror the base points through the centre.
        while len(anchors) < count:
            x, y = anchors[len(anchors) - base]
            anchors.append((2 * c - x, 2 * c - y))

    occupied: list[tuple[int, int]] = []
    for ax, ay in anchors[:count]:
        p = _nearest_land(grid, ax, ay, occupied, min_distance, level)
        if p is None:
            p = _nearest_land(grid, ax, ay, occupied, min_distance * 0.5, level)
        if p is None:
            p = _nearest_land(grid, ax, ay, occupied, 0, level)
        if p is not None:
            occupied.append(p)
    if len(occupied) < count:
        occupied.extend(_spread_on_land(grid, count - len(occupied), rng,
                                        max(4, min_distance // 2), level))
    return occupied[:count]


def pair_distance(a: tuple[int, int], b: tuple[int, int]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])
