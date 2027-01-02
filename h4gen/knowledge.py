"""Knowledge about the game, learned from the installed game data.

Everything here is derived from the player's own installation and cached in
the application data folder:

* object shapes (``adv_object.*.h4d``): footprint size and blocked cells;
* object entrances: the cells in front of an object where the original maps
  put guards and heroes, i.e. the editor's yellow access side;
* terrain/road/rock transitions (see :mod:`transitions`);
* which terrain every object model is used on in the original maps, so the
  generator only puts e.g. snow trees on snow and cacti on sand.
"""

from __future__ import annotations

import gzip
import json
import os
import struct
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from . import h4map
from .data import GameMapsError, h4r_entries, iter_map_files, maps_dir, maps_mended, maps_seen
from .transitions import NEIGHBOURS, PatternLearner, PatternTable, RockTable

KNOWLEDGE_VERSION = 5

ARCHIVE_ORDER = ["x2_override.h4r", "storm_override.h4r", "updates.h4r",
                 "x2.h4r", "storm.h4r", "heroes4.h4r"]

# Generated maps are kept out of the learning set.
EXCLUDED_FOLDERS = {"opencode"}
BLANK_MODEL = "mage_guilds.random"


@dataclass
class Shape:
    width: int
    height: int
    blocked: list[tuple[int, int]]          # offsets (dx, dy) of blocked cells
    side_a: bool = False                     # raw trigger arrays present
    side_b: bool = False
    entrances: list[tuple[int, int, int]] = field(default_factory=list)  # (dx, dy, count)

    @property
    def cells(self) -> list[tuple[int, int]]:
        return [(dx, dy) for dx in range(self.width) for dy in range(self.height)]

    def entrance_cells(self) -> list[tuple[int, int]]:
        """Approach cells outside the footprint, most used first.

        Learned positions come first.  Models never guarded in the original
        maps fall back to the front sides: the +x side, the +y side and the
        corner between them, which is where every visitable object in the
        game opens (verified against the learned positions).
        """
        out = [(dx, dy) for dx, dy, c in sorted(self.entrances, key=lambda e: -e[2])
               if c >= 2]
        if out:
            return out
        w, h = self.width, self.height
        front = []
        if self.side_b or not self.side_a:
            front += [(w, dy) for dy in range(h - 1, -1, -1)]
        if self.side_a or not self.side_b:
            front += [(dx, h) for dx in range(w - 1, -1, -1)]
        front.append((w, h))
        return front


