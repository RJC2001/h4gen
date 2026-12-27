"""Reader/writer for Heroes of Might and Magic IV scenario maps (``.h4c``).

The format is a gzip stream inside a small ``H4CAMPAIGN`` envelope.  The
decompressed payload is a little-endian binary structure: a scenario header,
global/script data, a list of placed objects, the isometric tile grid and the
per-vertex height field.

This module is intentionally dependency-free.  It grew out of the validated
prototype in ``reference/h4map.py`` and keeps the same parsing rules.
"""

from __future__ import annotations

import gzip
import struct
import zlib
from dataclasses import dataclass

# The game stores text in the active code page.  Polish installations use
# cp1250 (the old prototype used cp1251 by mistake, which mangled diacritics).
TEXT_ENCODING = "cp1250"

H4C_MAGIC = b"H4CAMPAIGN"
H4C_ENVELOPE_VERSION = 0x16

COLOR_NAMES = {
    0: ("red", "Czerwony"),
    1: ("blue", "Niebieski"),
    2: ("green", "Zielony"),
    3: ("orange", "Pomarańczowy"),
    4: ("purple", "Fioletowy"),
    5: ("teal", "Seledynowy"),
}

FACTION_KEYS = ("life", "order", "death", "chaos", "nature", "might")
FACTION_BITS = {name: 1 << i for i, name in enumerate(FACTION_KEYS)}
# Authentic names: the first part is the town, the bracketed part is the
# magic sphere.  Polish town names verified against Jaskinia Behemota.
FACTION_NAMES = {
    "life": ("Haven (life)", "Przystań (życie)"),
    "order": ("Academy (order)", "Akademia (ład)"),
    "death": ("Necropolis (death)", "Nekropolis (śmierć)"),
    "chaos": ("Asylum (chaos)", "Azyl (chaos)"),
    "nature": ("Preserve (nature)", "Rezerwat (natura)"),
    "might": ("Stronghold (might)", "Twierdza (moc)"),
}
FACTION_SHORT = {
    "life": ("Haven", "Przystań"),
    "order": ("Academy", "Akademia"),
    "death": ("Necropolis", "Nekropolis"),
    "chaos": ("Asylum", "Azyl"),
    "nature": ("Preserve", "Rezerwat"),
    "might": ("Stronghold", "Twierdza"),
}
# Starting hero classes.  Polish names verified against Jaskinia Behemota.
HERO_CLASS_NAMES = {
    "knight": ("Knight", "Rycerz"),
    "priest": ("Priest", "Kapłan"),
    "death_knight": ("Death Knight", "Rycerz śmierci"),
    "necromancer": ("Necromancer", "Nekromanta"),
    "thief": ("Thief", "Złodziej"),
    "sorcerer": ("Sorcerer", "Czarownik"),
    "archer": ("Archer", "Łucznik"),
    "druid": ("Druid", "Druid"),
    "lord": ("Lord", "Lord"),
    "mage": ("Mage", "Mag"),
    "barbarian": ("Barbarian", "Barbarzyńca"),
}

# Terrain ids used by the tile grid.  The first nine are the documented
# terrains; higher ids exist for blended/rare variants.  For generation we
# only emit the nine base terrains.
TERRAIN_NAMES = {
    0: ("water", "Woda"),
    1: ("grass", "Trawa"),
    2: ("rough", "Trudny teren"),
    3: ("swamp", "Bagno"),
    4: ("volcanic", "Wulkan"),
    5: ("snow", "Śnieg"),
    6: ("sand", "Piasek"),
    7: ("dirt", "Ziemia"),
    8: ("subterranean", "Podziemia"),
    9: ("river", "Rzeka"),
    10: ("lava", "Lawa"),
    11: ("ice", "Lód"),
}

WATER_TERRAIN = 0


# ---------------------------------------------------------------------------
# primitive packing helpers
# ---------------------------------------------------------------------------
def p8(v: int) -> bytes:
    return struct.pack("<B", v & 0xFF)


def p16(v: int) -> bytes:
    return struct.pack("<H", v & 0xFFFF)


def p32(v: int) -> bytes:
    return struct.pack("<I", v & 0xFFFFFFFF)


def pi16(v: int) -> bytes:
    return struct.pack("<h", v)


def pi32(v: int) -> bytes:
    return struct.pack("<i", v)


def ps16(text: str | None, encoding: str = TEXT_ENCODING) -> bytes:
    data = (text or "").encode(encoding, errors="replace")
    return p16(len(data)) + data


def cdiv(a: int, b: int) -> int:
    """C-style integer division (towards zero), as used by the game."""
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


# ---------------------------------------------------------------------------
# reader
# ---------------------------------------------------------------------------
class R:
    def __init__(self, data: bytes, pos: int = 0):
        self.d = data
        self.pos = pos

    def take(self, n: int) -> bytes:
        if n > len(self.d) - self.pos:
            raise ValueError(
                f"need {n} bytes at {self.pos:#x}, only {len(self.d) - self.pos} left"
            )
        s = self.d[self.pos:self.pos + n]
        self.pos += n
        return s

    def u8(self) -> int:
        return self.take(1)[0]

    def u16(self) -> int:
        return struct.unpack("<H", self.take(2))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.take(4))[0]

    def i32(self) -> int:
        return struct.unpack("<i", self.take(4))[0]

    def i16(self) -> int:
        return struct.unpack("<h", self.take(2))[0]

    def s16(self) -> str:
        n = self.u16()
        return self.take(n).decode(TEXT_ENCODING, errors="replace")

    def text(self) -> str:
        return self.s16()


