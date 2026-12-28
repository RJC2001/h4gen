"""Which objects suit which terrain.

Most objects of the game fit any ground (a well, a chest, a school of war)
and are simply absent here.  The rest have a climate of their own: a forest
glen belongs in the woods, a pyramid in the desert, an igloo on snow.  The
lists follow where the original maps put each object and what it looks like.

Terrain numbers are the map editor's: 1 grass, 2 rough, 3 swamp, 4 volcanic,
5 snow, 6 sand, 7 dirt, 8 subterranean.
"""

from __future__ import annotations

GRASS, ROUGH, SWAMP, VOLCANIC, SNOW, SAND, DIRT, CAVE = range(1, 9)

# The blended ground types (12-18) count as the plain terrains they mix.
BLENDED = {
    10: (VOLCANIC,), 11: (SNOW,), 12: (SNOW,), 13: (GRASS,), 14: (DIRT, GRASS),
    15: (VOLCANIC, DIRT), 16: (VOLCANIC,), 17: (GRASS,), 18: (ROUGH, DIRT),
}

# Model (without case) -> terrains it may stand on.
CLIMATE: dict[str, tuple[int, ...]] = {
    # creature banks
    "creature bank.forest glenn": (GRASS,),
    "creature bank.faerie ring": (GRASS,),
    "creature bank.ruins": (SWAMP, GRASS),
    "creature bank.graveyard": (VOLCANIC, DIRT),
    "creature bank.crypt": (VOLCANIC, DIRT, SWAMP),
    "creature bank.dragon city": (VOLCANIC, DIRT, ROUGH, CAVE),
    "creature bank.imp cache": (VOLCANIC, DIRT, CAVE),
    "creature bank.pyramid": (SAND, ROUGH),
    "creature bank.harpy nest": (SAND, ROUGH, DIRT, GRASS),
    "creature bank.griffin nest": (GRASS, SNOW, ROUGH, SAND),
    "creature bank.temple": (GRASS, SNOW, DIRT),
    "creature bank.keep": (GRASS, DIRT, SNOW, ROUGH),
    "creature bank.red dwarf mines": (GRASS, DIRT, SNOW, ROUGH, CAVE),
    "creature bank.ivory tower": (GRASS, SNOW, SAND),
    "creature bank.labyrinth": (GRASS, DIRT, ROUGH, SWAMP, VOLCANIC, CAVE),
    # dwellings
    "creature generators.altar of air": (SNOW, SAND, DIRT, GRASS, ROUGH),
    "creature generators.altar of earth": (DIRT, ROUGH, SAND, GRASS, CAVE),
    "creature generators.altar of fire": (VOLCANIC, DIRT),
    "creature generators.altar of light": (GRASS, DIRT),
    "creature generators.altar of water": (GRASS, SNOW, SWAMP),
    "creature generators.altar of wishes": (SAND, DIRT, GRASS),
    "creature generators.archery range": (GRASS,),
    "creature generators.ballista works": (GRASS, DIRT),
    "creature generators.barracks": (GRASS, DIRT),
    "creature generators.barrow mound": (VOLCANIC, DIRT, SWAMP),
    "creature generators.beast_pen": (ROUGH, SWAMP, DIRT),
    "creature generators.behemoth crag": (ROUGH, GRASS, CAVE),
    "creature generators.berserker dwelling": (ROUGH, GRASS, SWAMP),
    "creature generators.black wood": (ROUGH, DIRT, VOLCANIC, SWAMP),
    "creature generators.cemetery": (VOLCANIC, DIRT, SWAMP),
    "creature generators.centaur stables": (GRASS, ROUGH),
    "creature generators.cliff nest": (ROUGH, GRASS, DIRT, SNOW),
    "creature generators.cloud castle": (GRASS, SNOW, SAND, DIRT),
    "creature generators.crypt": (VOLCANIC, DIRT),
    "creature generators.cyclops cave": (ROUGH, SAND, SWAMP, DIRT, CAVE),
    "creature generators.dark_knights_sanctum": (VOLCANIC, DIRT),
    "creature generators.dragon cave": (VOLCANIC, ROUGH, DIRT, CAVE),
    "creature generators.dragon factory": (GRASS, SAND, SNOW),
    "creature generators.dragon graveyard": (VOLCANIC, DIRT, SAND, CAVE),
    "creature generators.dwarven mines": (GRASS, SNOW, DIRT, CAVE),
    "creature generators.embalmers lab": (SAND, VOLCANIC, DIRT),
    "creature generators.fae trees": (GRASS,),
    "creature generators.funeral pyre": (VOLCANIC, DIRT, ROUGH),
    "creature generators.gargantuan_dell": (GRASS, DIRT, ROUGH),
    "creature generators.gnoll hut": (ROUGH, GRASS, SWAMP),
    "creature generators.goblin_armory": (ROUGH, GRASS, DIRT),
    "creature generators.golden pavilion": (GRASS, SAND),
    "creature generators.golem factory": (GRASS, SNOW, SAND, DIRT),
    "creature generators.griffin cliffs": (DIRT, GRASS, ROUGH, SNOW),
    "creature generators.guardhouse": (GRASS, DIRT, SNOW),
    "creature generators.halfling burrow": (GRASS, SAND, DIRT),
    "creature generators.harpy nest": (SNOW, GRASS, ROUGH, SAND),
    "creature generators.homestead": (GRASS,),
    "creature generators.hot_house": (GRASS, SWAMP),
    "creature generators.hovel": (GRASS, DIRT),
    "creature generators.hydra pond": (SWAMP, GRASS),
    "creature generators.ice gate": (SNOW,),
    "creature generators.kennels": (VOLCANIC, DIRT),
    "creature generators.knight's chapter": (GRASS, DIRT),
    "creature generators.lava tube": (VOLCANIC,),
    "creature generators.mage tower": (GRASS, SNOW, SAND, DIRT),
    "creature generators.magic forest": (GRASS,),
    "creature generators.magic rainbow": (GRASS, DIRT, SWAMP),
    "creature generators.mansion": (VOLCANIC, DIRT),
    "creature generators.mantis nest": (GRASS, SWAMP, DIRT),
    "creature generators.minotaur's maze": (DIRT, ROUGH, GRASS, SWAMP, CAVE),
    "creature generators.monestary": (GRASS, DIRT),
    "creature generators.nomad tents": (SAND, ROUGH, DIRT),
    "creature generators.ogre fort": (ROUGH, GRASS, CAVE),
    "creature generators.orc camp": (ROUGH, SAND, GRASS, DIRT),
    "creature generators.parapet": (VOLCANIC, DIRT),
    "creature generators.pillarofeyes": (SWAMP, SAND, ROUGH),
    "creature generators.siege_workshop": (GRASS, DIRT, ROUGH),
    "creature generators.spawning pit": (VOLCANIC, DIRT),
    "creature generators.squire's guild": (GRASS, DIRT),
    "creature generators.statuary garden": (SAND, ROUGH, GRASS, DIRT),
    "creature generators.temple of the damned": (VOLCANIC, DIRT),
    "creature generators.tiger den": (GRASS, SNOW, DIRT),
    "creature generators.torture chamber": (VOLCANIC, DIRT),
    "creature generators.troglodyte warren": (VOLCANIC, DIRT, CAVE),
    "creature generators.troll cave": (ROUGH, DIRT, SWAMP, VOLCANIC, CAVE),
    "creature generators.unicorn glade": (GRASS,),
    "creature generators.ward_sorcery": (VOLCANIC, SWAMP, DIRT),
    "creature generators.wine_keg": (GRASS,),
    "creature generators.wolf den": (GRASS, SNOW),
    # movement: a hut teaches the ground it stands on, never another
    "movement modifiers.barbarian's camp": (ROUGH,),
    "movement modifiers.brimstone lodge": (VOLCANIC,),
    "movement modifiers.desert hut": (SAND,),
    "movement modifiers.wet log inn": (SWAMP,),
    "movement modifiers.winter lodge": (SNOW,),
    "movement modifiers.oasis": (SAND,),
    "movement modifiers.stables": (GRASS, DIRT),
    "movement modifiers.evil_tunnel_down": (VOLCANIC, DIRT, SWAMP),
    # lookouts
    "shroud removers.redwood tree": (GRASS,),
    "shroud removers.spires of ice": (SNOW,),
    "shroud removers.icespire_sprite": (SNOW,),
    # temples, shrines and guilds of the five magics
    "moral-luck boosters.temple of chaos": (VOLCANIC, SWAMP, SAND, ROUGH, DIRT),
    "moral-luck boosters.temple of darkness": (VOLCANIC, DIRT),
    "moral-luck boosters.temple of light": (GRASS, SNOW, DIRT),
    "moral-luck boosters.temple of nature": (GRASS, SWAMP),
    "moral-luck boosters.temple of order": (GRASS, SAND, SNOW),
    "moral-luck boosters.clover field": (GRASS,),
    "mage_guilds.chaos": (VOLCANIC, ROUGH, SWAMP),
    "mage_guilds.death": (VOLCANIC, DIRT),
    "mage_guilds.life": (GRASS, DIRT, SNOW),
    "mage_guilds.nature": (GRASS, SWAMP),
    "mage_guilds.order": (GRASS, SAND, SNOW),
    "scholars.druid": (GRASS, SWAMP),
    "scholars.lich": (VOLCANIC, DIRT),
    # economy
    "mana rechargers.lake of the scarlet swan": (GRASS,),
    "mine.weekly.imp pit": (VOLCANIC, DIRT, CAVE),
    "mine.weekly.leprechaun": (GRASS, SWAMP),
    "mine.weekly.woodcutters_cottage": (GRASS, SNOW, DIRT),
    "miscellaneous.sign skull": (SWAMP, VOLCANIC, DIRT, SAND, CAVE),
}
# Seers' huts by their looks.
CLIMATE.update({
    "seer's hut.igloo": (SNOW,),
    "seer's hut.mushroom": (GRASS, SWAMP, DIRT, CAVE),
    "seer's hut.desolate": (VOLCANIC, SAND, ROUGH, CAVE),
    "seer's hut.obsidian": (VOLCANIC, DIRT, ROUGH, CAVE),
    "seer's hut.farmhouse": (GRASS, DIRT),
    "seer's hut.normalhouse": (GRASS, SAND, DIRT),
    "seer's hut.house": (GRASS, SAND, DIRT),
    "seer's hut.dillapidated house": (GRASS, ROUGH, DIRT, SWAMP),
    "seer's hut.mansion": (GRASS, DIRT),
    "seer's hut.shop": (GRASS, ROUGH, DIRT, SAND),
    "seer's hut.cave": (ROUGH, DIRT, VOLCANIC, CAVE),
    "seer's hut.earthy": (DIRT, GRASS, SAND),
    "seer's hut.bone": (VOLCANIC, DIRT, CAVE),
    "seer's hut.evil temple": (VOLCANIC, DIRT, SWAMP, CAVE),
    "seer's hut.sun_temple": (SAND, ROUGH),
})
# Each of these takes the toil out of marching over one kind of ground.
CLIMATE.update({
    "movement modifiers.wet log inn": (SWAMP,),
    "movement modifiers.brimstone lodge": (VOLCANIC,),
    "movement modifiers.barbarian's camp": (ROUGH,),
    "movement modifiers.winter lodge": (SNOW,),
    "movement modifiers.desert hut": (SAND,),
})
_SCHOOLS = {
    "shrines.chaos": (ROUGH, VOLCANIC, SWAMP, SAND),
    "shrines.death": (VOLCANIC, DIRT),
    "shrines.life": (GRASS, SNOW, DIRT),
    "shrines.nature": (GRASS, SWAMP),
    "shrines.order": (GRASS, SAND, SNOW),
}
for _school, _where in _SCHOOLS.items():
    for _level in range(1, 6):
        CLIMATE[f"{_school} {_level}"] = _where

