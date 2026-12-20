"""Locate the game and extract authentic object records from installed maps.

The generator does not ship any game assets.  On first use it scans the maps
that ship with the player's own installation and caches compact object
templates (raw ``.h4c`` object records plus the offsets needed to change
position, owner and town name).  Those records are then reused and patched.
"""

from __future__ import annotations

import gzip
import json
import os
import struct
import time
import zlib
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import h4map
from .h4map import R, row_ranges

CATALOG_VERSION = 9
FOOTPRINT_VERSION = 1
ROSTER_VERSION = 2
ARTIFACT_LEVELS_VERSION = 1

COMMON_GAME_DIRS = [
    r"C:\Program Files\GOG Galaxy\Games\HoMM 4 Complete",
    r"C:\Program Files (x86)\GOG Galaxy\Games\HoMM 4 Complete",
    r"C:\GOG Games\HoMM 4 Complete",
    r"C:\Program Files\3DO\Heroes of Might and Magic IV",
    r"C:\Program Files (x86)\3DO\Heroes of Might and Magic IV",
    r"E:\3DO\Heroes of Might and Magic IV - Zlota Edycja",
]

# Creature ids as the game numbers them (the save format and heroes4.exe),
# roughly alphabetical by the game's internal keyword.
CREATURE_NAMES = [
    "air elemental", "archangel", "ballista", "bandit", "behemoth", "beholder",
    "black dragon", "bone dragon", "centaur", "cerberus", "champion",
    "crossbowman", "crusader", "cyclops", "venom spawn", "archdevil",
    "dragon golem", "dwarf", "earth elemental", "efreet", "elf",
    "faerie dragon", "fire elemental", "gargoyle", "genie", "ghost",
    "berserker", "gold golem", "griffin", "halfling", "harpy", "hydra",
    "ice demon", "imp", "leprechaun", "mage", "mantis", "medusa", "mermaid",
    "minotaur", "monk", "mummy", "naga", "nightmare", "nomad", "ogre mage",
    "orc", "peasant", "phoenix", "pikeman", "pirate", "satyr", "sea monster",
    "skeleton", "squire", "sprite", "thunderbird", "titan", "troglodyte",
    "troll", "unicorn", "vampire", "water elemental", "white tiger", "wolf",
    "zombie", "waspwort",
]

_FACTION_LEVEL_NAMES = {
    "chaos": [["bandit", "orc", "pirate", "troglodyte"],
              ["beholder", "medusa", "minotaur", "troll"],
              ["efreet", "nightmare"], ["black dragon", "hydra"]],
    "death": [["imp", "skeleton", "zombie"],
              ["cerberus", "gargoyle", "ghost", "mummy"],
              ["ice demon", "vampire", "venom spawn"], ["archdevil", "bone dragon"]],
    "life": [["crossbowman", "peasant", "squire"], ["ballista", "pikeman"],
             ["crusader", "monk"], ["archangel", "champion"]],
    "might": [["berserker", "centaur"], ["harpy", "mermaid", "nomad"],
              ["cyclops", "ogre mage"], ["behemoth", "sea monster", "thunderbird"]],
    "nature": [["leprechaun", "sprite", "wolf"], ["elf", "satyr", "white tiger"],
               ["air elemental", "earth elemental", "fire elemental",
                "water elemental", "griffin", "unicorn", "waspwort"],
               ["faerie dragon", "mantis", "phoenix"]],
    "order": [["dwarf", "halfling"], ["gold golem", "mage"], ["genie", "naga"],
              ["dragon golem", "titan"]],
}

CREATURES_BY_FACTION_LEVEL = {
    faction: [[CREATURE_NAMES.index(n) for n in level] for level in levels]
    for faction, levels in _FACTION_LEVEL_NAMES.items()
}

FACTION_TOWN_MODEL = {
    "life": "castle.Haven.Fort",
    "order": "castle.Academy.Fort",
    "death": "castle.Necropolis.Fort",
    "chaos": "castle.Asylum.Fort",
    "nature": "castle.Preserve.fort",
    "might": "castle.Stronghold.fort",
}


