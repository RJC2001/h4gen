"""Build and place map objects using authentic records from installed maps."""

from __future__ import annotations

import math
import random
import struct
from dataclasses import dataclass

from . import h4map
from .data import (
    Catalog,
    CREATURES_BY_FACTION_LEVEL,
    FACTION_TOWN_MODEL,
    Template,
)
from .h4map import pi16, pi32, p8, p16, ps16
from .terrain import TerrainMap


FACTION_WORDS = {
    "life": ("Haven", "life"),
    "order": ("Academy", "order"),
    "death": ("Necropolis", "death"),
    "chaos": ("Asylum", "chaos"),
    "nature": ("Preserve", "nature"),
    "might": ("Stronghold", "might"),
}

# The 11 base classes and the factions that can start with them.  A hero's
# class follows from the chosen portrait, so random classes are rolled inside
# the player's faction instead of across all 577 portraits.
CLASS_IDS = {
    "knight": 0, "priest": 1, "lord": 2, "mage": 3, "death_knight": 4,
    "necromancer": 5, "thief": 6, "sorcerer": 7, "archer": 8, "druid": 9,
    "barbarian": 10,
}

FACTION_CLASSES = {
    "life": ("knight", "priest"),
    "order": ("lord", "mage"),
    "death": ("death_knight", "necromancer"),
    "chaos": ("thief", "sorcerer"),
    "nature": ("archer", "druid"),
    "might": ("barbarian",),
}

# Objects that must stand on the shoreline rather than in open water or deep
# inland.  Their catalog terrain is the land tile they were found on.
COAST_OBJECT_TYPES = {"shipyard", "lighthouse", "ferry"}

# Objects that only make sense on water.  A catalog record's stored terrain is
# not a reliable test on its own: some land objects were sampled on a water
# tile by the scanner, and routing those to water put treasures mid-ocean.
WATER_OBJECT_TYPES = {
    "buoy", "dolphin_school", "kelp_beds", "oyster", "ship", "whirlpool",
    "flotsam", "ocean_bottle", "sea_monster", "shipwreck_survivor",
}

# Catalog "random monster" records are the editor's level-tagged guards.  They
# make the game roll a random creature of that tier instead of baking a
# concrete army into the map.
GUARD_LEVELS = ("level_1", "level_2", "level_3", "level_4")

# Which guard tier protects which mine.  Tier 0 is the editor's level 1.
MINE_GUARD_TIERS = {
    "sawmill": 0,
    "ore pit": 0,
    "alchemists lab": 1,
    "sulfur": 1,
    "gem": 1,
    "crystal": 1,
    "gold": 2,
}

# Artifact levels come from the game's own table.Artifacts.h4d.  Treasure and
# potions are basic finds, Relic/Divine finds need the strongest guards.
ARTIFACT_GUARD_TIERS = {
    "item": 0,
    "treasure": 0,
    "minor": 1,
    "major": 2,
    "fragment": 2,
    "relic": 3,
    "divine": 3,
}


def mine_guard_tier(model: str) -> int:
    text = (model or "").lower()
    for keyword, tier in MINE_GUARD_TIERS.items():
        if keyword in text:
            return tier
    return 0


def artifact_guard_tier(level: str) -> int | None:
    return ARTIFACT_GUARD_TIERS.get((level or "").strip().lower())


WATER_MODEL_PREFIXES = {"water objects", "rocks.water", "water"}


def is_water_template(tmpl: Template) -> bool:
    if tmpl.type in WATER_OBJECT_TYPES:
        return True
    prefix = (tmpl.model or "").split(".")[0].strip().lower()
    return prefix in WATER_MODEL_PREFIXES


def is_coast_template(tmpl: Template) -> bool:
    return tmpl.type in COAST_OBJECT_TYPES


def coast_ok(grid: TerrainMap, x: int, y: int, level: int) -> bool:
    return any(grid.get(nx, ny, level) == h4map.WATER_TERRAIN
               for nx, ny in grid.neighbours(x, y))


# ---------------------------------------------------------------------------
# low-level patching / construction
# ---------------------------------------------------------------------------
def patch_position(raw: bytes, x: int, y: int, level: int) -> bytes:
    b = bytearray(raw)
    struct.pack_into("<iii", b, 0, x, y, level)
    return bytes(b)


def patch_owner(raw: bytes, owner_off: int | None, owner: int) -> bytes:
    if owner_off is None:
        return raw
    b = bytearray(raw)
    b[owner_off] = owner & 0xFF
    return bytes(b)


def replace_string(raw: bytes, off: int | None, text: str) -> bytes:
    if off is None:
        return raw
    b = bytearray(raw)
    old = struct.unpack_from("<H", b, off)[0]
    enc = text.encode(h4map.TEXT_ENCODING, errors="replace")
    b[off:off + 2 + old] = struct.pack("<H", len(enc)) + enc
    return bytes(b)


# Town buildings by their number in the game (the bit order of a town record).
# Every faction has its own name for the potion seller, but it is one building:
# Order of Paladins, Alchemist Shop, Armory, Thieves' Guild, Hunters' Guild,
# Arsenal.
TOWN_SHIPYARD, TOWN_TAVERN, TOWN_BLACKSMITH = 6, 9, 10
TOWN_BUILDINGS = 43
# Built in a town left at the editor's default: town hall, fort, tavern, the
# first dwellings and mage guild, as most original towns state it outright.
DEFAULT_BUILT = 0x10320A
TOWN_FORT, TOWN_MAGE_GUILD = 3, 20
START_BUILT = DEFAULT_BUILT      # what the town of every player starts with
# The rest by number: 1-2 town and city hall, 3-5 fort, citadel and castle,
# 7 caravan, 8 prison, 11 grail, 12-19 two dwellings of each creature level,
# 20-24 mage guild levels, 25-26 libraries, 27-42 what one faction alone has.
TOWN_SPECIALS = {
    "haven": (27, 28, 29), "academy": (30, 31), "necropolis": (32, 33),
    "asylum": (34, 35, 36), "preserve": (37, 38, 39), "stronghold": (35, 40, 41, 42),
}


def town_buildings(raw: bytes) -> tuple[int, int, int, int] | None:
    """``(offset, length, built, allowed)`` of a town record's building sets."""
    r = h4map.R(raw)
    try:
        r.pos = 13
        r.s16()
        r.u16()
        r.u16()
        kind = r.s16()
        for _ in range(2):
            r.u16()
            r.s16()
        r.u16()
        if kind == "town":
            h4map.read_spell_set(r)
            h4map.read_spell_set(r)
        else:
            h4map.read_random_kind(r)
        r.u16()
        r.u8()
        r.text()
        if r.u8() != 0:
            h4map.read_army(r)
        at = r.pos
        if r.u8() == 0:
            return at, 2, DEFAULT_BUILT, (1 << TOWN_BUILDINGS) - 1
        sets = r.take(12)
    except Exception:
        return None
    return at, 13, int.from_bytes(sets[:6], "little"), int.from_bytes(sets[6:], "little")


def set_town_buildings(raw: bytes, banned=(), *, coast: bool = False) -> bytes:
    """Let a town build everything except ``banned`` (and a shipyard inland).

    This is how the original maps forbid a building: its bit is cleared in
    the town's set of allowed buildings, so it is not even offered.
    """
    found = town_buildings(raw)
    if found is None:
        raise ValueError("unreadable town record")
    at, length, built, _ = found
    allowed = (1 << TOWN_BUILDINGS) - 1
    for number in (*banned, *(() if coast else (TOWN_SHIPYARD,))):
        allowed &= ~(1 << number)
    built &= allowed
    return (raw[:at] + p8(1) + built.to_bytes(6, "little") + allowed.to_bytes(6, "little")
            + raw[at + length:])


