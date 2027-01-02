"""Map layout: zones, water, caverns and terrain.

The map is planned in *zones*, like the random map generators of the later
Heroes games: every player gets a home zone, neutral zones lie between them,
and zones are separated by impassable borders (mountains, forests, cave rock)
with guarded passages.  Zones are laid out in the square the game shows
(visual coordinates) and rasterised onto the storage grid with a noisy
distance field, so their borders are organic instead of polygonal.

Terrain is painted per zone in large, smooth regions of compatible terrains
(learned from which terrains touch in the original maps) and written with the
transition masks the editor itself would store (:mod:`transitions`).
"""

from __future__ import annotations

import heapq
import math
import random
from collections import Counter, deque
from dataclasses import dataclass, field

from . import h4map
from .layout import storage_to_visual, visual_anchors, visual_to_storage
from .transitions import NEIGHBOURS, soften

WATER = (0, 0)
DEEP_WATER = (0, 1)
RAGGED = 2.6             # how far a shore strays from its line, in tiles
# Cliffs: the most of a shore they take, their shortest stretch, the smallest water.
CLIFF_SHARE, CLIFF_LENGTH, CLIFF_SEA = 0.38, 6, 60
RIM = 2                  # width of the edge of the map without units and doors
ORTHO = ((1, 0), (-1, 0), (0, 1), (0, -1))

# Terrain keys ``(terrain, variant)`` as listed by the map editor.
SURFACE_BIOMES = {
    "grass": [((1, 0), 5), ((1, 1), 5)],
    "rough": [((2, 0), 5), ((2, 1), 4)],
    "swamp": [((3, 1), 5), ((3, 0), 3)],
    "volcanic": [((4, 1), 5), ((4, 0), 3)],
    "snow": [((5, 0), 5), ((5, 1), 3)],
    "sand": [((6, 1), 5), ((6, 0), 2)],
    "dirt": [((7, 0), 5), ((7, 1), 5)],
}
# Secondary terrains that blend naturally into a biome (verified against the
# terrain pairs that touch most often in the installed maps).
BIOME_PATCHES = {
    "grass": [(1, 1), (1, 0), (7, 1), (3, 1), (13, 0), (17, 0), (7, 0)],
    "rough": [(2, 1), (18, 0), (7, 0), (18, 0), (4, 1), (1, 0)],
    "swamp": [(3, 0), (1, 1), (7, 1), (3, 1)],
    "volcanic": [(4, 0), (7, 1), (16, 0), (15, 0), (2, 0)],
    "snow": [(5, 1), (5, 0), (7, 0), (12, 0)],
    "sand": [(6, 0), (7, 0), (2, 0), (6, 1)],
    "dirt": [(7, 1), (14, 0), (2, 0), (15, 0), (18, 0)],
}
# On a one-biome map only the varieties of the same ground are mixed in.
ONE_BIOME_PATCHES = {
    "grass": [(1, 1), (1, 0), (13, 0), (17, 0)],
    "rough": [(2, 1), (18, 0), (2, 0)],
    "swamp": [(3, 0), (3, 1)],
    "volcanic": [(4, 0), (4, 1), (16, 0), (15, 0)],
    "snow": [(5, 1), (5, 0), (12, 0)],
    "sand": [(6, 0), (6, 1)],
    "dirt": [(7, 1), (7, 0), (14, 0)],
}
UNDERGROUND_BIOMES = {
    "cave": [((8, 0), 5), ((8, 1), 3), ((7, 0), 2)],
    "cave_dirt": [((7, 0), 4), ((7, 1), 3), ((8, 0), 2)],
    "cave_lava": [((4, 1), 3), ((8, 0), 3), ((16, 0), 1)],
}
UNDERGROUND_PATCHES = {
    "cave": [(8, 1), (7, 0), (7, 1)],
    "cave_dirt": [(7, 1), (8, 0), (8, 1)],
    "cave_lava": [(4, 0), (8, 1), (16, 0)],
}

# Terrain a faction's towns stand on in the original maps.
FACTION_BIOMES = {
    "life": ("grass",),
    "order": ("grass", "snow", "sand"),
    "death": ("volcanic", "dirt"),
    "chaos": ("swamp", "volcanic", "sand"),
    "nature": ("grass", "swamp"),
    "might": ("rough", "grass", "snow"),
}

# The home of a player lies on ground that hardly slows the faction down (see
# SLOW in mines.py); of a random town nobody knows what it will be.
HOME_BIOMES = {
    "life": ("grass",),
    "order": ("grass", "snow"),
    "death": ("volcanic", "dirt"),
    "chaos": ("swamp", "volcanic"),
    "nature": ("grass", "dirt"),
    "might": ("rough", "grass"),
}
ANY_HOME = ("grass", "dirt", "rough", "volcanic")

BIOME_NAMES = tuple(SURFACE_BIOMES)


# ---------------------------------------------------------------------------
# noise
# ---------------------------------------------------------------------------
class Noise:
    """Fractal value noise on the visual square (inputs in tiles)."""

    def __init__(self, rng: random.Random, scale: float, octaves: int = 3):
        self.seed = rng.randrange(1 << 30)
        self.scale = scale
        self.octaves = octaves

    def _hash(self, ix: int, iy: int, o: int) -> float:
        h = (ix * 374761393 + iy * 668265263 + (self.seed + o * 7919) * 2147483647) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

    def _layer(self, x: float, y: float, o: int) -> float:
        ix, iy = math.floor(x), math.floor(y)
        fx, fy = x - ix, y - iy
        fx = fx * fx * (3 - 2 * fx)
        fy = fy * fy * (3 - 2 * fy)
        a = self._hash(ix, iy, o)
        b = self._hash(ix + 1, iy, o)
        c = self._hash(ix, iy + 1, o)
        d = self._hash(ix + 1, iy + 1, o)
        return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy

    def __call__(self, x: float, y: float) -> float:
        total, amp, norm, freq = 0.0, 1.0, 0.0, 1.0 / self.scale
        for o in range(self.octaves):
            total += amp * self._layer(x * freq, y * freq, o)
            norm += amp
            amp *= 0.5
            freq *= 2.0
        return total / norm


# ---------------------------------------------------------------------------
# zones
# ---------------------------------------------------------------------------
@dataclass
class Zone:
    index: int
    level: int
    kind: str                      # player / neutral / water / cave
    center: tuple[float, float]    # visual coordinates 0..1
    weight: float = 1.0
    owner: int | None = None       # player colour for player zones
    faction: str | None = None
    biome: str = "grass"
    ground: tuple | None = None    # the one ground of the biome it is made of
    island: bool = False
    richness: int = 1              # 0 home, 1 normal, 2 rich, 3 treasure
    cells: list = field(default_factory=list)
    core: tuple[int, int] | None = None   # storage cell near the centre

    @property
    def is_land(self) -> bool:
        return self.kind != "water"


@dataclass
class Passage:
    a: int
    b: int
    cells: list                     # storage cells forming the opening
    guard_cell: tuple[int, int] | None = None
    strength: int = 1               # guard level 1..4 (0 = unguarded)
    water: bool = False
    fortified: bool = False         # a garrison with walls holds the opening
    keyed: bool = False             # one tile wide, for a border or quest guard
    along_x: bool = True            # a keyed one: the path crosses it along x