def zero_ver(r: R, what: str = "") -> None:
    v = r.u16()
    if v != 0:
        raise ValueError(f"{what}: version {v} at {r.pos - 2:#x}")


def read_artifact(r: R) -> int:
    at = r.pos
    k = r.u16()
    if k >= 249:
        raise ValueError(f"artifact {k} at {at:#x}")
    if k in (0x7C, 0xA6):
        r.u16()
    return k


def read_spell_set(r: R) -> bytes:
    v = r.u8()
    n = 23 if v == 0 else 24 if v in (1, 2) else None
    if n is None:
        raise ValueError(f"spell set ver {v} at {r.pos - 1:#x}")
    return r.take(n)


def read_skill_set(r: R) -> bytes:
    v = r.u8()
    if v != 0:
        raise ValueError(f"skill set ver {v}")
    return r.take(5)


def read_artifact_list(r: R) -> list[int]:
    return [read_artifact(r) for _ in range(r.u16())]


# ---------------------------------------------------------------------------
# scripts / events
# ---------------------------------------------------------------------------
def read_script(r: R) -> None:
    read_action(r, r.u16())


def read_sequence(r: R, version: int) -> None:
    for _ in range(r.u16()):
        read_action(r, version)


def read_action(r: R, version: int) -> str:
    at = r.pos
    kind = r.s16()
    if kind in (
        "build", "change_owner", "clear_lc_text", "clear_l_msg", "clear_vc_text",
        "clear_v_msg", "disable_vc", "enable_vc", "lose", "win",
    ):
        r.u8()
    elif kind == "combat":
        r.u8()
        read_army(r)
        read_action(r, version)
        read_action(r, version)
    elif kind == "if":
        read_boolean(r)
        read_action(r, version)
        read_action(r, version)
    elif kind in ("dec_mana", "inc_mana", "dec_pop", "inc_pop", "give_spell"):
        r.u8()
        r.u16()
    elif kind in (
        "dec_damage", "dec_max_hp", "dec_max_mana", "dec_speed",
        "inc_damage", "inc_max_hp", "inc_max_mana", "inc_speed",
    ):
        r.u8()
        r.u16()
        r.u8()
    elif kind in ("dec_luck", "dec_morale", "inc_luck", "inc_morale", "inc_move", "inc_level"):
        r.u8()
        r.u8()
    elif kind in ("detonate", "gosub"):
        r.text()
    elif kind == "text":
        r.text()
        if version >= 1:
            read_sequence(r, version)
    elif kind in ("give_artifact", "rem_artifact"):
        r.u8()
        for _ in range(r.u16()):
            read_artifact(r)
    elif kind in ("give_creature", "take_creature"):
        r.u8()
        r.u16()
        r.u16()
    elif kind in ("give_material", "take_material"):
        r.u8()
        for _ in range(7):
            r.i32()
    elif kind in ("give_skill", "inc_skill"):
        r.u8()
        r.u8()
        r.u8()
    elif kind == "inc_exp":
        r.u8()
        r.u32()
    elif kind in ("no_op", "rem_event", "rem_this"):
        pass
    elif kind == "ask":
        r.text()
        read_action(r, version)
        read_action(r, version)
    elif kind == "seq":
        read_sequence(r, version)
    elif kind == "set_bool":
        r.text()
        read_boolean(r)
    elif kind == "set_num":
        r.text()
        read_numeric(r)
    elif kind in ("set_lc_text", "set_l_msg", "set_vc_text", "set_v_msg"):
        r.u8()
        r.text()
    else:
        raise ValueError(f"unknown action {kind!r} at {at:#x}")
    return kind


def read_numeric(r: R) -> str:
    at = r.pos
    kind = r.s16()
    if kind in ("day", "dow", "month", "week", "wom"):
        pass
    elif kind in ("/", "-", "+", "%", "*"):
        read_numeric(r)
        read_numeric(r)
    elif kind == "neg":
        read_numeric(r)
    elif kind == "creatures":
        r.u8()
        r.u16()
    elif kind in ("exp_level", "player", "total_creatures", "total_heroes"):
        r.u8()
    elif kind in ("mastery", "materials"):
        r.u8()
        r.u8()
    elif kind == "lit":
        r.i32()
    elif kind == "rand":
        r.i32()
        r.i32()
    elif kind == "var":
        r.text()
    else:
        raise ValueError(f"unknown numeric {kind!r} at {at:#x}")
    return kind