def player_link(colour: int) -> bytes:
    """Makes a random object suit the faction of this player."""
    return p8(0) + p8(0) + ps16("player") + p8(colour)


def with_random_link(raw: bytes, link: bytes) -> bytes | None:
    """``raw`` with its random-kind link replaced by ``link``."""
    r = h4map.R(raw)
    r.pos = 13
    at = {}
    orig = h4map.read_random_kind

    def hook(rr):
        at.setdefault("pos", rr.pos)
        kind = orig(rr)
        at.setdefault("end", rr.pos)
        return kind
    h4map.read_random_kind = hook
    try:
        h4map.read_placed(r)
    except Exception:
        return None
    finally:
        h4map.read_random_kind = orig
    if "pos" not in at or r.pos != len(raw):
        return None
    return raw[:at["pos"]] + link + raw[at["end"]:]


def with_patrol(raw: bytes, reach: int) -> bytes | None:
    """A random monster told to wander up to ``reach`` tiles from its place.

    The record has a switch and, when it is on, the kind of patrol (0 keeps
    watch, 1 wanders) and its radius.  Without them the monsters do what the
    players choose before the game: stand still or move about.
    """
    r = h4map.R(raw)
    r.pos = 13
    r.s16()
    r.u16()
    for _ in range(3):
        r.u16()
        r.s16()
    if r.u16() < 3 or raw[r.pos] != 0:
        return None
    return raw[:r.pos] + p8(1) + p8(1) + p8(reach) + raw[r.pos + 1:]


def town_bans(rng) -> tuple[int, ...]:
    """Buildings forbidden in the towns of all players alike.

    Only what every faction has and nobody starts with: city hall, citadel,
    castle, caravan, prison and one dwelling of a level, never both.  The
    tavern and the potion seller are left to their own switches.
    """
    pool = [2, 4, 5, 7, 8, *(first + rng.randrange(2) for first in (14, 16, 18))]
    return tuple(sorted(rng.sample(pool, rng.randint(2, 4))))


def start_buildings(raw: bytes, stronghold: bool) -> bytes:
    """The town of a player starts like the towns of all others.

    The records come from original maps, where one town has a fort and the
    next one has none.  Only a Stronghold cannot have a mage guild.
    """
    at, length, _built, allowed = town_buildings(raw)
    built = START_BUILT & ~(1 << TOWN_MAGE_GUILD) if stronghold else START_BUILT
    built &= allowed
    return (raw[:at] + p8(1) + built.to_bytes(6, "little") + allowed.to_bytes(6, "little")
            + raw[at + length:])


def neutral_buildings(raw: bytes, model: str, rng, banned=(), *, coast: bool = False) -> bytes:
    """A town of nobody with buildings of its own, some of them forbidden.

    Buildings that grow in steps (halls, walls, mage guild) are whole up to
    the step drawn.  Dwellings stand without those they would need, but a
    town has one of the two of levels 2 to 4, as on the original maps.  A
    random town gets only what every faction has.
    """
    raw = set_town_buildings(raw, banned, coast=coast)
    at, length, _built, allowed = town_buildings(raw)
    model = model.lower()
    own = next((v for k, v in TOWN_SPECIALS.items() if k in model), ())
    guild = "stronghold" not in model

    def steps(first, count, weights):
        return range(first, first + rng.choices(range(count + 1), weights)[0])

    built = {*steps(1, 2, (3, 5, 2)), *steps(3, 3, (3, 5, 2, 1))}
    if guild:
        built.update(steps(TOWN_MAGE_GUILD, 5, (4, 4, 3, 2, 1, 1)))
    built.update(n for n in (12, 13) if rng.random() < 0.7)
    for first, chance in ((14, 0.5), (16, 0.3), (18, 0.15)):
        if rng.random() < chance:
            built.add(first + rng.randrange(2))
    others = ((TOWN_TAVERN, 0.5), (TOWN_BLACKSMITH, 0.35), (7, 0.2), (8, 0.3), (TOWN_SHIPYARD, 0.3),
              *((n, 0.15) for n in (25, 26) if guild), *((n, 0.25) for n in own))
    built.update(n for n, chance in others if rng.random() < chance)

    # Forbidden for whoever takes the town: a few in half of the towns, never
    # the tavern or the potion seller, which have switches of their own.
    may = [n for n in (2, 4, 5, 7, 8, *range(14, 20),
                       *(range(21, 27) if guild else ()), *own) if n not in built]
    if rng.random() < 0.5:
        for n in rng.sample(may, min(len(may), rng.choice((1, 1, 2, 2, 3, 4)))):
            allowed &= ~(1 << n)
    bits = sum(1 << n for n in built) & allowed
    return (raw[:at] + p8(1) + bits.to_bytes(6, "little") + allowed.to_bytes(6, "little")
            + raw[at + length:])


def make_town(tmpl: Template, x: int, y: int, level: int, owner: int,
              *, banned=(), coast: bool = False) -> bytes:
    """A town without a name: the game draws one at every start."""
    raw = patch_position(tmpl.raw, x, y, level)
    raw = patch_owner(raw, tmpl.owner_off, owner)
    raw = replace_string(raw, tmpl.name_off, "")
    raw = set_town_buildings(raw, banned, coast=coast)
    return raw if owner == 6 else start_buildings(raw, "stronghold" in tmpl.model.lower())


def make_army_object(x: int, y: int, level: int, owner: int,
                     stacks: list[tuple[int, int]],
                     hero_raw: bytes | list[bytes] | None = None,
                     boat: int | None = None, default: bool = False) -> bytes:
    """Build a ``__army__`` object.

    ``stacks`` is a list of ``(creature_kind, count)``.  ``hero_raw`` is a
    hero record, or a list of them for an army led by several heroes; the
    heroes take the first slots and creature stacks fill the rest of the
    seven.  A count of 0 lets the game use its default amount.

    ``boat`` (0-5, the boat's look) puts the army aboard a ship: the game
    reads it from the map-army v7 byte, which is 0xFF for an army on foot.
    Such an army is written as version 9, the way the original maps do.
    So is a neutral hero: in the short version 3 he leaves his place after a
    few days and hunts the players.

    ``default`` is the editor's "default army", the last byte of version 9:
    at every start the game itself draws troops of the player's faction.
    """
    slots: list[bytes] = []
    heroes = [] if hero_raw is None else (list(hero_raw) if isinstance(hero_raw, (list, tuple)) else [hero_raw])
    for hero in heroes:
        slots.append(p8(1) + hero)
    for kind, count in stacks:
        if len(slots) >= 7:
            break
        slots.append(p8(0) + p16(0) + pi16(kind) + pi16(count))
    while len(slots) < 7:
        slots.append(p8(0xFF))
    full = default or boat is not None or (bool(heroes) and owner == 6)    # 6: nobody's
    body = bytearray()
    body += pi32(x) + pi32(y) + pi32(level) + p8(1)
    body += p16(9 if full else 3)   # map army version
    body += p8(owner & 0xFF)       # owner
    body += p16(0)                 # army version
    for slot in slots:
        body += slot
    if full:
        body += p8(0)                          # no optional pair
        for _ in range(3):                     # built-in events, empty
            body += _builtin_event(ps16("seq") + p16(0))
        body += p16(0) * 3                     # timed / triggerable / continuous
        body += p8(0xFF if boat is None else boat & 0xFF) + p8(0) + p8(default)  # v7 boat, v8, v9
    return bytes(body)