# Scenery by the beginning of its name; the longest one that fits counts.
SCENERY: dict[str, tuple[int, ...]] = {
    "trees.pine.": (GRASS, DIRT),
    "trees.grass.": (GRASS, DIRT),
    "trees.grass.willow": (GRASS, DIRT, SWAMP),
    "trees.autumn": (GRASS, DIRT, ROUGH),
    "trees.dead": (VOLCANIC, DIRT, ROUGH, SWAMP, SAND),
    "trees.desert": (SAND, ROUGH),
    "trees.snow": (SNOW,),
    "trees.swamps": (SWAMP,),
    "trees.subterranean": (CAVE,),
    "mountains.grass": (GRASS, SWAMP),
    "mountains.grass rough": (GRASS, DIRT, ROUGH, SWAMP),
    "mountains.rough": (ROUGH,),
    "mountains.lava": (VOLCANIC,),
    "mountains.desert": (SAND,),
    "mountains.snow": (SNOW,),
    "mountains.subterranean": (CAVE,),
    "rocks.grass": (GRASS, DIRT),
    "rocks.rough": (ROUGH, DIRT, GRASS, SWAMP, CAVE),
    "rocks.lava": (VOLCANIC,),
    "rocks.sand": (SAND,),
    "rocks.snow": (SNOW,),
    "rocks.swamp": (SWAMP, GRASS),
    "rocks.subterranean": (CAVE,),
    "shrubs.cactus": (SAND, ROUGH),
    "shrubs.cattails.snow": (SNOW,),
    "dunes.sand": (SAND,),
    "dunes.snow": (SNOW,),
    "cracks-holes.lava": (VOLCANIC,),
    "lava flows-mud.flow": (VOLCANIC,),
    "lava flows-mud.mud": (DIRT, CAVE, SWAMP, ROUGH),
    "geysers.lava": (VOLCANIC,),
    "farms.snow": (SNOW,),
    "farms.green": (GRASS, DIRT),
}
# Never underground: they turn in the wind, hang in the sky or need the sun.
OPEN_AIR = ("mine.weekly.windmill", "moral-luck boosters.rainbow", "moral-luck boosters.faerie ring",
            "creature bank.faerie ring", "creature generators.altar of air",
            "creature generators.altar of light", "creature generators.cloud castle",
            "creature generators.farm")