def read_boolean(r: R) -> str:
    at = r.pos
    kind = r.s16()
    if kind in ("and", "or"):
        read_boolean(r)
        read_boolean(r)
    elif kind == "not":
        read_boolean(r)
    elif kind in ("==", ">", ">=", "<", "<="):
        read_numeric(r)
        read_numeric(r)
    elif kind in ("true", "false"):
        pass
    elif kind in ("has_alignment", "is_alignment", "is_color"):
        r.u8()
        r.u8()
    elif kind in ("has_hero", "owns_hero", "owns_town"):
        r.u8()
        r.text()
    elif kind == "give_skill?":
        r.u8()
        r.u8()
        r.u8()
    elif kind == "has_artifact":
        r.u8()
        r.u8()
        read_artifact(r)
    elif kind in ("is_dead", "is_imprisoned", "var"):
        r.text()
    elif kind in ("is_computer", "is_eliminated", "is_human"):
        r.u8()
    else:
        raise ValueError(f"unknown boolean {kind!r} at {at:#x}")
    return kind


def read_versioned_boolean(r: R) -> None:
    r.u16()
    read_boolean(r)


# ---------------------------------------------------------------------------
# events
# ---------------------------------------------------------------------------
def read_discrete(r: R) -> None:
    read_script(r)
    r.text()
    for _ in range(7):
        r.i32()


def read_built_in(r: R) -> None:
    zero_ver(r, "built_in")
    read_discrete(r)
    r.u8()
    r.u8()


def read_owned_timed(r: R) -> None:
    for _ in range(r.u16()):
        zero_ver(r, "owned timed")
        read_discrete(r)
        r.text()
        r.u16()
        r.u16()
        r.u8()
        r.u8()


def read_owned_triggerable(r: R) -> None:
    for _ in range(r.u16()):
        zero_ver(r, "owned trig")
        read_discrete(r)
        r.text()
        r.u8()
        r.u8()


def read_owned_continuous(r: R) -> None:
    for _ in range(r.u16()):
        zero_ver(r, "owned cont")
        read_script(r)
        r.text()
        r.u8()
        r.u8()
        r.u8()


def read_owned_events(r: R, built_in: int) -> None:
    for _ in range(built_in):
        read_built_in(r)
    read_owned_timed(r)
    read_owned_triggerable(r)
    read_owned_continuous(r)


def read_global_events(r: R) -> None:
    for _ in range(r.u16()):
        zero_ver(r, "timed")
        read_discrete(r)
        r.text()
        r.u16()
        r.u16()
        r.u8()
        r.u8()
    for _ in range(r.u16()):
        zero_ver(r, "trigger")
        read_discrete(r)
        r.text()
    for _ in range(r.u16()):
        zero_ver(r, "continuous")
        read_script(r)
        r.text()
    for _ in range(r.u16()):
        v = r.u16()
        if v > 1:
            raise ValueError(f"placed event ver {v}")
        read_discrete(r)
        if v >= 1:
            r.u8()
            r.u8()
        r.text()


# ---------------------------------------------------------------------------
# heroes / armies
# ---------------------------------------------------------------------------
def read_hero(r: R) -> dict:
    at = r.pos
    v = r.u16()
    if not (8 <= v <= 10):
        raise ValueError(f"hero ver {v} at {at:#x}")
    portrait = r.i16()
    cls = r.u8()
    gender = r.u8()
    r.u8()
    if v < 10:
        r.u16()
        r.u16()
    else:
        r.u8()
        r.u8()
    r.u8()
    r.u8()
    bio = r.text()
    name = r.text()
    if r.u8() != 0:
        r.take(36)
    read_spell_set(r)
    eq = 0
    for _ in range(14):
        if r.u8() != 0:
            read_artifact(r)
            eq += 1
    backpack = read_artifact_list(r)
    read_owned_events(r, 3)
    if v >= 9:
        r.u8()
    return dict(
        version=v, portrait=portrait, cls=cls, level=cls, gender=gender,
        name=name, bio=bio, equipped=eq, backpack=len(backpack),
    )


def read_stack(r: R) -> tuple:
    at = r.pos
    k = r.u8()
    if k == 0xFF:
        return ("empty",)
    if k == 0:
        v = r.u16()
        if v > 1:
            raise ValueError(f"creature stack ver {v}")
        kind = r.i16()
        count = r.i16()
        if v >= 1:
            read_artifact_list(r)
        return ("creatures", kind, count)
    if k == 1:
        return ("hero", read_hero(r))
    raise ValueError(f"stack kind {k} at {at:#x}")


def read_army(r: R) -> list[tuple]:
    zero_ver(r, "army")
    return [read_stack(r) for _ in range(7)]


def read_map_army(r: R) -> dict:
    at = r.pos
    info: dict = dict(type="__army__")
    v = r.u16()
    if v == 0 or v > 9:
        raise ValueError(f"map army ver {v} at {at:#x}")
    if v >= 2:
        info["owner_off"] = r.pos
        info["owner"] = r.u8()
    if v < 3:
        raise ValueError(f"map army ver {v}")
    info["army"] = read_army(r)
    if v == 4 or (v >= 5 and r.u8() != 0):
        r.u8()
        r.u8()
    if v >= 6:
        read_owned_events(r, 3)
    for x in range(7, 10):
        if v >= x:
            b = r.u8()
            if x == 7:
                info["boat"] = b
    return info