def _hero_string_offsets(hb: bytes):
    """Return ``(biography_off, name_off)`` for a serialized hero record."""
    try:
        r = h4map.R(hb)
        v = r.u16()
        r.i16(); r.u8(); r.u8(); r.u8()
        if v < 10:
            r.u16(); r.u16()
        else:
            r.u8(); r.u8()
        r.u8(); r.u8()
        bio_off = r.pos
        r.text()
        name_off = r.pos
        return bio_off, name_off
    except Exception:
        return None, None


def _set_hero_string(hb: bytearray, off: int | None, text: str) -> None:
    if off is None or off + 2 > len(hb):
        return
    old = struct.unpack_from("<H", hb, off)[0]
    enc = text.encode(h4map.TEXT_ENCODING, errors="replace")
    hb[off:off + 2 + old] = struct.pack("<H", len(enc)) + enc


def hero_bytes(
    tmpl: Template,
    *,
    class_name: str = "random",
    faction: str | None = None,
    roster: list[dict] | None = None,
    rng: random.Random | None = None,
    used_portraits: set[int] | None = None,
    name: str = "",
    level: int = 1,
) -> bytes:
    """Build a hero record from a catalog template.

    Byte 4 of the record is the class (0 knight ... 10 barbarian), byte 5
    the gender (1 male, 0 female) and byte 6 the starting level.  The portrait
    is always left random (-1); the game picks one of the given class and
    gender.
    """
    if tmpl.hero_off is None or tmpl.hero_len is None:
        return b""
    hb = bytearray(tmpl.raw[tmpl.hero_off:tmpl.hero_off + tmpl.hero_len])
    if len(hb) < 8:
        return bytes(hb)
    struct.pack_into("<h", hb, 2, -1)       # random portrait by default
    hb[4] = 255                             # random class
    hb[5] = 255                             # random gender
    hb[6] = int(level) if int(level) > 1 else 0
    chosen = (class_name or "random").strip().lower().replace(" ", "_")
    if chosen == "random" and roster:
        pool_classes = FACTION_CLASSES.get(faction or "", ())
        if pool_classes:
            chosen = rng.choice(pool_classes) if rng else pool_classes[0]
        else:
            chosen = rng.choice(
                [h["cls"] for h in roster if h.get("cls")]
            ) if rng else "random"
    if chosen and chosen != "random" and roster:
        from .data import roster_candidates
        candidates = roster_candidates(roster, chosen)
        if candidates:
            used = used_portraits or set()
            fresh = [item for item in candidates if item[0] not in used]
            pool = fresh or candidates
            portrait, info = rng.choice(pool) if rng else pool[0]
            # The game rejects a map whose hero has a fixed portrait index
            # ("file is damaged"), so the portrait stays random: the class
            # and gender below make the game pick a matching one.
            hb[4] = CLASS_IDS.get(chosen, 255)
            hb[5] = 0 if info.get("sex", "").lower() == "female" else 1
            if not name:
                name = info["name"]
            if used_portraits is not None:
                used_portraits.add(portrait)
    # The string field order is biography then name.  Replace the biography
    # first and re-locate the name afterwards, because the length changes.
    bio_off, _ = _hero_string_offsets(bytes(hb))
    _set_hero_string(hb, bio_off, "")
    _, name_off = _hero_string_offsets(bytes(hb))
    _set_hero_string(hb, name_off, name)
    return bytes(hb)


def hero_loss_event(color: int, hero: str) -> bytes:
    """Map continuous event: the player loses with the one hero ``hero``.

    The hero may fall for good or be carried off to an enemy prison; either
    way there is no second hero to play on with.
    """
    lost = (ps16("or") + ps16("is_dead") + ps16(hero)
            + ps16("is_imprisoned") + ps16(hero))
    action = (ps16("if") + lost
              + ps16("seq") + p16(2) + ps16("rem_event")
              + ps16("lose") + p8(script_player(color))
              + ps16("seq") + p16(0))
    return p16(0) + p16(2) + action + ps16(f"last hero {color}")


def make_sign(x: int, y: int, level: int, text: str,
              model: str = "miscellaneous.Sign") -> bytes:
    out = bytearray()
    out += pi32(x) + pi32(y) + pi32(level) + p8(0)
    out += ps16(model)
    out += p16(0) + p16(0x52) + ps16("sign")
    out += p16(0) + ps16("") + p16(0) + ps16("")
    out += p16(1) + ps16(text)
    return bytes(out)


# ---------------------------------------------------------------------------
# quest / mission construction
#
# The format is the inverse of ``h4map.read_quest_site``.  A Seer's Hut is a
# one-time mission: its condition names a variable that the guard army sets
# when it is defeated, and the reward script fires exactly once.
# ---------------------------------------------------------------------------
def _script_seq(actions: list[bytes]) -> bytes:
    return p16(2) + ps16("seq") + p16(len(actions)) + b"".join(actions)


def _action_text(text: str) -> bytes:
    return ps16("text") + ps16(text) + p16(0)


def _action_give_material(player: int, amounts: list[int]) -> bytes:
    out = ps16("give_material") + p8(player & 0xFF)
    for value in (amounts + [0] * 7)[:7]:
        out += pi32(int(value))
    return out


def _action_give_creature(army: int, kind: int, count: int) -> bytes:
    """``army`` 0 is the visiting army; 1 is a town's own (as in the originals)."""
    return (ps16("give_creature") + p8(army & 0xFF)
            + p16(kind & 0xFFFF) + p16(max(1, count) & 0xFFFF))


def recruits(name: str, kinds: list[tuple[int, int]]) -> bytes:
    """An event of a garrison: every Monday one of ``kinds``, ``(creature,
    count)``, drawn by lot, joins the troops of whoever holds it, without a word."""
    var = "H4GenRecruit"        # a space in the name crashes the map editor
    action = b""
    for n, (kind, count) in reversed(list(enumerate(kinds, 1))):
        come = [_action_give_creature(1, kind, count)]
        action = _seq(come) if not action else (
            ps16("if") + ps16("==") + _var(var) + _lit(n) + _seq(come) + action)
    draw = _set_num(var, ps16("rand") + pi32(1) + pi32(len(kinds)))
    return (p16(0) + _script_seq([draw, action]) + ps16("") + pi32(0) * 7 + ps16(name)
            + p16(8) + p16(7) + p8(0x3F) + p8(3))


PANDORA_MODEL = "Resources.Pandoras Box"


def make_pandora_box(x: int, y: int, level: int, name: str) -> bytes:
    """A Pandora's box; what it does is the map's placed event ``name``."""
    out = pi32(x) + pi32(y) + pi32(level) + p8(0)
    out += ps16(PANDORA_MODEL) + p16(0) + p16(0x34) + ps16("pandoras_box")
    out += p16(0) + ps16("") + p16(0) + ps16("")
    out += p16(1) + ps16(name)
    return out


def choice(question: str, yes: list[bytes], no: list[bytes]) -> bytes:
    """Ask, and do one thing or the other."""
    return ps16("ask") + ps16(question) + _seq(yes) + _seq(no)


def placed_event(name: str, action: bytes) -> bytes:
    """What a Pandora's box or an event trigger does with whoever comes; the
    object is gone once the script says ``rem_this``."""
    return p16(1) + _script_seq([action]) + ps16("") + pi32(0) * 7 + p8(0x3F) + p8(3) + ps16(name)


def ambush(army: list[tuple[int, int]], rewards: list[bytes], text: str) -> bytes:
    """A box with guards inside: whoever opens it has to fight at once,
    and only once: as in the original maps the box goes away whatever the result."""
    return _seq([_action_text(text), _fight(army, rewards), ps16("rem_this")])