# These need the sky above them.
SURFACE = ("mountains.grass", "rocks.grass")
# So does all that is green, except where somebody wants a meadow in a cave.
LIVING = ("trees.", "flowers", "shrubs.", "farms.", "gardens")
LIFELESS = ("trees.dead", "trees.subterranean")
CAVE_FLOOR = (DIRT, CAVE, *range(12, 19))      # with the magic grounds


def climate(model: str) -> tuple[int, ...] | None:
    """Terrains ``model`` belongs to, or ``None`` for an object that fits
    everywhere."""
    model = (model or "").lower()
    found = CLIMATE.get(model)
    if found is None:
        name = max((n for n in SCENERY if model.startswith(n)), key=len, default=None)
        found = SCENERY.get(name)
    return found


def suits(model: str, terrain: int) -> bool:
    """Whether ``model`` may stand on tiles of ``terrain``."""
    where = climate(model)
    if where is None or terrain in where:
        return True
    return any(t in where for t in BLENDED.get(terrain, ()))


def scenery_suits(model: str, terrain: int, level: int = 0) -> bool:
    """:func:`suits` for scenery, which also differs above and below the
    ground: bare earth and magic grounds have woods above, cave growth below."""
    model = (model or "").lower()
    if level and terrain in CAVE_FLOOR:
        if model.startswith(SURFACE) or model.startswith(LIVING) and not model.startswith(LIFELESS):
            return False
        if ".subterranean" in model:
            return True
    if not level and terrain == CAVE and (suits(model, ROUGH) or suits(model, DIRT)):
        return True                    # cave floor under the open sky
    return suits(model, terrain)