# ---------------------------------------------------------------------------
# placed objects
# ---------------------------------------------------------------------------
PLAIN = {
    "academy", "arena", "artifact_pile", "blacksmith", "blattner_stone", "border_gate",
    "border_guard", "bridge", "buoy", "campfire", "cartographer", "chain", "clover_field",
    "coliseum", "corpse", "creature_bank", "decorative", "dolphin_school", "exhausted_mine",
    "eye_of_the_magi", "faerie_ring", "flotsam", "fountain", "hut_of_the_magi", "idol_of_fortune",
    "kelp_beds", "keymaster_tent", "magic_gem", "mana_recharger", "material_pile", "medicine_wagon",
    "mercenary_camp", "movement_booster", "nothing", "obelisk", "oyster", "path_arrow",
    "pathfinder", "port", "rainbow", "random_artifact", "random_material_pile", "random_potion",
    "random_staff", "random_tome", "sacred_grove", "sanctuary", "selection_ring", "ship",
    "shipwreck_survivor", "sphinx", "stagecoach", "system_object", "tavern", "temple", "tower",
    "trading_post", "training_grounds", "treasure", "tree_of_knowledge", "vein", "victory_flag",
}
NAMED = {
    "deletion_marker", "event_trigger", "ferry", "gateway", "ocean_bottle", "pandoras_box",
    "sign", "subterranean_gate", "teleporter_entrance", "teleporter_exit", "whirlpool",
}
SCRIPTABLE = {
    "creature_dwelling", "lighthouse", "random_weekly_material_generator", "shipyard",
    "weekly_material_generator", "windmill",
}


def _ver(r: R, mx: int, what: str) -> int:
    at = r.pos
    v = r.u16()
    if v > mx:
        raise ValueError(f"{what}: version {v} at {at:#x}")
    return v


def read_random_kind(r: R) -> tuple:
    zero_ver(r, "random kind")
    k = r.s16()
    if k == "none":
        return ("none",)
    if k == "player":
        return ("player", r.u8())
    if k == "town":
        return ("town", r.text())
    raise ValueError(f"random kind {k!r}")


def read_owned_scriptable(r: R, v: int) -> tuple[int | None, int | None]:
    off = None
    owner = None
    if v >= 1:
        off = r.pos
        owner = r.u8()
    if v >= 2:
        read_owned_triggerable(r)
    return owner, off


def read_garrisonable(r: R) -> tuple[int, int | None]:
    off = None
    owner = None
    v = _ver(r, 2, "garrisonable")
    if v >= 1:
        off = r.pos
        owner = r.u8()
    else:
        owner = 6
    if v >= 2 and owner != 6:
        r.u8()
    if v >= 2:
        for _ in range(4):
            read_built_in(r)
    read_owned_continuous(r)
    read_owned_timed(r)
    read_owned_triggerable(r)
    if v >= 2 and r.u8() != 0:
        read_army(r)
    return owner, off


def read_town_data(r: R) -> tuple[int, int, str, int]:
    at = r.pos
    v = r.u16()
    if not (6 <= v <= 8):
        raise ValueError(f"town data ver {v} at {at:#x}")
    off = r.pos
    owner = r.u8()
    noff = r.pos
    tname = r.text()
    if r.u8() != 0:
        read_army(r)
    if r.u8() != 0:
        r.take(12)
    else:
        r.u8()
    for _ in range(4):
        read_built_in(r)
    read_owned_timed(r)
    read_owned_triggerable(r)
    read_owned_continuous(r)
    if v >= 7 and r.u8() != 0:
        read_skill_set(r)
        read_skill_set(r)
    if v >= 8:
        r.u8()
    return owner, off, tname, noff


def town_events_at(raw: bytes) -> int:
    """Where the timed events of a town record begin."""
    r = R(raw)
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
        read_spell_set(r)
        read_spell_set(r)
    else:
        read_random_kind(r)
    r.u16()
    r.u8()
    r.text()
    if r.u8() != 0:
        read_army(r)
    r.take(12 if r.u8() != 0 else 1)
    for _ in range(4):
        read_built_in(r)
    return r.pos


def read_quest_site(r: R, t: str) -> None:
    mx = 1 if t == "quest_gate" else 2
    v = _ver(r, mx, t)
    if v == 0:
        return
    for _ in range(4):
        r.text()
    read_script(r)
    read_versioned_boolean(r)
    if t == "quest_guard":
        r.text()
        if v >= 2:
            read_script(r)
    elif t == "seers_hut":
        r.text()
        if v >= 2:
            read_script(r)
        r.text()
        if v < 2:
            read_script(r)


