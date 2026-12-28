"""Terrain, road and rock transitions learned from the game's own maps.

The map editor stores, for every tile, the list of masks that blend the
neighbouring terrains (and roads) over the tile's own ground.  Without them
the game draws every tile as a hard diamond, which is why hand-painted maps
look smooth and naively generated ones look jagged.

The editor's choice depends on the 3x3 neighbourhood of a tile: for every
other terrain (terrain type *and* variant) present around a tile, the pattern
of the eight neighbours carrying it decides which masks are drawn.  The rule
is learned once from the installed maps (about 650 000 tiles) and cached.  On
maps it was not trained on it reproduces 94 % of the tiles exactly; the rest
differ only where the original author repainted by hand.
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict

from .terrain import TRANSITION_INDEX, _mask_ids

# Neighbour order used for the 8-bit patterns (storage-grid offsets).
NEIGHBOURS = ((-1, -1), (-1, 0), (-1, 1), (0, 1),
              (1, 1), (1, 0), (1, -1), (0, -1))


MASK_CODE = {index: code for code, index in TRANSITION_INDEX.items()}
# A mask is four corners, north 1, west 10, south 100 and east 1000, each
# covered from the edge before it (1), after it (2) or both (3).  So an edge
# has two halves; here for the neighbours across two of them, as the tile
# itself has the half and as the neighbour does.
HALVES = {(-1, 0): (((1, 2), (10, 1)), ((1000, 1), (100, 2))),
          (0, -1): (((10, 2), (100, 1)), ((1, 1), (1000, 2)))}


def _ks(k) -> str:
    return ".".join(map(str, k)) if isinstance(k, tuple) else str(k)


class PatternLearner:
    """Collects ``(base, cover, pattern) -> masks`` statistics."""

    def __init__(self):
        self.exact: dict[tuple, Counter] = defaultdict(Counter)
        self.pair = defaultdict(lambda: [0, 0])
        self.order = Counter()
        self.sets: dict[tuple, Counter] = defaultdict(Counter)
        self.any_sets: dict = defaultdict(Counter)

    def add(self, base, neighbours: list, stored: list[tuple]) -> None:
        """``stored``: list of ``(cover, mask, mask_set)`` in file order."""
        trs: dict = defaultdict(list)
        seen: list = []
        for cover, mask, mset in stored:
            trs[cover].append(mask)
            self.sets[(base, cover)][mset] += 1
            self.any_sets[cover][mset] += 1
            if cover not in seen:
                seen.append(cover)
        for i in range(len(seen)):
            for j in range(i + 1, len(seen)):
                self.order[(seen[i], seen[j])] += 1
        for c in (set(neighbours) - {None, base}) | set(trs):
            bits = "".join(str(int(n == c)) for n in neighbours)
            out = tuple(sorted(trs.get(c, ())))
            self.exact[(base, c, bits)][out] += 1
            self.pair[(base, c)][0] += 1
            self.pair[(base, c)][1] += bool(out)

    def export(self) -> dict:
        covers = {(b, c): v[1] / v[0] > 0.5 for (b, c), v in self.pair.items() if v[0] >= 5}
        generic: dict[tuple, Counter] = defaultdict(Counter)
        for (b, c, bits), cnt in self.exact.items():
            generic[(covers.get((b, c), False), bits)].update(cnt)
        keys = {k for pair in self.order for k in pair}
        rank = {}
        for k in keys:
            before = sum(v for (a, _b), v in self.order.items() if a == k)
            after = sum(v for (_a, b), v in self.order.items() if b == k)
            rank[_ks(k)] = after / max(1, before + after)
        return dict(
            exact={f"{_ks(b)}|{_ks(c)}|{bits}": list(cnt.most_common(1)[0][0])
                   for (b, c, bits), cnt in self.exact.items() if sum(cnt.values()) >= 2},
            generic={f"{int(rel)}|{bits}": list(cnt.most_common(1)[0][0])
                     for (rel, bits), cnt in generic.items()},
            covers={f"{_ks(b)}|{_ks(c)}": v for (b, c), v in covers.items()},
            rank=rank,
            mask_sets={**{f"{_ks(b)}|{_ks(c)}": sorted(cnt.items())
                          for (b, c), cnt in self.sets.items()},
                       **{f"*|{_ks(c)}": sorted(cnt.items())
                          for c, cnt in self.any_sets.items()}},
        )


class PatternTable:
    """Predicts the stored masks for one tile from its neighbourhood."""

    def __init__(self, data: dict, default_sets=(15, 16, 17, 18, 19)):
        self.exact = data.get("exact", {})
        self.generic = data.get("generic", {})
        self.covers = data.get("covers", {})
        self.rank = data.get("rank", {})
        self.mask_sets = data.get("mask_sets", {})
        self.default_sets = default_sets

    def _covers(self, base, cover) -> bool:
        v = self.covers.get(f"{_ks(base)}|{_ks(cover)}")
        rev = self.covers.get(f"{_ks(cover)}|{_ks(base)}")
        if v is False and rev is False:
            # Seen too rarely to tell: go by the plain variants of the two.
            if isinstance(base, tuple) and (base[1] or cover[1]) and base[0] != cover[0]:
                return self._covers((base[0], 0), (cover[0], 0))
            return cover > base
        if v is not None:
            return v
        if rev is not None:
            return not rev
        b0 = base[0] if isinstance(base, tuple) else base
        c0 = cover[0] if isinstance(cover, tuple) else cover
        if b0 == 0 and c0 != 0:
            return True
        if c0 == 0 and b0 != 0:
            return False
        return cover > base

    def masks(self, base, cover, bits: str) -> list[int]:
        pair = f"{_ks(base)}|{_ks(cover)}"
        hit = self.exact.get(f"{pair}|{bits}")
        unsure = (self.covers.get(pair) is False
                  and self.covers.get(f"{_ks(cover)}|{_ks(base)}") is False)
        if hit is not None and not unsure:
            return hit
        rel = "1" if self._covers(base, cover) else "0"
        return self.generic.get(f"{rel}|{bits}", [])

    def mask_set(self, base, cover, rng: random.Random) -> int:
        options = (self.mask_sets.get(f"{_ks(base)}|{_ks(cover)}")
                   or self.mask_sets.get(f"*|{_ks(cover)}"))
        if not options:
            return rng.choice(self.default_sets)
        total = sum(c for _, c in options)
        pick = rng.random() * total
        for value, count in options:
            pick -= count
            if pick <= 0:
                return int(value)
        return int(options[-1][0])

    def predict(self, base, neighbours: list, rng: random.Random) -> list[tuple]:
        """Return ``[(cover, mask, mask_set), ...]`` in drawing order."""
        covers = {n for n in neighbours if n is not None and n != base}
        if not covers:
            return []
        if isinstance(base, tuple) and base[0] == 0:
            # Land that only touches a corner of the water leaves no mark there;
            # drawn, it is a speck in the middle of a lake.
            land = [i for i, n in enumerate(neighbours) if n is not None and n[0] != 0]
            if len(land) == 1 and land[0] in (0, 2, 4, 6):
                covers -= {neighbours[land[0]]}
        out = []
        for cover in sorted(covers, key=lambda c: (self.rank.get(_ks(c), 0.5), _ks(c))):
            bits = "".join(str(int(n == cover)) for n in neighbours)
            for mask in self.masks(base, cover, bits):
                out.append((cover, mask, self.mask_set(base, cover, rng)))
        return out


def soften(table: PatternTable, ground: dict, tiles: dict) -> None:
    """Blend every half of an edge between two grounds that is still hard.

    The original maps have none; the learned patterns leave some where three
    grounds meet.  ``ground`` is cell -> terrain key, ``tiles`` cell -> tile
    with its transitions as ``(terrain, variant, mask, mask set)``.
    """
    def covered(c, place, digit) -> bool:
        return any(MASK_CODE.get(mask, 0) // place % 10 in (digit, 3)
                   for *_, mask, _set in tiles[c]["transitions"])

    for c, key in ground.items():
        for step, halves in HALVES.items():
            n = (c[0] + step[0], c[1] + step[1])
            other = ground.get(n)
            if other is None or other == key:
                continue
            for mine, theirs in halves:
                if covered(c, *mine) or covered(n, *theirs):
                    continue
                if table._covers(key, other):
                    _add_half(table, tiles[c], c, key, other, *mine)
                else:
                    _add_half(table, tiles[n], n, other, key, *theirs)
    draw_once(table, ground, tiles)


def draw_once(table: PatternTable, ground: dict, tiles: dict) -> int:
    """Leave every half of an edge to one of its two tiles; the halves cut.

    Drawn by both, each ground over the other, an edge comes out as a loose
    strip.  The original maps have none.  A rounded corner stays, the straight
    piece goes.
    """
    def drawn(c, cover, place, digit) -> int:
        """0 nothing, 1 this half alone, 2 the whole corner."""
        return max((1 + (have == 3) for t in tiles[c]["transitions"] if tuple(t[:2]) == cover
                    for have in (MASK_CODE.get(t[2], 0) // place % 10,) if have in (digit, 3)),
                   default=0)

    cut = 0
    for corner in (True, False):               # the clear cases first
        for c, key in ground.items():
            for step, halves in HALVES.items():
                n = (c[0] + step[0], c[1] + step[1])
                other = ground.get(n)
                if other is None or other == key:
                    continue
                for mine, theirs in halves:
                    here, there = drawn(c, other, *mine), drawn(n, key, *theirs)
                    if not here or not there or corner and here == there:
                        continue
                    if here > there or here == there and table._covers(key, other):
                        _cut_half(tiles[n], key, *theirs)
                    else:
                        _cut_half(tiles[c], other, *mine)
                    cut += 1
    return cut


def _cut_half(tile, cover, place: int, digit: int) -> None:
    out = []
    for t in tile["transitions"]:
        code = MASK_CODE.get(t[2], 0)
        have = code // place % 10
        if tuple(t[:2]) != cover or have not in (digit, 3):
            out.append(t)
            continue
        code -= place * (digit if have == 3 else have)
        out += [(*cover, mask, t[3]) for mask in _mask_ids(code)] if code else []
    tile["transitions"] = out


def _add_half(table, tile, c, base, cover, place: int, digit: int) -> None:
    corners = Counter()
    rest, sets = [], []
    for t in tile["transitions"]:
        if t[:2] != cover:
            rest.append(t)
            continue
        sets.append(t[3])
        for p in (1, 10, 100, 1000):
            d = MASK_CODE.get(t[2], 0) // p % 10
            corners[p] = d if not corners[p] or corners[p] == 4 else corners[p] | d % 4
    corners[place] = digit if corners[place] in (0, 4) else corners[place] | digit
    code = sum(p * d for p, d in corners.items())
    mask_set = sets[0] if sets else table.mask_set(base, cover, random.Random(c[0] * 7919 + c[1]))
    rest += [(*cover, mask, mask_set) for mask in _mask_ids(code)]
    rest.sort(key=lambda t: (table.rank.get(_ks(t[:2]), 0.5), _ks(t[:2])))
    tile["transitions"] = rest


class RockTable:
    """``rock_transition`` flag of a tile from its rock neighbourhood."""

    def __init__(self, data: dict | None = None):
        self.table: dict[str, int] = dict(data or {})
        self._learn: dict[str, Counter] = defaultdict(Counter)

    def add(self, rock: int, neighbours: list, flag: int) -> None:
        self._learn[f"{rock}|{''.join(str(n) for n in neighbours)}"][flag] += 1

    def export(self) -> dict:
        return {k: c.most_common(1)[0][0] for k, c in self._learn.items()}

    def flag(self, rock: int, neighbours: list) -> int:
        if not rock:
            return 0
        key = f"{rock}|{''.join(str(n) for n in neighbours)}"
        v = self.table.get(key)
        if v is not None:
            return v
        # Unknown pattern: border rock tiles carry the flag.
        return int(any(n != rock for n in neighbours if n != "x"))