class World:
    """Terrain, rock, roads and zone ownership of every tile."""

    def __init__(self, size: int, levels: int, cave_only: bool = False):
        self.size = size
        self.levels = levels
        self.dark = [lv > 0 or cave_only for lv in range(levels)]     # underground
        self.rows = h4map.row_ranges(size)
        self.cells = [(x, y) for x, (s, e) in enumerate(self.rows) for y in range(s, e)]
        self.cell_set = set(self.cells)
        self.top = min(x + y for x, y in self.cells)
        # Cells by the edge of the map: a unit there looks half off the board.
        self.rim = {(x, y) for x, y in self.cells
                    if any((x + dx, y + dy) not in self.cell_set
                           for dx in (-RIM, 0, RIM) for dy in (-RIM, 0, RIM))}
        self.terrain = [dict.fromkeys(self.cells, (1, 0)) for _ in range(levels)]
        self.rock = [dict.fromkeys(self.cells, 0) for _ in range(levels)]
        self.road = [dict.fromkeys(self.cells, 0) for _ in range(levels)]
        self.zone_of: list[dict] = [dict() for _ in range(levels)]
        self.zones: list[Zone] = []
        self.passages: list[Passage] = []
        self.cliffs: set = set()                       # shore that drops into deep water
        self.border: list[set] = [set() for _ in range(levels)]   # obstacle bands
        self.visual = {c: storage_to_visual(c[0], c[1], size) for c in self.cells}

    # -- helpers --------------------------------------------------------------
    def row(self, c) -> int:
        """Rows between ``c`` and the top of the screen; row 0 is cut in half."""
        return c[0] + c[1] - self.top

    def inside(self, x: int, y: int) -> bool:
        return (x, y) in self.cell_set

    def is_water(self, level: int, c) -> bool:
        return self.terrain[level].get(c, WATER)[0] == 0

    def is_open(self, level: int, c) -> bool:
        """Walkable ground before objects: land, no cave rock."""
        return c in self.cell_set and not self.is_water(level, c) and not self.rock[level][c]

    def is_firm(self, level: int, c) -> bool:
        """Land that looks like land: one of a square of four such tiles.  The
        water on both sides of a thinner strip is painted right over it, and
        what stands there seems to float."""
        x, y = c
        dry = {(i, j): not self.is_water(level, (x + i, y + j)) or (x + i, y + j) not in self.cell_set
               for i in (-1, 0, 1) for j in (-1, 0, 1)}
        return any(dry[0, 0] and dry[i, 0] and dry[0, j] and dry[i, j] for i in (-1, 1) for j in (-1, 1))

    def neighbours8(self, c):
        x, y = c
        for dx, dy in NEIGHBOURS:
            n = (x + dx, y + dy)
            if n in self.cell_set:
                yield n

    def tile_distance(self, a, b) -> int:
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]))

    def zone(self, level: int, c) -> Zone | None:
        i = self.zone_of[level].get(c)
        return self.zones[i] if i is not None else None

    def storage(self, u: float, v: float) -> tuple[int, int]:
        x, y = visual_to_storage(u, v, self.size)
        best = (int(round(x)), int(round(y)))
        if best in self.cell_set:
            return best
        return min(self.cells, key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)

    # -- output ---------------------------------------------------------------
    def tiles(self, knowledge, rng: random.Random) -> list[dict]:
        out = []
        for lv in range(self.levels):
            ter = self.terrain[lv]
            rock = self.rock[lv]
            road = self.road[lv]
            placed = {}
            for x, (s, e) in enumerate(self.rows):
                for y in range(s, e):
                    c = (x, y)
                    key = ter[c]
                    tile = h4map.default_tile(key[0], key[1])
                    nbk = [ter.get((x + dx, y + dy)) for dx, dy in NEIGHBOURS]
                    tile["transitions"] = [
                        (cv[0], cv[1], mask, mset)
                        for cv, mask, mset in knowledge.terrain.predict(key, nbk, rng)]
                    r = rock[c]
                    if r:
                        tile["rock"] = r
                        tile["rockt"] = knowledge.rock.flag(
                            r, [rock.get((x + dx, y + dy), "x") for dx, dy in NEIGHBOURS])
                    rd = road[c]
                    nbr = [road.get((x + dx, y + dy)) for dx, dy in NEIGHBOURS]
                    if rd or any(nbr):
                        tile["road"] = rd
                        # Cover 0 is the bare ground reaching over the road's
                        # own tile; without it the road is a row of diamonds.
                        tile["road_transitions"] = knowledge.roads.predict(rd, nbr, rng)
                    out.append(tile)
                    placed[c] = tile
            soften(knowledge.terrain, ter, placed)
        return out


# ---------------------------------------------------------------------------
# planning
# ---------------------------------------------------------------------------
# Magic grounds, each good for one kind of magic or for might, and the plain
# grounds they lie in: Magic Plains, Field of Life, Enchanted Rock, Cursed
# Ground, Scorched Earth, Magic Garden, Field of Glory.
MAGIC_GROUNDS = {12: (5, 1, 7, 8), 13: (1, 7), 14: (1, 7, 5, 8), 15: (7, 4, 8), 16: (4, 7, 8), 17: (1, 3),
                 18: (2, 7)}


@dataclass
class LayoutPlan:
    size: int
    levels: int
    template: str
    players: list[dict]            # dicts with colour, faction, faction_random
    water: str                     # none / normal / islands
    water_percent: int
    extra_towns: int               # of all players together, beyond the first ones
    neutral_towns: int
    arena: bool = False
    biomes: tuple = ()              # (ground or None, biome) to choose from; none = any
    cave_only: bool = False         # the zones lie underground, divided by rock
    cave_biomes: tuple = ()         # the same as ``biomes`` for the caves below


def _relax(points: list, fixed: int, rng: random.Random, min_gap: float) -> list:
    """Push the movable points (index >= fixed) apart and away from the rim."""
    pts = [list(p) for p in points]
    for _ in range(60):
        for i in range(fixed, len(pts)):
            fx = fy = 0.0
            for j, q in enumerate(pts):
                if i == j:
                    continue
                dx, dy = pts[i][0] - q[0], pts[i][1] - q[1]
                d = math.hypot(dx, dy) or 1e-6
                if d < min_gap:
                    push = (min_gap - d) / d * 0.5
                    fx += dx * push
                    fy += dy * push
            pts[i][0] = min(0.9, max(0.1, pts[i][0] + fx))
            pts[i][1] = min(0.9, max(0.1, pts[i][1] + fy))
    return [tuple(p) for p in pts]