def read_placed(r: R) -> dict:
    model = r.s16()
    zero_ver(r, "object type")
    r.u16()
    t = r.s16()
    r.u16()
    major = r.s16()
    r.u16()
    minor = r.s16()
    owner = None
    ooff = None
    tname = None
    noff = None
    rlink = None
    patrol = None
    if t in PLAIN:
        zero_ver(r, t)
    elif t in NAMED:
        if _ver(r, 1, t) >= 1:
            r.text()
    elif t in SCRIPTABLE:
        v = _ver(r, 2, t)
        owner, ooff = read_owned_scriptable(r, v)
    elif t in ("school", "teacher"):
        if _ver(r, 1, t) >= 1:
            read_skill_set(r)
            read_skill_set(r)
    elif t in ("mine", "garrison"):
        owner, ooff = read_garrisonable(r)
    elif t == "abandoned_mine":
        v = _ver(r, 1, t)
        if v >= 1:
            for _ in range(4):
                read_built_in(r)
        read_owned_continuous(r)
        read_owned_timed(r)
        read_owned_triggerable(r)
        if v >= 1 and r.u8() != 0:
            read_army(r)
    elif t == "artifact":
        if _ver(r, 1, t) >= 1:
            r.u32()
    elif t == "conservatory":
        if _ver(r, 1, t) >= 1:
            read_spell_set(r)
            read_spell_set(r)
    elif t == "obelisk_marker":
        if _ver(r, 1, t) >= 1:
            r.u16()
    elif t == "outpost":
        if _ver(r, 1, t) >= 1:
            ooff = r.pos
            owner = r.u8()
    elif t == "prison":
        if _ver(r, 1, t) >= 1:
            read_hero(r)
    elif t == "carryover_hero":
        v = _ver(r, 2, t)
        if v >= 1:
            ooff = r.pos
            owner = r.u8()
            r.text()
            if v >= 2 and r.u8() != 0:
                r.u8()
                r.u8()
            read_owned_events(r, 3)
    elif t == "random_creature_dwelling":
        v = _ver(r, 3, t)
        base = 0 if v == 0 else 1 if v in (1, 2) else 2
        owner, ooff = read_owned_scriptable(r, base)
        if v >= 2:
            rlink = read_random_kind(r)
    elif t == "random_conservatory":
        v = _ver(r, 2, t)
        if v == 2:
            read_spell_set(r)
            read_spell_set(r)
        if v >= 1:
            rlink = read_random_kind(r)
    elif t in ("random_monster", "random_random_monster"):
        v = _ver(r, 4, t)
        if v >= 3 and r.u8() != 0:
            patrol = (r.u8(), r.u8())       # 0 keeps watch, 1 wanders; radius
        if v >= 2:
            read_owned_events(r, 3)
        if v >= 1:
            rlink = read_random_kind(r)
        if v >= 4:
            mn = r.i32()
            if mn >= 0:
                r.i32()
    elif t == "random_shrine":
        v = _ver(r, 3, t)
        if v == 1:
            r.take(23)
        elif v >= 2:
            read_spell_set(r)
        if v >= 3:
            rlink = read_random_kind(r)
    elif t == "shrine":
        v = _ver(r, 2, t)
        if v == 1:
            r.take(23)
        elif v == 2:
            read_spell_set(r)
    elif t == "random_teacher":
        if _ver(r, 1, t) >= 1:
            r.u16()
            rlink = read_random_kind(r)
    elif t == "random_temple":
        if _ver(r, 1, t) >= 1:
            rlink = read_random_kind(r)
    elif t in ("quest_gate", "quest_guard", "seers_hut"):
        read_quest_site(r, t)
    elif t == "random_town":
        at = r.pos
        v = r.u16()
        if v != 7:
            raise ValueError(f"random town ver {v} at {at:#x}")
        rlink = read_random_kind(r)
        owner, ooff, tname, noff = read_town_data(r)
    elif t == "town":
        at = r.pos
        v = r.u16()
        if v != 4:
            raise ValueError(f"town ver {v} at {at:#x}")
        read_spell_set(r)
        read_spell_set(r)
        owner, ooff, tname, noff = read_town_data(r)
    else:
        raise ValueError(f"object type {t!r} model {model!r} no reader at {r.pos:#x}")
    return dict(
        model=model, type=t, major=major, minor=minor, owner=owner,
        owner_off=ooff, town_name=tname, name_off=noff, random_link=rlink,
        patrol=patrol,
    )


def read_obelisk(r: R) -> None:
    zero_ver(r, "obelisk")
    has = r.u8()
    r.u16()
    if has:
        for _ in range(r.u16()):
            zero_ver(r, "obelisk reward")
            t = r.s16()
            if t == "artifact":
                read_artifact(r)
                r.u32()
            elif t == "material":
                r.u8()
                r.u32()
            else:
                raise ValueError(f"obelisk reward {t!r}")


def read_player_data(r: R, version: int, players: list[int]) -> None:
    if version <= 15:
        return
    for _ in players:
        c = r.u8()
        if c not in players:
            raise ValueError(f"player data color {c}")
        if r.u8() != 0:
            r.u16()
        if version >= 23:
            r.u8()


