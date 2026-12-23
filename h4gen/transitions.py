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

# Neighbour order used for the 8-bit patterns (storage-grid offsets).
NEIGHBOURS = ((-1, -1), (-1, 0), (-1, 1), (0, 1),
              (1, 1), (1, 0), (1, -1), (0, -1))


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
        out = []
        for cover in sorted(covers, key=lambda c: (self.rank.get(_ks(c), 0.5), _ks(c))):
            bits = "".join(str(int(n == cover)) for n in neighbours)
            for mask in self.masks(base, cover, bits):
                out.append((cover, mask, self.mask_set(base, cover, rng)))
        return out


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
