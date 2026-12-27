"""What a hero knows at a given level: skills and spells.

The game gives a hero who starts above level 1 random skills and asks
nothing.  A hero record may list them instead: 36 ranks, first the nine
primary skills in the order of ``SKILLS``, then the three secondary skills of
each, 0 (basic) to 4 (grandmaster) or 255 for none.  Here a rank counts from
1, and 0 is none.

A hero has two ranks at level 1 and gets one more with every level.  What a
rank asks for follows the game's own skill texts.
"""
from __future__ import annotations

import random

from .altars import KNOWN, MIGHT, SKILLS

SECONDARY = {
    "tactics": ("offense", "defense", "leadership"),
    "combat": ("toughness", "archery", "resistance"),
    "scouting": ("pathfinding", "seamanship", "stealth"),
    "nobility": ("estates", "mining", "diplomacy"),
    "life": ("healing", "spirit", "resurrection"),
    "order": ("enchantment", "mind", "charm"),
    "death": ("black", "demonology", "necromancy"),
    "chaos": ("conjuration", "pyromancy", "sorcery"),
    "nature": ("herbalism", "meditation", "summoning"),
}
ORDER = SKILLS + tuple(s for p in SKILLS for s in SECONDARY[p])
PARENT = {s: p for p, group in SECONDARY.items() for s in group}
# English and Polish names, as the game shows them.
NAMES = {
    "tactics": ("Tactics", "Taktyka"),
    "combat": ("Combat", "Walka"),
    "scouting": ("Scouting", "Zwiad"),
    "nobility": ("Nobility", "Szlachectwo"),
    "life": ("Life Magic", "Magia Życia"),
    "order": ("Order Magic", "Magia Ładu"),
    "death": ("Death Magic", "Magia Śmierci"),
    "chaos": ("Chaos Magic", "Magia Chaosu"),
    "nature": ("Nature Magic", "Magia Natury"),
    "offense": ("Offense", "Atak"),
    "defense": ("Defense", "Obrona"),
    "leadership": ("Leadership", "Dowodzenie"),
    "toughness": ("Melee", "Walka wręcz"),
    "archery": ("Archery", "Łucznictwo"),
    "resistance": ("Magic Resistance", "Odporność na magię"),
    "pathfinding": ("Pathfinding", "Znajdowanie drogi"),
    "seamanship": ("Seamanship", "Żeglarstwo"),
    "stealth": ("Stealth", "Ukrywanie się"),
    "estates": ("Estates", "Zarządzanie"),
    "mining": ("Mining", "Górnictwo"),
    "diplomacy": ("Diplomacy", "Dyplomacja"),
    "healing": ("Healing", "Leczenie"),
    "spirit": ("Spirituality", "Duchowość"),
    "resurrection": ("Resurrection", "Wskrzeszanie"),
    "enchantment": ("Enchantment", "Zaklęcia"),
    "mind": ("Wizardry", "Talent magiczny"),
    "charm": ("Charm", "Urok"),
    "black": ("Occultism", "Okultyzm"),
    "demonology": ("Demonology", "Demonologia"),
    "necromancy": ("Necromancy", "Nekromancja"),
    "conjuration": ("Conjuration", "Przyzywanie"),
    "pyromancy": ("Pyromancy", "Piromancja"),
    "sorcery": ("Sorcery", "Czarnoksięstwo"),
    "herbalism": ("Herbalism", "Zielarstwo"),
    "meditation": ("Meditation", "Medytacja"),
    "summoning": ("Summoning", "Przywoływanie"),
}
# Of no use in a duel: learnt only where another skill asks for them.
PEACEFUL = ("pathfinding", "seamanship", "estates", "mining", "diplomacy")
MAX_RANK = 5
START_RANKS = 2
# The first skill of each class; its magic class knows a school of magic.
CLASS_SKILL = {
    "knight": "tactics", "priest": "life", "lord": "nobility", "mage": "order",
    "death_knight": "tactics", "necromancer": "death", "thief": "scouting",
    "sorcerer": "chaos", "archer": "combat", "druid": "nature", "barbarian": "combat",
}
# Spells a hero can learn, by the game's internal number: school -> level 1-5.
SPELLS = {
    "life": ((8, 10, 35, 58, 61, 158),
             (16, 31, 56, 59, 79, 117, 118, 120, 121, 144, 148),
             (29, 32, 80, 88, 131),
             (84, 91, 92, 93, 94, 99, 114),
             (30, 53, 137)),
    "order": ((27, 28, 72, 109, 115, 183),
             (22, 46, 63, 64, 105, 113, 150),
             (5, 47, 83, 90, 127, 178, 181),
             (6, 11, 18, 96),
             (62, 106, 149)),
    "death": ((15, 23, 111, 125, 128),
             (2, 34, 68, 101, 141, 145, 185),
             (36, 73, 81, 82, 110, 124),
             (24, 98, 100, 182),
             (54, 126, 136)),
    "chaos": ((13, 14, 44, 55, 71, 140),
             (21, 39, 45, 77, 102, 147),
             (12, 41, 43, 69, 74, 95),
             (19, 65, 66, 85, 89, 130),
             (4, 17, 26)),
    "nature": ((104, 108, 151, 169, 173, 177, 179),
             (48, 51, 123, 143, 155, 156, 172, 174),
             (3, 87, 135, 157, 163, 165, 176),
             (86, 97, 166, 175, 187),
             (33, 164, 170, 171)),
}


