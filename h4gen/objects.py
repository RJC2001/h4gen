"""Build and place map objects using authentic records from installed maps."""

from __future__ import annotations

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
FACTION_CLASSES = {
    "life": ("knight", "priest"),
    "order": ("lord", "mage"),
    "death": ("death_knight", "necromancer"),
    "chaos": ("thief", "sorcerer"),
    "nature": ("archer", "druid"),
    "might": ("barbarian",),
}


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


def make_town(tmpl: Template, x: int, y: int, level: int, owner: int, name: str) -> bytes:
    raw = patch_position(tmpl.raw, x, y, level)
    raw = patch_owner(raw, tmpl.owner_off, owner)
    raw = replace_string(raw, tmpl.name_off, name)
    return raw


def make_army_object(x: int, y: int, level: int, owner: int,
                     stacks: list[tuple[int, int]], hero_raw: bytes | None = None) -> bytes:
    """Build a ``__army__`` object.

    ``stacks`` is a list of ``(creature_kind, count)``.  With ``hero_raw`` the
    first slot is the hero and at most six creature stacks fit; otherwise up
    to seven neutral stacks are allowed.
    """
    slots: list[bytes] = []
    if hero_raw is not None:
        slots.append(p8(1) + hero_raw)
    for kind, count in stacks:
        if len(slots) >= 7:
            break
        slots.append(p8(0) + p16(0) + pi16(kind) + pi16(count))
    while len(slots) < 7:
        slots.append(p8(0xFF))
    body = bytearray()
    body += pi32(x) + pi32(y) + pi32(level) + p8(1)
    body += p16(3)                 # map army version
    body += p8(owner & 0xFF)       # owner
    body += p16(0)                 # army version
    for slot in slots:
        body += slot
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

    The real class is derived by the game from the portrait index into its
    hero roster, so a concrete class means picking a portrait of that class.
    Byte 4 of the record is the hero's starting level, not the class.
    """
    if tmpl.hero_off is None or tmpl.hero_len is None:
        return b""
    hb = bytearray(tmpl.raw[tmpl.hero_off:tmpl.hero_off + tmpl.hero_len])
    if len(hb) < 8:
        return bytes(hb)
    struct.pack_into("<h", hb, 2, -1)       # random portrait by default
    hb[4] = max(1, min(10, int(level)))     # starting level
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
            struct.pack_into("<h", hb, 2, portrait)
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


def make_sign(x: int, y: int, level: int, text: str) -> bytes:
    out = bytearray()
    out += pi32(x) + pi32(y) + pi32(level) + p8(0)
    out += ps16("miscellaneous.Sign")
    out += p16(0) + p16(0x52) + ps16("sign")
    out += p16(0) + ps16("") + p16(0) + ps16("")
    out += p16(1) + ps16(text)
    return bytes(out)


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


def choose_mine_template(cat: Catalog, model: str, *, owned: bool,
                         rng: random.Random) -> Template | None:
    candidates = [
        t for t in cat.of_type("mine")
        if t.model.lower() == model.lower() and (t.owner not in (None, 6)) == owned
    ]
    if not candidates:
        candidates = [
            t for t in cat.of_type("mine")
            if t.model.lower() == model.lower()
        ]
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


class Placer:
    def __init__(self, grid: TerrainMap, rng: random.Random):
        self.grid = grid
        self.rng = rng
        self.occupied: set[tuple[int, int, int]] = set()
        self.objects: list[PlacedObject] = []
        self.land = {lvl: grid.land_cells(lvl) for lvl in range(grid.levels)}

    # -- space management --------------------------------------------------
    def reserve(self, x: int, y: int, level: int, radius: int) -> None:
        # Use a square footprint.  Most H4 objects occupy a 2x2/3x3 block and
        # a diamond reservation lets objects overlap at the corners.
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                nx, ny = x + dx, y + dy
                if self.grid.in_bounds(nx, ny):
                    self.occupied.add((nx, ny, level))

    def is_free(self, x: int, y: int, level: int, radius: int) -> bool:
        # The reserved square must be free.  For the terrain check use a small
        # margin around the centre: the reservation radius is padding, not the
        # real footprint, and demanding a full 7x7 of land makes small maps
        # impossible to populate.
        land_radius = 1 if radius > 0 else 0
        for dx in range(-land_radius, land_radius + 1):
            for dy in range(-land_radius, land_radius + 1):
                if not self.grid.is_land(x + dx, y + dy, level):
                    return False
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if (x + dx, y + dy, level) in self.occupied:
                    return False
        return True

    def find_spot(self, level: int, radius: int,
                  near: tuple[int, int] | None = None,
                  max_radius: int | None = None,
                  predicate=None) -> tuple[int, int] | None:
        if near is None:
            pool = self.land.get(level) or []
            for _ in range(max(60, min(600, len(pool)))):
                x, y = self.rng.choice(pool)
                if predicate and not predicate(x, y):
                    continue
                if self.is_free(x, y, level, radius):
                    return x, y
            return None
        else:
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
            if self.is_free(x, y, level, radius):
                return x, y
        return None

    def add(self, raw: bytes, type_: str, x: int, y: int, level: int,
            radius: int = 0) -> PlacedObject:
        obj = PlacedObject(raw=raw, type=type_, x=x, y=y, level=level)
        self.objects.append(obj)
        self.reserve(x, y, level, radius)
        return obj

    def add_template(self, tmpl: Template, x: int, y: int, level: int,
                     *, owner: int | None = None, name: str | None = None,
                     radius: int = 1) -> PlacedObject:
        raw = patch_position(tmpl.raw, x, y, level)
        if owner is not None:
            raw = patch_owner(raw, tmpl.owner_off, owner)
        if name is not None:
            raw = replace_string(raw, tmpl.name_off, name)
        return self.add(raw, tmpl.type, x, y, level, radius)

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


def duel_starting_army(faction: str, rng: random.Random) -> list[tuple[int, int]]:
    """One stack from each of the four creature levels, as duel maps expect."""
    levels = CREATURES_BY_FACTION_LEVEL.get(faction, CREATURES_BY_FACTION_LEVEL["life"])
    counts = {0: 18, 1: 10, 2: 5, 3: 2}
    out = []
    for lvl in range(4):
        pool = levels[lvl] if lvl < len(levels) else levels[-1]
        out.append((rng.choice(pool), counts[lvl]))
    return out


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
