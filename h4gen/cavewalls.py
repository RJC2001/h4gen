"""Walls along the edge of cave rock.

Rock underground is only a black area.  The wall a player sees at its edge is
a row of objects, one on every rock tile that touches open ground: "Cavern"
pieces on rock of kind 1, "Stone" pieces on kind 2.  The original maps have
one on every such tile; without them a cave ends in a bare black edge.

Which piece belongs on a tile follows from the rock around it.  The rule here
was read off the original maps and agrees with 98% of their 30,000 pieces.
"""

from __future__ import annotations

import random
import struct

from . import h4map

# Order of the eight neighbours in a pattern.
AROUND = ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))

_NAMES = {1: "Cavern", 2: "Stone"}
# The game's archive spells some cavern pieces with a small c.
_SMALL_C = {"01a", "01b", "01c", "01d", "02c", "02d", "03a", "03b", "03c", "03d", "04d",
            "05a", "05b", "05c", "05d", "06a", "06c", "06d", "07a", "07b", "07c", "07d",
            "08c", "08d", "09a", "09b", "10a", "10b", "11a", "11b", "12a", "12b"}
_ABSENT = {"Stone.02c", "Stone.02d", "Stone.03d"}      # looks the game does not have
_SHORT = {"09", "10", "11", "12"}            # corner pieces come in three looks, not five


def _piece(rock: list[bool], rng: random.Random) -> str | None:
    """Number of the wall piece for a rock tile, or None inside the rock."""
    open_ = [i for i in range(8) if not rock[i]]
    if not open_:
        return None
    sides = {i for i in open_ if i % 2}
    if not sides:
        if len(open_) == 1:
            return {0: "06", 2: "04", 4: "02", 6: "08"}[open_[0]]
        if open_ == [0, 2]:
            return "05"
        if open_ == [0, 6]:
            return "07"
    if sides == {1} and rock[4] and rock[6]:
        return "05"
    if sides == {7} and rock[2] and rock[4]:
        return "07"
    if sides == {3} and rock[0] and rock[6]:
        return "03" if rng.random() < 0.8 else "01"
    if sides == {5} and rock[0] and rock[2]:
        return "01" if rng.random() < 0.8 else "03"
    if sides == {5, 7} and rock[2]:
        return "12"
    if sides == {1, 3} and rock[6]:
        return "10"
    if sides == {1, 7} and rock[4]:
        return "11"
    if sides == {3, 5} and rock[0]:
        return "09"
    return rng.choice(("01", "03"))          # thin or ragged rock: a plain pillar


def _model(kind: int, number: str, rng: random.Random) -> str:
    name = _NAMES.get(kind, "Cavern")
    looks = ("", "a", "b") if number in _SHORT else ("", "a", "b", "c", "d")
    look = number + rng.choice([a for a in looks if f"{name}.{number}{a}" not in _ABSENT])
    if name == "Cavern" and look in _SMALL_C:
        name = "cavern"
    return f"internal.Walls.{name}.{look}"


def _record(model: str, x: int, y: int, level: int) -> bytes:
    return (struct.pack("<iii", x, y, level) + b"\x00" + h4map.ps16(model)
            + b"\x00\x00W\x00" + h4map.ps16("system_object")
            + b"\x00\x00" + h4map.ps16("wall") + bytes(6))


def rock_edges(m: dict) -> dict:
    """{(x, y, level): (kind, rock pattern)} of rock tiles beside open ground."""
    cells = [(x, y) for x, (s, e) in enumerate(h4map.row_ranges(m["size"])) for y in range(s, e)]
    out = {}
    for lv in range(m["levels"]):          # the first one too: a map may be all caves
        rock = {c: t["rock"] for c, t in zip(cells, m["tiles"][lv * len(cells):])}
        for (x, y), kind in rock.items():
            if kind:
                pattern = [bool(rock.get((x + dx, y + dy), 1)) for dx, dy in AROUND]
                if not all(pattern):
                    out[x, y, lv] = kind, pattern
    return out


def _is_wall(o: dict) -> bool:
    return (o.get("model") or "").lower().startswith("internal.walls.")


def bare_edges(m: dict) -> int:
    """How many rock tiles at the edge of a cave have no wall."""
    walls = {(o["x"], o["y"], o["level"]) for o in m["objects"] if _is_wall(o)}
    return sum(1 for c in rock_edges(m) if c not in walls)


def build_cave_walls(path: str) -> int:
    """Put a wall on every bare rock edge of a finished map; return how many."""
    m = h4map.parse(path)
    walls = {(o["x"], o["y"], o["level"]) for o in m["objects"] if _is_wall(o)}
    rng = random.Random(m["size"] * 7919 + len(m["objects"]))
    new = [_record(_model(kind, _piece(pattern, rng), rng), *c)
           for c, (kind, pattern) in rock_edges(m).items() if c not in walls]
    if new:
        data = m["data"]
        payload = (bytes(data[:m["objects_start"]])
                   + struct.pack("<I", len(m["objects"]) + len(new))
                   + b"".join(bytes(data[o["start"]:o["end"]]) for o in m["objects"])
                   + b"".join(new) + bytes(data[m["body_end"]:]))
        with open(path, "wb") as f:
            f.write(h4map.wrap_gzip(payload))
    return len(new)