def plan_surface_zones(plan: LayoutPlan, rng: random.Random) -> list[Zone]:
    n = len(plan.players)
    template = plan.template
    if plan.arena:
        anchors = [(0.44, 0.44), (0.56, 0.56)] if rng.random() < 0.5 else [(0.44, 0.56), (0.56, 0.44)]
    else:
        anchors = visual_anchors(template, n, rng) if n else []
    zones: list[Zone] = []
    for i, p in enumerate(plan.players):
        faction = None if p.get("faction_random") else p.get("faction")
        zones.append(Zone(i, 0, "player", anchors[i], weight=1.15,
                          owner=p["color"], faction=p.get("faction"),
                          biome=rng.choice(HOME_BIOMES.get(faction, ANY_HOME)), richness=0))
    if plan.arena:
        return _set_biomes(zones, plan, rng)

    # Neutral zones: one per player on the way to the others, the centre, and
    # more on bigger maps.
    area_factor = {76: 0, 152: 1, 228: 2, 304: 3}.get(plan.size, 1)
    extra = max(1, n) + 1 + area_factor * 2 + plan.extra_towns
    pts = [z.center for z in zones]
    centre_used = any(math.hypot(u - 0.5, v - 0.5) < 0.15 for u, v in pts)
    if not centre_used:
        pts.append((0.5 + rng.uniform(-0.03, 0.03), 0.5 + rng.uniform(-0.03, 0.03)))
    while len(pts) < n + extra:
        pts.append((rng.uniform(0.12, 0.88), rng.uniform(0.12, 0.88)))
    gap = 0.85 / math.sqrt(len(pts))
    pts = _relax(pts, n, rng, gap)
    for j, c in enumerate(pts[n:]):
        central = math.hypot(c[0] - 0.5, c[1] - 0.5) < 0.12
        richness = 3 if central else (2 if rng.random() < 0.35 else 1)
        zones.append(Zone(len(zones), 0, "neutral", c, weight=0.95 if not central else 1.05,
                          biome=rng.choice(BIOME_NAMES), richness=richness))
    return _set_biomes(zones, plan, rng)


def _set_biomes(zones: list[Zone], plan: LayoutPlan, rng: random.Random) -> list[Zone]:
    """The chosen biomes, each used while there are zones left for it, or at
    least two of any kind when the map should mix them."""
    if plan.biomes:
        # Players first: a town gets a ground its faction likes, if there is one.
        left = []
        unknown = {p["color"] for p in plan.players if p.get("faction_random")}
        for z in sorted(zones, key=lambda z: z.kind != "player"):
            if not left:
                left = rng.sample(plan.biomes, len(plan.biomes))
            pick = left[0]
            if z.kind == "player":
                faction = None if z.owner in unknown else z.faction
                for likes in (HOME_BIOMES.get(faction, ANY_HOME), FACTION_BIOMES.get(faction, ())):
                    fits = [b for b in left if b[1] in likes]
                    if fits:
                        pick = fits[0]
                        break
            left.remove(pick)
            z.ground, z.biome = pick
    elif not plan.arena:
        # What lies between the homes takes the grounds the map has least of,
        # so that a map of many zones shows them all.
        seen = Counter(z.biome for z in zones if z.kind == "player")
        for z in zones:
            if z.kind != "player":
                z.biome = min(BIOME_NAMES, key=lambda b: (seen[b], rng.random()))
                seen[z.biome] += 1
    return zones


def _warped_owner(world: World, zones: list[Zone], level: int, rng: random.Random,
                  warp: float, cells=None) -> dict:
    """Assign every cell to the zone with the smallest noisy weighted distance."""
    nu = Noise(rng, scale=world.size * 0.18, octaves=3)
    nv = Noise(rng, scale=world.size * 0.18, octaves=3)
    out = {}
    size = world.size
    for c in (cells or world.cells):
        u, v = world.visual[c]
        wu = u + (nu(u * size, v * size) - 0.5) * warp
        wv = v + (nv(u * size + 91.7, v * size - 13.1) - 0.5) * warp
        best, best_d = None, 1e9
        for z in zones:
            d = math.hypot(wu - z.center[0], wv - z.center[1]) / z.weight
            if d < best_d:
                best, best_d = z.index, d
        out[c] = best
    return out


def _zone_adjacency(world: World, level: int) -> dict[tuple[int, int], list]:
    """Border cells between every pair of touching zones."""
    zo = world.zone_of[level]
    pairs: dict[tuple[int, int], list] = {}
    for c in world.cells:
        a = zo.get(c)
        if a is None:
            continue
        for dx, dy in ORTHO:
            n = (c[0] + dx, c[1] + dy)
            b = zo.get(n)
            if b is not None and b != a:
                key = (min(a, b), max(a, b))
                pairs.setdefault(key, []).append(c)
    return pairs


def _connect(zones: list[Zone], pairs: dict, rng: random.Random,
             avoid_player_links: bool) -> list[tuple[int, int]]:
    """Spanning tree over touching land zones plus a few loops."""
    land = [z.index for z in zones if z.is_land]
    edges = []
    for (a, b), cells in pairs.items():
        if not (zones[a].is_land and zones[b].is_land):
            continue
        both_players = zones[a].kind == "player" and zones[b].kind == "player"
        cost = rng.random() + (3.0 if both_players and avoid_player_links else 0.0)
        cost -= min(1.0, len(cells) / 60.0) * 0.5
        edges.append((cost, a, b))
    edges.sort()
    parent = {i: i for i in land}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    chosen = []
    rest = []
    for cost, a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            chosen.append((a, b))
        else:
            rest.append((cost, a, b))
    for cost, a, b in rest:
        both_players = zones[a].kind == "player" and zones[b].kind == "player"
        if both_players and avoid_player_links:
            continue
        if rng.random() < 0.45:
            chosen.append((a, b))
    return chosen


def _components(cells: set) -> list[set]:
    seen = set()
    comps = []
    for c in cells:
        if c in seen:
            continue
        comp = {c}
        seen.add(c)
        q = deque([c])
        while q:
            x, y = q.popleft()
            for dx, dy in NEIGHBOURS:
                n = (x + dx, y + dy)
                if n in cells and n not in seen:
                    seen.add(n)
                    comp.add(n)
                    q.append(n)
        comps.append(comp)
    return comps


# ---------------------------------------------------------------------------
# surface
# ---------------------------------------------------------------------------
def _apply_water(world: World, plan: LayoutPlan, zones: list[Zone], rng: random.Random) -> None:
    """Decide which cells are water.

    ``normal``: seas at the rim and in some neutral zones plus a few lakes;
    the land between the players stays connected.
    ``islands``: every zone becomes an island in open sea.
    """
    ter = world.terrain[0]
    zo = world.zone_of[0]
    if plan.water == "none" or plan.water_percent <= 0:
        return
    target = plan.water_percent / 100.0
    total = len(world.cells)
    coast_noise = Noise(rng, scale=world.size * 0.12, octaves=3)
    size = world.size

    if plan.water == "islands":
        # Distance of every cell to its zone centre relative to the zone's
        # own extent; the outer part of each zone becomes sea.
        dist = {}
        extent: dict[int, float] = {}
        for c in world.cells:
            z = zones[zo[c]]
            u, v = world.visual[c]
            d = math.hypot(u - z.center[0], v - z.center[1])
            dist[c] = d
            extent[z.index] = max(extent.get(z.index, 0.0), d)
        score = {}
        for c in world.cells:
            z = zones[zo[c]]
            u, v = world.visual[c]
            rel = dist[c] / max(1e-6, extent[z.index])
            score[c] = rel + (coast_noise(u * size, v * size) - 0.5) * 0.45
        order = sorted(world.cells, key=lambda c: -score[c])
        water_n = int(total * max(0.3, target))
        for c in order[:water_n]:
            ter[c] = WATER
        for z in zones:
            z.island = True
        return

    # normal water
    rim = {}
    for c in world.cells:
        u, v = world.visual[c]
        edge = min(u, v, 1 - u, 1 - v)
        rim[c] = edge
    sea_zones = set()
    neutral = [z for z in zones if z.kind == "neutral" and z.richness < 3]
    rng.shuffle(neutral)
    wanted_zone_share = max(0.0, target - 0.12)
    share = 0.0
    zone_size = {z.index: sum(1 for c in world.cells if zo[c] == z.index) for z in zones}
    for z in neutral:
        if share >= wanted_zone_share:
            break
        # Only drop a zone into the sea when the remaining land stays linked.
        trial = sea_zones | {z.index}
        if _land_zone_graph_connected(world, zones, trial):
            sea_zones.add(z.index)
            share += zone_size[z.index] / total
    for z in zones:
        if z.index in sea_zones:
            z.kind = "water"
    score = {}
    for c in world.cells:
        u, v = world.visual[c]
        n = coast_noise(u * size, v * size)
        s = (0.18 - rim[c]) * 3.0 + (n - 0.5) * 0.9
        if zo[c] in sea_zones:
            s += 1.2
        if zones[zo[c]].kind == "player":
            s -= 1.5
        score[c] = s
    order = sorted(world.cells, key=lambda c: -score[c])
    for c in order[:int(total * target)]:
        ter[c] = WATER


