"""Armies for the arena duel.

An army has seven slots.  An arena hero brings one stack of each creature
level (1-4): five slots.  The two free slots are the same for both players,
so neither side gets a stronger line-up: each is either a second hero or a
second stack of one creature level.  The two extras differ, so no option is
taken three times.  A second hero means one hero of the faction's might class
and one of its magic class.  Two stacks of one level are always two
different creatures, which the battle would otherwise merge into one.

Creatures come from the faction's own town and from the neutral creatures of
the same alignment (levels and alignments as in the game's creature table):
an Asylum army may bring pirates or troglodytes at level 1, a Stronghold one
mermaids at level 2.  Stack sizes are left at 0, which the game reads as
"default amount", as in the scenario maps.
"""

from __future__ import annotations

import random

from .data import CREATURE_NAMES, CREATURES_BY_FACTION_LEVEL

EXTRA_OPTIONS = ("hero", "1", "2", "3", "4")
ARENA_TERRAINS = ("random", "land", "water")

# Creatures that live in the sea: only in a water arena.
SEA_CREATURES = {CREATURE_NAMES.index("sea monster")}

# The faction's might class first, then its magic class.  Stronghold has no
# magic class: both its heroes are barbarians.
CLASS_PAIRS = {
    "life": ("knight", "priest"),
    "order": ("lord", "mage"),
    "death": ("death_knight", "necromancer"),
    "chaos": ("thief", "sorcerer"),
    "nature": ("archer", "druid"),
    "might": ("barbarian", "barbarian"),
}

DEFAULT_COUNT = 0

# Creature names as the Polish game shows them, in creature-id order.
CREATURE_NAMES_PL = {
    "bandit": "bandyta", "orc": "ork", "pirate": "pirat", "troglodyte": "troglodyta",
    "beholder": "obserwator", "medusa": "meduza", "minotaur": "minotaur",
    "troll": "troll", "efreet": "ifrit", "nightmare": "zmora",
    "black dragon": "czarny smok", "hydra": "hydra",
    "imp": "chochlik", "skeleton": "szkielet", "zombie": "zombie",
    "cerberus": "cerber", "gargoyle": "gargulec", "ghost": "duch", "mummy": "mumia",
    "ice demon": "lodowy demon", "vampire": "wampir",
    "venom spawn": "jadowity pomiot", "archdevil": "diabeł",
    "bone dragon": "kościany smok",
    "crossbowman": "kusznik", "peasant": "chłop", "squire": "giermek",
    "ballista": "balista", "pikeman": "pikinier", "crusader": "krzyżowiec",
    "monk": "mnich", "archangel": "anioł", "champion": "czempion",
    "berserker": "berserker", "centaur": "centaur", "harpy": "harpia",
    "mega dragon": "demosmok", "mermaid": "syrena", "nomad": "nomad", "cyclops": "cyklop",
    "ogre mage": "ogrzy mag", "behemoth": "behemot", "sea monster": "potwór morski",
    "thunderbird": "ptak gromu",
    "leprechaun": "leprekaun", "sprite": "rusałka", "wolf": "wilk", "elf": "elf",
    "satyr": "satyr", "white tiger": "biały tygrys",
    "air elemental": "żywiołak powietrza", "earth elemental": "żywiołak ziemi",
    "fire elemental": "żywiołak ognia", "water elemental": "żywiołak wody",
    "griffin": "gryf", "unicorn": "jednorożec", "waspwort": "osetnica",
    "faerie dragon": "czarodziejski smok", "mantis": "modliszka", "phoenix": "feniks",
    "dwarf": "krasnolud", "halfling": "niziołek", "gold golem": "złoty golem",
    "mage": "mag", "genie": "dżinn", "naga": "naga", "dragon golem": "smoczy golem",
    "titan": "tytan",
    "goblin knight": "gobliński rycerz", "evil sorceress": "zła czarownica",
    "gargantuan": "gargantuan", "dark champion": "mroczny czempion",
    "catapult": "katapulta", "frenzied gnasher": "dziki zębacz",
}


def creature_label(kind: int, language: str) -> str:
    name = CREATURE_NAMES[kind]
    if language == "pl":
        name = CREATURE_NAMES_PL.get(name, name)
    return name[:1].upper() + name[1:]


def creature_pool(faction: str, level: int, water: bool) -> list[int]:
    """Creatures of one level (1-4) open to a faction's arena army."""
    levels = CREATURES_BY_FACTION_LEVEL.get(faction, CREATURES_BY_FACTION_LEVEL["life"])
    pool = list(levels[level - 1])
    if not water:
        pool = [k for k in pool if k not in SEA_CREATURES]
    return pool


def resolve_extras(extras, rng: random.Random) -> list[str]:
    """Two different extra slots; ``random`` entries are rolled."""
    wanted = [str(e) if str(e) in EXTRA_OPTIONS else "random" for e in (list(extras or []) + ["random", "random"])[:2]]
    out: list[str] = []
    for e in wanted:
        if e != "random" and e not in out:
            out.append(e)
    while len(out) < 2:
        out.append(rng.choice([o for o in EXTRA_OPTIONS if o not in out]))
    return out


def army_slots(extras: list[str]) -> list[int]:
    """Creature levels of the stacks, in slot order: 1, 2, 3, 4 and extras."""
    levels = [1, 2, 3, 4]
    for e in extras:
        if e != "hero":
            levels.append(int(e))
    return sorted(levels)


def arena_army(faction: str, extras: list[str], chosen: dict | None,
               rng: random.Random, *, water: bool = False) -> list[tuple[int, int]]:
    """Creature stacks for one arena hero.

    ``chosen`` maps a level ("1".."4") to a list of creature ids or
    ``"random"``: the first entry is the level's first stack, the second the
    extra stack of that level.
    """
    chosen = chosen or {}
    stacks: list[tuple[int, int]] = []
    for level in (1, 2, 3, 4):
        count = 1 + sum(1 for e in extras if e == str(level))
        pool = creature_pool(faction, level, water)
        picks = list(chosen.get(str(level)) or [])
        taken: list[int] = []
        for n in range(count):
            want = picks[n] if n < len(picks) else "random"
            kind = None
            if want not in (None, "", "random"):
                try:
                    kind = int(want)
                except (TypeError, ValueError):
                    kind = None
                if kind not in pool or kind in taken:
                    kind = None
            if kind is None:
                free = [k for k in pool if k not in taken] or pool
                kind = rng.choice(free)
            taken.append(kind)
            stacks.append((kind, DEFAULT_COUNT))
    return stacks


def hero_classes(faction: str, extras: list[str], wanted: str | None,
                 rng: random.Random) -> list[str | None]:
    """Classes of the arena heroes: one, or a might and a magic hero."""
    if "hero" in extras:
        pair = CLASS_PAIRS.get(faction, ("knight", "priest"))
        return [pair[0], pair[1]]
    if wanted in (None, "", "random"):
        pair = CLASS_PAIRS.get(faction)
        return [rng.choice(pair) if pair else None]
    return [wanted]
