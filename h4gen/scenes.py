"""Landscapes of the land arena.

Every arena is the same duelling ground: two equal halves with a barrier
between them, small enough for one screen.  What differs is what closes it in
and what stands behind: a fence with fields, castle walls, a cave, a wood...
The buildings behind are scenery only: real huts, mines and castles, since the
game calls a map with anything else in their looks damaged, but out of reach.
"""

from __future__ import annotations

import math
import random
import struct
from collections import deque
from dataclasses import dataclass

from .biomes import scenery_suits
from .placement import Placed
from .world import NEIGHBOURS, WATER, Noise, World, _deep_water

HALF, SIDE = 5, 4            # a half is 5 tiles deep and 2 * 4 + 1 wide
SEEN = 13                    # how far behind the field there is anything to see
HUT, GEN, BANK = "Seer's hut.", "creature generators.", "creature bank."
WEEK, POWER, MISC = "mine.Weekly.", "power ups.", "miscellaneous."
LUCK, MOVE, SCOUT = "moral-luck boosters.", "movement modifiers.", "Shroud Removers."
SKILL, MANA = "Skill Enhancer.", "Mana Rechargers."


@dataclass(frozen=True)
class Scene:
    ground: tuple                  # the field
    around: tuple                  # grounds behind it
    ring: str                      # wild, fence, street, regular, evil, hedge, ruins, rock, sea
    wood: tuple                    # scenery that fills the ring, big and small
    barrier: tuple | str           # scenery of the barrier, or a line of fence, wall or pillars
    props: tuple                   # buildings behind the ring
    litter: tuple = ()             # small things lying about there
    heart: str = ""                # a fenced building that stays in the middle, only to look at
    icon: str = ""
    density: float = 0.25          # how thick the scenery grows farther out
    lying: float = 0.15            # and how much lies about
    road: int = 0                  # paving of the field


def _named(prefix: str, *names: str) -> tuple:
    return tuple(prefix + n for n in names)