def is_game_dir(path: str | os.PathLike | None) -> bool:
    if not path:
        return False
    p = Path(path)
    return (p / "heroes4.exe").exists() and (p / "maps").is_dir()


def find_game_dir(preferred: str | None = None) -> str | None:
    candidates = []
    if preferred:
        candidates.append(preferred)
    env = os.environ.get("H4GEN_GAME_DIR")
    if env:
        candidates.append(env)
    candidates.extend(COMMON_GAME_DIRS)
    # GOG sometimes installs under the user's home.
    home = Path.home()
    for base in (home / "GOG Games", home / "Games", Path("C:/GOG Games")):
        candidates.append(str(base / "HoMM 4 Complete"))
    for c in candidates:
        if is_game_dir(c):
            return str(Path(c))
    return None


def maps_dir(game_dir: str) -> str:
    return str(Path(game_dir) / "maps")


def iter_map_files(root: str | os.PathLike):
    for dp, _dn, fn in os.walk(root):
        for f in sorted(fn):
            if f.lower().endswith(".h4c"):
                yield str(Path(dp) / f)


# ---------------------------------------------------------------------------
# text tables (used for the friendly names shown in the UI)
# ---------------------------------------------------------------------------
def gzip_members(data: bytes):
    pos = 0
    while True:
        i = data.find(b"\x1f\x8b\x08", pos)
        if i < 0:
            return
        try:
            obj = zlib.decompressobj(31)
            out = obj.decompress(data[i:]) + obj.flush()
            yield i, out
            pos = len(data) - len(obj.unused_data)
        except Exception:
            pos = i + 3


def parse_string_table(blob: bytes):
    """Parse the game's row/column string-table format.  Returns (cols, rows)."""
    if len(blob) < 6:
        raise ValueError("short table")
    rc = struct.unpack_from("<I", blob, 0)[0]
    cc = struct.unpack_from("<H", blob, 4)[0]
    if rc > 500000 or not (1 <= cc <= 128):
        raise ValueError("bad table header")
    pos = 6
    cols = []
    for _ in range(cc):
        n = struct.unpack_from("<H", blob, pos)[0]
        pos += 2
        if pos + n > len(blob):
            raise ValueError("eof in header")
        cols.append(blob[pos:pos + n].decode("cp1250", "replace"))
        pos += n
    rows = []
    while pos + 2 <= len(blob):
        n = struct.unpack_from("<H", blob, pos)[0]
        if n != cc:
            break
        p = pos + 2
        row = []
        ok = True
        for _ in range(cc):
            if p + 2 > len(blob):
                ok = False
                break
            ln = struct.unpack_from("<H", blob, p)[0]
            p += 2
            if p + ln > len(blob):
                ok = False
                break
            row.append(blob[p:p + ln].decode("cp1250", "replace"))
            p += ln
        if not ok:
            break
        rows.append(row)
        pos = p
    return cols, rows


def extract_text_tables(game_dir: str):
    path = Path(game_dir) / "Data" / "text.h4r"
    if not path.exists():
        return []
    data = path.read_bytes()
    tables = []
    for off, blob in gzip_members(data):
        try:
            cols, rows = parse_string_table(blob)
        except ValueError:
            continue
        if rows:
            tables.append(dict(offset=off, cols=cols, rows=rows))
    return tables


# ---------------------------------------------------------------------------
# hero roster (portrait index -> name/class/gender)
# ---------------------------------------------------------------------------
HERO_CLASSES = (
    "archer", "barbarian", "death_knight", "druid", "knight", "lord",
    "mage", "necromancer", "priest", "sorcerer", "thief",
)