def read_artifact_set(r: R) -> None:
    zero_ver(r, "artifact set")
    bits = r.u16()
    r.take((bits + 7) // 8)


def read_allowed(r: R, version: int) -> None:
    if version > 17:
        if r.u8() != 0:
            read_artifact_set(r)
        if r.u8() != 0:
            n = r.u16()
            r.take(n)
    if version >= 18 and r.u8() != 0:
        read_skill_set(r)
    if version > 17 and r.u8() != 0:
        bits = r.u16()
        if bits > 188:
            raise ValueError(f"spells {bits}")
        r.take((bits + 7) // 8)
    if version >= 22:
        read_artifact_set(r)
        read_artifact_set(r)


def read_ai_importance(r: R, version: int) -> None:
    if version < 23:
        return
    for what, lim in (("artifact", 248), ("spell", 189), ("spell", 189)):
        zero_ver(r, "ai importance")
        for _ in range(r.u16()):
            i = r.u16()
            imp = r.u8()
            if i >= lim or not (1 <= imp <= 2):
                raise ValueError(f"ai {what} {i}:{imp}")


def read_objects(r: R) -> list[dict]:
    count = r.u32()
    objs = []
    for _ in range(count):
        start = r.pos
        x = r.i32()
        y = r.i32()
        level = r.i32()
        is_army = r.u8() != 0
        if is_army:
            info = read_map_army(r)
        else:
            info = read_placed(r)
        info.update(x=x, y=y, level=level, is_army=is_army, start=start, end=r.pos,
                    size=r.pos - start)
        objs.append(info)
    return objs


# ---------------------------------------------------------------------------
# header / tiles
# ---------------------------------------------------------------------------
def row_ranges(size: int) -> list[tuple[int, int]]:
    """Valid ``y`` (column) interval for every ``x`` (row) of the tile grid."""
    w = size
    h = 64
    view_x = cdiv(w * h * 2, 2)
    view_y = cdiv(w * h, 2)
    h2 = 2 * h
    a = cdiv(w * h - view_y, 2)
    b = cdiv(h2 * w - view_x, 2) - cdiv(h2 * w, 2)
    down = cdiv(h - 1 + (view_y + a) * 2, h)
    up = cdiv(h2 - 1 + (view_x + b) * 2, h2) + 1
    first_start = cdiv(a * 2, h) - 1 - down
    second_start = cdiv(b * 2 - h2 + 1, h2) - up
    rows = []
    for _ in range(size):
        start = first_start + down
        if start < 0:
            start = max(second_start + up, 0)
        end = min(w, down) if w < up else up
        rows.append((start, end))
        up += 1
        down -= 1
    return rows


def vertex_row_ranges(size: int) -> list[tuple[int, int]]:
    tiles = row_ranges(size)
    rows = [(tiles[0][0], tiles[0][1] + 1)]
    for i in range(1, size):
        rows.append((min(tiles[i - 1][0], tiles[i][0]), max(tiles[i - 1][1], tiles[i][1]) + 1))
    rows.append((tiles[-1][0], tiles[-1][1] + 1))
    return rows


def is_dark(m: dict, level: int) -> bool:
    """Whether a level is underground: every one below the first, and the only
    one of a map that is all caves."""
    if level or m["levels"] > 1:
        return level > 0
    return sum(1 for t in m["tiles"] if t["rock"]) > len(m["tiles"]) * 0.1


def tile_count(size: int, levels: int = 1) -> int:
    return sum(e - s for s, e in row_ranges(size)) * levels


def vertex_count(size: int, levels: int = 1) -> int:
    return sum(e - s for s, e in vertex_row_ranges(size)) * levels


def read_tile(r: R, ver: int) -> dict:
    t = r.u8()
    st = r.u8()
    if t >= 19 or st >= (2 if t <= 8 else 1):
        raise ValueError(f"bad terrain {t}/{st} at {r.pos - 2:#x}")
    road = r.u8()
    if road > 3:
        raise ValueError("bad road")
    rock = r.u8()
    rockt = r.u8()
    if rock > 2 or rockt > 1:
        raise ValueError("bad rock")
    vis = r.u32() if ver == 4 else None
    if ver == 4 and (vis & 0xFFFC0000) != 0x80000:
        raise ValueError(f"bad visibility {vis:#x} at {r.pos - 4:#x}")
    trans = []
    for _ in range(r.u8()):
        tt = r.u8()
        ss = r.u8()
        if tt >= 19 or ss >= (2 if tt <= 8 else 1):
            raise ValueError("bad trans")
        trans.append((tt, ss, r.u16(), r.u8()))
    road_trans = []
    for _ in range(r.u8()):
        rr = r.u8()
        if rr > 3:
            raise ValueError("bad road trans")
        road_trans.append((rr, r.u16(), r.u8()))
    return dict(
        terrain=t, subtype=st, road=road, rock=rock, rockt=rockt, vis=vis,
        transitions=trans, road_transitions=road_trans,
        n=len(trans), m=len(road_trans),
    )


def falsify_vis(vis: int) -> bool:
    return (vis & 0xFFFC0000) == 0x80000


def unpack(path_or_bytes) -> bytes:
    data = path_or_bytes if isinstance(path_or_bytes, (bytes, bytearray)) else open(path_or_bytes, "rb").read()
    if bytes(data[:10]) != H4C_MAGIC:
        raise ValueError(f"not an H4C file: {bytes(data[:10])!r}")
    fv = struct.unpack("<I", data[10:14])[0]
    if fv != H4C_ENVELOPE_VERSION:
        raise ValueError(f"unsupported envelope version {fv:#x}")
    return gzip.decompress(bytes(data[15:]))


def parse(path) -> dict:
    d = unpack(path)
    r = R(d)
    version = r.u16()
    if not (20 <= version <= 29):
        raise ValueError(f"map ver {version}")
    expansion = r.u16() if version >= 28 else 0
    size = r.u16()
    levels = r.u8()
    seed = r.u32()
    n = r.u8()
    if not (1 <= n <= 6):
        raise ValueError(f"players {n}")
    players = []
    for _ in range(n):
        c = r.u8()
        play = r.u8()
        unk = r.u8()
        tv = r.u8()
        mask = r.u8()
        if tv != 0:
            raise ValueError(f"town set ver {tv}")
        players.append(dict(color=c, playable=play, unknown=unk, towns=mask & 0x3F,
                            raw_mask=mask))
    name = r.s16()
    diff = r.u8()
    if diff > 4:
        raise ValueError(f"diff {diff}")
    desc = r.s16()
    tv = r.u16()
    if tv != 0:
        raise ValueError(f"teams ver {tv}")
    tc = r.u8()
    teams = list(r.take(tc))
    for c in range(6):
        present = any(p["color"] == c for p in players)
        cnt = sum(1 for t in teams if t & (1 << c))
        if cnt != int(present):
            raise ValueError(f"color {c} in {cnt} teams")
    loss = r.s16() if r.u8() else None
    victory = r.s16() if r.u8() else None
    flag_a = None
    if version >= 25:
        flag_a = r.u8() != 0
    cuts = [None, None]
    if version >= 24:
        for i in range(2):
            if r.u8():
                cv = r.u16()
                if cv != 0:
                    raise ValueError("cut scene ver")
                cuts[i] = (r.s16(), r.s16(), r.s16())
    notes = r.s16() if version >= 27 else ""
    flag_b = None
    if version >= 29:
        flag_b = r.u8() != 0
    header_end = r.pos

    read_global_events(r)
    off_events_end = r.pos
    for _ in range(12):
        read_obelisk(r)
    off_obelisk_end = r.pos
    read_player_data(r, version, [p["color"] for p in players])
    off_playerdata_end = r.pos
    read_allowed(r, version)
    off_allowed_end = r.pos
    read_ai_importance(r, version)
    objects_start = r.pos
    objects = read_objects(r)
    body_end = r.pos

    tilever = 4 if version >= 26 else 3
    per_level = sum(e - s for s, e in row_ranges(size))
    ntiles = per_level * levels
    tiles = [read_tile(r, tilever) for _ in range(ntiles)]
    verts = sum(e - s for s, e in vertex_row_ranges(size)) * levels
    heights = r.take(verts)
    if r.pos != len(d):
        raise ValueError(f"leftover {len(d) - r.pos} bytes (body_end {body_end:#x})")
    return dict(
        version=version, expansion=expansion, size=size, levels=levels, seed=seed,
        players=players, name=name, diff=diff, desc=desc, teams=teams, notes=notes,
        loss=loss, victory=victory,
        flags=(flag_a, flag_b), cuts=cuts, header_end=header_end, body_end=body_end,
        off_events_end=off_events_end, off_obelisk_end=off_obelisk_end,
        off_playerdata_end=off_playerdata_end, off_allowed_end=off_allowed_end,
        objects_start=objects_start, tiles_start=body_end,
        objects=objects, tiles=tiles, heights=heights, data=d,
    )


# ---------------------------------------------------------------------------
# writer
# ---------------------------------------------------------------------------
def encode_tile(tile: dict) -> bytes:
    out = bytearray()
    out += p8(tile.get("terrain", WATER_TERRAIN))
    out += p8(tile.get("subtype", 0))
    out += p8(tile.get("road", 0))
    out += p8(tile.get("rock", 0))
    out += p8(tile.get("rockt", 0))
    out += p32(tile.get("vis", 0x00080000))
    trans = tile.get("transitions") or []
    out += p8(len(trans))
    for tt, ss, val, flag in trans:
        out += p8(tt) + p8(ss) + p16(val) + p8(flag)
    road_trans = tile.get("road_transitions") or []
    out += p8(len(road_trans))
    for rr, val, flag in road_trans:
        out += p8(rr) + p16(val) + p8(flag)
    return bytes(out)


def empty_global_events() -> bytes:
    # Four event lists (timed, triggerable, continuous, placed), all empty.
    return p16(0) * 4


def empty_obelisks() -> bytes:
    # The engine always keeps a fixed set of 12 obelisks.
    return (p16(0) + p8(0) + p16(0)) * 12


def encode_player_data(colors: list[int]) -> bytes:
    out = bytearray()
    for c in colors:
        out += p8(c) + p8(0) + p8(0)
    return bytes(out)


def encode_allowed_default() -> bytes:
    # All "custom allowed set" flags off, followed by the two mandatory empty
    # artifact sets required by map version >= 22.
    out = bytearray()
    out += p8(0) + p8(0) + p8(0) + p8(0)
    out += p16(0) + p16(0)  # artifact set 1
    out += p16(0) + p16(0)  # artifact set 2
    return bytes(out)


def encode_ai_importance_empty() -> bytes:
    out = bytearray()
    for _ in range(3):
        out += p16(0) + p16(0)
    return bytes(out)


def encode_header(
    *,
    version: int = 29,
    expansion: int = 2,
    size: int,
    levels: int,
    seed: int,
    players: list[dict],
    name: str,
    difficulty: int,
    description: str,
    teams: list[int],
    notes: str = "",
    loss: str | None = None,
    victory: str | None = None,
    flag_a: bool = False,
    flag_b: bool = False,
) -> bytes:
    out = bytearray()
    out += p16(version)
    if version >= 28:
        out += p16(expansion)
    out += p16(size)
    out += p8(levels)
    out += p32(seed)
    out += p8(len(players))
    for p in players:
        out += p8(p["color"])
        out += p8(p.get("playable", 1))
        out += p8(p.get("unknown", 0))
        out += p8(0)  # town set version
        out += p8(p.get("towns", 0x3F))
    out += ps16(name)
    out += p8(difficulty)
    out += ps16(description)
    out += p16(0)  # teams version
    out += p8(len(teams))
    out += bytes(t & 0xFF for t in teams)
    out += (p8(1) + ps16(loss)) if loss is not None else p8(0)
    out += (p8(1) + ps16(victory)) if victory is not None else p8(0)
    if version >= 25:
        out += p8(1 if flag_a else 0)
    if version >= 24:
        out += p8(0) + p8(0)  # two absent cut scenes
    if version >= 27:
        out += ps16(notes)
    if version >= 29:
        out += p8(1 if flag_b else 0)
    return bytes(out)


def build_map_bytes(
    *,
    size: int,
    levels: int,
    seed: int,
    players: list[dict],
    name: str,
    difficulty: int,
    description: str = "",
    teams: list[int] | None = None,
    notes: str = "",
    loss: str | None = None,
    victory: str | None = None,
    objects: list[bytes] | None = None,
    tiles: list[dict] | None = None,
    heights: bytes | None = None,
    version: int = 29,
    expansion: int = 2,
    flag_a: bool = False,
    flag_b: bool = False,
    timed_events: list[bytes] | None = None,
    continuous_events: list[bytes] | None = None,
    placed_events: list[bytes] | None = None,
) -> bytes:
    objects = objects or []
    if teams is None:
        teams = [1 << p["color"] for p in players]
    if tiles is None:
        tiles = [default_tile(1) for _ in range(tile_count(size, levels))]
    if len(tiles) != tile_count(size, levels):
        raise ValueError(f"expected {tile_count(size, levels)} tiles, got {len(tiles)}")
    if heights is None:
        heights = bytes(vertex_count(size, levels))
    if len(heights) != vertex_count(size, levels):
        raise ValueError(
            f"expected {vertex_count(size, levels)} height bytes, got {len(heights)}"
        )

    out = bytearray()
    out += encode_header(
        version=version, expansion=expansion, size=size, levels=levels, seed=seed,
        players=players, name=name, difficulty=difficulty, description=description,
        teams=teams, notes=notes, loss=loss, victory=victory,
        flag_a=flag_a, flag_b=flag_b,
    )
    timed_events = timed_events or []
    continuous_events = continuous_events or []
    out += p16(len(timed_events)) + b"".join(timed_events)
    out += p16(0)                                   # triggerable
    out += p16(len(continuous_events)) + b"".join(continuous_events)
    placed_events = placed_events or []
    out += p16(len(placed_events)) + b"".join(placed_events)
    out += empty_obelisks()
    out += encode_player_data([p["color"] for p in players])
    out += encode_allowed_default()
    out += encode_ai_importance_empty()
    out += p32(len(objects))
    for obj in objects:
        out += obj
    for t in tiles:
        out += encode_tile(t)
    out += heights
    return bytes(out)


def wrap_gzip(payload: bytes) -> bytes:
    """Encode the payload the same way the game does (XFL=0, OS=11)."""
    co = zlib.compressobj(9, zlib.DEFLATED, 31)
    gz = co.compress(payload) + co.flush()
    # Rewrite the gzip header flags to match the game's own writer.
    gz = gz[:8] + b"\x00" + b"\x0b" + gz[10:]
    return H4C_MAGIC + struct.pack("<I", H4C_ENVELOPE_VERSION) + b"\x00" + gz


def save_map(path, **kwargs) -> bytes:
    payload = build_map_bytes(**kwargs)
    blob = wrap_gzip(payload)
    with open(path, "wb") as f:
        f.write(blob)
    return payload


def rename_map(path, name: str) -> None:
    """Replace only the map's header name, keeping every other byte intact."""
    payload = bytearray(unpack(path))
    version = struct.unpack_from("<H", payload, 0)[0]
    off = 2
    if version >= 28:
        off += 2
    off += 2 + 1 + 4          # size, levels, seed
    players = payload[off]
    off += 1 + players * 5    # per-player colour/playable/unknown/town fields
    old_len = struct.unpack_from("<H", payload, off)[0]
    encoded = ps16(name)
    payload[off:off + 2 + old_len] = encoded
    blob = wrap_gzip(bytes(payload))
    with open(path, "wb") as f:
        f.write(blob)


def default_tile(terrain: int = 1, subtype: int = 0) -> dict:
    return dict(
        terrain=terrain, subtype=subtype, road=0, rock=0, rockt=0,
        vis=0x00080000, transitions=[], road_transitions=[],
    )