SCENES = {
    "farm": Scene(
        (1, 0), ((1, 0), (1, 1)), "fence", ("trees.grass.oak", "trees.grass.willow", "trees.grass.plum"),
        "fence",
        (*_named(HUT, "Farmhouse", "House", "Normalhouse"), WEEK + "windmill", MISC + "tavern",
         MOVE + "Stables", MOVE + "Water Trough"),
        ("animals.pig", "animals.rooster", "animals.chicken", "flowers", "logs"),
        icon=WEEK + "windmill", density=0.06, lying=0.2),
    "town": Scene(
        (7, 0), ((7, 0),), "street", ("trees.grass.cherry", "trees.grass.plum"), "pillars",
        (*_named(HUT, "House", "Shop", "Mansion", "Normalhouse"),
         *_named(MISC, "tavern", "BlackSmith", "Trading Post"), GEN + "Guardhouse",
         LUCK + "Temple of Light", SKILL + "Library"),
        ("gardens", "flowers"), heart=MANA + "Magic Fountain", icon=HUT + "Mansion", density=0.05, lying=0.25, road=3),
    "castle": Scene(
        (1, 1), ((1, 0), (1, 1)), "regular", ("trees.grass.oak", "trees.pine", "rocks.grass"), "regular",
        ("castle.Haven.Fort", GEN + "Guardhouse", SCOUT + "Tower", POWER + "Training Grounds",
         MISC + "BlackSmith", BANK + "Keep", MOVE + "Stables"),
        ("flowers", "shrubs.grass"), icon=GEN + "Guardhouse", density=0.12),
    "garden": Scene(
        (1, 0), ((1, 0),), "hedge", ("trees.grass.cherry", "trees.grass.magnolia", "trees.grass.plum"),
        ("geysers.0",),
        (*_named(LUCK, "Temple of Light", "Temple of Nature", "Clover Field"), GEN + "Statuary Garden",
         HUT + "Mansion", MANA + "Lake of the Scarlet Swan", *_named(POWER, "Fountain of Fortune",
                                                                     "Sacred Fountain")),
        ("gardens", "flowers"), icon=GEN + "Statuary Garden", density=0.08, lying=0.35),
    "forest": Scene(
        (1, 1), ((1, 0), (1, 1)), "wild", ("trees.grass.oak", "trees.pine", "trees.grass.willow"),
        ("rocks.grass",),
        (HUT + "Mushroom", GEN + "Fae Trees", SCOUT + "Redwood Tree", WEEK + "woodcutters_cottage",
         BANK + "Forest Glenn", LUCK + "Faerie Ring"),
        ("logs", "mushrooms", "stumps"), icon=GEN + "Fae Trees", density=0.5),
    "autumn": Scene(
        (7, 1), ((7, 0), (7, 1)), "wild", ("trees.autumn", "rocks.grass"),
        ("lava flows-mud.mud",),
        (WEEK + "woodcutters_cottage", HUT + "Normalhouse", HUT + "Earthy", "mine.Sawmill",
         SKILL + "beastmaster's hut", GEN + "Wolf Den"),
        ("logs", "stumps"), icon=WEEK + "woodcutters_cottage", density=0.4),
    "mountains": Scene(
        (1, 1), ((1, 1), (2, 0)), "wild", ("mountains.grass rough", "rocks.rough", "trees.pine"),
        ("rocks.rough",),
        (BANK + "Red Dwarf Mines", WEEK + "Miner's Guilds", "mine.Gold", "mine.ore pit",
         BANK + "Griffin Nest", GEN + "Cliff Nest"),
        ("shrubs.grass", "logs"), icon=BANK + "Red Dwarf Mines", density=0.5),
    "snow": Scene(
        (5, 0), ((5, 0), (5, 1)), "wild", ("mountains.snow", "trees.snow", "rocks.snow"),
        ("rocks.snow", "dunes.snow"),
        (HUT + "Igloo", MOVE + "Winter Lodge", SCOUT + "Spires of Ice", "mine.Crystal",
         LUCK + "Temple of Order"),
        ("shrubs.snow", "animals.reindeer"), icon=HUT + "Igloo", density=0.4),
    "desert": Scene(
        (6, 0), ((6, 0), (6, 1)), "wild", ("mountains.desert", "rocks.sand", "dunes.sand", "trees.desert"),
        ("skeletons.0", "skeletons.rib cage", "skeletons.dragon", "dunes.sand"),
        (BANK + "Pyramid", POWER + "Sphinx", HUT + "Sun_Temple", GEN + "Nomad Tents", MOVE + "Desert Hut",
         MOVE + "Oasis"),
        ("shrubs.cactus", "skeletons"), icon=BANK + "Pyramid", density=0.3),
    "volcano": Scene(
        (4, 0), ((4, 0), (4, 1)), "wild", ("mountains.lava", "rocks.lava"),
        ("lava flows-mud.flow",),
        (GEN + "Altar of Fire", GEN + "Lava Tube", GEN + "Dragon Cave", BANK + "Imp Cache",
         HUT + "Obsidian", WEEK + "Imp Pit"),
        ("skeletons",), icon=GEN + "Lava Tube", density=0.4, lying=0.06),
    "swamp": Scene(
        (3, 0), ((3, 0), (3, 1)), "wild", ("trees.swamps", "rocks.swamp", "trees.grass.willow"),
        ("lava flows-mud.mud",),
        (SKILL + "Witch's Hut", GEN + "Hydra Pond", MOVE + "Wet Log Inn", HUT + "Mushroom",
         HUT + "Dillapidated House", HUT + "Evil Temple"),
        ("shrubs.reeds", "shrubs.cattails.0", "animals.frog", "logs"), icon=SKILL + "Witch's Hut",
        density=0.35, lying=0.25),
    "graveyard": Scene(
        (7, 1), ((7, 0), (7, 1)), "evil", ("trees.dead", "rocks.rough"), "evil",
        (GEN + "Cemetery", BANK + "Graveyard", BANK + "Crypt", HUT + "Bone", LUCK + "Temple of Darkness",
         HUT + "Evil Temple"),
        ("skeletons", "animals.crow", "stumps"), icon=GEN + "Cemetery", density=0.15),
    "ruins": Scene(
        (2, 0), ((2, 0), (2, 1)), "ruins", ("burned out buildings", "trees.dead"),
        ("burned out buildings",),
        (BANK + "ruins", HUT + "Dillapidated House", HUT + "Desolate", "mine.Abandoned.Sawmill"),
        ("skeletons", "stumps", "logs"), icon=BANK + "ruins", density=0.25),
    "camp": Scene(
        (2, 0), ((2, 0), (2, 1)), "wild", ("mountains.rough", "rocks.rough"),
        ("skeletons.0", "skeletons.rib cage", "rocks.rough"),
        (GEN + "Orc Camp", GEN + "Ogre Fort", GEN + "Cyclops Cave", GEN + "Berserker Dwelling",
         MOVE + "Barbarian's Camp", POWER + "Mercenary Camp", GEN + "Behemoth Crag"),
        ("shrubs.rough", "skeletons", "logs"), icon=GEN + "Orc Camp", density=0.35),
    "academy": Scene(
        (1, 0), ((1, 0), (1, 1)), "regular", ("trees.grass.magnolia", "trees.grass.oak"), "pillars",
        (BANK + "Ivory Tower", *_named(SKILL, "School of Magic", "Library", "Magic University"),
         "mage_guilds.order", "mage_guilds.life", "shrines.Order 4", WEEK + "Apprentice's Lab",
         MANA + "Magician's Pool"),
        ("geysers.magic", "flowers", "gardens"), icon=BANK + "Ivory Tower", density=0.1, lying=0.25),
    "cave": Scene(
        (8, 0), ((8, 0), (8, 1)), "rock", ("rocks.subterranean", "trees.subterranean"),
        ("cracks-holes.crack",),
        (HUT + "Cave", GEN + "PillarOfEyes", GEN + "Minotaur's Maze", "mine.Gem", "mine.Crystal",
         HUT + "Mushroom", BANK + "Lair"),
        ("mushrooms",), icon=HUT + "Cave", density=0.3, lying=0.25),
    "pirates": Scene(
        (6, 0), ((6, 0),), "sea", ("trees.desert", "rocks.sand"),
        ("rocks.sand", "skeletons.0", "skeletons.rib cage"),
        (BANK + "Pirate Islands", BANK + "Shipwreck", BANK + "Derelict Ship", BANK + "Shipwreck 2",
         HUT + "Houseboat", GEN + "Pirates Cove", "water objects.buoy"),
        icon=GEN + "Pirates Cove", density=0.06),
}
# Buildings open towards the player's eye, so they stand behind the field and
# face it.  These look the same from all sides and may lie in front as well.
ROUND = (LUCK + "Clover Field", LUCK + "Faerie Ring", MANA + "Lake of the Scarlet Swan", MOVE + "Oasis",
         MOVE + "Water Trough", MANA + "Magic Fountain")
