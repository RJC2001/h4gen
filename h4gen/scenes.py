"""Landscapes of the arena, on land and at sea.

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
from .world import DEEP_WATER, NEIGHBOURS, WATER, Noise, World, _deep_water

HALF, SIDE = 5, 4            # a half is 5 tiles deep and 2 * 4 + 1 wide
SEEN = 13                    # how far behind the field there is anything to see
HUT, GEN, BANK = "Seer's hut.", "creature generators.", "creature bank."
WEEK, POWER, MISC = "mine.Weekly.", "power ups.", "miscellaneous."
LUCK, MOVE, SCOUT = "moral-luck boosters.", "movement modifiers.", "Shroud Removers."
SKILL, MANA = "Skill Enhancer.", "Mana Rechargers."
SEA = WATER
MAGIC, LIFE, ORDER, CURSED, SCORCHED, GARDEN, GLORY = ((t, 0) for t in range(12, 19))
STONE = 1                    # the grey road; the game's cobblestones look like sand


@dataclass(frozen=True)
class Scene:
    ground: tuple                  # the field
    around: tuple                  # grounds behind it
    ring: str                      # wild, fence, columns, gargoyles, regular, evil, hedge, ruins, rock, sea
    wood: tuple                    # scenery that fills the ring, big and small
    barrier: tuple | str           # fence, beds, or scenery: every map takes one of these kinds
    props: tuple                   # buildings behind the ring
    litter: tuple = ()             # small things lying about there
    heart: str = ""                # a fenced building that stays in the middle, only to look at
    icon: str = ""
    density: float = 0.25          # how thick the scenery grows farther out
    lying: float = 0.15            # and how much lies about
    road: int = 0                  # paving, all over the map
    wall: str = ""                 # a second wall, round the whole town
    floats: tuple = ()             # plants a ship sails through
    quay: bool = False             # open sea in front, the town behind only

    @property
    def sea(self) -> bool:
        return self.ground[0] == 0


def _named(prefix: str, *names: str) -> tuple:
    return tuple(prefix + n for n in names)


BONES = ("skeletons.0", "skeletons.rib cage", "skeletons.dragon")
SCENES = {
    "island": Scene(
        (1, 1), ((6, 0),), "sea", ("trees.desert", "rocks.sand"), ("rocks.grass", "trees.grass.willow"),
        (MOVE + "Lighthouse", HUT + "Normalhouse", HUT + "Houseboat", BANK + "Derelict Ship",
         "water objects.buoy", "water objects.Sea Chest", BANK + "Shipwreck 2"),
        ("shrubs.cactus", "flowers"), icon=MOVE + "Lighthouse", density=0.12, lying=0.3,
        floats=("water objects.kelp",)),
    "farm": Scene(
        (1, 0), ((1, 0), (1, 1)), "fence", ("trees.grass.oak", "trees.grass.willow", "trees.grass.plum"),
        "fence",
        (*_named(HUT, "Farmhouse", "House", "Normalhouse"), WEEK + "windmill", MISC + "tavern",
         MOVE + "Stables", MOVE + "Water Trough"),
        ("animals.pig", "animals.rooster", "animals.chicken", "flowers", "logs"),
        icon=WEEK + "windmill", density=0.06, lying=0.2),
    "town": Scene(
        (7, 0), ((7, 0),), "columns", (), ("geysers.0",),
        (*_named(HUT, "House", "Shop", "Mansion", "Normalhouse"),
         *_named(MISC, "tavern", "BlackSmith", "Trading Post"), GEN + "Guardhouse",
         LUCK + "Temple of Light", SKILL + "Library"),
        heart=MANA + "Magic Fountain", icon=HUT + "Mansion", density=0, road=STONE, wall="regular"),
    "castle": Scene(
        (7, 0), ((7, 0),), "regular", (), ("columns.1", "columns.2"),
        ("castle.Haven.Fort", SCOUT + "Tower", BANK + "Keep", SKILL + "War College",
         *_named(GEN, "Archery Range", "Ballista Works", "Barracks", "Knight's Chapter", "Siege_workshop",
                 "Squire's Guild"), *_named(POWER, "Training Grounds", "arena_might"),
         LUCK + "Victory Flag Blue", LUCK + "Victory Flag Red", MISC + "BlackSmith"),
        icon=GEN + "Knight's Chapter", density=0, road=STONE, wall="regular"),
    "necropolis": Scene(
        (4, 1), ((4, 1),), "evil", (), ("columns.3", "columns.4", BONES),
        ("castle.Necropolis.Fort", *_named(GEN, "Dark_knights_sanctum", "Parapet", "Mansion", "Torture Chamber",
                                           "Temple of the Damned", "Kennels"), "mage_guilds.death"),
        ("skeletons",), icon="mage_guilds.death", density=0, lying=0.06, wall="evil"),
    "darktown": Scene(
        (7, 1), ((7, 1),), "gargoyles", (), ("burned out buildings.0",),
        (*_named(HUT, "Dillapidated House", "Evil Temple", "Mansion", "Obsidian"),
         LUCK + "Temple of Darkness", GEN + "Den Of thieves", *_named(MISC, "tavern", "BlackSmith")),
        ("animals.crow", "skeletons"), icon=HUT + "Evil Temple", density=0, lying=0.06, road=STONE),
    "garden": Scene(
        GARDEN, (GARDEN, (1, 1)), "hedge", ("trees.grass.cherry", "trees.grass.magnolia", "trees.grass.plum"),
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
        ("lava flows-mud.mud", "rocks.grass"),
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
        ("rocks.snow",),
        (HUT + "Igloo", MOVE + "Winter Lodge", SCOUT + "Spires of Ice", "mine.Crystal",
         LUCK + "Temple of Order"),
        ("shrubs.snow", "animals.reindeer"), icon=HUT + "Igloo", density=0.4),
    "desert": Scene(
        (6, 0), ((6, 0), (6, 1)), "wild", ("mountains.desert", "rocks.sand", "dunes.sand", "trees.desert"),
        (BONES, "rocks.sand"),
        (BANK + "Pyramid", POWER + "Sphinx", HUT + "Sun_Temple", GEN + "Nomad Tents", MOVE + "Desert Hut",
         MOVE + "Oasis"),
        ("shrubs.cactus", "skeletons"), icon=BANK + "Pyramid", density=0.3),
    "volcano": Scene(
        (4, 0), ((4, 0), (4, 1)), "wild", ("mountains.lava", "rocks.lava"),
        ("lava flows-mud.flow", "geysers.lava", "cracks-holes.lava"),
        (GEN + "Altar of Fire", GEN + "Lava Tube", GEN + "Dragon Cave", BANK + "Imp Cache",
         HUT + "Obsidian", WEEK + "Imp Pit"),
        ("skeletons",), icon=GEN + "Lava Tube", density=0.4, lying=0.06),
    "swamp": Scene(
        (3, 0), ((3, 0), (3, 1)), "wild", ("trees.swamps", "rocks.swamp", "trees.grass.willow"),
        ("lava flows-mud.mud", "rocks.swamp"),
        (SKILL + "Witch's Hut", GEN + "Hydra Pond", MOVE + "Wet Log Inn", HUT + "Mushroom",
         HUT + "Dillapidated House", HUT + "Evil Temple"),
        ("shrubs.reeds", "shrubs.cattails.0", "animals.frog", "logs"), icon=SKILL + "Witch's Hut",
        density=0.35, lying=0.25),
    "graveyard": Scene(
        (7, 1), ((7, 0), (7, 1)), "wild", ("trees.dead", "rocks.rough"),
        (BONES, "columns.3"),
        (GEN + "Cemetery", BANK + "Graveyard", BANK + "Crypt", HUT + "Bone", LUCK + "Temple of Darkness", "shrines.Death 4",
         MISC + "Dark_Castle"),
        ("skeletons", "animals.crow", "stumps"), icon=GEN + "Cemetery", density=0.25),
    "ruins": Scene(
        (2, 0), ((2, 0), (2, 1)), "ruins", ("burned out buildings", "trees.dead"),
        ("burned out buildings.0", "columns.1", "rocks.rough"),
        (BANK + "ruins", HUT + "Dillapidated House", HUT + "Desolate", "mine.Abandoned.Sawmill"),
        ("skeletons", "stumps", "logs"), icon=BANK + "ruins", density=0.25),
    "camp": Scene(
        (2, 0), ((2, 0), (2, 1)), "wild", ("mountains.rough", "rocks.rough"),
        (BONES, "rocks.rough"),
        (GEN + "Orc Camp", GEN + "Ogre Fort", GEN + "Cyclops Cave", GEN + "Berserker Dwelling",
         MOVE + "Barbarian's Camp", POWER + "Mercenary Camp", GEN + "Behemoth Crag"),
        ("shrubs.rough", "skeletons", "logs"), icon=GEN + "Orc Camp", density=0.35),
    "academy": Scene(
        (1, 0), ((1, 0), (1, 1)), "wild", ("trees.grass.magnolia", "trees.grass.cherry"), "beds",
        (BANK + "Ivory Tower", *_named(SKILL, "School of Magic", "Library", "Magic University"),
         "mage_guilds.order", "mage_guilds.life", "shrines.Order 4", MANA + "Magician's Pool"),
        ("geysers.magic", "flowers", "gardens"), icon=BANK + "Ivory Tower", density=0.1, lying=0.25),
    "cave": Scene(
        (8, 0), ((8, 0), (8, 1)), "rock", ("rocks.subterranean", "trees.subterranean"),
        ("cracks-holes.crack", "rocks.subterranean"),
        (HUT + "Cave", GEN + "PillarOfEyes", GEN + "Minotaur's Maze", "mine.Gem", "mine.Crystal",
         HUT + "Mushroom", BANK + "Lair"),
        ("mushrooms",), icon=HUT + "Cave", density=0.3, lying=0.25),
    "orchard": Scene(
        (1, 0), ((1, 0), (1, 1)), "wild", ("trees.grass.plum",), ("rocks.grass",),
        (*_named(GEN, "Wine_Keg", "Halfling Burrow", "Homestead"), HUT + "Farmhouse", MISC + "tavern",
         MOVE + "Water Trough"),
        ("flowers", "animals.rooster"), icon=GEN + "Wine_Keg", density=0.3, lying=0.25),
    "frozen": Scene(
        (5, 1), ((5, 1),), "wild", ("mountains.snow", "dunes.snow"), ("geysers.0",),
        (*_named(GEN, "Ice Gate", "Altar of Water", "Wolf Den"), SCOUT + "Spires of Ice",
         SCOUT + "IceSpire_sprite", "mine.Crystal"),
        ("shrubs.snow tufts",), icon=GEN + "Ice Gate", density=0.25, lying=0.06),
    "dragons": Scene(
        (4, 1), ((4, 1),), "wild", ("mountains.lava", "rocks.lava"), (BONES, "rocks.lava"),
        (*_named(GEN, "Dragon Cave", "Dragon Graveyard"), BANK + "Dragon City", "mine.Gold", MISC + "Dark_Castle"),
        ("skeletons",), icon=GEN + "Dragon Cave", density=0.3, lying=0.12),
    "magicplains": Scene(
        MAGIC, (MAGIC, (5, 0)), "wild", ("trees.snow", "rocks.snow"), ("geysers.0", "rocks.snow"),
        (*_named(GEN, "Mage Tower", "Cloud Castle", "Altar of Air", "Golem Factory"), MANA + "Mana Vortex",
         POWER + "Learning Stone"),
        ("geysers.magic",), icon=GEN + "Cloud Castle", density=0.15, lying=0.08),
    "lifefield": Scene(
        LIFE, (LIFE, (1, 1)), "wild", ("trees.grass.oak", "rocks.grass"), ("rocks.grass",),
        (*_named(GEN, "Altar of Light", "Monestary", "Unicorn Glade"), LUCK + "Temple of Light",
         "mage_guilds.life", "shrines.Life 5"),
        ("flowers",), icon=GEN + "Altar of Light", density=0.12, lying=0.15),
    "enchanted": Scene(
        ORDER, (ORDER,), "columns", ("trees.grass.magnolia",), ("columns.2", "geysers.0"),
        (*_named(GEN, "Golden Pavilion", "Dragon Factory", "Altar of Wishes"), LUCK + "Temple of Order",
         "mage_guilds.order", "shrines.Order 5"),
        ("flowers",), icon=LUCK + "Temple of Order", density=0.14, lying=0.12),
    "cursed": Scene(
        CURSED, (CURSED, (7, 0)), "wild", ("trees.dead",), (BONES, "cracks-holes.crack"),
        (*_named(GEN, "Spawning Pit", "Temple of the Damned", "Black Wood", "Barrow Mound", "Ward_sorcery"),
         LUCK + "Temple of Darkness", "mage_guilds.death", MISC + "Dark_Castle"),
        ("skeletons", "animals.crow"), icon=LUCK + "Temple of Darkness", density=0.25, lying=0.06),
    "scorched": Scene(
        SCORCHED, (SCORCHED, (4, 0)), "wild", ("rocks.lava", "trees.dead"),
        ("cracks-holes.lava", "geysers.lava"),
        (*_named(GEN, "Funeral Pyre", "Kennels"), LUCK + "Temple of Chaos", "mage_guilds.chaos",
         "shrines.Chaos 5", MOVE + "Brimstone Lodge"),
        ("stumps",), icon=LUCK + "Temple of Chaos", density=0.2, lying=0.04),
    "glory": Scene(
        GLORY, (GLORY, (2, 1)), "wild", ("rocks.rough",), ("burned out buildings.04", "rocks.rough"),
        (*_named(SKILL, "School of War", "Veteran's_Guild", "War College"), GEN + "Siege_workshop",
         *_named(POWER, "Training Grounds", "arena_might"), LUCK + "Victory Flag Blue",
         LUCK + "Victory Flag Red"),
        ("skeletons",), icon=SKILL + "War College", density=0.15, lying=0.05),
    "pirates": Scene(
        (6, 0), ((6, 0),), "sea", ("trees.desert", "rocks.sand"),
        ("rocks.sand", BONES),
        (BANK + "Pirate Islands", BANK + "Shipwreck", BANK + "Derelict Ship", BANK + "Shipwreck 2",
         HUT + "Houseboat", GEN + "Pirates Cove", "water objects.buoy"),
        icon=GEN + "Pirates Cove", density=0.1, floats=("water objects.kelp",)),
}
# Buildings open towards the player's eye, so they stand behind the field and
# face it.  These look the same from all sides and may lie in front as well.
ROUND = (LUCK + "Clover Field", LUCK + "Faerie Ring", MANA + "Lake of the Scarlet Swan", MOVE + "Oasis",
         MOVE + "Water Trough", MANA + "Magic Fountain")
# So tall that the shroud hides it from afar: it comes first and close by, now and then.
TALL = (MISC + "Dark_Castle",)
# A strip between two rows of posts or fences; other barriers are two tiles thick, columns one.
FENCED = ("fence", "beds")
SCENES.update({
    "reef": Scene(
        SEA, (SEA,), "wild", ("rocks.water",), ("rocks.water",),
        (BANK + "Shipwreck", BANK + "Shipwreck 2", BANK + "Derelict Ship", BANK + "Pirate Islands"),
        icon=BANK + "Derelict Ship", density=0.25, floats=("water objects.kelp",)),
    "ice": Scene(
        SEA, (SEA,), "wild", ("water objects.iceberg", "water objects.ice flows"),
        ("water objects.ice flows", "water objects.iceberg"), (BANK + "Shipwreck 2",),
        icon=SCOUT + "Spires of Ice", density=0.3),
    "lilies": Scene(
        SEA, ((1, 0), (1, 1)), "wild", ("trees.grass.willow", "rocks.grass", "trees.grass.oak"),
        ("water objects.lily pads",),
        (HUT + "Mushroom", HUT + "House", LUCK + "Faerie Ring", GEN + "Fae Trees", LUCK + "Temple of Nature"),
        ("shrubs.reeds", "flowers", "shrubs.grass"), icon=LUCK + "Temple of Nature", density=0.25, lying=0.3,
        floats=("water objects.lily pads",)),
    "bog": Scene(
        SEA, ((3, 0), (3, 1)), "wild", ("trees.swamps", "rocks.swamp"),
        ("water objects.lily pads", "rocks.water"),
        (SKILL + "Witch's Hut", GEN + "Hydra Pond", MOVE + "Wet Log Inn", HUT + "Dillapidated House"),
        ("shrubs.reeds", "shrubs.cattails.0", "animals.frog", "animals.crocodile"),
        icon=MOVE + "Wet Log Inn", density=0.35, lying=0.3, floats=("water objects.lily pads", "water objects.kelp")),
    "fjord": Scene(
        SEA, ((5, 0), (5, 1)), "wild", ("mountains.snow", "rocks.snow", "trees.snow"),
        ("water objects.ice flows", "water objects.iceberg"),
        (HUT + "Igloo", MOVE + "Winter Lodge", SCOUT + "Spires of Ice", "mine.Crystal"),
        ("shrubs.snow", "animals.reindeer"), icon=MOVE + "Winter Lodge", density=0.4),
    "lagoon": Scene(
        SEA, ((6, 0),), "wild", ("trees.desert", "rocks.sand"), ("rocks.water",),
        (MOVE + "Desert Hut", GEN + "Nomad Tents", HUT + "Sun_Temple", BANK + "Pyramid"),
        ("shrubs.cactus", "skeletons"), icon=MOVE + "Desert Hut", density=0.2,
        floats=("water objects.kelp",)),
    "harbor": Scene(
        SEA, ((7, 0),), "columns", ("rocks.water",), ("rocks.water",),
        (*_named(HUT, "House", "Shop", "Mansion", "Normalhouse"), *_named(MISC, "tavern", "Trading Post"),
         GEN + "Guardhouse", BANK + "Derelict Ship", HUT + "Houseboat", "water objects.buoy"),
        icon=MISC + "tavern", density=0.1, floats=("water objects.kelp",), quay=True, road=STONE, wall="regular"),
    "canyon": Scene(
        SEA, ((2, 0), (2, 1)), "wild", ("mountains.rough", "rocks.rough"), ("rocks.water",),
        (*_named(GEN, "Cyclops Cave", "Troll Cave", "Cliff Nest", "Dwarven Mines"), BANK + "Griffin Nest",
         "mine.ore pit"),
        ("shrubs.rough", "skeletons", "logs"), icon=GEN + "Troll Cave", density=0.35),
    "autumnlake": Scene(
        SEA, ((7, 0), (7, 1)), "wild", ("trees.autumn", "rocks.grass"),
        ("water objects.lily pads", "rocks.water"),
        (WEEK + "woodcutters_cottage", HUT + "Normalhouse", HUT + "Earthy", "mine.Sawmill",
         *_named(GEN, "Wine_Keg", "Halfling Burrow")),
        ("logs", "stumps"), icon=GEN + "Wine_Keg", density=0.35, floats=("water objects.lily pads",)),
    "grotto": Scene(
        SEA, ((8, 0), (8, 1)), "rock", ("rocks.subterranean", "trees.subterranean"), ("rocks.water",),
        (HUT + "Cave", "mine.Gem", "mine.Crystal", GEN + "PillarOfEyes", HUT + "Mushroom"),
        ("mushrooms",), icon="mine.Gem", density=0.3, lying=0.25),
    "tarn": Scene(
        SEA, ((1, 1), (2, 0)), "wild", ("mountains.grass rough", "rocks.rough", "trees.pine"),
        ("rocks.water",),
        (BANK + "Red Dwarf Mines", WEEK + "Miner's Guilds", BANK + "Griffin Nest", GEN + "Cliff Nest"),
        ("shrubs.grass", "logs"), icon=BANK + "Griffin Nest", density=0.45),
    "magiclake": Scene(
        SEA, (MAGIC, (5, 0)), "wild", ("trees.snow", "rocks.snow"), ("water objects.ice flows", "water objects.iceberg"),
        (*_named(GEN, "Mage Tower", "Cloud Castle", "Altar of Air", "Altar of Water"), MANA + "Mana Vortex"),
        ("geysers.magic",), icon=GEN + "Altar of Water", density=0.15, lying=0.08),
    "lifelake": Scene(
        SEA, (LIFE, (1, 1)), "wild", ("trees.grass.oak", "rocks.grass"), ("water objects.lily pads",),
        (*_named(GEN, "Altar of Light", "Monestary", "Unicorn Glade"), LUCK + "Temple of Light",
         "shrines.Life 5"),
        ("flowers",), icon=GEN + "Monestary", density=0.12, lying=0.15, floats=("water objects.lily pads",)),
    "enchantedlake": Scene(
        SEA, (ORDER,), "columns", ("trees.grass.magnolia",), ("rocks.water",),
        (*_named(GEN, "Golden Pavilion", "Dragon Factory", "Altar of Wishes"), LUCK + "Temple of Order",
         "shrines.Order 5"),
        ("flowers",), icon=GEN + "Golden Pavilion", density=0.14, lying=0.12),
    "cursedlake": Scene(
        SEA, (CURSED, (7, 0)), "wild", ("trees.dead", "rocks.rough"), ("rocks.water",),
        (*_named(GEN, "Cemetery", "Spawning Pit", "Barrow Mound"), LUCK + "Temple of Darkness",
         BANK + "Crypt", HUT + "Bone", MISC + "Dark_Castle"),
        ("skeletons", "animals.crow"), icon=GEN + "Barrow Mound", density=0.25, lying=0.06),
    "scorchedlake": Scene(
        SEA, (SCORCHED,), "wild", ("rocks.lava", "trees.dead"), ("rocks.water",),
        (*_named(GEN, "Funeral Pyre", "Kennels"), LUCK + "Temple of Chaos", "shrines.Chaos 5",
         MOVE + "Brimstone Lodge"),
        ("stumps",), icon=GEN + "Funeral Pyre", density=0.3, lying=0.08),
    "gardenpond": Scene(
        SEA, (GARDEN, (1, 1)), "wild", ("trees.grass.cherry", "trees.grass.magnolia", "trees.grass.plum"),
        ("water objects.lily pads",),
        (*_named(LUCK, "Temple of Nature", "Clover Field"), GEN + "Statuary Garden", HUT + "Mansion",
         *_named(POWER, "Fountain of Fortune", "Sacred Fountain")),
        ("gardens", "flowers"), icon=GEN + "Statuary Garden", density=0.12, lying=0.3,
        floats=("water objects.lily pads",)),
    "glorylake": Scene(
        SEA, (GLORY, (2, 1)), "wild", ("rocks.rough",), ("rocks.water",),
        (*_named(SKILL, "School of War", "Veteran's_Guild", "War College"), GEN + "Siege_workshop",
         POWER + "arena_might", LUCK + "Victory Flag Blue", LUCK + "Victory Flag Red"),
        ("skeletons",), icon=SKILL + "School of War", density=0.15, lying=0.05),
    "lavabay": Scene(
        SEA, ((4, 0), (4, 1)), "wild", ("mountains.lava", "rocks.lava"), ("rocks.water",),
        (GEN + "Altar of Fire", GEN + "Lava Tube", GEN + "Dragon Cave", HUT + "Obsidian"),
        ("skeletons",), icon=GEN + "Altar of Fire", density=0.4, lying=0.06),
})
SEA_SCENES = tuple(k for k, s in SCENES.items() if s.sea)
LAND_SCENES = tuple(k for k in SCENES if k not in SEA_SCENES)
ARENA_SCENES = ("random", *LAND_SCENES, *SEA_SCENES)
# Rings that run straight along the tiles; the others follow an uneven field.
# What stands in the water.
WET = ("rocks.water", "water objects.")
AFLOAT = (BANK + "Pirate Islands", BANK + "Shipwreck", BANK + "Derelict Ship", HUT + "Houseboat",
          GEN + "Pirates Cove", "water objects.buoy", "water objects.Sea Chest")
STRAIGHT = ("fence", "columns", "gargoyles", "regular", "evil", "hedge", "ruins")


def lay_ground(w: World, zones: list, scene: Scene, rng: random.Random) -> None:
    """Shape the field, its two halves and the barrier, and paint the ground."""
    mid = w.size // 2
    turned = rng.random() < 0.5            # which way the barrier runs
    bumps = [rng.uniform(-0.18, 0.18) for _ in range(HALF * 9)]

    def spot(across: int, along: int):
        return (mid + along, mid + across) if turned else (mid + across, mid + along)

    # Between the two rows plants need room, or their leaves hide them.
    kind = w.scene_barrier = scene.barrier if isinstance(scene.barrier, str) else rng.choice(scene.barrier)
    thick = 4 if kind in FENCED else 1 if kind[:7] == "columns" else 2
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
        if c not in field:
            other_ground = [g for g in scene.around if g != scene.ground]
            if (scene.sea or scene.ring == "sea") and scene.around[0] != scene.ground:
                w.terrain[0][c] = scene.around[rough > 0.55 and len(scene.around) > 1]
            elif other_ground and rough > 0.55:
                w.terrain[0][c] = other_ground[0]
        if scene.quay and c not in field and any(a > max(v) for a, v in zip(c, zip(*field))):
            w.terrain[0][c] = WATER
        d = far.get(c, 99)
        if scene.ring == "sea" and d > 1.5 + 2.5 * other(*c):
            w.terrain[0][c] = WATER
        if scene.ring == "rock" and d > 3 + 3 * other(*c):
            w.rock[0][c] = 1
    if scene.ring == "rock":
        w.dark[0] = True
    if scene.ring == "sea":
        _deep_water(w)
    elif scene.sea:
        # One depth all over: shallows along the shore would frame a deep square.
        tone = DEEP_WATER if all(g == SEA for g in scene.around) else WATER
        for c in w.cells:
            if w.is_water(0, c):
                w.terrain[0][c] = tone
    if scene.road:
        # A town has streets everywhere, not in the field alone.
        for c in w.cells:
            if not w.is_water(0, c):
                w.road[0][c] = scene.road
    # The first player stands farther from the eye, with the buildings in sight.
    first, second = 0, 1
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

    def posts(self, x0: int, y0: int, x1: int, y1: int, look: str = "columns.1") -> None:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                if (x in (x0, x1) or y in (y0, y1)) and not self.w.is_water(0, (x, y)):
                    self.put(look, (x, y))

    def wall(self, style: str, x0: int, y0: int, x1: int, y1: int) -> None:
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                if (x in (x0, x1) or y in (y0, y1)) and (x, y) in self.w.cell_set \
                        and not self.w.is_water(0, (x, y)):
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
        if ring == "fence":
            self.fence(x0, y0, x1, y1)
        elif ring == "columns":
            self.posts(x0, y0, x1, y1)
        elif ring == "gargoyles":
            self.posts(x0, y0, x1, y1, "columns.3")
        elif ring in ("regular", "evil"):
            self.wall(ring, x0, y0, x1, y1)
        elif ring == "hedge":
            # The corner tiles stay empty: a piece reaches both edges of its
            # tile, so in a corner it would cross the other line.
            for line, size, (dx, dy) in ((sorted(rows, key=lambda c: (c[1], c[0])), 0, (1, 0)),
                                         (sorted(columns), 1, (0, 1))):
                for c in line:
                    if not self.free(c):
                        continue
                    n = (c[0] + dx, c[1] + dy)
                    # Every piece runs one way only: these along x, those along y.
                    self.put("shrubs.vines." + (("14", "13") if n in line and self.free(n)
                                                else ("06", "05"))[size], c)
            # A hedge can be walked through, unlike the trees behind it: where
            # the barrier meets it a spring in the hedge parts the halves for good.
            for c in (*rows, *columns):
                if any(n in self.w.border[0] and (n[0] == c[0] or n[1] == c[1])
                       for n in self.w.neighbours8(c)):
                    self.put("geysers.01", c)

    def buildings(self) -> int:
        """Buildings behind the field, never right beside it: a hero must not
        come near enough to enter one."""
        w, rng, ring = self.w, self.rng, self.scene.ring
        # Behind a high wall only what stands tall and a little way off shows.
        near = {"hedge": 3, "regular": 4, "evil": 4}.get(ring, 2)
        town = bool(self.scene.wall or self.scene.road)
        props = [m for m in self.scene.props if m not in TALL or rng.random() < 1 / 3]
        props = sorted(rng.sample(props, len(props)),
                       key=lambda m: (m not in TALL, -self.b.k.shape(m).width * self.b.k.shape(m).height))
        limit = 9 if town else 8
        wide = [c for c in w.cells if near <= self.far.get(c, 99) <= limit]
        centre = [(a + z + 1) / 2 for a, z in zip(self.low, self.top)]
        made: list = []
        ahead = 0                              # those on the player's side of the field
        for turn in range(7 if town else 4):
            facing = not town and turn > 1     # these turns are for that side only
            for model in props:
                s = self.b.k.shape(model)
                size = max(s.width, s.height)
                if facing and (ahead >= 5 or size > 4):
                    continue
                if turn == 1 and not town and (size > 2 or not model.startswith((HUT, GEN, MISC, BANK + "Shipwreck", "mine.", WEEK))):
                    continue
                best = None
                taken = {q for m, x, y in made for q in self.cells(m, (x, y))[0]}
                for c in rng.sample(wide, len(wide)):
                    cells = self.cells(model, c)[0]
                    afloat = model.startswith(AFLOAT)
                    if not all(self.free(q) and (4 if afloat else near) <= self.far[q] <= limit + 1 and q not in w.rim
                               and w.is_water(0, q) == afloat for q in cells):
                        continue
                    if facing and not all(self.front(q) and (afloat or self.far[q] >= 2 + size) for q in cells):
                        continue               # low enough not to cover the field
                    if any((x + i, y + i) in taken for x, y in cells for i in (-3, -2, -1, 1, 2, 3)):
                        continue               # none hides another
                    if not afloat:
                        if not all(scenery_suits(model, w.terrain[0][q][0], w.dark[0]) for q in cells):
                            continue
                        # In a town the streets go on this side as well.
                        if not facing and model not in ROUND and any(self.front(q) and (not town or size > 3 or self.far[q] < 2 + size)
                                                      for q in cells):
                            continue
                    gap = min((max(abs(c[0] - x), abs(c[1] - y)) for m, x, y in made if m == model),
                              default=99)
                    if gap < (4 if town else 5) or any(n in taken for q in cells for n in w.neighbours8(q)):
                        continue
                    score = (math.hypot(c[0] + s.width / 2 - centre[0], c[1] + s.height / 2 - centre[1])
                             + rng.random() * 8)    # here and there, not in a row
                    if model in TALL:      # beside the first hero, low on the screen
                        aside = c[1] - c[0] + (s.height - s.width) / 2 - (-3 if w.scene_turned else 3)
                        score = max(0, abs(aside) - 5) * 4 - c[0] - c[1] + rng.random()
                    if best is None or score < best[0]:
                        best = score, c
                if best:
                    self.put(model, best[1])
                    made.append((model, *best[1]))
                    ahead += facing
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
            wet = model.startswith(WET)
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
        if ring in ("wild", "ruins", "rock", "sea", "hedge") or self.scene.sea:
            near = 2 if ring == "hedge" else 1
            ring_ = [c for c, d in self.far.items() if d == near and not self.w.rock[0][c]
                     and c not in self.occ.blocked[0]]
            low = tuple(f for f in self.scene.wood if not f.startswith("trees."))
            if self.scene.sea and low:     # no tree hides a ship
                self.fill([c for c in ring_ if self.front(c)], low)
            self.fill([c for c in ring_ if self.bare(c)], self.scene.wood)
        start = 3 if ring in STRAIGHT else 2
        wood = self.pool(self.scene.wood)
        sea = wood if any(f.startswith(WET) for f in self.scene.wood) else self.pool(("rocks.water",))
        litter = [m for m in self.looks if m.startswith(self.scene.litter or ("-",))
                  and not self.b.k.shape(m).blocked]
        for c, d in sorted(self.far.items(), key=lambda i: (i[1], i[0])):
            if not start - 1 <= d <= SEEN or not self.free(c) or self.w.rock[0][c]:
                continue
            wet, roll = self.w.is_water(0, c), self.rng.random()
            if self.scene.sea and self.front(c) and d < 5 and wood is not sea:
                roll = max(roll, self.scene.density)
            if (sea or not wet) and (wood or wet) and roll < self.scene.density and d >= (5 if wet and sea is not wood else start):
                self.grow(c, sea if wet else wood, near=2)
            elif not wet and litter and roll > 1 - self.scene.lying:
                self.strew(c, litter)
        # Water lilies and rocks do not grow side by side.
        rocky = self.w.scene_barrier == "rocks.water"
        floats = [m for m in self.looks if m.startswith(self.scene.floats or ("-",))
                  and not (rocky and "lily" in m)
                  and not self.b.k.shape(m).blocked]
        for c in sorted(self.far):
            if floats and self.w.is_water(0, c) and self.free(c) and self.rng.random() < 0.08:
                self.strew(c, floats, near=0)

    def strew(self, c, pool: list, near: int = 2) -> None:
        """Something small that nobody trips over."""
        family = self.rng.choice(sorted({m.split(".")[0] for m in pool}))
        for _ in range(6):
            model = self.rng.choice([m for m in pool if m.split(".")[0] == family])
            cells = self.cells(model, c)[0]
            if all(self.free(q) and q not in self.occ.keep[0] and not self.w.rock[0][q]
                   and self.far.get(q, 0) >= near and self.w.is_water(0, q) == model.startswith(WET)
                   and (near == 0 or scenery_suits(
                       model, self.w.terrain[0][q][0], self.w.dark[0])) for q in cells):
                self.put(model, c)
                return

    def middle(self) -> None:
        """The barrier, and what stays in the middle once it is gone."""
        band, m, turned = self.w.border[0], self.w.size // 2, self.w.scene_turned
        style = self.w.scene_barrier
        if self.scene.heart:
            self.put(self.scene.heart, (m, m))
            self.posts(m - 1, m - 1, m + 2, m + 2)
            band -= {(x, y) for x in range(m - 1, m + 3) for y in range(m - 1, m + 3)}
        if style in FENCED:                # crops between fences, flower beds between posts
            inner = set()
            for x, y in sorted(band):
                across = (y if turned else x) - m
                if across in (0, 3) and style != "fence":
                    self.put("columns.1", (x, y))
                elif across in (0, 3):
                    self.put("walls.fence." + (("se" if across else "nw") if turned else
                                               ("sw" if across else "ne")), (x, y))
                else:
                    inner.add((x, y))
            if style == "fence":
                self.sow(sorted(inner), self.crop_kinds())
            left = inner if style == "beds" else set()
            for x, y in sorted(left):
                bed = {(x + i, y + j) for i in (0, 1) for j in (0, 1)}
                if bed <= left:
                    left -= bed
                    self.put(f"gardens.0{self.rng.randint(1, 6)}", (x, y))
        else:
            self.fill(band, (style,) if isinstance(style, str) else style, inside=band)


def paint(b, scene: Scene) -> int:
    """Everything that stands on the arena but the heroes; how many buildings."""
    p = _Painter(b, scene)
    p.middle()
    p.line()
    if scene.wall:                         # round the whole town, wider behind the houses
        p.wall(scene.wall, *(v - 10 for v in p.low), *(v + 7 for v in p.top))
    made = p.buildings()
    if scene.barrier == "fence":
        p.crops()
    p.scenery()
    return made


def tidy(b) -> None:
    """Take away small growth that came to lie on ground it does not suit."""
    w = b.world
    b.occ.objects[:] = [p for p in b.occ.objects if not p.decor or p.blocked or w.is_water(0, (p.x, p.y))
                        or all(scenery_suits(p.model, w.terrain[0][c][0], w.dark[0]) for c in p.cells)]


def _spread(w: World, blocked: set, start, sea: bool) -> set:
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for dx, dy in NEIGHBOURS:
            n = (x + dx, y + dy)
            if n not in seen and n not in blocked and n in w.cell_set and (
                    w.is_water(0, n) if sea else w.is_open(0, n)):
                seen.add(n)
                todo.append(n)
    return seen


def fault(b) -> str:
    """What is wrong with the arena as built, or nothing."""
    w, blocked = b.world, b.occ.blocked[0]
    a, z = [(x, y) for x, y, _ in b.starts][:2]
    sea = b.scene.sea
    one, two = _spread(w, blocked, a, sea), _spread(w, blocked, z, sea)
    if one & two:
        return "the barrier of the arena has a gap"
    after = _spread(w, blocked - w.border[0], a, sea)
    near = {n for c in after for n in (c, *w.neighbours8(c))}
    for p in b.occ.objects:
        if p.type not in ("decorative", "nothing", "__army__") and not near.isdisjoint(p.cells):
            return f"{p.model} can be reached from the arena"
    if sea and any(w.is_open(0, c) and c not in blocked for c in near):
        return "a ship can land"
    outside = 2 if b.scene.ring == "hedge" else 1
    if any(w.scene_far[c] >= outside for c in after):
        return "the arena is not closed"
    if z not in after or len(one) != len(two):
        return "the halves of the arena differ"
    return ""