def make_event_trigger(tmpl: Template, x: int, y: int, level: int, name: str) -> bytes:
    """An invisible event spot; the map's placed event ``name`` says what
    happens there."""
    r = h4map.R(tmpl.raw)
    r.pos = 13
    r.s16()
    r.u16()
    for _ in range(3):
        r.u16()
        r.s16()
    return patch_position(tmpl.raw[:r.pos], x, y, level) + p16(1) + ps16(name)


# ---------------------------------------------------------------------------
# quest gates and guards, and huts that work on every visit
# ---------------------------------------------------------------------------
# The game numbers materials gold, wood, ore, crystal, sulfur, mercury, gems.
def _lit(value: int) -> bytes:
    return ps16("lit") + pi32(int(value))


def _var(name: str) -> bytes:
    return ps16("var") + ps16(name)


def has_material(kind: int, amount: int) -> bytes:
    """The visiting player owns at least ``amount`` of material ``kind``."""
    return ps16(">=") + ps16("materials") + p8(1) + p8(kind) + _lit(amount)


def has_creatures(kind: int, count: int) -> bytes:
    """The visiting army has at least ``count`` creatures of ``kind``."""
    return ps16(">=") + ps16("creatures") + p8(0) + p16(kind) + _lit(count)


def take_creatures(kind: int, count: int) -> bytes:
    return ps16("take_creature") + p8(0) + p16(kind) + p16(count)


def has_hero() -> bytes:
    """The visiting army is led by a living hero: the game counts the fallen
    among ``total_heroes``, but they have no level."""
    return has_level(1)


def both(first: bytes, second: bytes) -> bytes:
    return ps16("and") + first + second


def either(first: bytes, second: bytes) -> bytes:
    return ps16("or") + first + second


def has_level(level: int) -> bytes:
    """A hero of the visiting army has reached ``level``."""
    return ps16(">=") + ps16("exp_level") + p8(4) + _lit(level)


def has_artifact(artifact: int) -> bytes:
    """The visiting army carries the artifact, as asked in the original maps."""
    return ps16("has_artifact") + p8(0) + p8(1) + p16(artifact)


def take_artifact(artifact: int) -> bytes:
    return ps16("rem_artifact") + p8(1) + p16(1) + p16(artifact)


def has_won(var_name: str) -> bytes:
    """The visiting player beat the guard that sets ``var_name``."""
    return ps16("==") + _player_number(1) + _var(var_name)


def _player_number(who: int) -> bytes:
    """Player ``who`` (1 the visitor, 2 the winner) counted from 1.

    The game counts players from 0 and an unset variable is 0 too, so without
    the 1 the first player would pass for the winner before any fight.
    """
    return ps16("+") + ps16("player") + p8(who) + _lit(1)


def take_material(kind: int, amount: int) -> bytes:
    amounts = [0] * 7
    amounts[kind] = int(amount)
    return ps16("take_material") + p8(1) + b"".join(pi32(v) for v in amounts)


def make_quest_barrier(tmpl: Template, texts: tuple[str, str, str, str],
                       condition: bytes, offer: str = "",
                       price: list[bytes] | None = None) -> bytes:
    """A grey quest gate or quest guard with its own task.

    A gate looks at the condition every time an army passes; a guard asks for
    the price once and goes away.
    """
    raw = tmpl.raw
    r = h4map.R(raw)
    r.pos = 13
    r.s16()
    r.u16()
    for _ in range(3):
        r.u16()
        r.s16()
    guard = tmpl.type == "quest_guard"
    out = raw[:r.pos] + p16(2 if guard else 1)
    for text in texts:
        out += ps16(text)
    out += _script_seq([]) + p16(2) + condition
    if guard:
        out += ps16(offer) + _script_seq(price or [])
    return out


def _seq(actions: list[bytes]) -> bytes:
    return ps16("seq") + p16(len(actions)) + b"".join(actions)


def _if(condition: bytes, yes: list[bytes], no: list[bytes]) -> bytes:
    return ps16("if") + condition + _seq(yes) + _seq(no)


def _set_num(name: str, value: bytes) -> bytes:
    return ps16("set_num") + ps16(name) + value


def _sale(offer: str, price: dict[int, int], goods: list[bytes], after: list[bytes],
          poor: str) -> bytes:
    """Ask, take the price ``{material: amount}`` and hand over the goods."""
    can_pay, pay = b"", []
    for kind, amount in sorted(price.items()):
        test = has_material(kind, amount)
        can_pay = ps16("and") + can_pay + test if can_pay else test
        pay.append(take_material(kind, amount))
    buy = _if(can_pay, [*pay, *goods, *after],
              [_action_text(poor)])
    return ps16("ask") + ps16(offer) + buy + _seq([])


def make_service_hut(tmpl: Template, x: int, y: int, level: int, title: str,
                     visit: bytes) -> bytes:
    """A seer's hut that is no mission: it does ``visit`` on every visit.

    Its quest can never be completed (the condition is plain "false", as in
    the original maps), so the hut never pays a reward, never closes and never
    renews; a hut is either a mission or a service, not both.
    """
    out = bytearray(_quest_header(tmpl.model, "seers_hut", tmpl.major, tmpl.minor, x, y, level))
    out += p16(2) + ps16(title) + ps16("") * 3
    out += p16(2) + visit
    out += p16(2) + ps16("false")
    out += ps16("") + _script_seq([]) + ps16("")
    return bytes(out)


def dwelling_visit(var: str, kind: int, count: int, price: dict[int, int], texts: dict,
                   days: int = 0) -> bytes:
    """Creatures for hire: once, or a fresh group ``days`` days after the last was hired."""
    if days:
        ready = ps16(">=") + ps16("day") + _var(var)
        after = [_set_num(var, ps16("+") + ps16("day") + _lit(days))]
    else:
        ready, after = ps16("==") + _var(var) + _lit(0), [_set_num(var, _lit(1))]
    return _if(ready, [_sale(texts["offer"], price, [_action_give_creature(0, kind, count)],
                             after, texts["poor"])],
               [_action_text(texts["empty"])])


def lesson_visit(var: str, exp: int, price: int, texts: dict) -> bytes:
    """Experience for gold, only once: a lesson every week would make one hero
    stronger than any army."""
    sale = _sale(texts["offer"], {0: price}, [_action_inc_exp(4, exp)], [_set_num(var, _lit(1))],
                 texts["poor"])
    return _if(ps16("==") + _var(var) + _lit(1), [_action_text(texts["empty"])],
               [_if(has_hero(), [sale], [_action_text(texts["alone"])])])


def shop_visit(var: str, wares: list[tuple[int, int, str]], texts: dict) -> bytes:
    """Artifacts for sale one after another: ``(artifact id, price, offer)``.

    ``var`` counts what has been sold; when the shelf is empty the hut only
    says so.
    """
    action = _seq([_action_text(texts["empty"])])
    for n in range(len(wares) - 1, -1, -1):
        artifact, price, offer = wares[n]
        action = (ps16("if") + ps16("==") + _var(var) + _lit(n)
                  + _seq([_sale(offer, {0: price}, [_action_give_artifact(1, [artifact])],
                                [_set_num(var, _lit(n + 1))], texts["poor"])])
                  + action)
    return action


def script_player(color: int) -> int:
    """A player colour as the map scripts name it (0-2 are relative players)."""
    return 3 + color