def _land_zone_graph_connected(world: World, zones: list[Zone], sea: set) -> bool:
    pairs = _zone_adjacency(world, 0)
    land = [z.index for z in zones if z.index not in sea]
    if not land:
        return False
    graph = {i: set() for i in land}
    for (a, b) in pairs:
        if a in graph and b in graph:
            graph[a].add(b)
            graph[b].add(a)
    seen = {land[0]}
    q = deque([land[0]])
    while q:
        a = q.popleft()
        for b in graph[a]:
            if b not in seen:
                seen.add(b)
                q.append(b)
    return len(seen) == len(land)


def _clean_water(world: World, level: int, min_lake: int, min_island: int,
                 keep_islands: bool) -> None:
    ter = world.terrain[level]
    for _ in range(2):
        water = {c for c in world.cells if ter[c][0] == 0}
        for comp in _components(water):
            if len(comp) < min_lake:
                for c in comp:
                    ter[c] = (1, 0)
        land = {c for c in world.cells if ter[c][0] != 0}
        comps = sorted(_components(land), key=len, reverse=True)
        for comp in comps[1:]:
            if len(comp) < (min_island if keep_islands else max(min_island, 60)):
                for c in comp:
                    ter[c] = WATER
    # Thin water necks and one-tile spits look broken; smooth with a vote.
    for _ in range(2):
        change = {}
        for c in world.cells:
            wet = sum(1 for n in world.neighbours8(c) if ter[n][0] == 0)
            if ter[c][0] == 0 and wet <= 2:
                change[c] = (1, 0)
            elif ter[c][0] != 0 and wet >= 6:
                change[c] = WATER
        for c, v in change.items():
            ter[c] = v


def _ragged(world: World, rng: random.Random) -> None:
    """Bays and headlands along the open sea.

    Shores cut out of zones run straight for long stretches.  Each is moved in
    or out by up to ``RAGGED`` tiles; straits and narrow land stay as they are.
    """
    ter = world.terrain[0]
    near = sorted(((math.hypot(dx, dy), dx, dy) for dx in range(-6, 7) for dy in range(-6, 7)
                   if 0 < math.hypot(dx, dy) <= 6))
    wet = {c: ter[c][0] == 0 for c in world.cells}
    shore = {c for c in world.cells if any(wet[n] != wet[c] for n in world.neighbours8(c))}
    band = {(x + dx, y + dy) for x, y in shore for _, dx, dy in near} | shore
    away = {}                        # tiles to the shore, below zero at sea
    for c in band & world.cell_set:
        d = next((d for d, dx, dy in near if wet.get((c[0] + dx, c[1] + dy), wet[c]) != wet[c]), 6.5)
        away[c] = 0.5 - d if wet[c] else d - 0.5
    noise = Noise(rng, scale=9, octaves=2)
    blur = [(math.exp(-d * d / 5), dx, dy) for d, dx, dy in near if d <= 3.7] + [(1.0, 0, 0)]
    change = {}
    for c, d in away.items():
        if abs(d) > RAGGED + 1 or c in world.rim:
            continue
        round_ = [away[n] for _, dx, dy in near if _ <= 4.3 and (n := (c[0] + dx, c[1] + dy)) in away]
        if (min(round_) > -4 if wet[c] else max(round_) < 4):
            continue
        parts = [(w, away[n]) for w, dx, dy in blur if (n := (c[0] + dx, c[1] + dy)) in away]
        level = sum(w * v for w, v in parts) / sum(w for w, _ in parts)
        level += max(-1.0, min(1.0, (noise(*c) - 0.5) * 3.5)) * RAGGED
        if (level < 0) != wet[c]:
            change[c] = WATER if level < 0 else (1, 0)
    ter.update(change)