def extract_roster(game_dir: str) -> list[dict]:
    """Read the hero roster table from the installed game's text archive."""
    for table in extract_text_tables(game_dir):
        cols = [c.strip().lower() for c in table["cols"]]
        if not ({"name", "class"} <= set(cols) and len(table["rows"]) > 100):
            continue
        ni = cols.index("name")
        ci = cols.index("class")
        si = cols.index("sex") if "sex" in cols else None
        ki = cols.index("keyword") if "keyword" in cols else ni
        roster = []
        for row_index, row in enumerate(table["rows"]):
            if len(row) <= max(ni, ci, ki):
                continue
            cls = row[ci].strip().lower().replace(" ", "_")
            if not cls or cls in ("generic", ""):
                continue
            roster.append(dict(
                portrait=row_index,
                keyword=row[ki].strip(),
                name=row[ni].strip(),
                sex=(row[si].strip().lower() if si is not None and len(row) > si else ""),
                cls=cls,
            ))
        if roster:
            return roster
    return []


def load_roster(game_dir: str, app_data_dir: str) -> list[dict]:
    cp = Path(app_data_dir) / "roster.json"
    if cp.exists():
        try:
            data = json.loads(cp.read_text(encoding="utf-8"))
            if data.get("version") == ROSTER_VERSION and data.get("roster"):
                return data["roster"]
        except Exception:
            pass
    roster = extract_roster(game_dir)
    try:
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps({"version": ROSTER_VERSION, "roster": roster},
                                 ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return roster


def roster_candidates(roster: list[dict], cls: str, sex: str | None = None) -> list[tuple[int, dict]]:
    cls = (cls or "").strip().lower().replace(" ", "_")
    out = [(h["portrait"], h) for h in roster if h["cls"] == cls]
    if sex:
        matching = [x for x in out if x[1].get("sex") == sex]
        if matching:
            return matching
    return out


# ---------------------------------------------------------------------------
# object templates
# ---------------------------------------------------------------------------
@dataclass
class Template:
    type: str
    model: str
    major: str = ""
    minor: str = ""
    raw: bytes = b""
    owner: int | None = None
    owner_off: int | None = None
    name_off: int | None = None
    terrain: int | None = None
    level: int = 0
    source: str = ""
    hero_level: int | None = None
    hero_gender: int | None = None
    hero_portrait: int | None = None
    hero_off: int | None = None
    hero_len: int | None = None
    footprint: list[int] | None = None   # [width, height] from adv_object.*.h4d
    artifact_id: int | None = None       # index into the game's artifact table
    artifact_level: str = ""             # Treasure/Minor/Major/Relic/Divine/Fragment

    def to_json(self) -> dict:
        d = asdict(self)
        d["raw"] = self.raw.hex()
        return d

    @classmethod
    def from_json(cls, d: dict) -> "Template":
        d = dict(d)
        d["raw"] = bytes.fromhex(d.get("raw", ""))
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in known})


@dataclass
class Catalog:
    templates: dict[str, list[Template]] = field(default_factory=dict)
    maps_scanned: int = 0
    created: float = 0.0

    def add(self, tmpl: Template) -> None:
        self.templates.setdefault(tmpl.type, []).append(tmpl)

    def of_type(self, *types: str) -> list[Template]:
        out = []
        for t in types:
            out.extend(self.templates.get(t, ()))
        return out

    def by_model(self, type_: str, model: str) -> list[Template]:
        return [t for t in self.templates.get(type_, ()) if t.model == model]

    def to_json(self) -> dict:
        return dict(
            version=CATALOG_VERSION,
            maps_scanned=self.maps_scanned,
            created=self.created,
            templates={k: [t.to_json() for t in v] for k, v in self.templates.items()},
        )

    @classmethod
    def from_json(cls, d: dict) -> "Catalog":
        if d.get("version") != CATALOG_VERSION:
            raise ValueError("catalog cache version mismatch")
        cat = cls(maps_scanned=d.get("maps_scanned", 0), created=d.get("created", 0.0))
        for k, items in d.get("templates", {}).items():
            cat.templates[k] = [Template.from_json(x) for x in items]
        return cat


def _tile_lookup(m: dict):
    size = m["size"]
    rows = row_ranges(size)
    offs = []
    acc = 0
    for s, e in rows:
        offs.append(acc)
        acc += e - s
    per = acc

    def at(x, y, level=0):
        if not (0 <= x < size) or not (0 <= level < m["levels"]):
            return None
        s, e = rows[x]
        if not (s <= y < e):
            return None
        return m["tiles"][level * per + offs[x] + (y - s)]

    return at


