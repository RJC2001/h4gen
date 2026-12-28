"""Alliances of unequal size with equal forces.

A player of a smaller team stands for several of a larger one: against a team
of five, one alone counts for five.  A whole missing ally leaves a town with a
hero (two towns at most) and the materials of the mines by it.  What is left, a
part of an ally or a third one, comes on top of the common start: a larger army
at once, a stock of materials on the first day and, every week, their materials
and the troops their towns would have raised.  The original maps strengthen a
side with the same events.
"""

from __future__ import annotations

from . import h4map
from .data import CREATURE_NAMES
from .h4map import p8, p16, pi32, ps16

# What the towns of a faction raise: ``(first day, creatures)``, the stronger
# ones as late as a town could have built their dwelling.
TROOPS = {
    "life": ("squire", "crossbowman", "pikeman", "crusader", "champion"),
    "order": ("dwarf", "halfling", "mage", "genie", "titan"),
    "death": ("skeleton", "imp", "cerberus", "vampire", "bone dragon"),
    "chaos": ("orc", "bandit", "medusa", "nightmare", "black dragon"),
    "nature": ("wolf", "sprite", "elf", "griffin", "phoenix"),
    "might": ("berserker", "centaur", "nomad", "ogre mage", "behemoth"),
}
FIRST_DAY = (8, 8, 8, 15, 29)
# Gold, wood, ore, crystal, sulfur, mercury, gems of one missing ally.
STOCK = (10000, 20, 20, 10, 10, 10, 10)
MOST_TOWNS = 2
WEEKLY = (2000, 14, 14, 2, 2, 2, 2)      # as the mines by one home bring


def shares(teams: list[int]) -> dict[int, float]:
    """Colour -> how many players of the largest team that player stands for."""
    size = {t: t.bit_count() for t in teams if t}
    most = max(size.values(), default=1)
    return {c: most / n for t, n in size.items() for c in range(6) if t >> c & 1}


def spare_towns(share: float, towns: int) -> int:
    """How many towns of missing allies a player of that share starts with.
    Allies get the same, so only a whole ally for each of them counts."""
    return min(int(share + 1e-9) - 1, MOST_TOWNS // max(1, towns)) * towns


def _event(name: str, text: str, colour: int, day: int, every: int,
           materials=(0,) * 7, actions: tuple = ()) -> bytes:
    """A timed event for one colour, whoever plays it."""
    script = p16(2) + ps16("seq") + p16(len(actions)) + b"".join(actions)
    return (p16(0) + script + ps16(text) + b"".join(pi32(int(n)) for n in materials)
            + ps16(name) + p16(day) + p16(every) + p8(1 << colour) + p8(3))


def supplies(colour: int, share: float, texts: dict, settled: float = 0) -> list[bytes]:
    """Map events with the materials of the missing allies; ``settled`` more
    have left a town and only lack their mines."""
    return [_event(f"H4Gen {name} {colour}", texts[name], colour, day, every,
                   [round(n * missing) for n in what])
            for name, day, every, what, missing in (("stock", 1, 0, STOCK, share - 1),
                                                    ("weekly", 8, 7, WEEKLY, share - 1 + settled))
            if missing > 0]


def with_troops(raw: bytes, faction: str, colour: int, share: float, towns: int,
                stats: dict, texts: dict) -> bytes:
    """The record of a town whose garrison grows every week by the troops of
    the missing allies.  They stop when the town falls to somebody else."""
    missing = (share - 1) * max(1, towns)
    if missing <= 0:
        return raw
    by_day: dict[int, list] = {}
    for day, name in zip(FIRST_DAY, TROOPS[faction]):
        count = max(1, round(missing * stats.get(name, {}).get("growth", 1)))
        by_day.setdefault(day, []).append(
            ps16("give_creature") + p8(1) + p16(CREATURE_NAMES.index(name)) + p16(count))
    # One message a week: the later troops come without a word.
    events = [_event(f"H4Gen troops {day}", texts["troops"] if day == FIRST_DAY[0] else "",
                     colour, day, 7, actions=tuple(what)) for day, what in by_day.items()]
    at = h4map.town_events_at(raw)
    old = int.from_bytes(raw[at:at + 2], "little")
    return raw[:at] + p16(old + len(events)) + b"".join(events) + raw[at + 2:]
