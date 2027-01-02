"""What signposts and messages in bottles say.

Both tell where something nearby lies.  Things still move while a map is being
evened out, so the texts are written at the very end, from what stands where.
"""

from __future__ import annotations

import math
import random

from . import h4map
from .doors import _write
from .h4map import p16, ps16

REACH = 6, 45           # how near and how far a thing may lie, in tiles
SIGN, BOTTLE = "miscellaneous.sign", "water objects.ocean bottle"

# Type, or type and kind -> its name in Polish and in English.
NAMED = {
    "town": ("miasto", "a town"), "random_town": ("miasto", "a town"),
    "mine.sawmill": ("tartak", "a sawmill"), "mine.ore_pit": ("kopalnia rudy", "an ore pit"),
    "mine.gold_mine": ("kopalnia złota", "a gold mine"), "mine.sulfur_mine": ("kopalnia siarki", "a sulfur mine"),
    "mine.gem_mine": ("kopalnia klejnotów", "a gem mine"),
    "mine.crystal_mine": ("kopalnia kryształów", "a crystal mine"),
    "mine.alchemists_lab": ("pracownia alchemika", "an alchemist's lab"),
    "abandoned_mine": ("opuszczona kopalnia", "an abandoned mine"),
    "creature_dwelling": ("siedlisko istot", "a creature dwelling"),
    "random_creature_dwelling": ("siedlisko istot", "a creature dwelling"),
    "creature_bank": ("strzeżony skarb", "a guarded hoard"),
    "gateway": ("monolit", "a monolith"), "teleporter_entrance": ("monolit", "a monolith"),
    "subterranean_gate": ("zejście do podziemi", "a way underground"),
    "keymaster_tent": ("namiot klucznika", "a keymaster's tent"),
    "seers_hut": ("chata misji", "a hut with a mission"), "prison": ("więzienie", "a prison"),
    "shipyard": ("stocznia", "a shipyard"), "lighthouse": ("latarnia morska", "a lighthouse"),
    "garrison": ("garnizon", "a garrison"), "quest_gate": ("strzeżona brama", "a guarded gate"),
    "border_gate": ("strzeżona brama", "a guarded gate"), "tavern": ("tawerna", "a tavern"),
    "trading_post": ("faktoria handlowa", "a trading post"), "shrine": ("kapliczka", "a shrine"),
    "random_shrine": ("kapliczka", "a shrine"), "arena": ("arena", "an arena"),
    "tree_of_knowledge": ("Drzewo Wiedzy", "a Tree of Knowledge"),
    "mercenary_camp": ("obóz najemników", "a mercenary camp"),
    "ferry": ("prom", "a ferry"), "whirlpool": ("wir", "a whirlpool"),
}
# By the way the player looks at the map: up is north.
WAYS = (("na północ", "north"), ("na północny wschód", "north-east"), ("na wschód", "east"),
        ("na południowy wschód", "south-east"), ("na południe", "south"),
        ("na południowy zachód", "south-west"), ("na zachód", "west"), ("na północny zachód", "north-west"))


def name_of(o: dict, language: str) -> str | None:
    found = NAMED.get(f"{o['type']}.{o.get('major')}") or NAMED.get(o["type"])
    return found[language != "pl"] if found else None


def way_to(a, c) -> int:
    """Index in :data:`WAYS` of the way from ``a`` to ``c``."""
    dx, dy = c[0] - a[0], c[1] - a[1]
    right, up = dy - dx, -(dx + dy)        # +x runs down to the left, +y down to the right
    return round(math.atan2(right, up) / (math.pi / 4)) % 8


def directions(o: dict, things: list, language: str, rng, most: int) -> list[str]:
    """``most`` lines at the longest, each of another way and another thing."""
    here, best = (o["x"], o["y"]), {}
    for t in things:
        at = (t["x"] + 1, t["y"] + 1)
        far = max(abs(at[0] - here[0]), abs(at[1] - here[1]))
        if t["level"] == o["level"] and REACH[0] <= far <= REACH[1]:
            way = way_to(here, at)
            if far < best.get(way, (99,))[0]:
                best[way] = far, name_of(t, language)
    picks, said = [], set()
    for way in rng.sample(sorted(best), len(best)):
        if best[way][1] not in said and len(picks) < most:
            said.add(best[way][1])
            picks.append(way)
    lines = []
    for way in sorted(picks):
        text = WAYS[way][language != "pl"]
        lines.append(f"{text[0].upper()}{text[1:]}: {best[way][1]}.")
    return lines


def write_signs(path: str, knowledge, language: str) -> int:
    """Write every plain signpost and bottle of a finished map anew."""
    m = h4map.parse(path)
    objs, data = m["objects"], m["data"]
    raws = [bytes(data[o["start"]:o["end"]]) for o in objs]
    things = [o for o in objs if name_of(o, language)]
    rng, made = random.Random(m["seed"] ^ 0x516E), 0
    for i, o in enumerate(objs):
        model = (o.get("model") or "").lower()
        if model not in (SIGN, BOTTLE):
            continue
        lines = directions(o, things, language, rng, 2 if model == BOTTLE else 3)
        if model == BOTTLE:
            says = " ".join(lines) or ("Płyń dalej, tu nic nie ma." if language == "pl"
                                       else "Sail on, there is nothing here.")
            text = f'Wiadomość w butelce głosi: "{says}"' if language == "pl" else f'The message in the bottle says: "{says}"'
        elif lines:
            text = "\n".join(lines)
        else:
            continue
        at = _text_at(raws[i])
        if at is None:
            continue
        raws[i] = raws[i][:at] + p16(1) + ps16(text)
        made += 1
    if made:
        _write(path, m, raws)
    return made


def _text_at(raw: bytes) -> int | None:
    """Where the text of a sign or a bottle starts: it ends the record."""
    at = 13
    for numbers in (0, 4, 2, 2):       # model, type and two kinds with what stands before each
        at += numbers
        if at + 2 > len(raw):
            return None
        at += 2 + int.from_bytes(raw[at:at + 2], "little")
    if at + 4 > len(raw) or at + 4 + int.from_bytes(raw[at + 2:at + 4], "little") != len(raw):
        return None
    return at