def _army_hero_info(raw: bytes):
    """Return ``(level, portrait, gender, start, length)`` for a hero stack.

    The byte historically called ``cls`` in the prototype is the hero's
    starting level (0..10); the real class follows from the portrait index
    into the game's hero roster.
    """
    try:
        r = R(raw)
        r.i32(); r.i32(); r.i32()
        if r.u8() == 0:
            return None
        r.u16()  # map army version
        r.u8()   # owner
        r.u16()  # army version
        for _ in range(7):
            kind = r.u8()
            if kind == 0xFF:
                continue
            if kind == 0:
                v = r.u16()
                r.i16(); r.i16()
                if v >= 1:
                    h4map.read_artifact_list(r)
            elif kind == 1:
                start = r.pos
                info = h4map.read_hero(r)
                return (info["cls"], info["portrait"], info["gender"],
                        start, r.pos - start)
            else:
                return None
    except Exception:
        return None
    return None


def _decor_prefix(model: str) -> str:
    return (model or "").split(".")[0].strip().lower()


_DECOR_KEEP = {
    "trees", "rocks", "shrubs", "mountains", "flowers", "moss", "cacti",
    "swamp", "snow", "dead", "fungal", "water objects", "animals", "Animals",
}


def _read_h4r_string(data: bytes, offset: int):
    length = struct.unpack_from("<H", data, offset)[0]
    start = offset + 2
    end = start + length
    return data[start:end].decode("cp1251", "replace"), end


def h4r_entries(path: str | os.PathLike):
    """Yield ``(name, alias, payload)`` for every entry of a game archive."""
    try:
        with open(path, "rb") as handle:
            head = handle.read(8)
            if len(head) < 8:
                return
            directory = struct.unpack_from("<I", head, 4)[0]
            handle.seek(directory)
            data = handle.read()
    except OSError:
        return
    if len(data) < 4:
        return
    count = struct.unpack_from("<I", data, 0)[0]
    if count > 2_000_000:
        return
    offset = 4
    entries = []
    try:
        for _ in range(count):
            entry_offset, compressed, size, kind = struct.unpack_from("<IIII", data, offset)
            offset += 16
            name, offset = _read_h4r_string(data, offset)
            source, offset = _read_h4r_string(data, offset)
            alias, offset = _read_h4r_string(data, offset)
            offset += 4
            entries.append((name, alias, entry_offset, compressed))
    except (struct.error, IndexError):
        return
    try:
        with open(path, "rb") as handle:
            for name, alias, entry_offset, compressed in entries:
                handle.seek(entry_offset)
                yield name, alias, handle.read(compressed)
    except OSError:
        return


def extract_footprints(game_dir: str) -> dict[str, list[int]]:
    """Read width/height of every ``adv_object.*.h4d`` model in the game data."""
    root = Path(game_dir) / "Data"
    if not root.is_dir():
        return {}
    order = ["x2_override.h4r", "updates.h4r", "text.h4r", "music.h4r",
             "movies.h4r", "x2.h4r", "storm.h4r", "heroes4.h4r"]
    present = [p for p in (root / name for name in order) if p.exists()]
    present += [p for p in sorted(root.glob("*.h4r"))
                if p.name.lower() not in {n.lower() for n in order}]
    models: dict[str, list[int]] = {}
    for archive in present:
        for name, alias, payload in h4r_entries(archive):
            lower = name.lower()
            if alias or not lower.startswith("adv_object.") or not lower.endswith(".h4d"):
                continue
            key = lower[len("adv_object."):-len(".h4d")]
            if key in models:
                continue
            try:
                data = gzip.decompress(payload)
                version = struct.unpack_from("<H", data, 0)[0]
                offset = 3
                if version >= 3:
                    offset += 2
                width, height = struct.unpack_from("<HH", data, offset)
            except Exception:
                continue
            if 0 < width <= 32 and 0 < height <= 32:
                models[key] = [width, height]
    return models