def arena_victory_event(winner: int, loser: int) -> bytes:
    """Map continuous event: ``winner`` wins once ``loser`` is eliminated.

    An arena has no towns, so the game would not end on its own when the
    last enemy hero falls; the original maps end such duels with the same
    kind of script (``if ... then win``).
    """
    # The game drops a player who has neither towns nor heroes; the
    # numeric test (total_heroes == 0) is refused by the game's loader.
    lost = ps16("is_eliminated") + p8(script_player(loser))
    action = (ps16("if") + lost
              + ps16("seq") + p16(1) + ps16("win") + p8(script_player(winner))
              + ps16("seq") + p16(0))
    return p16(0) + p16(2) + action + ps16(f"arena {winner}")


def _action_give_artifact(player: int, artifacts: list[int]) -> bytes:
    out = ps16("give_artifact") + p8(player & 0xFF) + p16(len(artifacts))
    for artifact in artifacts:
        out += p16(int(artifact) & 0xFFFF)
        if int(artifact) in (0x7C, 0xA6):
            out += p16(0)          # scroll/potion spell
    return out


def _action_inc_exp(hero: int, amount: int) -> bytes:
    """``hero`` 4 is the visiting hero, like the level tests use."""
    return (ps16("inc_exp") + p8(hero & 0xFF)
            + struct.pack("<I", max(0, int(amount)) & 0xFFFFFFFF))


def _quest_condition(var_name: str) -> bytes:
    # The guard's death event sets that variable to the player who won.
    return p16(2) + has_won(var_name)


def _builtin_event(action: bytes, text: str = "",
                   chance: int = 127, flag: int = 3) -> bytes:
    out = p16(0) + p16(2) + action + ps16(text)
    out += pi32(0) * 7
    out += p8(chance) + p8(flag)
    return out


def _quest_header(model: str, type_: str, major: str, minor: str,
                  x: int, y: int, level: int) -> bytes:
    out = pi32(x) + pi32(y) + pi32(level) + p8(0)
    out += ps16(model) + p16(0) + p16(0) + ps16(type_) + p16(0)
    out += ps16(major) + p16(0) + ps16(minor)
    return out


def make_mission_guard(x: int, y: int, level: int,
                       stacks: list[tuple[int, int]],
                       var_name: str, intro_text: str = "",
                       won_text: str = "") -> bytes:
    """A neutral army whose defeat sets ``var_name`` (one-time quest flag).

    ``intro_text`` is shown before the fight, ``won_text`` after it.
    """
    out = bytearray()
    out += pi32(x) + pi32(y) + pi32(level) + p8(1)
    out += p16(9)                 # map army version
    out += p8(6)                  # neutral owner
    out += p16(0)                 # army data version
    slots = list(stacks)[:7]
    for kind, count in slots:
        out += p8(0) + p16(1) + pi16(kind) + pi16(count) + p16(0)
    while len(slots) < 7:
        out += p8(0xFF)
        slots.append((0, 0))
    out += p8(0)                  # no optional pair
    out += _builtin_event(ps16("rem_event"), intro_text)
    out += _builtin_event(_set_num(var_name, _player_number(2)), won_text)
    out += _builtin_event(ps16("seq") + p16(0))
    out += p16(0) * 3             # timed / triggerable / continuous
    out += p8(0xFF) + p8(0) + p8(0)  # map-army v7..9 tails
    return bytes(out)


def _fight(army: list[tuple[int, int]], won: list[bytes]) -> bytes:
    """A battle with ``army``, and ``won`` for whoever is left standing."""
    slots = [p8(0) + p16(0) + pi16(kind) + pi16(count) for kind, count in army[:7]]
    slots += [p8(0xFF)] * (7 - len(slots))
    # The game runs the battle's second action whatever the result (seen in
    # game: after a win, a defeat and a flight), so it asks whether anyone of
    # the visiting army is still standing there.  A fallen hero still counts
    # among the heroes, so it is the level of a living one that tells.
    standing = (ps16(">=") + ps16("+") + ps16("total_creatures") + p8(0)
                + ps16("exp_level") + p8(4) + _lit(1))
    return ps16("combat") + p8(0) + p16(0) + b"".join(slots) + _seq([]) + _if(standing, won, [])


def mission_visit(var: str, army: list[tuple[int, int]], rewards: list[bytes],
                  texts: dict) -> bytes:
    """A hut with its guards inside: ask, fight, and pay the winner once.

    Whoever loses or runs may come back; ``var`` is set by the first win.
    """
    fight = _fight(army, [_set_num(var, _lit(1)), *rewards])
    return _if(ps16("==") + _var(var) + _lit(1), [_action_text(texts["empty"])],
               [ps16("ask") + ps16(texts["offer"]) + fight + _seq([])])


def task_visit(var: str, condition: bytes, price: list[bytes], rewards: list[bytes],
               texts: dict) -> bytes:
    """A hut whose task is done elsewhere: ask when it is met, pay once.

    Until then every visit only tells what is wanted.
    """
    done = [_set_num(var, _lit(1)), *price, _action_text(texts["done"]), *rewards]
    met = _if(condition, [ps16("ask") + ps16(texts["offer"]) + _seq(done) + _seq([])],
              [_action_text(texts["task"])])
    return _if(ps16("==") + _var(var) + _lit(1), [_action_text(texts["empty"])], [met])


# What a hut can teach a hero for good, by the worth of the reward.  The names
# mislead: seen in game, inc_max_hp raises both defences and inc_damage attack.
# No levels: one raises several of these at once, and is worth the more the
# higher the hero already is.  Experience does the same for all.
HERO_BONUS = {"inc_max_hp": (10, 20, 30), "inc_damage": (10, 20, 30), "inc_max_mana": (20, 30, 50),
              "inc_speed": (1, 2, 3)}
# The rewards that only a hero can take, and the commands behind each.
HERO_REWARDS = {"attack": ("inc_damage",), "defence": ("inc_max_hp",), "magic": ("inc_max_mana",), "speed": ("inc_speed",)}


def hero_bonus(reward: str, value: int, rng: random.Random) -> tuple[str, int]:
    """``(script command, amount)`` worth about ``value`` gold."""
    kind = rng.choice(HERO_REWARDS[reward])
    return kind, HERO_BONUS[kind][0 if value < 12000 else 1 if value < 20000 else 2]


def give_hero_bonus(bonus: tuple[str, int]) -> bytes:
    """Target 1 as in the huts of the original maps: one hero, not all."""
    kind, amount = bonus
    return ps16(kind) + p8(1) + p16(amount) + p8(1)


# Gold a unit of each material is worth to the one who asks for it.
GOODS_VALUE = {0: 1.25, 1: 300, 2: 300, 3: 450, 4: 450, 5: 450, 6: 450}


def some_goods(value: float, rng: random.Random) -> list[int]:
    """Amounts of all materials: one of them, not gold, worth ``value`` gold."""
    goods = [0] * 7
    kind = rng.randint(1, 6)
    goods[kind] = max(10, round(value / GOODS_VALUE[kind] / 5) * 5)
    return goods


# Creatures no town can recruit.  They are what huts mostly give; town
# creatures only fill up factions that have few of their own.
OUTSIDERS = {
    "peasant", "catapult", "evil sorceress", "satyr", "air elemental", "earth elemental",
    "fire elemental", "water elemental", "waspwort", "mantis", "gargantuan", "leprechaun",
    "troglodyte", "pirate", "beholder", "troll", "goblin knight", "mega dragon",
    "zombie", "gargoyle", "mummy", "ice demon", "dark champion", "frenzied gnasher",
    "mermaid", "sea monster",
}
OUTSIDER_WEIGHT = 3                # an outsider comes this many times as often

