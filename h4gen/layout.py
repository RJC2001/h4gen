"""Start-position templates.

The game displays the map as a square, while the file stores it on a rotated
isometric grid.  Templates are therefore authored in *visual* square
coordinates ``(u, v)`` in ``0..1`` and converted to storage coordinates only
when the map is generated.  This keeps the gallery and the template editor in
the same orientation as the game.
"""

from __future__ import annotations

import math
import random

from .terrain import TerrainMap


def storage_to_visual(x: float, y: float, size: int) -> tuple[float, float]:
    """Map a storage cell to normalized visual square coordinates."""
    c = (size - 1) / 2.0
    return ((y - c) - (x - c)) / size + 0.5, ((x - c) + (y - c)) / size + 0.5


def visual_to_storage(u: float, v: float, size: int) -> tuple[float, float]:
    """Map normalized visual square coordinates to storage cell coordinates."""
    c = (size - 1) / 2.0
    a = (float(u) - 0.5) * size
    b = (float(v) - 0.5) * size
    return c + (b - a) / 2.0, c + (b + a) / 2.0


def visual_anchors(template: str, count: int,
                   rng: random.Random) -> list[tuple[float, float]]:
    """Return ``count`` desired start positions in visual square coordinates."""
    if count <= 0:
        return []
    if template == "scattered":
        points: list[tuple[float, float]] = []
        attempts = 0
        while len(points) < count and attempts < count * 400:
            attempts += 1
            p = (rng.uniform(0.12, 0.88), rng.uniform(0.12, 0.88))
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= 0.09 ** 2
                   for q in points):
                points.append(p)
        return points[:count]
    if template == "symmetric_random":
        base = max(1, (count + 1) // 2)
        points = [(rng.uniform(0.18, 0.82), rng.uniform(0.18, 0.82))
                  for _ in range(base)]
        for i in range(count - len(points)):
            x, y = points[i % base]
            points.append((1.0 - x, 1.0 - y))
        return points[:count]
    if template == "corners":
        offset, ring = math.pi / 4, 0.30
    elif template == "plus":
        offset, ring = 0.0, 0.30
    elif template == "circle":
        offset, ring = math.pi / 8, 0.25
    elif template == "diagonals":
        offset, ring = math.pi / 4, 0.20
    else:  # random and unknown values
        offset, ring = math.pi / 4, 0.28
    points = []
    for i in range(count):
        angle = offset + 2.0 * math.pi * i / count
        ux, uy = math.cos(angle), math.sin(angle)
        scale = ring / max(abs(ux), abs(uy), 1e-6)
        points.append((0.5 + ux * scale, 0.5 + uy * scale))
    return points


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
    for p in candidates[: max(400, len(candidates) // 3)]:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= min_dist ** 2
               for q in occupied):
            return p
    return None


def _spread_on_land(grid: TerrainMap, count: int, rng: random.Random,
                    min_dist: float, level: int = 0) -> list[tuple[int, int]]:
    land = grid.land_cells(level)
    if not land:
        return []
    result: list[tuple[int, int]] = []
    attempts = 0
    while len(result) < count and attempts < len(land) * 3:
        attempts += 1
        p = rng.choice(land)
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= min_dist ** 2
               for q in result):
            result.append(p)
    if len(result) < count:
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
    """Choose storage cells for player starts.

    ``custom`` entries are normalized visual ``(u, v)`` positions.  Anchors are
    snapped to the nearest land cell with the requested separation.
    """
    if count <= 0:
        return []
    rng = random.Random(seed ^ 0xA11A7)
    if min_distance is None:
        min_distance = max(10, int(grid.size * 0.17))
    min_distance = int(min_distance)

    if custom:
        anchors = [(float(u), float(v)) for u, v in custom[:count]]
    else:
        anchors = visual_anchors(template, count, rng)

    occupied: list[tuple[int, int]] = []
    for u, v in anchors[:count]:
        sx, sy = visual_to_storage(u, v, grid.size)
        p = _nearest_land(grid, sx, sy, occupied, min_distance, level)
        if p is None:
            p = _nearest_land(grid, sx, sy, occupied, min_distance * 0.5, level)
        if p is None:
            p = _nearest_land(grid, sx, sy, occupied, 0, level)
        if p is not None:
            occupied.append(p)
    if len(occupied) < count:
        occupied.extend(_spread_on_land(grid, count - len(occupied), rng,
                                        max(4, min_distance // 2), level))
    return occupied[:count]


def pair_distance(a: tuple[int, int], b: tuple[int, int]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])