def load_footprints(game_dir: str, app_data_dir: str) -> dict[str, list[int]]:
    cache = Path(app_data_dir) / "footprints.json"
    if cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if data.get("version") == FOOTPRINT_VERSION and data.get("models"):
                return data["models"]
        except Exception:
            pass
    models = extract_footprints(game_dir)
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"version": FOOTPRINT_VERSION, "models": models},
                                    ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return models


def _decode_h4_table(raw: bytes) -> list[dict]:
    """Decode a ``table.*.h4d`` file into rows of string columns."""
    if len(raw) < 10:
        return []
    off = 8
    ncol = struct.unpack_from("<H", raw, off)[0]
    off += 2
    columns = []
    for _ in range(ncol):
        if off + 2 > len(raw):
            return []
        n = struct.unpack_from("<H", raw, off)[0]
        off += 2
        columns.append(raw[off:off + n].decode("latin-1"))
        off += n
    rows = []
    while off + 2 <= len(raw):
        fields = struct.unpack_from("<H", raw, off)[0]
        off += 2
        if fields == 0 or fields > ncol:
            break
        values = []
        try:
            for _ in range(fields):
                n = struct.unpack_from("<H", raw, off)[0]
                off += 2
                if off + n > len(raw):
                    raise ValueError
                values.append(raw[off:off + n].decode("latin-1"))
                off += n
        except (struct.error, ValueError):
            break
        rows.append(dict(zip(columns, values)))
    return rows


def extract_artifact_levels(game_dir: str) -> dict[str, str]:
    """Map artifact keywords to the game's own Treasure/Minor/... level."""
    root = Path(game_dir) / "Data"
    if not root.is_dir():
        return {}
    order = ["updates.h4r", "x2_override.h4r", "x2.h4r", "storm.h4r",
             "heroes4.h4r"]
    levels: dict[str, str] = {}
    for name in order:
        archive = root / name
        if not archive.exists():
            continue
        try:
            entries = list(h4r_entries(archive))
        except Exception:
            continue
        for entry_name, alias, payload in entries:
            if alias or entry_name.lower() != "table.artifacts.h4d":
                continue
            try:
                rows = _decode_h4_table(gzip.decompress(payload))
            except Exception:
                continue
            for row in rows:
                keyword = (row.get("Keyword") or "").strip().lower()
                level = (row.get("Level") or "").strip()
                if keyword and level and keyword not in levels:
                    levels[keyword] = level
        if levels:
            break
    return levels