# Who lives in each kind of mission hut: ``fights`` are the pairs of guards and
# the creatures they keep.  The look of the hut suits the guards, who are at
# home there: beasts live in caves and on rocks, never in a house.  Nobody
# guards their own kind: a captive is the enemy, the rival or the opposite of
# the guards (fire and water, heaven and hell, orcs and elves), or their catch,
# and that is seen at once.  The weaker keeps the stronger, up to three levels
# above, and then comes in great numbers; equals only where they are a true pair,
# like the elementals and the genies.  Guards may keep several
# kinds, each in another hut, but every captive has one kind of guards on all huts together.  Nobody
# is a guard and a captive in the same hut.  Some huts suit many guards and some
# few: nobody is there to make up the number.  One guard is stronger than its
# captives in a hut: bandits, who took peasants.
# The guards can also be hired where they live, once: they have dwellings of
# their own on the maps.  Captives have to be won, but for these three, which no
# dwelling of the game gives: they come again, so many after so many days.
# No faster than from a dwelling outside a town, which gives half of the weekly
# growth in the table (seen in the game: 4 harpies of 8, 1 behemoth of 2).
STEADY_HIRES = {"mermaid": (4, 7), "sea monster": (1, 7), "mega dragon": (1, 28)}
MISSION_HUTS = {
    "igloo": dict(fights=(
        ("berserker", "white tiger"),               # hunters of the north and their catch
        ("ice demon", "behemoth"),                  # frost and a shaggy beast
        ("water elemental", "fire elemental"))),    # water and fire
    "mushroom": dict(fights=(
        ("waspwort", "mantis"),                     # a plant that catches insects
        ("troglodyte", "beholder"),                 # cave dwellers, blind and all-seeing
        ("elf", "venom spawn"))),                   # archers of the forest and the vermin that poisons it
    "desolate": dict(fights=(
        ("harpy", "griffin"),                       # rivals from nests on the rocks
        ("thunderbird", "phoenix"),                 # great birds, of storm and of fire
        ("earth elemental", "air elemental"))),     # stone and wind
    "obsidian": dict(fights=(
        ("efreet", "genie"),                        # spirits, of fire and of air
        ("fire elemental", "water elemental"),      # fire and water
        ("imp", "sprite"))),                        # small and winged, evil and good
    "farmhouse": dict(fights=(
        ("peasant", "vampire"),                     # farmers with pitchforks and a vampire
        ("halfling", "titan"))),                    # giant slayers and a giant
    "normalhouse": dict(fights=(
        ("elf", "troll"),                           # elves and trolls of the forest
        ("berserker", "wolf"))),                    # hunters and a wolf
    "house": dict(fights=(
        ("bandit", "peasant"),                      # a hideout and the villagers held in it
        ("crossbowman", "unicorn"),                 # hunters and the beast of the tales
        ("nomad", "nightmare"))),                   # riders of the desert and a steed of fire
    "dillapidated house": dict(fights=(
        ("zombie", "pikeman"),                      # the dead and the living
        ("ghost", "monk"))),                        # a ghost and a priest
    "mansion": dict(fights=(
        ("vampire", "archangel"),                   # darkness and light
        ("gargoyle", "crusader"))),                 # stone fiends and a holy knight
    "shop": dict(fights=(
        ("dwarf", "dragon golem"),                  # smiths and the golem they forged
        ("ballista", "catapult"),                   # siege engines of two sides
        ("leprechaun", "gold golem"))),             # craftsmen who love gold
    "cave": dict(fights=(
        ("white tiger", "frenzied gnasher"),        # beasts of prey, rivals for the lair
        ("cyclops", "gargantuan"),                  # two giants
        ("black dragon", "mega dragon"))),          # rivals among the dragons
    "earthy": dict(fights=(
        ("orc", "cyclops"),                         # a tribe and the giant it caught
        ("ogre mage", "faerie dragon"),             # a shaman and a dragon full of magic
        ("centaur", "minotaur"))),                  # half horses and half bulls
    "bone": dict(fights=(
        ("bone dragon", "hydra"),                   # great reptiles, a dead and a living one
        ("skeleton", "squire"),                     # the bones of old warriors and a young one
        ("wolf", "cerberus"))),                     # dogs drawn by the bones, a pack and a three-headed one
    "evil temple": dict(fights=(
        ("goblin knight", "champion"),              # knights, black and shining
        ("medusa", "naga"),                         # rival snake women
        ("mummy", "satyr"))),                       # the dead of the tombs and one who loves life
    "sun_temple": dict(fights=(
        ("monk", "archdevil"),                      # heaven and hell
        ("crusader", "dark champion"),              # knights, of light and of darkness
        ("titan", "black dragon"))),                # age-old enemies
    "point of power": dict(fights=(
        ("mage", "evil sorceress"),                 # magic, good and evil
        ("genie", "efreet"),                        # spirits, of air and of fire
        ("air elemental", "earth elemental"))),     # wind and stone
    "houseboat": dict(fights=(
        ("pirate", "mermaid"),                      # a catch at sea
        ("water elemental", "sea monster"))),       # the deep
}


def hut_hires(hut: str) -> tuple[str, ...]:
    """Who can be hired in a hut: its guards, and captives without a dwelling."""
    fights = MISSION_HUTS[hut]["fights"]
    return tuple(dict.fromkeys([g for g, _ in fights] + [p for _, p in fights if p in STEADY_HIRES]))


def pick_outsiders(rng: random.Random, names: list, key=lambda n: n):
    """One of ``names``, creatures from outside the towns first."""
    return rng.choices(names, [OUTSIDER_WEIGHT if key(n) in OUTSIDERS else 1 for n in names])[0]


# Which seer-hut models fit which surface terrain.
MISSION_HUT_TERRAINS = {
    "igloo": (5, 11),
    "mushroom": (1, 3, 7, 8),
    "desolate": (4, 6, 2, 8),
    "obsidian": (4, 7, 2, 8),
    "farmhouse": (1, 7),
    "normalhouse": (1, 6, 7),
    "house": (1, 6, 7),
    "dillapidated house": (1, 2, 7),
    "mansion": (1, 7),
    "shop": (1, 2, 7),
    "cave": (2, 7, 4, 8),
    "earthy": (7, 1, 6),
    "bone": (4, 7, 8),
    "evil temple": (4, 7, 3, 8),
    "sun_temple": (6, 2),
    "point of power": (1, 2, 3, 4, 5, 6, 7, 11),
}


# Guards of a mission are this many times as strong as what they keep, in every
# hut.  In the banks of Heroes III it is between 1.7 and 3.5 times.
MISSION_EDGE = 3.0
# Chances of the four sizes, as in the banks of Heroes III.  There the largest
# holds two and a half to five times the smallest, mostly three times.
MISSION_CHANCE = (30, 30, 30, 10)
MISSION_WORTH = (2000, 3000, 4000, 6000)    # the least a mission of each size is worth
# One size of a reward, as a part of the week's growth of its level.
MISSION_PART = {1: 1.0, 2: 0.5, 3: 0.6, 4: 0.5}