def curve(a, b, rng: random.Random, bend: float = 0.25) -> list[tuple[float, float, float]]:
    """``(x, y, part of the way)`` along a gently bent line between two cells."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    p, q = rng.uniform(-bend, bend), rng.uniform(-bend, bend)
    c1 = (a[0] + dx / 3 - dy * p, a[1] + dy / 3 + dx * p)
    c2 = (a[0] + 2 * dx / 3 - dy * q, a[1] + 2 * dy / 3 + dx * q)
    steps = max(2, int(2 * math.hypot(dx, dy)))
    out = []
    for k in range(steps + 1):
        t = k / steps
        w = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        out.append((*(w[0] * a[i] + w[1] * c1[i] + w[2] * c2[i] + w[3] * b[i] for i in (0, 1)), t))
    return out


def disc(world: World, x: float, y: float, radius: float):
    """Cells of the map around a point."""
    r = int(radius) + 1
    for cx in range(round(x) - r, round(x) + r + 1):
        for cy in range(round(y) - r, round(y) + r + 1):
            if (cx, cy) in world.cell_set and math.hypot(cx - x, cy - y) <= radius:
                yield cx, cy


def _bridge_land(world: World, rng: random.Random) -> None:
    """Join every piece of land to the mainland with a short isthmus.

    With normal water the players must be able to walk to each other; seas
    are scenery and shortcuts, not the only way through.  An isthmus bends,
    widens towards both shores and belongs half to each of them.
    """
    ter = world.terrain[0]
    owner = world.zone_of[0]
    for _ in range(12):
        land = {c for c in world.cells if ter[c][0] != 0}
        comps = sorted(_components(land), key=len, reverse=True)
        if len(comps) <= 1:
            return
        main, piece = comps[0], comps[1]
        # The shortest way over water, away from the edge of the map.
        cost = dict.fromkeys(piece, 0)
        start = {c: c for c in piece}
        queue = [(0, c) for c in piece]
        heapq.heapify(queue)
        hit = None
        while queue:
            g, c = heapq.heappop(queue)
            if g > cost[c]:
                continue
            if c in main:
                hit = c
                break
            for n in world.neighbours8(c):
                step = 14 if n[0] != c[0] and n[1] != c[1] else 10
                g2 = g + step * (3 if n in world.rim else 1)
                if g2 < cost.get(n, 1 << 30):
                    cost[n], start[n] = g2, start[c]
                    heapq.heappush(queue, (g2, n))
        if hit is None:
            return
        shore = start[hit]
        waist = rng.uniform(1.8, 2.6)
        swing = rng.uniform(0, 2 * math.pi)
        for x, y, t in curve(shore, hit, rng):
            flare = 2.5 * abs(2 * t - 1) ** 3
            radius = waist + flare + 0.4 * math.sin(swing + 9 * t)
            for n in disc(world, x, y, radius):
                if ter[n][0] == 0:
                    ter[n] = (1, 0)
                    owner[n] = owner[shore] if t < 0.5 else owner[hit]


def _paint_zone_terrain(world: World, level: int, zones: list[Zone], rng: random.Random,
                        biomes: dict, patches: dict) -> None:
    """Large smooth terrain regions per zone with compatible secondary patches."""
    ter = world.terrain[level]
    zo = world.zone_of[level]
    size = world.size
    patch_noise = Noise(rng, scale=max(6.0, size * 0.07), octaves=3)
    pick_noise = Noise(rng, scale=max(5.0, size * 0.05), octaves=2)
    variant_noise = Noise(rng, scale=max(7.0, size * 0.09), octaves=2)
    zone_keys = {}
    for z in zones:
        if z.level != level:
            continue
        if z.ground:
            kin = [k for k, _ in biomes[z.biome] if k != z.ground]
            if z.ground[0] == 8:
                kin = [(8, 1 - z.ground[1]), *kin]
            zone_keys[z.index] = (z.ground, [], kin)
            continue
        opts = biomes.get(z.biome) or next(iter(biomes.values()))
        keys = [k for k, _ in opts]
        weights = [w for _, w in opts]
        main = rng.choices(keys, weights)[0]
        alt = [k for k in keys if k != main]
        zone_keys[z.index] = (main, alt, patches.get(z.biome, []))
    for c in world.cells:
        if ter[c][0] == 0 and level == 0:
            continue
        zi = zo.get(c)
        if zi is None or zi not in zone_keys:
            continue
        main, alt, extra = zone_keys[zi]
        u, v = world.visual[c]
        px, py = u * size, v * size
        key = main
        if alt and variant_noise(px + 311.0, py) > 0.62:
            key = alt[0]
        if extra and patch_noise(px, py) > 0.66:
            k = int(pick_noise(px - 57.0, py + 23.0) * len(extra)) % len(extra)
            key = extra[k]
        ter[c] = key


def _smooth_terrain(world: World, level: int, passes: int = 2, min_region: int = 7) -> None:
    """Majority filter and small-region merge so every terrain area is broad."""
    ter = world.terrain[level]
    for _ in range(passes):
        change = {}
        for c in world.cells:
            k = ter[c]
            if k[0] == 0:
                continue
            counts: dict = {}
            for n in world.neighbours8(c):
                nk = ter[n]
                if nk[0] == 0:
                    continue
                counts[nk] = counts.get(nk, 0) + 1
            if not counts:
                continue
            best = max(counts, key=counts.get)
            if best != k and counts[best] >= 5 and counts.get(k, 0) <= 2:
                change[c] = best
        for c, v in change.items():
            ter[c] = v
    # Merge tiny regions into their most common neighbour.
    seen = set()
    for c in world.cells:
        if c in seen or ter[c][0] == 0:
            continue
        k = ter[c]
        comp = [c]
        seen.add(c)
        q = deque([c])
        while q:
            p = q.popleft()
            for n in world.neighbours8(p):
                if n not in seen and ter[n] == k:
                    seen.add(n)
                    comp.append(n)
                    q.append(n)
        if len(comp) >= min_region:
            continue
        around: dict = {}
        for p in comp:
            for n in world.neighbours8(p):
                nk = ter[n]
                if nk != k and nk[0] != 0:
                    around[nk] = around.get(nk, 0) + 1
        if around:
            best = max(around, key=around.get)
            for p in comp:
                ter[p] = best


def _magic_grounds(world: World, zones: list[Zone], rng: random.Random, anywhere: bool) -> None:
    """A field of every magic ground, away from the homes so that nobody has
    the use of one from the start.  ``anywhere``: also where no ground of the
    map suits it; else only what goes with the grounds the player chose."""
    ter, zo = world.terrain[0], world.zone_of[0]
    homes = [z.center for z in zones if z.kind == "player"]
    far = 0.16 if world.size <= 76 else 0.13
    wild = [c for c in world.cells if ter[c][0] != 0 and not world.rock[0].get(c) and c not in world.rim
            and zones[zo[c]].kind == "neutral"
            and all(math.dist(world.visual[c], h) > far for h in homes)]
    here = Counter(ter[c][0] for c in wild)
    made: list = []
    for ground, hosts in sorted(MAGIC_GROUNDS.items(), key=lambda _: rng.random()):
        if here[ground] >= 12:
            continue
        lie = [c for c in wild if ter[c][0] in hosts] or (
            [c for c in wild if ter[c][0] not in MAGIC_GROUNDS] if anywhere else [])
        best: set = set()
        for n, c in enumerate(rng.sample(lie, min(120, len(lie)))):
            if n >= 40 and len(best) >= 9:
                break
            if any(math.dist(c, m) < (9 if n < 60 else 6) for m in made):
                continue
            reach, waves = rng.uniform(2.3, 3.6), rng.uniform(0, 6.3)
            spot = {q for dx in range(-5, 6) for dy in range(-5, 6)
                    if (q := (c[0] + dx, c[1] + dy)) in world.cell_set and ter[q][0] not in (0, *MAGIC_GROUNDS)
                    and math.hypot(dx, dy) <= reach * (1 + 0.22 * math.sin(3 * math.atan2(dy, dx) + waves))
                    and zones[zo[q]].kind == "neutral"}
            if len(spot) > len(best):
                best, centre = spot, c
            if len(best) >= 24:
                break
        if len(best) >= 9:
            made.append(centre)
            for q in best:
                ter[q] = (ground, 0)


def _beaches(world: World, rng: random.Random) -> None:
    """Sand beaches on part of the coast, as on the hand-made maps."""
    ter = world.terrain[0]
    noise = Noise(rng, scale=world.size * 0.1, octaves=2)
    size = world.size
    for c in world.cells:
        k = ter[c]
        if k[0] in (0, 5, 3, 4):
            continue
        if any(ter[n][0] == 0 for n in world.neighbours8(c)):
            u, v = world.visual[c]
            if noise(u * size, v * size) > 0.55:
                ter[c] = (6, 0)


def _pieces(world: World, cells: set) -> list[set]:
    left, out = set(cells), []
    while left:
        piece = {left.pop()}
        todo = list(piece)
        while todo:
            for n in world.neighbours8(todo.pop()):
                if n in left:
                    left.discard(n)
                    piece.add(n)
                    todo.append(n)
        out.append(piece)
    return out


def _cliffs(world: World, rng: random.Random) -> set:
    """Stretches of shore that drop straight into deep water.

    A third of the shores of the original maps have no shallows.  Every piece of
    land keeps most of its shore flat, so that ships find a landing everywhere;
    beaches, swamps, ponds and narrow strips of land have no cliffs.
    """
    ter = world.terrain[0]
    wide = [(dx, dy) for dx in range(-3, 4) for dy in range(-3, 4)]
    noise = Noise(rng, scale=max(8.0, world.size * 0.11), octaves=2)
    sea = set().union(*(p for p in _pieces(world, {c for c in world.cells if ter[c][0] == 0})
                        if len(p) >= CLIFF_SEA))
    out = set()
    for land in _pieces(world, {c for c in world.cells if ter[c][0] != 0}):
        shore = [c for c in land if any(n in sea for n in world.neighbours8(c))]
        score = {}
        for c in shore:
            zone = world.zone(0, c)
            if (ter[c][0] == 3 or (ter[c] == (6, 0) and zone is not None and zone.biome != "sand")
                    or c in world.rim
                    or sum((c[0] + dx, c[1] + dy) in land for dx, dy in wide) < 0.3 * len(wide)):
                continue
            u, v = world.visual[c]
            score[c] = noise(u * world.size, v * world.size)
        steep = sorted(score, key=score.get, reverse=True)[:int(len(shore) * CLIFF_SHARE)]
        for piece in _pieces(world, set(steep)):
            if len(piece) >= CLIFF_LENGTH:
                out |= piece
    return out


def _deep_water(world: World) -> None:
    """Shallows along every flat shore, measured as the crow flies.  Water is
    like the shore nearest to it, so a cliff has none."""
    ter = world.terrain[0]
    near = [(math.hypot(dx, dy), dx, dy) for dx in range(-3, 4) for dy in range(-3, 4)
            if math.hypot(dx, dy) < 3.7]
    flat, steep = {}, {}
    for c in world.cells:
        if ter[c][0] != 0 and any(ter[n][0] == 0 for n in world.neighbours8(c)):
            to = steep if c in world.cliffs else flat
            for d, dx, dy in near:
                n = (c[0] + dx, c[1] + dy)
                if d < to.get(n, 9):
                    to[n] = d
    for c in world.cells:
        if ter[c][0] == 0:
            ter[c] = WATER if flat.get(c, 9) < steep.get(c, 9) else DEEP_WATER


def build_surface(world: World, plan: LayoutPlan, rng: random.Random) -> list[Zone]:
    zones = plan_surface_zones(plan, rng)
    warp = 0.14 if plan.size <= 76 else 0.17
    owner = _warped_owner(world, zones, 0, rng, warp)
    world.zone_of[0] = owner
    _apply_water(world, plan, zones, rng)
    min_lake = 12 if plan.water != "islands" else 30
    _clean_water(world, 0, min_lake=min_lake, min_island=25,
                 keep_islands=plan.water == "islands")
    if plan.water != "none" and not plan.arena:
        _ragged(world, rng)
        _clean_water(world, 0, min_lake=min_lake, min_island=25,
                     keep_islands=plan.water == "islands")
    if plan.water != "islands":
        _bridge_land(world, rng)
    world.zones.extend(zones)
    if plan.cave_only and not plan.biomes:
        for z in zones:                # no town stands in lava
            z.biome = rng.choice([b for b in UNDERGROUND_BIOMES
                                  if z.kind != "player" or b != "cave_lava"])
        _paint_zone_terrain(world, 0, zones, rng, UNDERGROUND_BIOMES, UNDERGROUND_PATCHES)
    else:
        _paint_zone_terrain(world, 0, zones, rng, SURFACE_BIOMES,
                            ONE_BIOME_PATCHES if plan.biomes else BIOME_PATCHES)
    if not plan.biomes and not plan.cave_only:
        _beaches(world, rng)
    _smooth_terrain(world, 0)
    if not plan.arena:
        _magic_grounds(world, zones, rng, anywhere=not plan.biomes)
    if not plan.arena and not plan.cave_only:
        world.cliffs = _cliffs(world, rng)
    _deep_water(world)
    for z in zones:
        z.cells = [c for c in world.cells if owner[c] == z.index and not world.is_water(0, c)]
    _merge_fragments(world, zones, 0, min_cells=max(60, plan.size * plan.size // 60))
    for z in zones:
        # A home zone keeps its owner even at sea (the water arena); the
        # generator decides whether it can live without land.
        if not z.cells and z.kind not in ("water", "player"):
            z.kind = "water"
    _choose_cores(world, zones, 0)
    return zones


def _merge_fragments(world: World, zones: list[Zone], level: int, min_cells: int) -> None:
    """Give detached pieces of a zone, and neutral zones too small to hold
    anything, to the neighbouring land zone they touch most."""
    owner = world.zone_of[level]
    for _ in range(6):
        changed = False
        for z in zones:
            if not z.cells:
                continue
            cellset = set(z.cells)
            comps = []
            seen = set()
            for c in z.cells:
                if c in seen:
                    continue
                comp = [c]
                seen.add(c)
                q = deque([c])
                while q:
                    a = q.popleft()
                    for n in world.neighbours8(a):
                        if n in cellset and n not in seen:
                            seen.add(n)
                            comp.append(n)
                            q.append(n)
                comps.append(comp)
            comps.sort(key=len, reverse=True)
            drop = comps[1:]
            if z.kind == "neutral" and len(comps[0]) < min_cells:
                drop = comps
            for comp in drop:
                compset = set(comp)
                touch: dict[int, int] = {}
                for c in comp:
                    for n in world.neighbours8(c):
                        if n in compset or world.is_water(level, n):
                            continue
                        o = owner.get(n)
                        if o is not None and o != z.index and zones[o].cells:
                            touch[o] = touch.get(o, 0) + 1
                if not touch:
                    continue
                target = zones[max(touch, key=touch.get)]
                for c in comp:
                    owner[c] = target.index
                target.cells.extend(comp)
                z.cells = [c for c in z.cells if c not in compset]
                changed = True
        if not changed:
            break


def _choose_cores(world: World, zones: list[Zone], level: int) -> None:
    """The heart of each zone: deep inside its land, near its centre."""
    for z in zones:
        if not z.cells:
            continue
        cellset = set(z.cells)
        dist = {}
        q = deque()
        for c in z.cells:
            if any(n not in cellset for n in world.neighbours8(c)) or \
                    sum(1 for _ in world.neighbours8(c)) < 8:
                dist[c] = 0
                q.append(c)
        while q:
            c = q.popleft()
            for n in world.neighbours8(c):
                if n in cellset and n not in dist:
                    dist[n] = dist[c] + 1
                    q.append(n)
        # Room for a town, and then rather where the layout wants the zone
        # than a few steps deeper inside.
        cu, cv = z.center
        z.core = max(z.cells, key=lambda c: (
            min(dist.get(c, 0), 5),
            min(dist.get(c, 0), 9) - 14 * math.hypot(world.visual[c][0] - cu, world.visual[c][1] - cv)))


def closed_homes(world: World, zones: list[Zone], rng: random.Random) -> dict[int, int]:
    """``{home zone: zone}``: where a monolith leads from every home when no
    home has a tunnel; empty if the other zones do not hang together."""
    free = {z.index for z in zones if z.kind == "neutral" and z.cells}
    homes = [z for z in zones if z.kind == "player"]
    near = {i: set() for i in free}
    for (a, b), cells in _zone_adjacency(world, 0).items():
        if a in free and b in free and sum(world.is_open(0, c) for c in cells) >= 4:
            near[a].add(b)
            near[b].add(a)
    seen = set(sorted(free)[:1])
    stack = list(seen)
    while stack:
        for i in near[stack.pop()] - seen:
            seen.add(i)
            stack.append(i)
    # Nobody comes out in the middle of the map, nor two at one place.
    ends = [i for i in sorted(free) if zones[i].richness < 3]
    if seen != free or len(ends) < len(homes):
        return {}
    out = {}
    for _, home, end in sorted((math.dist(h.center, zones[i].center), h.index, i)
                               for h in homes for i in ends):
        if home not in out and end not in out.values():
            out[home] = end
    return out


def build_passages(world: World, level: int, zones: list[Zone], rng: random.Random,
                   avoid_player_links: bool = True, width: int = 3,
                   closed: frozenset = frozenset()) -> list[Passage]:
    """Mark obstacle bands between zones and open guarded passages.  Zones in
    ``closed`` get none: another way leads there."""
    pairs = _zone_adjacency(world, level)
    land_pairs = {}
    for (a, b), cells in pairs.items():
        land_cells = [c for c in cells if world.is_open(level, c)]
        if len(land_cells) >= 4:
            land_pairs[(a, b)] = land_cells
    links = _connect(zones, {pair: cells for pair, cells in land_pairs.items()
                             if closed.isdisjoint(pair)}, rng, avoid_player_links)
    zo = world.zone_of[level]
    band = set()
    for (a, b), cells in land_pairs.items():
        for c in cells:
            band.add(c)
            # Thicken the band to two tiles.
            for dx, dy in ORTHO:
                n = (c[0] + dx, c[1] + dy)
                if zo.get(n) == zo.get(c) and world.is_open(level, n) and rng.random() < 0.7:
                    band.add(n)
    passages = []
    for a, b in links:
        cells = land_pairs[(min(a, b), max(a, b))]
        # The opening sits near the middle of the shared border.
        mu = sum(world.visual[c][0] for c in cells) / len(cells)
        mv = sum(world.visual[c][1] for c in cells) / len(cells)
        inner = [c for c in cells if c not in world.rim] or cells
        mid = min(inner, key=lambda c: (world.visual[c][0] - mu) ** 2 + (world.visual[c][1] - mv) ** 2)
        opening = [c for c in band if world.tile_distance(c, mid) <= width // 2 + 1]
        for c in opening:
            band.discard(c)
        strength = 1
        za, zb = zones[a], zones[b]
        rich = max(za.richness, zb.richness)
        if za.kind == "player" and zb.kind == "player":
            strength = 3
        elif rich >= 3:
            strength = 4 if world.size >= 152 else 3
        elif rich == 2:
            strength = 3
        else:
            strength = 2
        passages.append(Passage(a, b, opening, guard_cell=mid, strength=strength))
    world.border[level] |= {c for c in band if world.is_open(level, c)}
    world.passages.extend(passages)
    return passages


# ---------------------------------------------------------------------------
# underground
# ---------------------------------------------------------------------------
def build_underground(world: World, plan: LayoutPlan, rng: random.Random,
                      surface_zones: list[Zone]) -> list[Zone]:
    """Caverns carved from rock, linked by tunnels.  No water underground."""
    lv = 1
    n = max(4, len(plan.players) + 1 + {76: 0, 152: 2, 228: 3, 304: 5}.get(plan.size, 2))
    net = rng.choices(("wheel", "web", "tree"), (0.35, 0.4, 0.25))[0]
    if net == "wheel":
        turn, spin = rng.uniform(0, 2 * math.pi), 2 * math.pi / (n - 1)
        pts = [(0.5, 0.5)]
        for i in range(n - 1):
            angle, r = turn + spin * (i + rng.uniform(-0.15, 0.15)), rng.uniform(0.33, 0.4)
            pts.append((0.5 + r * math.cos(angle), 0.5 + r * math.sin(angle)))
    else:
        pts = [(rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)) for _ in range(n)]
        pts = _relax(pts, 0, rng, 0.8 / math.sqrt(n))
    base = len(world.zones)
    zones = [Zone(base + i, lv, "cave", p, weight=1.0,
                  biome=rng.choice(list(UNDERGROUND_BIOMES)),
                  richness=2 if i else 3) for i, p in enumerate(pts)]
    owner = _warped_owner(world, zones, lv, rng, 0.12)
    world.zone_of[lv] = owner
    ter = world.terrain[lv]
    rock = world.rock[lv]
    size = world.size
    noise = Noise(rng, scale=size * 0.08, octaves=3)
    # Distance from each cell to its cave centre relative to the cave extent.
    extent: dict[int, float] = {}
    for c in world.cells:
        z = zones[owner[c] - base]
        u, v = world.visual[c]
        extent[z.index] = max(extent.get(z.index, 0.0), math.hypot(u - z.center[0], v - z.center[1]))
    for c in world.cells:
        z = zones[owner[c] - base]
        u, v = world.visual[c]
        rel = math.hypot(u - z.center[0], v - z.center[1]) / max(1e-6, extent[z.index])
        rel += (noise(u * size, v * size) - 0.5) * 0.5
        rock[c] = 0 if rel < 0.5 else 1
    # Caverns never touch: where two of them meet, cave rock divides them,
    # and only the tunnels below lead from one to the other.
    # The wall is uneven: one to four tiles on each side of the seam.
    seam = [c for c in world.cells
            if any(owner.get(n) != owner[c] for n in world.neighbours8(c))]
    depth = dict.fromkeys(seam, 0)
    front = list(seam)
    for d in range(1, 4):
        nxt = []
        for c in front:
            for n in world.neighbours8(c):
                if n not in depth and owner.get(n) == owner[c]:
                    depth[n] = d
                    nxt.append(n)
        front = nxt
    for c, d in depth.items():
        u, v = world.visual[c]
        if d <= 1 + int(noise(u * size * 1.7, v * size * 1.7) * 3.2):
            rock[c] = 1
    if plan.cave_biomes:
        left = []
        for z in zones:
            left = left or rng.sample(plan.cave_biomes, len(plan.cave_biomes))
            z.ground, z.biome = left.pop()
    world.zones.extend(zones)
    for i, j in _cave_links(world, lv, zones, net, rng):
        a = world.storage(*zones[i].center)
        b = world.storage(*zones[j].center)
        width, swing = rng.uniform(1.5, 2.1), rng.uniform(0, 2 * math.pi)
        for x, y, t in curve(a, b, rng, 0.18):
            for c in disc(world, x, y, width + 0.4 * math.sin(swing + 11 * t)):
                rock[c] = 0
    # Rim of the map is always rock.
    for c in world.cells:
        if sum(1 for _ in world.neighbours8(c)) < 8:
            rock[c] = 1
    # Remove isolated pockets.
    open_cells = {c for c in world.cells if not rock[c]}
    comps = sorted(_components(open_cells), key=len, reverse=True)
    for comp in comps[1:]:
        for c in comp:
            rock[c] = 1
    # Thin rock spikes look broken: smooth.
    for _ in range(2):
        change = {}
        for c in world.cells:
            solid = sum(1 for nn in world.neighbours8(c) if rock[nn])
            if rock[c] and solid <= 2:
                change[c] = 0
            elif not rock[c] and solid >= 7:
                change[c] = 1
        for c, v in change.items():
            rock[c] = v
    open_cells = {c for c in world.cells if not rock[c]}
    comps = sorted(_components(open_cells), key=len, reverse=True)
    for comp in comps[1:]:
        for c in comp:
            rock[c] = 1
    _even(world, lv)
    _wall_style(world, lv, rng)
    _paint_zone_terrain(world, lv, zones, rng, *((SURFACE_BIOMES, ONE_BIOME_PATCHES) if plan.cave_biomes
                                                 else (UNDERGROUND_BIOMES, UNDERGROUND_PATCHES)))
    _smooth_terrain(world, lv)
    for z in zones:
        z.cells = [c for c in world.cells if owner.get(c) == z.index and not rock[c]]
    _choose_cores(world, [z for z in zones if z.cells], lv)
    return zones


def cave_in(world: World, rng: random.Random, taken: set) -> None:
    """Turn a finished first level into caves.

    Everything ``taken`` by objects and paths stays open.  The bands between
    the zones become walls of rock, uneven like those of the caverns, and so
    do the edge of the map and nooks where nothing stands.
    """
    rock, border, size = world.rock[0], world.border[0], world.size
    near = {n for c in taken for n in world.neighbours8(c)} | taken
    noise = Noise(rng, scale=size * 0.08, octaves=3)
    pillars = Noise(rng, scale=max(6.0, size * 0.07), octaves=2)
    depth = {c: 0 for c in border | world.rim}
    front = list(depth)
    for d in range(1, 4):
        nxt = []
        for c in front:
            for n in world.neighbours8(c):
                if n not in depth:
                    depth[n] = d
                    nxt.append(n)
        front = nxt
    for c in world.cells:
        if c in taken:
            continue
        u, v = world.visual[c]
        if c in border:
            rock[c] = 1
        elif c not in near and (depth.get(c, 9) <= 1 + int(noise(u * size * 1.7, v * size * 1.7) * 3.2)
                                or pillars(u * size, v * size) > 0.66):
            rock[c] = 1
    for _ in range(3):                 # no spikes and no holes
        change = {}
        for c in world.cells:
            solid = sum(1 for n in world.neighbours8(c) if rock[n])
            if rock[c] and solid <= 2 and c not in border:
                change[c] = 0
            elif not rock[c] and solid >= 6 and c not in taken:
                change[c] = 1
        rock.update(change)
    _even(world, 0, taken)
    for comp in _components({c for c in world.cells if not rock[c]}):
        if not comp & taken:
            rock.update(dict.fromkeys(comp, 1))
    _wall_style(world, 0, rng)
    for z in (z for z in world.zones if z.level == 0):
        z.cells = [c for c in z.cells if not rock[c]]


def _even(world: World, lv: int, fixed=frozenset()) -> None:
    """No cracks in the rock a single tile wide: one that leads nowhere is
    filled, one that joins two places is widened.  ``fixed`` tiles stay open."""
    rock = world.rock[lv]
    ring = ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))

    def open_(c):
        return c in world.cell_set and not rock[c]

    def simple(c):
        """Whether the open tiles round ``c`` hang together without it."""
        x, y = c
        left = {(x + a, y + b) for a, b in ring if open_((x + a, y + b))}
        return len(_components(left)) == 1 if left else True

    def wide(c):
        x, y = c
        return any(all(open_((x + i + a, y + j + b)) for a in (0, 1) for b in (0, 1))
                   for i in (-1, 0) for j in (-1, 0))

    for _ in range(4):
        thin = [c for c in world.cells if not rock[c] and not wide(c)]
        for c in thin:
            if c not in fixed and simple(c):
                rock[c] = 1
        for c in thin:
            if rock[c] or wide(c):
                continue
            x, y = c
            blocks = [[(x + i + a, y + j + b) for a in (0, 1) for b in (0, 1)
                       if not open_((x + i + a, y + j + b))] for i in (-1, 0) for j in (-1, 0)]
            for block in sorted(blocks, key=len):
                if all(n in world.cell_set and n not in world.rim and simple(n) for n in block):
                    rock.update(dict.fromkeys(block, 0))
                    break


def _cave_links(world: World, lv: int, zones: list[Zone], net: str,
                rng: random.Random) -> list[tuple[int, int]]:
    """Which caves a tunnel joins; every cave can be reached.

    ``wheel``: a ring of caves with spokes to the one in the middle;
    ``web``: most neighbours are joined; ``tree``: branches and one loop.
    """
    n = len(zones)
    if net == "wheel":
        ring = [(i, i % (n - 1) + 1) for i in range(1, n)]
        spokes = rng.sample(range(1, n), max(3, round((n - 1) * rng.uniform(0.6, 1.0))))
        return list(dict.fromkeys(tuple(sorted(link)) for link in ring + [(0, i) for i in spokes]))
    base = zones[0].index
    near = sorted((math.dist(zones[a - base].center, zones[b - base].center), a - base, b - base)
                  for (a, b), cells in _zone_adjacency(world, lv).items() if len(cells) >= 4)
    links, spare, group = [], [], list(range(n))
    for _, i, j in near:
        if group[i] == group[j]:
            spare.append((i, j))
            continue
        links.append((i, j))
        old, new = group[j], group[i]
        group = [new if g == old else g for g in group]
    if net == "web":
        return links + [link for link in spare if rng.random() < 0.7]
    return links + spare[:1]


def _wall_style(world: World, lv: int, rng: random.Random) -> None:
    """The game has two kinds of cave rock, 1 and 2, each with its own walls.
    A map uses one of them, like nearly all original maps (two thirds kind 1):
    where the two touch, the game paints a bare strip of ground between them."""
    rock = world.rock[lv]
    kind = 1 if rng.random() < 2 / 3 else 2
    for c in world.cells:
        if rock[c]:
            rock[c] = kind


# ---------------------------------------------------------------------------
# paths
# ---------------------------------------------------------------------------
def shortest_path(passable, start, goal, neighbours, limit: int = 200000):
    """A* on the storage grid with 8-neighbour moves."""
    if start == goal:
        return [start]
    openq = [(0, 0, start)]
    came = {start: None}
    cost = {start: 0}
    steps = 0
    while openq and steps < limit:
        steps += 1
        _, g, c = heapq.heappop(openq)
        if c == goal:
            path = [c]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            return path[::-1]
        if g > cost.get(c, 1e9):
            continue
        for n in neighbours(c):
            if n != goal and not passable(n):
                continue
            ng = g + (14 if (n[0] != c[0] and n[1] != c[1]) else 10)
            if ng < cost.get(n, 1e9):
                cost[n] = ng
                came[n] = c
                h = max(abs(n[0] - goal[0]), abs(n[1] - goal[1])) * 10
                heapq.heappush(openq, (ng + h, ng, n))
    return None
