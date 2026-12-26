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


def _circle(count: int, start: float, radius: float) -> list[tuple[float, float]]:
    """Equal steps round the middle, clockwise from ``start`` degrees (0 is up)."""
    turns = [math.radians(start + 360.0 * i / count) for i in range(count)]
    return [(0.5 + radius * math.sin(a), 0.5 - radius * math.cos(a)) for a in turns]


# Starts on the sides of a square: ``(across, down)`` from its middle, 1 is a side.
_FRAME = {
    3: ((0, -1), (1, 1), (-1, 1)),
    4: ((-1, -1), (1, -1), (1, 1), (-1, 1)),
    5: ((0, -1), (1, -0.3), (0.65, 1), (-0.65, 1), (-1, -0.3)),
    6: ((-1, -1), (1, -1), (1, 0), (1, 1), (-1, 1), (-1, 0)),
}


def _square(count: int, half: float, turned: bool = False) -> list[tuple[float, float]]:
    """Starts on the sides of a square; ``turned`` stands on its head, or on
    its side with six."""
    spots = _FRAME[count]
    if turned:
        spots = [(y, x) if count == 6 else (x, -y) for x, y in spots]
    return [(0.5 + half * x, 0.5 + half * y) for x, y in spots]


# Two players face each other: ``(across, down)`` from the middle to the first.
_DUELS = {
    "diamond": (-0.19, 0), "plus": (-0.30, 0), "edges": (-0.42, 0),
    "circle": (-0.19, -0.19), "corners": (-0.31, -0.31), "cross": (-0.41, -0.41),
    "square": (0.23, -0.23), "pairs": (0.32, -0.32), "ring": (0.40, -0.40),
    "star": (0, -0.21), "lines": (0, -0.31), "clock": (0, -0.41),
}


def visual_anchors(template: str, count: int,
                   rng: random.Random) -> list[tuple[float, float]]:
    """Return ``count`` desired start positions in visual square coordinates.

    Every template but the scattered one is a regular figure with any number of
    players: one half of the map mirrors the other.
    """
    if count <= 0:
        return []
    if template == "scattered":
        # Random starts, spread out: each new start is the best of many random
        # candidates (farthest from the others and from the map edge).
        points: list[tuple[float, float]] = []
        for _ in range(count):
            best, best_d = None, -1.0
            for _ in range(60):
                p = (rng.uniform(0.14, 0.86), rng.uniform(0.14, 0.86))
                d = min([math.dist(p, q) for q in points] or [1.0])
                if d > best_d:
                    best, best_d = p, d
            points.append(best)
        return points
    if count == 1:
        return [(0.5, 0.2)]
    if count == 2:
        x, y = _DUELS.get(template, _DUELS["corners"])
        return [(0.5 + x, 0.5 + y), (0.5 - x, 0.5 - y)]
    flat = 180.0 / count                   # a side on top instead of a corner
    if template == "diamond":
        return _circle(count, 0, 0.20)
    if template == "circle":
        return _circle(count, flat, 0.28)
    if template == "plus":
        return _circle(count, 0, 0.32)
    if template == "edges":
        return _circle(count, 0, 0.43)
    if template == "ring":
        if count == 4:                     # two on the left, two on the right
            return [(0.10, 0.36), (0.90, 0.36), (0.90, 0.64), (0.10, 0.64)]
        return _circle(count, flat, 0.43)
    if template == "square":
        return _square(count, 0.26, turned=True)
    if template == "cross":
        return _square(count, 0.41)
    if template == "star":
        if count % 2:                      # lying on its side
            return _circle(count, 90, 0.36)
        # Points far out and close in by turns.
        far, near = _circle(count // 2, 0, 0.42), _circle(count // 2, 360.0 / count, 0.18)
        return [p for pair in zip(far, near) for p in pair]
    if template == "lines":
        # Two facing lines: players alternate between the top and bottom edge.
        points = []
        for row, n in enumerate(((count + 1) // 2, count // 2)):
            wide = 0.6 if n > 2 else 0.4
            points.append([(0.5 + (wide * k / (n - 1) - wide / 2 if n > 1 else 0), (0.15, 0.85)[row])
                           for k in range(n)])
        return [points[i % 2][i // 2] for i in range(count)]
    if template == "pairs":
        # Neighbours in pairs around the map, every start equally far from
        # the centre; good for two-player teams.  An odd one is at the top.
        groups = (count + 1) // 2
        first = 360.0 / groups if count % 2 else 0
        points = [p for g in range(count // 2) for side in (-18, 18)
                  for p in _circle(1, first + 360.0 * g / groups + side, 0.38)]
        return points + (_circle(1, 0, 0.38) if count % 2 else [])
    if template == "clock":
        # The hours of a clock: twelve, two, four, six, eight and ten.
        hours = {3: (12, 4, 8), 4: (2, 4, 8, 10), 5: (12, 2, 4, 8, 10)}.get(count, (12, 2, 4, 6, 8, 10))
        return [_circle(1, 30.0 * h, 0.38)[0] for h in hours]
    return _square(count, 0.33)            # corners, random and unknown values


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