def load_artifact_levels(game_dir: str, app_data_dir: str) -> dict[str, str]:
    cache = Path(app_data_dir) / "artifact_levels.json"
    if cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if (data.get("version") == ARTIFACT_LEVELS_VERSION
                    and data.get("levels")):
                return data["levels"]
        except Exception:
            pass
    levels = extract_artifact_levels(game_dir)
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(
            {"version": ARTIFACT_LEVELS_VERSION, "levels": levels},
            ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return levels


def artifact_id_from_raw(raw: bytes) -> int | None:
    """Return the numeric artifact id stored in a placed map object.

    Every placed object record starts with ``x, y, level, is_army`` and then
    four (id, name) pairs: model, type, major and minor.  For an ``artifact``
    object the *major* id is the artifact id used by map actions, which is not
    the same as the row order of ``table.Artifacts.h4d``.
    """
    if len(raw) < 18:
        return None
    try:
        off = 13                       # x, y, level, is_army
        model_len = struct.unpack_from("<H", raw, off)[0]
        off += 2 + model_len
        off += 2                       # object type version (0)
        off += 2                       # model id
        type_len = struct.unpack_from("<H", raw, off)[0]
        off += 2 + type_len
        return struct.unpack_from("<H", raw, off)[0]
    except struct.error:
        return None


def scan_catalog(root: str | os.PathLike, progress=None,
                 footprints: dict[str, list[int]] | None = None,
                 artifact_levels: dict[str, str] | None = None) -> Catalog:
    # Maps written by this generator (the OpenCode test folder) must never
    # feed back into the catalog.
    files = [f for f in iter_map_files(root)
             if "opencode" not in {p.lower() for p in Path(f).parts}]
    cat = Catalog()
    seen: dict[tuple, int] = {}
    artifact_levels = artifact_levels or {}

    def keep(key, cap=1):
        n = seen.get(key, 0)
        if n >= cap:
            return False
        seen[key] = n + 1
        return True

    for idx, path in enumerate(files):
        if progress:
            progress(idx + 1, len(files), os.path.basename(path))
        try:
            m = h4map.parse(path)
        except Exception:
            continue
        at = _tile_lookup(m)
        source = os.path.basename(path)
        for o in m["objects"]:
            t = o["type"]
            model = o.get("model") or ""
            tile = at(o["x"], o["y"], o["level"])
            terrain = tile["terrain"] if tile else None
            owner = o.get("owner")
            base = dict(
                type=t, model=model, major=o.get("major") or "", minor=o.get("minor") or "",
                raw=m["data"][o["start"]:o["end"]],
                owner=owner,
                owner_off=(o["owner_off"] - o["start"]) if o.get("owner_off") is not None else None,
                name_off=(o["name_off"] - o["start"]) if o.get("name_off") is not None else None,
                terrain=terrain, level=o["level"], source=source,
                footprint=(footprints.get(model.lower()) if footprints else None),
            )
            if t == "town":
                if not keep(("town", model)):
                    continue
                cat.add(Template(**base))
            elif t == "random_town":
                if not keep(("random_town", model)):
                    continue
                cat.add(Template(**base))
            elif t in ("mine", "garrison"):
                owned = owner not in (None, 6)
                if not keep((t, model, owned)):
                    continue
                cat.add(Template(**base))
            elif t == "__army__":
                info = _army_hero_info(base["raw"])
                if info:
                    level, portrait, gender, hstart, hlen = info
                    key = ("army_hero", level, gender)
                    if not keep(key, cap=3):
                        continue
                    base.update(hero_level=level, hero_gender=gender,
                                hero_portrait=portrait,
                                hero_off=hstart, hero_len=hlen)
                else:
                    if not keep(("army_neutral", model), cap=4):
                        continue
                cat.add(Template(**base))
            elif t == "decorative":
                # One record per model: the generator chooses models by the
                # terrain they are used on (see knowledge.affinity).
                if not keep(("decor", model.lower())):
                    continue
                cat.add(Template(**base))
            elif t == "artifact":
                if not keep(("artifact", o.get("major"), o.get("minor"))):
                    continue
                aid = artifact_id_from_raw(base["raw"])
                level = artifact_levels.get((o.get("major") or "").lower(), "")
                cat.add(Template(**base, artifact_id=aid, artifact_level=level))
            elif t == "random_monster":
                if not keep(("random_monster", o.get("major"), o.get("minor"))):
                    continue
                cat.add(Template(**base))
            elif t in ("subterranean_gate", "teleporter_entrance", "teleporter_exit",
                       "gateway", "ferry", "whirlpool"):
                if not keep((t, model, o["level"], o.get("major"), o.get("minor"))):
                    continue
                cat.add(Template(**base))
            else:
                if not keep((t, model, o.get("major"), o.get("minor"))):
                    continue
                cat.add(Template(**base))
    cat.maps_scanned = len(files)
    cat.created = time.time()
    return cat


def cache_path(app_data_dir: str) -> str:
    return str(Path(app_data_dir) / "catalog.json")


def load_or_scan_catalog(game_dir: str, app_data_dir: str, *,
                         force: bool = False, progress=None) -> Catalog:
    root = maps_dir(game_dir)
    cp = Path(cache_path(app_data_dir))
    if not force and cp.exists():
        try:
            data = json.loads(cp.read_text(encoding="utf-8"))
            if data.get("version") == CATALOG_VERSION:
                return Catalog.from_json(data)
        except Exception:
            pass
    cat = scan_catalog(root, progress=progress,
                       footprints=load_footprints(game_dir, app_data_dir),
                       artifact_levels=load_artifact_levels(game_dir, app_data_dir))
    try:
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps(cat.to_json(), ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    return cat


def catalog_summary(cat: Catalog) -> dict:
    return {k: len(v) for k, v in sorted(cat.templates.items())}