# A line of these is one tile thick; other barriers take two.
THIN = ("regular", "evil", "pillars")
# The islet in a lake is the oldest of them; see ``world.build_surface``.
ISLAND = "island"
ISLAND_ICON = MOVE + "Lighthouse"
ARENA_SCENES = ("random", ISLAND, *SCENES)
# Rings that run straight along the tiles; the others follow an uneven field.
STRAIGHT = ("fence", "street", "regular", "evil", "hedge", "ruins")


def lay_ground(w: World, zones: list, scene: Scene, rng: random.Random) -> None:
    """Shape the field, its two halves and the barrier, and paint the ground."""
    mid = w.size // 2
    turned = rng.random() < 0.5            # which way the barrier runs
    bumps = [rng.uniform(-0.18, 0.18) for _ in range(HALF * 9)]

    def spot(across: int, along: int):
        return (mid + along, mid + across) if turned else (mid + across, mid + along)

    thick = 1 if scene.barrier in THIN and not scene.heart else 2
    # The second half mirrors the first one.
    middle = {spot(across, along) for across in range(thick) for along in range(-SIDE, SIDE + 1)}
    sides = ([], [])
    for deep in range(HALF):
        for along in range(-SIDE, SIDE + 1):
            if scene.ring in STRAIGHT or deep < 3 or \
                    (deep / 5.2) ** 2 + (along / 5.4) ** 2 <= 1 + bumps[deep * 9 + along + SIDE]:
                sides[0].append(spot(-deep - 1, along))
                sides[1].append(spot(deep + thick, along))
    field = middle.union(*sides)
    w.scene_field = field
    w.scene_turned = turned
    far = _distances(w, field)
    w.scene_far = far
    noise = Noise(rng, scale=5.0, octaves=2)
    other = Noise(rng, scale=4.0, octaves=2)
    w.border[0].clear()
    w.cliffs = set()
    for c in w.cells:
        rough = noise(*c)
        w.terrain[0][c] = scene.ground
        if c not in field and len(scene.around) > 1 and rough > 0.55:
            w.terrain[0][c] = next(g for g in scene.around if g != scene.ground)
        d = far.get(c, 99)
        if scene.ring == "sea" and d > 1.5 + 2.5 * other(*c):
            w.terrain[0][c] = WATER
        if scene.ring == "rock" and d > 3 + 3 * other(*c):
            w.rock[0][c] = 1
    if scene.ring == "rock":
        w.dark[0] = True
    if scene.ring == "sea":
        _deep_water(w)
    if scene.road:
        for c in field:
            w.road[0][c] = scene.road
    first, second = rng.sample((0, 1), 2)
    for z, side in zip(zones, (first, second)):
        z.cells = sorted(sides[side])
        z.ground = scene.ground
        # Both start as far from the barrier, in the middle of their half.
        z.core = spot(2 + thick if side else -3, 0)
        for c in w.cells:
            if (c[1] if turned else c[0]) > mid if side else (c[1] if turned else c[0]) <= mid:
                w.zone_of[0][c] = z.index
    w.border[0] |= middle


