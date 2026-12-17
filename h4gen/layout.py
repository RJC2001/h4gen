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
    if template == "symmetric_random":
        base = max(1, (count + 1) // 2)
        points = [(rng.uniform(0.18, 0.82), rng.uniform(0.18, 0.82))
                  for _ in range(base)]
        for i in range(count - len(points)):
            x, y = points[i % base]
            points.append((1.0 - x, 1.0 - y))
        return points[:count]
    def ring_points(offset: float, ring: float) -> list[tuple[float, float]]:
        out = []
        for i in range(count):
            angle = offset + 2.0 * math.pi * i / count
            ux, uy = math.cos(angle), math.sin(angle)
            scale = ring / max(abs(ux), abs(uy), 1e-6)
            out.append((0.5 + ux * scale, 0.5 + uy * scale))
        return out

    if template == "corners":
        return ring_points(math.pi / 4, 0.33)
    if template == "plus":
        return ring_points(0.0, 0.30)
    if template == "circle":
        return ring_points(math.pi / 8, 0.26)
    if template == "diamond":
        return ring_points(0.0, 0.19)
    if template == "diagonals":
        # A narrow X: two diagonal lanes crossing near the middle.
        return ring_points(math.pi / 4, 0.19)
    if template == "cross":
        # A broad X reaching towards the corners.
        return ring_points(math.pi / 4, 0.41)
    if template == "edges":
        return ring_points(0.0, 0.43)
    if template == "ring":
        return ring_points(math.pi / 8, 0.42)
    if template == "star":
        points = []
        for i in range(count):
            angle = -math.pi / 2 + 2.0 * math.pi * i / max(count, 1)
            radius = 0.42 if i % 2 == 0 else 0.16
            ux, uy = math.cos(angle), math.sin(angle)
            scale = radius / max(abs(ux), abs(uy), 1e-6)
            points.append((0.5 + ux * scale, 0.5 + uy * scale))
        return points
    if template == "square":
        points = []
        for i in range(count):
            t = (i / max(count, 1)) * 4.0
            side = int(t) % 4
            f = t - int(t)
            a, b = 0.24, 0.76
            if side == 0:
                points.append((a + (b - a) * f, a))
            elif side == 1:
                points.append((b, a + (b - a) * f))
            elif side == 2:
                points.append((b - (b - a) * f, b))
            else:
                points.append((a, b - (b - a) * f))
        return points
    if template == "lines":
        # Two facing lines: players alternate between the top and bottom edge.
        top = (count + 1) // 2
        bottom = count - top
        points = []
        for i in range(count):
            row, k = (0, i // 2) if i % 2 == 0 else (1, i // 2)
            n = top if row == 0 else bottom
            u = 0.5 if n == 1 else 0.2 + 0.6 * k / (n - 1)
            if row == 1:
                u = 1.0 - u
            points.append((u, 0.17 if row == 0 else 0.83))
        return points
    if template == "pairs":
        # Neighbours in pairs around the map, every start equally far from
        # the centre; good for two-player teams.
        groups = (count + 1) // 2
        points = []
        for i in range(count):
            g, side = divmod(i, 2)
            angle = -math.pi / 2 + 2.0 * math.pi * g / max(groups, 1)
            if count > 1 and not (count % 2 and g == groups - 1):
                angle += -0.32 if side == 0 else 0.32
            ux, uy = math.cos(angle), math.sin(angle)
            points.append((0.5 + ux * 0.36, 0.5 + uy * 0.36))
        return points
    if template == "clock":
        # Six clock positions, starting at noon and going clockwise.
        positions = [(0.5, 0.12), (0.83, 0.31), (0.83, 0.69),
                     (0.5, 0.88), (0.17, 0.69), (0.17, 0.31)]
        step = max(1, 6 // max(count, 1))
        return [positions[(i * step) % 6] for i in range(count)]
    # random and unknown values
    return ring_points(math.pi / 4, 0.28)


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