def points(level: int, barbarian: bool = False) -> int:
    """Ranks a hero of this level has; a barbarian has one more than others.
    With fewer the game lets the hero rise a level in the first fight."""
    return START_RANKS + barbarian + max(1, level) - 1


def needs(skill: str, rank: int) -> dict[str, int]:
    """Ranks of other skills that this rank asks for."""
    if rank <= 0:
        return {}
    if skill in PARENT:
        head = PARENT[skill]
        place = SECONDARY[head].index(skill)
        if skill == "stealth" and rank >= 4:
            return {head: rank}
        if head in MIGHT or place == 2:
            return {head: max(1, rank - 1)}
        return {head: min(MAX_RANK, rank + place)}
    first, second, _ = SECONDARY[skill]
    if skill not in MIGHT:
        return {first: rank - 1, second: rank - 2}
    return {} if skill == "combat" else {first: rank - 2} if skill == "scouting" else {
        first: rank - 2, second: rank - 2}


def fits(ranks: dict[str, int]) -> bool:
    """Whether a hero could have learnt exactly these ranks."""
    return all(ranks.get(s, 0) >= n for skill, rank in ranks.items() for s, n in needs(skill, rank).items())


def raised(ranks: dict[str, int], skill: str) -> dict[str, int]:
    """The ranks with ``skill`` one higher, and whatever that asks for."""
    out = {**ranks, skill: min(MAX_RANK, ranks.get(skill, 0) + 1)}
    while not fits(out):
        for s, rank in list(out.items()):
            for other, least in needs(s, rank).items():
                if least > out.get(other, 0):
                    out[other] = least
    return out


def lowered(ranks: dict[str, int], skill: str) -> dict[str, int]:
    """The ranks with ``skill`` one lower, and whatever hung on it."""
    out = {**ranks, skill: max(0, ranks.get(skill, 0) - 1)}
    while not fits(out):
        for s, rank in list(out.items()):
            if any(out.get(o, 0) < least for o, least in needs(s, rank).items()):
                out[s] = rank - 1
    return {s: rank for s, rank in out.items() if rank}


def trimmed(ranks: dict[str, int], level: int, barbarian: bool = False) -> dict[str, int]:
    """As much of ``ranks`` as a hero of this level can have."""
    while sum(ranks.values()) > points(level, barbarian):
        ranks = lowered(ranks, max(ranks, key=lambda s: (ranks[s], ORDER.index(s))))
    return ranks


def choices(ranks: dict[str, int], groups) -> list[str]:
    """Skills of these groups the hero could learn next."""
    return [s for s in ORDER if PARENT.get(s, s) in groups and ranks.get(s, 0) < MAX_RANK
            and fits({**ranks, s: ranks.get(s, 0) + 1})]


def grow(cls: str, faction: str, level: int, rng: random.Random, ranks: dict | None = None) -> dict[str, int]:
    """Skills for a hero of this level, going on from ``ranks``.

    A hero gets good at the skill of the class first, and picks up a second
    one on the way: might heroes and mages alike like to know combat.  Where
    the first is of little use in a duel, the second matters more.  Skills
    chosen beforehand, which may be of any faction, set the way instead.
    """
    ranks = dict(ranks or {})
    chosen = sorted((s for s in SKILLS if ranks.get(s)), key=lambda s: -ranks[s])
    groups = {*KNOWN.get(faction, SKILLS), *chosen}
    main = chosen[0] if chosen else CLASS_SKILL.get(cls, "combat")
    rest = [s for s in KNOWN.get(faction, SKILLS) if s != main]
    side = chosen[1] if len(chosen) > 1 else None
    if side is None:
        rest = [s for s in rest if s not in ("scouting", "nobility")] or rest
        side = "combat" if "combat" in rest and rng.random() < 0.6 else rng.choice(rest)
    share = {main: 1, side: 6} if not chosen and main in ("scouting", "nobility") else {main: 6, side: 2}
    while sum(ranks.values()) < points(level, cls == "barbarian"):
        can = choices(ranks, groups)
        if not can:
            # All of these learnt to the end: on to another skill, up to five.
            more = [s for s in SKILLS if s not in groups]
            if not more or sum(ranks.get(s, 0) > 0 for s in SKILLS) >= 5:
                break
            groups.add(rng.choice(more))
            continue
        if not ranks and main in can:
            pick = main
        else:
            weights = [share.get(PARENT.get(s, s), 0.05) * (0.1 if s in PEACEFUL else 3 if s in SKILLS else 1)
                       for s in can]
            pick = rng.choices(can, weights)[0]
        ranks = raised(ranks, pick)
    return ranks


def skill_bytes(ranks: dict[str, int]) -> bytes:
    return bytes(ranks[s] - 1 if ranks.get(s) else 255 for s in ORDER)


def spells(ranks: dict[str, int]) -> list[int]:
    """Every spell of the hero's schools, up to the level they know."""
    return [n for school, levels in SPELLS.items() for of_level in levels[:ranks.get(school, 0)] for n in of_level]


def spell_bytes(numbers) -> bytes:
    out = bytearray(24)
    for n in numbers:
        out[n // 8] |= 1 << n % 8
    return bytes(out)