def _distances(w: World, field: set) -> dict:
    far = dict.fromkeys(field, 0)
    todo = deque(field)
    while todo:
        c = todo.popleft()
        for n in w.neighbours8(c):
            if n not in far:
                far[n] = far[c] + 1
                todo.append(n)
    return far


class _Painter:
    def __init__(self, b, scene: Scene):
        self.b, self.w, self.occ, self.rng, self.scene = b, b.world, b.occ, b.rng, scene
        self.field, self.far = b.world.scene_field, b.world.scene_far
        self.top = max(x for x, _ in self.field), max(y for _, y in self.field)
        self.low = min(x for x, _ in self.field), min(y for _, y in self.field)
        self.looks = {t.model.lower(): t for t in b.cat.of_type("decorative", "nothing")}
        # Of each building the plainest record: no story, no army, no reward.
        self.houses: dict = {}
        for t in sorted((t for ts in b.cat.templates.values() for t in ts), key=lambda t: len(t.raw)):
            self.houses.setdefault(t.model.lower(), t)

    # -- one object --------------------------------------------------------
    def cells(self, model: str, c) -> tuple[list, list]:
        s = self.b.k.shape(model)
        return ([(c[0] + i, c[1] + j) for i in range(s.width) for j in range(s.height)],
                [(c[0] + i, c[1] + j) for i, j in s.blocked])

    def put(self, model: str, c) -> None:
        cells, blocked = self.cells(model, c)
        t = self.looks.get(model.lower()) or self.houses[model.lower()]
        raw = bytearray(struct.pack("<iii", c[0], c[1], 0) + t.raw[12:])
        if t.owner_off is not None:
            raw[t.owner_off] = 6               # nobody's
        self.occ.objects.append(Placed(bytes(raw), t.type, t.model, c[0], c[1], 0, None, cells, blocked,
                                       decor=True))
        self.occ.decor[0] |= set(cells)
        self.occ.blocked[0] |= set(blocked)

    def free(self, c) -> bool:
        return (c in self.w.cell_set and c not in self.occ.blocked[0] and c not in self.occ.decor[0]
                and c not in self.occ.used[0])

    def bare(self, c) -> bool:
        return (c in self.w.cell_set and c not in self.occ.blocked[0] and c not in self.occ.used[0])

    def front(self, c) -> bool:
        """Between the field and the player's eye."""
        return c[0] > self.top[0] or c[1] > self.top[1]

    def fence(self, x0: int, y0: int, x1: int, y1: int) -> None:
        # Each piece runs along the edge of its tile that is nearer the middle.
        ring = {(x0, y0): "bottom", (x1, y0): "right", (x0, y1): "left", (x1, y1): "top"}
        for x in range(x0 + 1, x1):
            ring[x, y0], ring[x, y1] = "se", "nw"
        for y in range(y0 + 1, y1):
            ring[x0, y], ring[x1, y] = "sw", "ne"
        for c, part in ring.items():
            self.put(f"walls.fence.{part}", c)

    def wall(self, style: str, x0: int, y0: int, x1: int, y1: int) -> None:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                if x in (x0, x1) or y in (y0, y1):
                    post = x in (x0, x1) and y in (y0, y1)
                    part = "03" if post else "01" if x in (x0, x1) else "02"
                    self.put(f"walls.{style}.{part}", (x, y))

    # -- the parts ---------------------------------------------------------
    def line(self) -> None:
        """Fence, wall or hedge right round the field."""
        ring = self.scene.ring
        x0, x1 = min(x for x, _ in self.field) - 1, self.top[0] + 1
        y0, y1 = min(y for _, y in self.field) - 1, self.top[1] + 1
        rows = [(x, y) for x in range(x0 + 1, x1) for y in (y0, y1)]
        columns = [(x, y) for y in range(y0 + 1, y1) for x in (x0, x1)]
        corners = [(x0, y0), (x1, y0), (x0, y1), (x1, y1)]
        if ring in ("fence", "street"):
            self.fence(x0, y0, x1, y1)
        elif ring in ("regular", "evil"):
            self.wall(ring, x0, y0, x1, y1)
        elif ring == "hedge":
            # A hedge can be walked through, unlike the trees behind it: where
            # the barrier meets it two pillars part the halves for good.
            for c in (*rows, *columns):
                if any(n in self.w.border[0] and (n[0] == c[0] or n[1] == c[1])
                       for n in self.w.neighbours8(c)):
                    self.put("columns.1", c)
            for line, size, (dx, dy) in ((sorted([*corners, *rows], key=lambda c: (c[1], c[0])), 0, (1, 0)),
                                         (sorted(columns), 1, (0, 1))):
                for c in line:
                    if not self.free(c):
                        continue
                    n = (c[0] + dx, c[1] + dy)
                    looks = ((("14", "16"), ("13", "15"))[size] if n in line and self.free(n)
                             else ("05", "06"))
                    self.put("shrubs.vines." + self.rng.choice(looks), c)

    def buildings(self) -> int:
        """Buildings behind the field, never right beside it: a hero must not
        come near enough to enter one."""
        w, rng, ring = self.w, self.rng, self.scene.ring
        near = {"hedge": 3, "sea": 4}.get(ring, 2)
        packed = ring in ("street", "ruins")
        props = sorted(rng.sample(self.scene.props, len(self.scene.props)),
                       key=lambda m: -self.b.k.shape(m).width * self.b.k.shape(m).height)
        limit = 6 if ring == "street" else 8        # houses stay inside the town wall
        wide = [c for c in w.cells if near <= self.far.get(c, 99) <= limit]
        centre = [(a + z + 1) / 2 for a, z in zip(self.low, self.top)]
        made: list = []
        for turn in range(1 if ring == "sea" else 3 if packed else 2):
            for model in props:
                s = self.b.k.shape(model)
                size = max(s.width, s.height)
                if turn and (size > 2 or not model.startswith((HUT, GEN, MISC, "mine.", WEEK))):
                    continue
                best = None
                for c in rng.sample(wide, len(wide)):
                    cells = self.cells(model, c)[0]
                    if not all(self.free(q) and near <= self.far[q] <= limit + 1 and q not in w.rim
                               and w.is_water(0, q) == (ring == "sea") for q in cells):
                        continue
                    if ring != "sea":
                        if not all(scenery_suits(model, w.terrain[0][q][0], w.dark[0]) for q in cells):
                            continue
                        if model not in ROUND and any(self.front(q) for q in cells):
                            continue
                    gap = min((max(abs(c[0] - x), abs(c[1] - y)) for m, x, y in made if m == model),
                              default=99)
                    beside = any(n in taken for q in cells for n in w.neighbours8(q)) if (
                        taken := {q for m, x, y in made for q in self.cells(m, (x, y))[0]}) else False
                    if gap < 5 or (beside and not packed):
                        continue
                    score = (math.hypot(c[0] + s.width / 2 - centre[0], c[1] + s.height / 2 - centre[1])
                             + rng.random() * (1 if packed else 3))
                    if best is None or score < best[0]:
                        best = score, c
                if best:
                    self.put(model, best[1])
                    made.append((model, *best[1]))
        for model, x, y in made if ring == "rock" else ():
            for q in self.cells(model, (x, y))[0]:
                for n in (q, *w.neighbours8(q)):
                    w.rock[0][n] = 0
        return len(made)

    def crop_kinds(self) -> list:
        by: dict = {}
        for t in self.b.cat.of_type("decorative"):
            if t.model.lower().startswith("farms.green"):
                s = self.b.k.shape(t.model)
                by.setdefault(t.minor, {})[s.width, s.height] = t.model
        return [by[k] for k in sorted(by) if (1, 1) in by[k]]

    def sow(self, patch: list, kinds: list) -> None:
        """One crop on all of ``patch``."""
        looks, left = self.rng.choice(kinds), set(patch)
        for c in patch:
            if c in left:
                sizes = [s for s in looks if all((c[0] + i, c[1] + j) in left
                                                 for i in range(s[0]) for j in range(s[1]))]
                model = looks[self.rng.choice(sizes)]
                left -= set(self.cells(model, c)[0])
                self.put(model, c)

    def crops(self) -> None:
        """Strips of one crop each behind the fence."""
        kinds = self.crop_kinds()
        for _ in range(400):
            x, y = self.rng.choice(self.w.cells)
            wide, high = self.rng.randint(3, 5), self.rng.randint(3, 6)
            patch = [(x + i, y + j) for i in range(wide) for j in range(high)]
            if all(self.free(c) and 2 <= self.far.get(c, 0) <= 11 for c in patch) and not any(
                    n in self.occ.decor[0] and self.far[n] > 1 for c in patch for n in self.w.neighbours8(c)):
                self.sow(patch, kinds)

    def pool(self, families: tuple, biggest: int = 36) -> list:
        out = []
        for model in self.looks:
            if model.startswith(families):
                s = self.b.k.shape(model)
                if s.blocked and s.width * s.height <= biggest:
                    out.append(model)
        return sorted(out)

    def grow(self, c, pool: list, inside: set | None = None, near: int = 1) -> bool:
        """One piece of ``pool`` over ``c``, on tiles of its own ground."""
        for _ in range(12):
            family = self.rng.choice(sorted({m.rsplit(".", 1)[0] for m in pool}))
            model = self.rng.choice([m for m in pool if m.rsplit(".", 1)[0] == family])
            dx, dy = self.rng.choice(self.b.k.shape(model).blocked)
            at = (c[0] - dx, c[1] - dy)
            cells, blocked = self.cells(model, at)
            # A single piece also fills a corner that a bigger one leaves open.
            open_ = self.free if len(cells) > 1 else self.bare
            if not all(open_(q) and not self.w.rock[0][q] and (
                    q in inside if inside is not None else self.far.get(q, 0) >= near) for q in cells):
                continue
            wet = model.startswith("rocks.water")
            if any(self.w.is_water(0, q) != wet for q in cells):
                continue
            if not wet and not all(scenery_suits(model, self.w.terrain[0][q][0], self.w.dark[0])
                                   for q in blocked):
                continue
            if len(cells) > 4 and any(self.front(q) and self.far[q] <= 2 for q in cells):
                continue               # no mountain in front of the heroes
            self.put(model, at)
            return True
        return False

    def fill(self, cells, families: tuple, inside: set | None = None) -> None:
        """Close all of ``cells``: big pieces first, then single ones."""
        for biggest in (36, 4, 1):
            pool = self.pool(families, biggest)
            for c in self.rng.sample(sorted(cells), len(cells)):
                if pool and self.bare(c):
                    self.grow(c, pool, inside)

    def scenery(self) -> None:
        ring = self.scene.ring
        if ring in ("wild", "ruins", "rock", "sea", "hedge"):
            near = 2 if ring == "hedge" else 1
            self.fill([c for c, d in self.far.items() if d == near and not self.w.rock[0][c]
                       and c not in self.occ.blocked[0]], self.scene.wood)
        start = 3 if ring in STRAIGHT else 2
        wood, sea = self.pool(self.scene.wood), self.pool(("rocks.water",))
        litter = [m for m in self.looks if m.startswith(self.scene.litter or ("-",))
                  and not self.b.k.shape(m).blocked]
        for c, d in sorted(self.far.items(), key=lambda i: (i[1], i[0])):
            if not start - 1 <= d <= SEEN or not self.free(c) or self.w.rock[0][c]:
                continue
            wet, roll = self.w.is_water(0, c), self.rng.random()
            if roll < self.scene.density and d >= (5 if wet else start):
                self.grow(c, sea if wet else wood, near=2)
            elif not wet and litter and roll > 1 - self.scene.lying:
                self.strew(c, litter)

    def strew(self, c, pool: list) -> None:
        """Something small that nobody trips over."""
        family = self.rng.choice(sorted({m.split(".")[0] for m in pool}))
        for _ in range(6):
            model = self.rng.choice([m for m in pool if m.split(".")[0] == family])
            cells = self.cells(model, c)[0]
            if all(self.free(q) and not self.w.rock[0][q] and self.far.get(q, 0) >= 2
                   and scenery_suits(model, self.w.terrain[0][q][0], self.w.dark[0]) for q in cells):
                self.put(model, c)
                return

    def middle(self) -> None:
        """The barrier, and what stays in the middle once it is gone."""
        band, m, turned = self.w.border[0], self.w.size // 2, self.w.scene_turned
        style = self.scene.barrier
        if self.scene.heart:
            self.put(self.scene.heart, (m, m))
            self.fence(m - 1, m - 1, m + 2, m + 2)
            band -= {(x, y) for x in range(m - 1, m + 3) for y in range(m - 1, m + 3)}
        if style == "fence":               # a strip of crops fenced on both sides
            for x, y in sorted(band):
                late = (y if turned else x) > m
                self.put("walls.fence." + (("se" if late else "nw") if turned else
                                           ("sw" if late else "ne")), (x, y))
            self.sow(sorted(band), self.crop_kinds())
        elif style in ("regular", "evil"):
            for c in band:
                self.put(f"walls.{style}.{'02' if turned else '01'}", c)
        elif style == "pillars":
            for c in sorted(band):
                self.put("columns.1", c)
        else:
            self.fill(band, style, inside=band)


