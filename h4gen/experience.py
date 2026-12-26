"""Levels that gates and huts may ask for: never more than the map can teach.

Read from the game's program:

* the total a level takes is 0, 1000, 2000 and then every step is 1.2 times
  the one before, cut to hundreds;
* what a battle gives is divided by the difficulty of the player:
  2/3, 1, 1.5, 2 or 3.

At the highest difficulty the game also puts three times as many random
monsters, but nobody should have to beat them all.  So a third of what they
give at the middle one is counted, and only from those a hero can get at
without passing any gate that asks for a level.  Players who can reach the
same monsters share them.
"""

from __future__ import annotations

from .objects import has_level

HARDEST = 3.0                       # the divisor of the highest difficulty
TOP_LEVEL = 20                      # nothing asks for more


def _totals(levels: int = 70) -> list[int]:
    out = [0, 1000, 2000]
    while len(out) < levels:
        out.append(out[-1] + (out[-1] - out[-2]) * 12 // 1000 * 100)
    return out


TOTALS = _totals()                  # TOTALS[n - 1]: experience of a hero of level n


def level_at(experience: float) -> int:
    return sum(1 for total in TOTALS if total <= experience)


def within_reach(b, closed: set) -> dict[int, float]:
    """Colour -> experience its hero can count on, with the ``closed`` pairs
    of zones (passages behind a level) left out."""
    w = b.world
    links = {frozenset((ps.a, ps.b)) for ps in b._passages} - closed
    links |= {frozenset(pair) for pair in b.closed.items()}
    if b.rc.water == "islands":     # every player has a shipyard
        land = [z.index for z in w.zones if z.level == 0 and z.kind != "water" and z.cells]
        links |= {frozenset((land[0], i)) for i in land[1:]}
    # A gate down stands right above the gate up.
    doors = [p for p in b.occ.objects if p.type == "subterranean_gate"]
    for p in doors:
        links |= {frozenset((p.zone, q.zone)) for q in doors if q.level != p.level and None not in (p.zone, q.zone)
                  and max(abs(q.x - p.x), abs(q.y - p.y)) <= 1}
    reach = {}
    for home in w.zones:
        if home.kind != "player" or home.owner is None:
            continue
        seen, stack = {home.index}, [home.index]
        while stack:
            i = stack.pop()
            for pair in links:
                if i in pair:
                    stack.extend(pair - seen)
                    seen |= pair
        reach[home.owner] = seen
    out = dict.fromkeys(reach, 0.0)
    for x, y, lv, gives in b.guard_exp:
        zone = w.zone_of[lv].get((x, y))
        who = [c for c, seen in reach.items() if zone in seen]
        for c in who:
            out[c] += gives / len(who) / HARDEST
    return out


def fit_levels(b) -> None:
    """Lower the levels asked for to what everyone can reach."""
    asked, done = [], set()
    for level, words in b.level_tasks:
        parts = [*words(level), has_level(level)]
        for p in b.occ.objects:
            if id(p) not in done and all(part in p.raw for part in parts):
                done.add(id(p))
                asked.append((p, level, words))
                break
    if not asked:
        return
    closed = {frozenset((ps.a, ps.b)) for ps in b._passages if ps.guard_cell and any(
        p.level == 0 and p.type.startswith("quest") and ps.guard_cell in p.cells for p, _, _ in asked)}
    start = TOTALS[b.rc.hero_level - 1]
    most = level_at(start + min(within_reach(b, closed).values(), default=0.0))
    b.level_limit = most
    for p, level, words in asked:
        # Not every gate asks for the very most: up to two levels less.
        least = min(most, b.rc.hero_level + 1)
        new = level if level <= most else max(2, least, most - (level % 3 if p.type != "seers_hut" else 0))
        if new == level:
            continue
        for old, fresh in zip([*words(level), has_level(level)], [*words(new), has_level(new)]):
            p.raw = p.raw.replace(old, fresh)