def _read_shapes(game_dir: str) -> dict[str, Shape]:
    root = Path(game_dir) / "Data"
    shapes: dict[str, Shape] = {}
    archives = [root / n for n in ARCHIVE_ORDER if (root / n).exists()]
    archives += [p for p in sorted(root.glob("*.h4r"))
                 if p.name.lower() not in {n.lower() for n in ARCHIVE_ORDER}
                 and p.name.lower() not in ("music.h4r", "movies.h4r")]
    for archive in archives:
        for name, alias, payload in h4r_entries(archive):
            low = name.lower()
            if alias or not low.startswith("adv_object.") or not low.endswith(".h4d"):
                continue
            key = low[len("adv_object."):-len(".h4d")]
            if key in shapes:
                continue
            try:
                d = gzip.decompress(payload)
                ver = struct.unpack_from("<H", d, 0)[0]
                off = 3 + (2 if ver >= 3 else 0)
                w, h = struct.unpack_from("<HH", d, off)
                if not (0 < w <= 32 and 0 < h <= 32):
                    continue
                n = w * h
                nb = (n + 7) // 8
                n2 = (2 * n + 7) // 8
                base = off + 4
                bits = d[base:base + nb]
                a = d[base + nb:base + nb + n2]
                b = d[base + nb + n2:base + nb + 2 * n2]
            except Exception:
                continue
            blocked = [(i % w, i // w) for i in range(n) if (bits[i // 8] >> (i % 8)) & 1]
            shapes[key] = Shape(w, h, blocked, side_a=any(a), side_b=any(b))
    return shapes


def source_maps(game_dir: str, exclude: set[str] | None = None) -> list[str]:
    out = []
    exclude = {os.path.normcase(os.path.abspath(p)) for p in (exclude or ())}
    for path in iter_map_files(maps_dir(game_dir)):
        parts = {p.lower() for p in Path(path).parts}
        if parts & EXCLUDED_FOLDERS:
            continue
        if os.path.normcase(os.path.abspath(path)) in exclude:
            continue
        out.append(path)
    return out


def _learn(game_dir: str, shapes: dict[str, Shape], files: list[str], progress=None) -> dict:
    terrain = PatternLearner()
    roads = PatternLearner()
    rock = RockTable()
    entrances: dict[str, Counter] = defaultdict(Counter)
    affinity: dict[str, Counter] = defaultdict(Counter)
    usage = Counter()
    adjacent = Counter()
    broken = []
    for index, path in enumerate(files):
        if progress:
            progress(index + 1, len(files), os.path.basename(path))
        try:
            m = h4map.parse(path)
        except Exception:
            broken.append(path)
            continue
        rows = h4map.row_ranges(m["size"])
        g = {}
        i = 0
        for lv in range(m["levels"]):
            for x, (s, e) in enumerate(rows):
                for y in range(s, e):
                    g[(lv, x, y)] = m["tiles"][i]
                    i += 1
        for (lv, x, y), t in g.items():
            nb = [g.get((lv, x + dx, y + dy)) for dx, dy in NEIGHBOURS]
            base = (t["terrain"], t["subtype"])
            for n in nb[3:5]:
                if n and (n["terrain"], n["subtype"]) != base:
                    a, b = sorted((f"{base[0]}.{base[1]}", f"{n['terrain']}.{n['subtype']}"))
                    adjacent[f"{a}|{b}"] += 1
            terrain.add(base, [(n["terrain"], n["subtype"]) if n else None for n in nb],
                        [((tt, ss), mk, st) for tt, ss, mk, st in t["transitions"]])
            if t["road"] or t["road_transitions"] or any(n and n["road"] for n in nb):
                roads.add(t["road"], [n["road"] if n else None for n in nb],
                          [(r, v, fl) for r, v, fl in t["road_transitions"]])
            rock.add(t["rock"], [n["rock"] if n else "x" for n in nb], t["rockt"])
        stands = set()
        for o in m["objects"]:
            model = (o.get("model") or "").lower()
            if o.get("is_army") or o.get("type") == "random_monster":
                stands.add((o["level"], o["x"], o["y"]))
        for o in m["objects"]:
            if o.get("is_army"):
                continue
            model = (o.get("model") or "").lower()
            shape = shapes.get(model)
            w, h = (shape.width, shape.height) if shape else (1, 1)
            cnt = Counter()
            for dx in range(w):
                for dy in range(h):
                    t = g.get((o["level"], o["x"] + dx, o["y"] + dy))
                    if t:
                        cnt[f"{t['terrain']}.{t['subtype']}"] += 1
            if cnt:
                affinity[model][cnt.most_common(1)[0][0]] += 1
            usage[model] += 1
            if o.get("type") in ("decorative", "random_monster", "nothing"):
                continue
            for dx in range(-1, w + 1):
                for dy in range(-1, h + 1):
                    if 0 <= dx < w and 0 <= dy < h:
                        continue
                    if (o["level"], o["x"] + dx, o["y"] + dy) in stands:
                        entrances[model][(dx, dy)] += 1
    return dict(
        terrain=terrain.export(),
        roads=roads.export(),
        rock=rock.export(),
        entrances={k: [[dx, dy, c] for (dx, dy), c in v.items()] for k, v in entrances.items()},
        affinity={k: dict(v) for k, v in affinity.items()},
        usage=dict(usage),
        adjacent=dict(adjacent),
        maps=maps_seen(files, broken),
    )


class Knowledge:
    def __init__(self, shapes: dict[str, Shape], learned: dict):
        self.shapes = shapes
        self.terrain = PatternTable(learned["terrain"])
        self.roads = PatternTable(learned["roads"], default_sets=(10, 11, 12, 13, 14))
        self.rock = RockTable(learned["rock"])
        self.affinity: dict[str, dict[str, int]] = learned.get("affinity", {})
        self.usage: dict[str, int] = learned.get("usage", {})
        self.adjacent: dict[str, int] = learned.get("adjacent", {})
        for model, items in learned.get("entrances", {}).items():
            if model in shapes:
                shapes[model].entrances = [tuple(e) for e in items]
        # The one building whose file says neither what it covers nor where its
        # door is.  The game puts a conservatory there, and their doors differ.
        blank = shapes.get(BLANK_MODEL)
        if blank is not None and not blank.blocked:
            shapes[BLANK_MODEL] = Shape(blank.width, blank.height, blank.cells, True, True,
                                        [(2, 1, 4), (2, 2, 3), (1, 2, 2)])

    def shape(self, model: str) -> Shape:
        s = self.shapes.get((model or "").lower())
        if s is None:
            s = Shape(1, 1, [(0, 0)])
        return s

    def neighbourliness(self, a: str, b: str) -> int:
        """How often terrains ``a`` and ``b`` ("t.s") touch in the originals."""
        x, y = sorted((a, b))
        return self.adjacent.get(f"{x}|{y}", 0)

    def terrain_fit(self, model: str, terrain_key: str) -> float:
        """Share of the original placements of ``model`` on ``terrain_key``."""
        aff = self.affinity.get((model or "").lower())
        if not aff:
            return 0.0
        total = sum(aff.values())
        return aff.get(terrain_key, 0) / total


def load_knowledge(game_dir: str, app_data_dir: str, progress=None,
                   exclude: set[str] | None = None) -> Knowledge:
    cache = Path(app_data_dir) / "knowledge.json"
    data = None
    if cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if data.get("version") != KNOWLEDGE_VERSION or maps_mended(
                    data["learned"]["maps"], source_maps(game_dir, exclude)):
                data = None
        except Exception:
            data = None
    if data is None:
        shapes = _read_shapes(game_dir)
        learned = _learn(game_dir, shapes, source_maps(game_dir, exclude), progress)
        if not learned["maps"]["read"]:
            raise GameMapsError
        data = dict(
            version=KNOWLEDGE_VERSION,
            shapes={k: [s.width, s.height, s.blocked, int(s.side_a), int(s.side_b)]
                    for k, s in shapes.items()},
            learned=learned,
        )
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(data), encoding="utf-8")
        except OSError:
            pass
    shapes = {k: Shape(v[0], v[1], [tuple(c) for c in v[2]], bool(v[3]), bool(v[4]))
              for k, v in data["shapes"].items()}
    return Knowledge(shapes, data["learned"])