def paint(b, scene: Scene) -> int:
    """Everything that stands on the arena but the heroes; how many buildings."""
    p = _Painter(b, scene)
    p.middle()
    p.line()
    if scene.ring == "street":             # the town wall, wider behind the houses
        p.wall("regular", *(v - 8 for v in p.low), *(v + 4 for v in p.top))
    made = p.buildings()
    if scene.ring == "fence":
        p.crops()
    p.scenery()
    return made


def tidy(b) -> None:
    """Take away small growth that came to lie on ground it does not suit."""
    w = b.world
    b.occ.objects[:] = [p for p in b.occ.objects if not p.decor or p.blocked or w.is_water(0, (p.x, p.y))
                        or all(scenery_suits(p.model, w.terrain[0][c][0], w.dark[0]) for c in p.cells)]


def _spread(w: World, blocked: set, start) -> set:
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for dx, dy in NEIGHBOURS:
            n = (x + dx, y + dy)
            if n not in seen and w.is_open(0, n) and n not in blocked:
                seen.add(n)
                todo.append(n)
    return seen


def fault(b) -> str:
    """What is wrong with the arena as built, or nothing."""
    w, blocked = b.world, b.occ.blocked[0]
    a, z = [(x, y) for x, y, _ in b.starts][:2]
    one, two = _spread(w, blocked, a), _spread(w, blocked, z)
    if one & two:
        return "the barrier of the arena has a gap"
    after = _spread(w, blocked - w.border[0], a)
    near = {n for c in after for n in (c, *w.neighbours8(c))}
    for p in b.occ.objects:
        if p.type not in ("decorative", "nothing", "__army__") and not near.isdisjoint(p.cells):
            return f"{p.model} can be reached from the arena"
    outside = 2 if b.scene.ring == "hedge" else 1
    if any(w.scene_far[c] >= outside for c in after):
        return "the arena is not closed"
    if z not in after or len(one) != len(two):
        return "the halves of the arena differ"
    return ""