def mission_guard_army(hut: str, strength: float, rng: random.Random, stats: dict,
                       skip: tuple = ()) -> tuple[list[tuple[int, int]], tuple[int, int], int] | None:
    """``(guard stacks, (reward creature, count), guards' experience)``.

    Creatures are weighed by their power (see ``load_creature_stats``), not by
    hit points alone; the guards are counted from the reward.  Like in Heroes
    III there are four sizes.  ``skip`` names rewards not to be given;
    nothing if no other is left.
    """
    from .data import CREATURE_NAMES
    pairs = [p for p in MISSION_HUTS[hut]["fights"] if p[1] not in skip]
    if not pairs:
        return None
    guard, prize = pick_outsiders(rng, pairs, lambda p: p[1])
    g = stats[guard]
    size = rng.choices((1, 2, 3, 4), MISSION_CHANCE)[0]
    total, count = fight_size(guard, prize, size, strength, stats)
    parts = 1 if total < 12 else 3 if total < 60 else 5
    kind = CREATURE_NAMES.index(guard)
    army = [(kind, total // parts + (i < total % parts)) for i in range(parts)]
    # Even weak guards are worth coming for, and more of them are worth more.
    return army, (CREATURE_NAMES.index(prize), count), max(total * g["exp"], MISSION_WORTH[size - 1])


def fight_size(guard: str, prize: str, size: int, strength: float,
               stats: dict) -> tuple[int, int]:
    """``(guards, creatures given)`` for one of the four sizes."""
    g, r = stats[guard], stats[prize]
    gap, least = max(0, r["level"] - g["level"]), 1
    if prize != "mega dragon" and gap < 3:
        size, least = (2, 3, 4, 6)[size - 1], 2      # one creature alone is no reward
    hard = max(0.7, min(2.0, strength))
    # Two levels up it is a smaller part, or the guards run into hundreds.
    part = MISSION_PART[r["level"]] if gap < 2 else 0.4
    unit = max(1, int(r["growth"] * part))
    need = MISSION_EDGE * hard * r["power"] / g["power"]
    count = size * unit
    total = max(3, math.ceil(count * need))
    return total, count


def _hut_keyword(model: str) -> str | None:
    lower = (model or "").lower()
    matches = [keyword for keyword in MISSION_HUT_TERRAINS
               if keyword in lower]
    if not matches:
        return None
    # Longest match wins, so "dillapidated house" is not read as "house".
    return max(matches, key=len)


def mission_hut_kind(model: str) -> str:
    """The key of a hut in ``MISSION_HUTS``, by its look."""
    return "houseboat" if "houseboat" in (model or "").lower() else _hut_keyword(model) or "house"


def choose_mission_hut(cat: Catalog, terrain: int,
                       rng: random.Random,
                       exclude: set[str] | None = None) -> Template | None:
    """Pick a seer-hut model that matches the surrounding terrain.

    The houseboat is the only water hut and has its own place at sea.  ``exclude`` holds models already
    used on this map so the set of huts stays varied.
    """
    candidates = [t for t in cat.of_type("seers_hut")
                  if "houseboat" not in t.model.lower()]
    if not candidates:
        return None
    preferred = []
    for tmpl in candidates:
        keyword = _hut_keyword(tmpl.model)
        if keyword and terrain in MISSION_HUT_TERRAINS[keyword]:
            preferred.append(tmpl)
    pool = preferred or candidates
    unused = [t for t in pool if t.model not in (exclude or ())]
    if unused:
        pool = unused
    # The Point of Power model fits every terrain, so hold it back unless few
    # other styles are available; otherwise it crowds out the themed huts.
    specific = [t for t in pool if _hut_keyword(t.model) != "point of power"]
    if specific and rng.random() < 0.8:
        return rng.choice(specific)
    return rng.choice(pool)


# ---------------------------------------------------------------------------
# choosing templates
# ---------------------------------------------------------------------------
def choose_town_template(cat: Catalog, faction: str, *, random_town: bool,
                         rng: random.Random) -> Template | None:
    if random_town:
        candidates = cat.of_type("random_town")
    else:
        word = FACTION_WORDS.get(faction, ("", faction))[0].lower()
        candidates = [
            t for t in cat.of_type("town")
            if word in t.model.lower() and "village" not in t.model.lower()
        ]
        if not candidates:
            candidates = [t for t in cat.of_type("town") if word in t.model.lower()]
    if not candidates:
        candidates = cat.of_type("town", "random_town")
    return rng.choice(candidates) if candidates else None


def choose_hero_template(cat: Catalog, cls: str = "random",
                         rng: random.Random | None = None) -> Template | None:
    """Pick a hero record to use as a base.

    Level-255 records are the map editor's generic "random hero" records and
    contain no preset skills or equipment, which makes them ideal bases.
    """
    candidates = [t for t in cat.of_type("__army__") if t.hero_level is not None]
    if not candidates:
        return None
    rng = rng or random.Random(0)
    preferred = [t for t in candidates if t.hero_level in (255, 0, 1)]
    if not preferred:
        preferred = sorted(candidates, key=lambda t: t.hero_level or 0)[:20]
    return rng.choice(preferred)


def choose_decorations(cat: Catalog, terrain: int) -> list[Template]:
    return [t for t in cat.of_type("decorative") if t.terrain == terrain]


def choose_any(cat: Catalog, *types: str, rng: random.Random) -> Template | None:
    candidates = cat.of_type(*types)
    return rng.choice(candidates) if candidates else None


def group_guards(cat: Catalog) -> dict[str, list[Template]]:
    """Return the editor's level-tagged random monster records by tier."""
    groups: dict[str, list[Template]] = {}
    for tmpl in cat.of_type("random_monster"):
        groups.setdefault(tmpl.major or "", []).append(tmpl)
    return groups


def choose_guard(groups: dict[str, list[Template]], tier: int,
                 rng: random.Random) -> Template | None:
    tier = max(0, min(3, int(tier)))
    exact = groups.get(GUARD_LEVELS[tier])
    if exact:
        return rng.choice(exact)
    for fallback in GUARD_LEVELS:
        if groups.get(fallback):
            return rng.choice(groups[fallback])
    return None


# ---------------------------------------------------------------------------
# placement
# ---------------------------------------------------------------------------
@dataclass
class PlacedObject:
    raw: bytes
    type: str
    x: int
    y: int
    level: int
    footprint: tuple[int, int] | None = None
    model: str = ""
    tmpl: Template | None = None


def template_footprint(tmpl: Template) -> tuple[int, int] | None:
    fp = getattr(tmpl, "footprint", None)
    if fp and len(fp) >= 2:
        width, height = int(fp[0]), int(fp[1])
        if width > 0 and height > 0:
            return width, height
    return None


class Placer:
    def __init__(self, grid: TerrainMap, rng: random.Random):
        self.grid = grid
        self.rng = rng
        self.occupied: set[tuple[int, int, int]] = set()
        # Cells touching an object's footprint.  Keeping them free guarantees
        # the editor's yellow access side is never walled in by another object.
        self.access: set[tuple[int, int, int]] = set()
        self.objects: list[PlacedObject] = []
        self.land = {lvl: grid.land_cells(lvl) for lvl in range(grid.levels)}
        self.water = {
            lvl: [p for p in grid.iter_cells(lvl)
                  if grid.get(p[0], p[1], lvl) == h4map.WATER_TERRAIN]
            for lvl in range(grid.levels)
        }

    # -- space management --------------------------------------------------
    def reserve(self, x: int, y: int, level: int, radius: int) -> None:
        # Square reservation around the anchor, used for armies and signs
        # whose model footprint is not known.
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                nx, ny = x + dx, y + dy
                if self.grid.in_bounds(nx, ny):
                    self.occupied.add((nx, ny, level))

    def reserve_rect(self, x: int, y: int, level: int,
                     width: int, height: int, margin: int = 0) -> None:
        for dx in range(-margin, width + margin):
            for dy in range(-margin, height + margin):
                nx, ny = x + dx, y + dy
                if self.grid.in_bounds(nx, ny):
                    self.occupied.add((nx, ny, level))

    def rect_free(self, x: int, y: int, level: int, width: int, height: int,
                  *, water: bool = False, coast: bool = False,
                  allow_access: bool = False) -> bool:
        """Whether a ``width x height`` footprint anchored at ``x, y`` fits."""
        touches_water = False
        for dx in range(width):
            for dy in range(height):
                nx, ny = x + dx, y + dy
                if not self.grid.in_bounds(nx, ny):
                    return False
                tile = self.grid.get(nx, ny, level)
                if tile is None:
                    return False
                if tile == h4map.WATER_TERRAIN:
                    if not water and not coast:
                        return False
                    touches_water = True
                elif water:
                    return False
                if (nx, ny, level) in self.occupied:
                    return False
                if not allow_access and (nx, ny, level) in self.access:
                    return False
        if coast and not touches_water:
            # A shoreline building needs water next to its footprint.
            for dx in range(-1, width + 1):
                for dy in range(-1, height + 1):
                    nx, ny = x + dx, y + dy
                    if (self.grid.in_bounds(nx, ny)
                            and self.grid.get(nx, ny, level) == h4map.WATER_TERRAIN):
                        return True
            return False
        return True

    def is_free(self, x: int, y: int, level: int, radius: int,
                water: bool = False) -> bool:
        # The reserved square must be free.  For the terrain check use a small
        # margin around the centre: the reservation radius is padding, not the
        # real footprint, and demanding a full 7x7 of land makes small maps
        # impossible to populate.
        if water:
            if self.grid.get(x, y, level) != h4map.WATER_TERRAIN:
                return False
        else:
            land_radius = 1 if radius > 0 else 0
            for dx in range(-land_radius, land_radius + 1):
                for dy in range(-land_radius, land_radius + 1):
                    if not self.grid.is_land(x + dx, y + dy, level):
                        return False
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                key = (x + dx, y + dy, level)
                if key in self.occupied or key in self.access:
                    return False
        return True

    def find_spot(self, level: int, radius: int,
                  near: tuple[int, int] | None = None,
                  max_radius: int | None = None,
                  predicate=None, *, water: bool = False,
                  footprint: tuple[int, int] | None = None,
                  coast: bool = False) -> tuple[int, int] | None:
        width, height = footprint if footprint else (0, 0)

        def fits(x, y):
            if footprint:
                return self.rect_free(x, y, level, width, height,
                                      water=water, coast=coast)
            return self.is_free(x, y, level, radius, water=water)

        if near is None:
            pool = self.water.get(level) if water else self.land.get(level)
            pool = list(pool or [])
            if not pool:
                return None
            for _ in range(max(60, min(600, len(pool)))):
                x, y = self.rng.choice(pool)
                if predicate and not predicate(x, y):
                    continue
                if fits(x, y):
                    return x, y
            return None
        nx, ny = near
        mr = max_radius if max_radius is not None else max(8, self.grid.size // 8)
        candidates = []
        for dx in range(-mr, mr + 1):
            for dy in range(-mr, mr + 1):
                x, y = nx + dx, ny + dy
                if self.grid.in_bounds(x, y):
                    candidates.append((x, y))
        candidates.sort(key=lambda p: (p[0] - nx) ** 2 + (p[1] - ny) ** 2)
        for x, y in candidates:
            if predicate and not predicate(x, y):
                continue
            if fits(x, y):
                return x, y
        return None

    def find_adjacent(self, obj: PlacedObject) -> tuple[int, int] | None:
        """Find a free land cell touching an object's footprint.

        Guards are placed on an orthogonal access cell next to the footprint,
        so the neutral stack really blocks the way to the object.
        """
        width, height = obj.footprint or (1, 1)
        options = []
        for dx in range(-1, width + 1):
            for dy in range(-1, height + 1):
                if 0 <= dx < width and 0 <= dy < height:
                    continue
                if dx not in (-1, width) and dy not in (-1, height):
                    continue
                nx, ny = obj.x + dx, obj.y + dy
                if not self.grid.in_bounds(nx, ny):
                    continue
                if not self.grid.is_land(nx, ny, obj.level):
                    continue
                if (nx, ny, obj.level) in self.occupied:
                    continue
                # Favour edge neighbours over diagonal corners.
                corner = (dx in (-1, width)) and (dy in (-1, height))
                options.append((1 if corner else 0,
                                (dx - width / 2) ** 2 + (dy - height / 2) ** 2,
                                nx, ny))
        if not options:
            return None
        options.sort()
        return options[0][2], options[0][3]

    def add(self, raw: bytes, type_: str, x: int, y: int, level: int,
            radius: int = 0,
            footprint: tuple[int, int] | None = None,
            *, model: str = "", tmpl: Template | None = None) -> PlacedObject:
        obj = PlacedObject(raw=raw, type=type_, x=x, y=y, level=level,
                           footprint=footprint, model=model, tmpl=tmpl)
        self.objects.append(obj)
        if footprint:
            self.reserve_rect(x, y, level, footprint[0], footprint[1])
            self._mark_access(x, y, level, footprint[0], footprint[1])
        else:
            self.reserve(x, y, level, radius)
        return obj

    def _mark_access(self, x: int, y: int, level: int,
                     width: int, height: int) -> None:
        """Reserve the ring around a footprint so its entrance stays open."""
        for dx in range(-1, width + 1):
            for dy in range(-1, height + 1):
                if 0 <= dx < width and 0 <= dy < height:
                    continue
                nx, ny = x + dx, y + dy
                if self.grid.in_bounds(nx, ny):
                    self.access.add((nx, ny, level))

    def add_template(self, tmpl: Template, x: int, y: int, level: int,
                     *, owner: int | None = None, name: str | None = None,
                     radius: int = 1) -> PlacedObject:
        raw = patch_position(tmpl.raw, x, y, level)
        if owner is not None:
            raw = patch_owner(raw, tmpl.owner_off, owner)
        if name is not None:
            raw = replace_string(raw, tmpl.name_off, name)
        return self.add(raw, tmpl.type, x, y, level, radius,
                        footprint=template_footprint(tmpl),
                        model=tmpl.model, tmpl=tmpl)

    def distance_to_all(self, x: int, y: int,
                        points: list[tuple[int, int]]) -> float:
        if not points:
            return 1e9
        return min(((x - px) ** 2 + (y - py) ** 2) ** 0.5 for px, py in points)


# ---------------------------------------------------------------------------
# composite operations
# ---------------------------------------------------------------------------
def starting_army(faction: str, town_level: int, rng: random.Random) -> list[tuple[int, int]]:
    """A small faction-appropriate starting army (2-3 stacks)."""
    levels = CREATURES_BY_FACTION_LEVEL.get(faction, CREATURES_BY_FACTION_LEVEL["life"])
    result = []
    count = 2
    for lvl in range(min(count, len(levels))):
        pool = levels[lvl]
        if not pool:
            continue
        kind = rng.choice(pool)
        base = {0: 12, 1: 7, 2: 4, 3: 2}[lvl]
        amount = max(1, int(base * rng.uniform(0.75, 1.3)))
        result.append((kind, amount))
    return result


def monster_army(difficulty: int, strength: float, rng: random.Random,
                 faction: str | None = None) -> list[tuple[int, int]]:
    """Mixed stack scaled by difficulty and the global strength multiplier."""
    if faction is None:
        faction = rng.choice(list(CREATURES_BY_FACTION_LEVEL))
    levels = CREATURES_BY_FACTION_LEVEL[faction]
    tier = min(3, max(0, difficulty))
    stack_count = rng.randint(1, 3)
    out = []
    for _ in range(stack_count):
        lvl = max(0, min(3, tier + rng.choice([-1, 0, 0, 1])))
        pool = levels[lvl]
        kind = rng.choice(pool)
        base = {0: 10, 1: 6, 2: 3, 3: 1}[lvl]
        amount = max(1, int(base * strength * rng.uniform(0.6, 1.6)))
        out.append((kind, amount))
    return out
