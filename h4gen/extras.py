"""Rarer map features: water outposts, bridges, ferries, shore buildings,
quest gates, service huts, neutral heroes and everything that only makes
sense together with something else.

Every function takes the :class:`generator.Builder`.  An object that needs a
partner (a hut of the magi and its eyes, a keymaster's tent and its guard, two
ferry landings, two whirlpools) is only kept when the partner found a place
too; otherwise both are taken off the map again.
"""

from __future__ import annotations

import math
import struct
from collections import Counter

from . import h4map, names
from .arena import creatures_label
from .biomes import BLENDED, climate, scenery_suits, suits
from .altars import KNOWN, NEAR, PERKS, SKILLS
from .data import (CREATURE_NAMES, CREATURES_BY_FACTION_LEVEL, EXPANSION_LEVELS, SWIMMERS, boat_for,
                   load_creature_costs, load_creature_stats)
from .experience import TOP_LEVEL, TOTALS
from .h4map import p16, pi32, ps16
from .objects import (
    GOODS_VALUE, HERO_REWARDS, MISSION_HUTS, STEADY_HIRES, hut_hires, pick_outsiders,
    PANDORA_MODEL, _action_give_artifact, _action_give_creature, _action_give_material,
    _action_inc_exp, _action_text, _if, both, either, dwelling_visit, give_hero_bonus, has_creatures,
    has_hero, has_level, has_skill, has_material, has_won, make_army_object, make_event_trigger,
    make_mission_guard, make_pandora_box, make_quest_barrier, make_service_hut, make_sign,
    mission_guard_army, mission_hut_kind, mission_visit, placed_event,
    _seq, ambush, choice, has_artifact, hero_bonus, recruits, take_artifact, some_goods, take_creatures, take_material, task_visit,
)
from .placement import TOP_ROWS, Placed, is_water_model
from .sailing import seas
from .world import ORTHO

# Colour of a keymaster set -> the word the guard and gate models use for it.
KEY_COLOURS = {"green": "green", "teal": "teal", "red": "red", "blue": "blue",
               "purple": "purple", "yellow": "orange"}
EVIL_GROUND = (3, 4, 7)           # swamp, volcanic, dirt: the darker model set
NEUTRAL = 6

# The game asks as much for a mega dragon as for a black one, though it has
# 1000 hit points to 400 and is better in attack and defence: twice as much.
# The table also sells the two sea creatures for half of what others of their
# strength cost, as if it had never been finished.
PRICES = {"mega dragon": {0: 16000, 4: 8}, "sea monster": {0: 4000}, "mermaid": {0: 175}}
SEA_CREATURES = SWIMMERS
# Spells the original maps put on scrolls and parchments.
SCROLL_ARTIFACTS = {124, 166}
SCROLL_SPELLS = (8, 10, 18, 155)


# ---------------------------------------------------------------------------
# creatures and artifacts
# ---------------------------------------------------------------------------
def creatures_of_level(level: int, *, sea: bool = False) -> list[int]:
    out = {k for pools in CREATURES_BY_FACTION_LEVEL.values() for k in pools[level - 1]}
    out |= {CREATURE_NAMES.index(n) for n, lvl in EXPANSION_LEVELS.items() if lvl == level}
    if not sea:
        out -= set(SEA_CREATURES)
    return sorted(out)


def creature_stats(b) -> dict:
    if b.creature_stats is None:
        b.creature_stats = load_creature_stats(b.game_dir)
    return b.creature_stats


def even_count(b, kind: int, count: float) -> int:
    """``count`` average creatures of its level turned into as strong a group
    of ``kind``: more peasants than squires, fewer black dragons than champions."""
    stats = creature_stats(b)
    one = stats.get(CREATURE_NAMES[kind])
    if one is None:
        return max(1, round(count))
    peers = [s["power"] for s in stats.values() if s["level"] == one["level"]]
    middle = math.exp(sum(map(math.log, peers)) / len(peers))
    return max(1, round(count * middle / one["power"]))


def by_game(b, army: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """``army`` as it is, or with blank numbers where the game is to draw them
    by the level the players choose.  Then only the number of groups can tell
    a large army from a small one."""
    if not b.rc.game_counts or not army:
        return army
    from .generator import GUARD_FORCE
    stats, kind = creature_stats(b), army[0][0]
    one = stats.get(CREATURE_NAMES[kind])
    if one is None or any(k != kind for k, _ in army):
        return [(k, 0) for k, _ in army]
    groups = round(sum(n for _, n in army) * one["exp"] / (4 * GUARD_FORCE[one["level"]]))
    return [(kind, 0)] * max(1, min(7, groups))


def strong_count(b, kind: int, power: float) -> int:
    """How many of ``kind`` make a group of this strength."""
    one = creature_stats(b).get(CREATURE_NAMES[kind])
    return max(1, round(power / one["power"])) if one else 1


def artifact_raw(tmpl) -> bytes | None:
    """A scroll needs a spell on it; other artifacts are used as they are."""
    return None if tmpl.artifact_id not in SCROLL_ARTIFACTS else tmpl.raw[:_head(tmpl.raw)]


def _head(raw: bytes) -> int:
    r = h4map.R(raw)
    r.pos = 13
    r.s16()
    r.u16()
    for _ in range(3):
        r.u16()
        r.s16()
    return r.pos


def with_spell(b, tmpl) -> bytes | None:
    head = artifact_raw(tmpl)
    if head is None:
        return None
    return head + p16(1) + pi32(b.rng.choice(SCROLL_SPELLS))


# ---------------------------------------------------------------------------
# keymaster sets
# ---------------------------------------------------------------------------
def free_colours(b) -> list[str]:
    tents = {t.major for t in b.cat.of_type("keymaster_tent")}
    return [c for c in KEY_COLOURS if c not in b.key_colours and c in tents]


def tent_of(b, colour: str):
    return next(t for t in b.cat.of_type("keymaster_tent") if t.major == colour)


def by_model(b, *types) -> dict:
    return {t.model.lower(): t for t in b.cat.of_type(*types)}


def border_guard_model(b, colour: str, evil: bool, along_y: bool):
    word = KEY_COLOURS[colour]
    models = by_model(b, "border_guard")
    side = "" if along_y else " r"
    names_ = [f"borderguard-bordergate.{'evil_guards.' if evil else 'b guard '}{word}{side}",
              f"borderguard-bordergate.b guard {word}{side}",
              f"borderguard-bordergate.b guard {word}"]
    return next((models[n] for n in names_ if n in models), None)


def gate_tasks(b, tent_zone, *, guard: bool) -> list[str]:
    """The allowed tasks: a guard is paid and leaves, a gate stays and only
    looks at what one has."""
    never = {"wealth", "stores"} if guard else {"toll", "goods"}
    kinds = [k for k in b.rc.gate_tasks if k not in never and (k != "hunt" or tent_zone is not None)]
    # Heroes who start this high would find the gate open, or never open it.
    return [k for k in kinds if k != "level" or b.rc.hero_level + 2 <= TOP_LEVEL] or kinds


def quest_task(b, tent_zone, *, guard: bool, tier: int = 2, other=None):
    """``(texts, condition, offer, price)`` of a grey gate or guard.

    ``other`` is the zone behind it when players come from there too: a hunt
    then has a band on either side, and each player needs to beat but one."""
    rng = b.rng
    lang = b.rc.language
    kinds = gate_tasks(b, tent_zone, guard=guard)
    rng.shuffle(kinds)
    bands = _hunts(b, tent_zone, other) if kinds[:1] == ["hunt"] else []
    if bands:
        t = names.quest_barrier_texts(lang, "hunt")
        won = [has_won(var) for var in bands]
        return t[:4], won[0] if len(won) == 1 else either(*won), t[4], []
    kind = next((k for k in kinds if k != "hunt"), None)
    if kind is None:
        return None
    if kind == "stores":
        what = rng.randint(1, 6)
        amount = rng.randrange(10, 31, 5) if what < 3 else rng.randint(5, 10)
        t = names.quest_barrier_texts(lang, "stores", amount, what)
        return t[:4], has_material(what, amount), t[4], []
    if kind in ("toll", "wealth"):
        amount = rng.randrange(3, 7 + 2 * tier) * 500 + 1000
        t = names.quest_barrier_texts(lang, "gold" if guard else "wealth", amount)
        return t[:4], has_material(0, amount), t[4], [take_material(0, amount)]
    if kind == "goods":
        what, amount = rng.choice((1, 2)), rng.randrange(10, 31, 5)
        t = names.quest_barrier_texts(lang, "goods", amount, what)
        return t[:4], has_material(what, amount), t[4], [take_material(what, amount)]
    # What the map can teach is known only once all monsters stand: see experience.fit_levels.
    level = max(rng.randint(4, 6 + 2 * tier), min(b.rc.hero_level + 2, len(TOTALS)))
    b.level_tasks.append((level, lambda n: [ps16(x) for x in names.quest_barrier_texts(lang, "level", n)[1:3]]))
    t = names.quest_barrier_texts(lang, "level", level)
    return t[:4], has_level(level), t[4], []


def _hunts(b, zone, other=None) -> list[str]:
    """The variables of a band in ``zone`` and of one in ``other``, if any."""
    spots = [(z, open_spot(b, z, guarded=True)) for z in (zone, other) if z is not None]
    if any(spot is None for _, spot in spots):
        return []
    return [_hunt(b, z, spot=spot)[0] for z, spot in spots]


def _hunt(b, zone, times: float = 1.0, spot=None) -> tuple[str, int, int] | None:
    """A band of creatures to beat somewhere in ``zone``, ``times`` the usual
    size: ``(variable it sets, creature, count)``.  The level chosen at the
    start changes the count, so no text may name it."""
    spot = spot or open_spot(b, zone, guarded=True)
    if spot is None:
        return None
    b.var_index += 1
    var = f"H4GenHunt{b.var_index}"
    level = b.rng.choice((2, 3))
    kind = b.rng.choice(creatures_of_level(level))
    count = max(2, even_count(b, kind, {2: 28, 3: 13}[level] * times * max(0.5, b.rc.monster_strength)))
    stacks = [(kind, 0)] * (3 if times > 1 else 2) if b.rc.game_counts else [(kind, count)]
    raw = make_mission_guard(spot[0], spot[1], zone.level, stacks, var,
                             won_text=names.find_texts(b.rc.language)["band"])
    b.occ.put_raw(raw, "__army__", "quest band", spot[0], spot[1], zone.level,
                  blocking=False, keep=True)
    b.guard_spots.append((spot[0], spot[1], zone.level))
    return var, kind, count


def open_spot(b, zone, *, guarded: bool = False, spacing: int = 1):
    """A free single cell of ``zone`` that is linked to its paths."""
    w, occ, lv = b.world, b.occ, zone.level
    cells = list(b.zone_cells(zone))
    b.rng.shuffle(cells)
    for c in cells[:250]:
        if (not w.is_open(lv, c) or c in w.rim or c in occ.used[lv] or c in occ.keep[lv]
                or c in occ.blocked[lv] or not w.is_firm(lv, c)):
            continue
        if guarded and (b.safe_area(c, lv) or b.near_guard(c, lv)):
            continue
        if any((c[0] + dx, c[1] + dy) in occ.used[lv]
               for dx in range(-spacing, spacing + 1) for dy in range(-spacing, spacing + 1)):
            continue
        if b.link(zone, c):
            return c
    return None


# ---------------------------------------------------------------------------
# the sea
# ---------------------------------------------------------------------------
def water_bodies(w, min_size: int = 40) -> list[set]:
    """Seas and lakes of the surface; ships move diagonally too."""
    water = {c for c in w.cells if w.is_water(0, c)}
    out = []
    while water:
        start = water.pop()
        comp, stack = {start}, [start]
        while stack:
            c = stack.pop()
            for n in w.neighbours8(c):
                if n in water:
                    water.discard(n)
                    comp.add(n)
                    stack.append(n)
        if len(comp) >= min_size:
            out.append(comp)
    out.sort(key=len, reverse=True)
    return out


def straits(b, body: set, lo: int, hi: int) -> list[tuple]:
    """Straight stretches of ``lo``..``hi`` water cells with free land at both
    ends: ``(axis, [cells])``; axis 0 runs along x, 1 along y."""
    w, occ = b.world, b.occ
    out = []
    for axis, (dx, dy) in enumerate(((1, 0), (0, 1))):
        for c in body:
            p = (c[0] - dx, c[1] - dy)
            if p in body or not w.is_open(0, p):
                continue
            run = [c]
            while len(run) <= hi:
                n = (run[-1][0] + dx, run[-1][1] + dy)
                if n not in body:
                    break
                run.append(n)
            end = (run[-1][0] + dx, run[-1][1] + dy)
            if lo <= len(run) <= hi and w.is_open(0, end) and not any(q in occ.used[0] for q in run):
                out.append((axis, run))
    b.rng.shuffle(out)
    return out


def _cut(w, body: set, line: list, axis: int):
    """The smaller part of ``body`` that a barrier on ``line`` closes off."""
    wall = set(line)
    dx, dy = (0, 1) if axis == 0 else (1, 0)
    mid = line[len(line) // 2]
    a, c = (mid[0] + dx, mid[1] + dy), (mid[0] - dx, mid[1] - dy)
    if a not in body or c not in body:
        return None

    def flood(start, stop):
        seen, stack = {start}, [start]
        while stack:
            q = stack.pop()
            for n in w.neighbours8(q):
                if n in body and n not in wall and n not in seen:
                    if n == stop:
                        return None
                    seen.add(n)
                    stack.append(n)
        return seen
    one = flood(a, c)
    if one is None:
        return None
    two = flood(c, a)
    return min(one, two, key=len) if two is not None else None


def water_outposts(b, zones, limit: int = 2) -> int:
    """Chains across a strait with a guard on them, closing off a bay.

    A coloured guard lets ships with the keymaster's password through; a grey
    one sets its own task.  A bay with a player's shore is never closed.
    """
    w, occ, rng = b.world, b.occ, b.rng
    chain = by_model(b, "chain")
    guards = by_model(b, "border_guard", "quest_guard")
    made = 0
    pre = "borderguard-bordergate."
    for body in water_bodies(w, 120)[:3]:
        for axis, run in straits(b, body, 3, 12)[:140]:
            if made >= limit:
                return made
            bay = _cut(w, body, run, axis)
            if bay is None or len(bay) < 18 or len(bay) > len(body) * 0.45:
                continue
            shore = {w.zone_of[0].get(n) for c in bay for n in w.neighbours8(c)
                     if w.is_open(0, n)}
            if any(i is not None and w.zones[i].kind == "player" for i in shore):
                continue
            if any(c in occ.used[0] or c in occ.keep[0] for c in run):
                continue
            # Ships have to get in, and something has to wait for them there.
            room = max(seas(bay), key=len, default=set()) & bay
            if len(room) < 16:
                continue
            outer = body - bay - set(run)
            colours = free_colours(b) if "key" in b.rc.passage_kinds else []
            tasks = "quest" in b.rc.passage_kinds and gate_tasks(b, None, guard=True)
            quest = tasks and rng.random() < 0.35
            tent_zones = [z for z in zones if z.kind == "neutral" and z.cells and
                          (z.index not in shore or b.rc.water != "islands") and
                          (b.rc.water != "islands" or any(n in outer for c in z.cells
                                                          for n in w.neighbours8(c)))]
            if not tent_zones:
                continue
            goods = _bay_treasure(b, room, run)
            if not goods:
                continue
            tent = None
            if not quest and colours:
                colour = rng.choice(colours)
                tmpl = guards.get(f"{pre}b guard {KEY_COLOURS[colour]} water")
                tent = b.place(tent_of(b, colour), rng.choice(tent_zones), guarded=True)
                if tmpl is None or tent is None:
                    for p in (*goods, *([tent] if tent is not None else ())):
                        b.remove(p)
                    continue
                b.guard(tent, 3)
                b.key_colours.append(colour)
                raw = None
            elif tasks and "miscellaneous.quest guard water" in guards:
                tmpl = guards["miscellaneous.quest guard water"]
                raw = make_quest_barrier(tmpl, *quest_task(b, None, guard=True))
            else:
                for p in goods:
                    b.remove(p)
                continue
            # Posts on both shores, chain links between them, the guard on
            # the middle link.
            side = "" if axis == 0 else " r"
            first, last = ("post ul", "post dl") if axis == 0 else ("post ur", "post dr")
            mid = len(run) // 2
            for i, c in enumerate(run):
                if i == mid:
                    occ.put(tmpl, c[0], c[1], 0, None, raw=raw)
                    continue
                part = first if i == 0 else last if i == len(run) - 1 else \
                    f"chain{side}{'2' if i % 2 else ''}"
                piece = chain[pre + part] if pre + part in chain else chain[pre + "chain" + side]
                occ.put(piece, c[0], c[1], 0, None)
            dx, dy = (0, 1) if axis == 0 else (1, 0)
            for s in (-1, 1):
                for k in (1, 2):
                    occ.keep[0].add((run[mid][0] + s * k * dx, run[mid][1] + s * k * dy))
            b.closed_water |= bay
            made += 1
            break
    return made


def more_tents(b, zones) -> int:
    """Now and then a keymaster has two, three or four tents, far apart."""
    rng, w, made = b.rng, b.world, 0
    land = [z for z in zones if z.cells and z.kind == "neutral"]
    for colour in b.key_colours if land else ():
        for _ in range(rng.choices((0, 1, 2, 3), (40, 30, 20, 10))[0]):
            tents = [p for p in b.occ.objects if p.type == "keymaster_tent"
                     and p.model == tent_of(b, colour).model]
            if len(tents) >= 4:
                break
            tent = b.place(tent_of(b, colour), rng.choice(land), guarded=True)
            if tent is None:
                continue
            if _by_home(b, tent) or any(w.tile_distance((p.x, p.y), (tent.x, tent.y)) < 25 for p in tents):
                b.remove(tent)         # no use to have it next to another, or by one home only
                continue
            b.guard(tent, 3)
            made += 1
    return made


def _bay_treasure(b, bay: set, run: list) -> list:
    """What waits in a closed bay, one thing of them worth the trouble; nothing
    at all where there is no room for three."""
    rng = b.rng
    pool = [t for t in b.cat.of_type("treasure", "flotsam", "shipwreck_survivor")
            if is_water_model(t)]
    banks = [t for t in b.cat.of_type("creature_bank") if is_water_model(t)
             and "shipwreck" not in t.model.lower()]
    prize = [t for t in pool if t.type == "shipwreck_survivor"]
    # Nothing right behind the gate, where it would close the way in.
    cells = sorted(c for c in bay if all(max(abs(c[0] - x), abs(c[1] - y)) > 1 for x, y in run))
    out = []

    def lay(some: list) -> None:
        p = b.occ.place_in(rng.choice(some), cells, 0, water=True, spacing=1) if some else None
        if p:
            out.append(p)
    if len(bay) >= 40:
        lay(banks)
    lay(prize or pool)
    for _ in range(max(2, min(7, len(bay) // 18))):
        lay(pool)
    if len(out) < 3:
        for p in out:
            b.remove(p)
        return []
    return out


# Who sails besides pirates, by the faction whose boat it is: weak, middling
# and strong crews.  All of them walk: nobody with wings needs a ship.
CREWS = {
    "life": (("squire", "crossbowman"), ("pikeman",), ("crusader",)),
    "order": (("halfling", "dwarf"), ("mage",), ("naga",)),
    "death": (("skeleton", "zombie"), ("mummy",), ("vampire",)),
    "chaos": (("bandit", "orc"), ("medusa", "minotaur", "troll"), ("goblin knight",)),
    "nature": (("leprechaun",), ("elf", "satyr"), ("water elemental",)),
    "might": (("berserker", "centaur"), ("nomad",), ("cyclops", "ogre mage")),
}


def ship_crew(rng, level: int) -> list[str]:
    """Pirates mostly, now and then somebody else, or both on one ship."""
    others = rng.choice(CREWS[rng.choice(sorted(CREWS))][level - 1])
    kind = rng.choices(("pirates", "others", "both"), (60, 25, 15 if level > 1 else 0))[0]
    return {"pirates": ["pirate"], "others": [others], "both": ["pirate", others]}[kind]


def sea_army(b, cell, level: int = 1) -> None:
    """Sailors and sea creatures lying in wait on the water."""
    rng = b.rng
    kind = rng.choice({1: ("ship",), 2: ("mermaid", "ship"),
                       3: ("mermaid", "ship", "sea monster", "sea monster")}[level])
    crew = ship_crew(rng, level) if kind == "ship" else [kind]
    # As strong as 8, 22 or 42 mermaids together, whoever they are.
    stats = creature_stats(b)
    size = {1: 8, 2: 22, 3: 42}[level] * stats["mermaid"]["power"] * b.rc.monster_strength / len(crew)
    stacks = [(CREATURE_NAMES.index(name), 0 if b.rc.game_counts else
               max(1, round(size / stats[name]["power"] * rng.uniform(0.67, 1.33)))) for name in crew]
    raw = make_army_object(cell[0], cell[1], 0, NEUTRAL, stacks, boat=boat_for([k for k, _ in stacks]))
    b.occ.put_raw(raw, "__army__", "sea monsters", cell[0], cell[1], 0, blocking=False, keep=True)
    b.guard_spots.append((cell[0], cell[1], 0))


def sea_guard(b, pieces: list) -> bool:
    """Somebody lies in wait beside sea treasure: the better the find, the
    stronger.  Of a hoard, next to as many pieces of it as possible."""
    w, occ = b.world, b.occ
    worth = sum(SEA_WORTH.get(p.type, 0) for p in pieces)
    level = b.rng.choices((1, 2, 3), next(odds for least, odds in SEA_ODDS if worth >= least))[0]
    spots = Counter(c for p in pieces for q in p.cells for c in w.neighbours8(q)
                    if w.is_water(0, c) and c not in w.rim and c not in occ.used[0]
                    and c not in occ.blocked[0] and not b.safe_area(c, 0))
    if not spots:
        return False
    ways = {p.access for p in pieces}
    most = max(spots.values())
    best = sorted(c for c, n in spots.items() if n == most)
    sea_army(b, b.rng.choice([c for c in best if c in ways] or best), level)
    return True


def sea_find(b, spots: list, wide: bool, guarded: bool = True) -> list:
    """One thing afloat, or now and then a hoard of flotsam, chests and a
    castaway close together, as on the original maps.  Hoards lie on ``wide``
    water alone and never by a start, where nobody could guard them."""
    occ, rng = b.occ, b.rng
    pool = {}
    for t in b.cat.of_type(*SEA_FINDS):
        if is_water_model(t):
            pool.setdefault(t.type, []).append(t)

    def lay(types, **where):
        types = [t for t in types if t in pool]
        if not types:
            return None
        type_ = rng.choices(types, [SEA_FINDS[t] for t in types])[0]
        looks = [t for t in pool[type_] if t.model not in {p.model for p in found}] or pool[type_]
        return occ.place_in(rng.choice(looks), spots, 0, water=True, **where)

    found: list = []
    size = rng.choices((1, 2, 3, 4, 5), HOARDS)[0] if wide else 1
    first = lay(SEA_WORTH if size > 1 else SEA_FINDS)
    if first is None:
        return found
    found.append(first)
    for _ in range(0 if b.safe_area((first.x, first.y), 0) else size - 1):
        types = [t for t in SEA_WORTH if t != "shipwreck_survivor" or all(p.type != t for p in found)]
        p = lay(types, near=(first.x, first.y), min_dist=1, max_dist=2, spacing=0)
        if p:
            found.append(p)
    chance = (SEA_GUARDED.get(first.type, 0) if guarded else 0) if len(found) == 1 else HOARD_GUARDED[len(found)]
    if wide and rng.random() < chance:
        sea_guard(b, found)
    return found


def patrols(b, sea: set) -> None:
    """Ships and beasts out on the open sea, well apart and far from the starts."""
    w, occ, rng = b.world, b.occ, b.rng
    spots = [c for c in sorted(sea) if c not in w.rim and c not in occ.used[0] and c not in occ.blocked[0] and c not in occ.keep[0]
             and not b.safe_area(c, 0) and all(n in sea for n in w.neighbours8(c))]
    rng.shuffle(spots)
    for _ in range(min(5, len(sea) // 700)):
        spot = next((c for c in spots if all(lv or w.tile_distance(c, (x, y)) >= 9
                                             for x, y, lv in b.guard_spots)), None)
        if spot is None:
            return
        sea_army(b, spot, rng.choice((1, 2, 2, 3)))


def fill_sea(b, zones) -> None:
    """Treasure, banks, dwellings, whirlpools and beasts on open water."""
    w, occ, rng = b.world, b.occ, b.rng
    bodies = water_bodies(w)
    if not bodies:
        return
    sea = bodies[0] - b.closed_water
    size = len(sea)
    cells = sorted(sea)
    water = {}
    for t in b.cat.of_type("creature_bank", "creature_dwelling", "cartographer",
                           "port", "whirlpool"):
        if is_water_model(t):
            water.setdefault(t.type, []).append(t)

    def put(type_, spacing=2):
        pool = water.get(type_)
        return occ.place_in(rng.choice(pool), cells, 0, water=True, spacing=spacing) if pool else None

    # A wide sea always has a pair of whirlpools, well apart.
    for _ in range(8 if size >= 500 else 0):
        first, second = put("whirlpool"), put("whirlpool")
        if first and second and w.tile_distance((first.x, first.y), (second.x, second.y)) >= 12:
            break
        for p in (first, second):
            if p:
                b.remove(p)
    if size >= 300:
        for type_, chance in (("cartographer", 0.5), ("port", 0.35), ("creature_dwelling", 0.55)):
            if rng.random() < chance:
                p = put(type_)
                if p and type_ == "creature_dwelling" and p.access:
                    sea_army(b, p.access, 1)
    for _ in range(min(5, size // 700 + (rng.random() < 0.6))):
        bank = rng.choice(water["creature_bank"]) if water.get("creature_bank") else None
        if bank is None:
            break
        if "shipwreck" in bank.model.lower():
            _shipwreck(b, bank, sea)
        else:
            occ.place_in(bank, cells, 0, water=True)
    for body in bodies:
        spots = sorted(body - b.closed_water)
        for _ in range(max(1, len(spots) // 450)):
            sea_find(b, spots, len(body) >= 150)
    # Nobody sails half a sea and finds nothing.
    for body in bodies:
        near = within(w, body & occ.used[0], 13)
        open_water = sorted(body - b.closed_water)
        for c in rng.sample(open_water, len(open_water)):
            if c in near:
                continue
            around = [q for q in open_water if w.tile_distance(c, q) <= 3]
            found = sea_find(b, around, len(body) >= 150, guarded=False)
            near |= within(w, [q for p in found for q in p.cells] or [c], 13)
    if size >= 300:
        if b.rc.hire_kinds:
            _houseboat(b, cells, True)
        if b.rc.mission_huts and rng.random() < 0.6:
            _houseboat(b, cells, False)
    patrols(b, sea)


# How often somebody lies in wait beside each.
SEA_GUARDED = {"treasure": 0.6, "shipwreck_survivor": 0.4, "flotsam": 0.3}
# About as often as on the original maps, where flotsam, the wood and gold of
# the sea, is the commonest and bottles are rare.
SEA_FINDS = {"flotsam": 10, "treasure": 5, "shipwreck_survivor": 2.5, "buoy": 3, "dolphin_school": 3,
             "oyster": 2.5, "ocean_bottle": 0.6}
SEA_WORTH = {"flotsam": 1, "treasure": 2, "shipwreck_survivor": 3}
# Chances of a weak, middling and strong guard, by the least worth they apply to.
SEA_ODDS = ((4, (0, 60, 40)), (3, (5, 70, 25)), (2, (20, 55, 25)), (0, (60, 40, 0)))
HOARDS = 78, 11, 6, 3, 2        # chances of one to five things together
HOARD_GUARDED = {2: 0.5, 3: 0.65, 4: 0.85, 5: 1}


def _shipwreck(b, tmpl, sea: set):
    """A wreck run aground: the raised bow rests on the shore, the side where
    the waves break and the way in are in the water.  Without such a shore it
    drifts on the open sea, like most wrecks in the original maps."""
    w, occ = b.world, b.occ
    s = b.k.shape(tmpl.model)
    # Seen on the screen, +x runs down-left and +y down-right.  The bow of the
    # short wreck points right, that of the long one up-left.
    if s.height > s.width:
        dry = ((0, -1), (1, -1))
        wet = ((-1, 0), (-1, 1), (-1, 2), (0, 2), (0, 3), (1, 1), (1, 2), (-1, 3), (1, 3))
    else:
        dry = ((-1, 0), (-1, 1))
        wet = ((0, -1), (1, -1), (1, 0), (1, 1), (2, 0), (2, -1), (1, -2), (2, -2), (0, -2))
    near = [(dx, dy) for dx in range(-2, s.width + 2) for dy in range(-2, s.height + 2)]

    def at(c, cells):
        return [(c[0] + dx, c[1] + dy) for dx, dy in cells]

    def ashore(c) -> bool:
        return (all(w.is_open(0, q) and q not in occ.used[0] for q in at(c, dry))
                and all(q in w.cell_set and w.is_water(0, q) for q in at(c, wet)))

    cells = sorted(sea)
    spots = [c for c in cells if ashore(c)]
    b.rng.shuffle(spots)
    adrift = [c for c in cells if all(q in w.cell_set and w.is_water(0, q) for q in at(c, near))]
    b.rng.shuffle(adrift)
    for c in spots[:300] + adrift[:100]:
        acc = occ.fits(tmpl, c[0], c[1], 0, water=True)
        if acc is not None:
            return occ.put(tmpl, c[0], c[1], 0, acc)
    return None


# Tasks of the other huts, as on the original maps, and how often each comes.
MISSIONS = {"fight": 10, "hunt": 3, "creatures": 3, "find": 3, "tribute": 2, "goods": 2, "level": 1, "skill": 1}


def _costs(b) -> dict:
    if b.creature_costs is None:
        b.creature_costs = load_creature_costs(b.game_dir)
    return b.creature_costs


def _hut_artifacts(b, level: str) -> dict:
    return {t.artifact_id: t for t in b.cat.of_type("artifact")
            if t.artifact_id is not None and t.artifact_id not in SCROLL_ARTIFACTS
            and t.major != "grail" and (t.artifact_level or "").lower() == level}


def _recruits(b) -> list[int]:
    """Creatures of the first three levels with a dwelling on this map."""
    from .generator import DWELLING_NAME_FIX
    models = {p.model for p in b.occ.objects if p.type == "creature_dwelling"}
    out = set()
    for t in b.cat.of_type("creature_dwelling"):
        if t.model in models:
            name = (t.major or "").replace("_dwelling", "").replace("_", " ")
            name = DWELLING_NAME_FIX.get(name, name)
            if name in CREATURE_NAMES and creature_stats(b).get(name, {}).get("level", 9) <= 3:
                out.add(CREATURE_NAMES.index(name))
    return sorted(out - set(SEA_CREATURES))


def _task_prize(b, hut: str, value: float, *, bar: str = "") -> tuple[list[bytes], str, bool] | None:
    """``(actions, words, for a hero only)``: one kind of reward worth
    ``value`` gold, every kind equally likely, but for what was
    paid, ``bar``: nobody pays gold for gold, nor goods for goods."""
    rng, lang = b.rng, b.rc.language
    value = max(8000, min(40000, value))
    pool = _hut_artifacts(b, "relic" if value >= 16000 else "major")
    # Only strong captives are a reward for a task: weak ones would be a crowd.
    strong = sorted(p for _, p in MISSION_HUTS[hut]["fights"] if creature_stats(b)[p]["level"] >= 3)
    kinds = [k for k in _hut_choice(b, b.rc.hut_rewards)
             if k != bar and (bar != "gold" or k != "choice") and (pool or k != "artifact") and (strong or k != "units")]
    if not kinds:
        return None
    kind = rng.choice(kinds)
    b.hut_holds = {kind}
    if kind == "choice":
        gold = round(value / 500) * 500
        exp = _choice_exp(gold)
        words = f"{gold} sztuk złota albo {exp} punktów doświadczenia" if lang == "pl" else f"{gold} gold or {exp} experience"
        return [choice(names.choice_text(lang, "", gold, exp), [_action_give_material(1, [gold])],
                       [_action_inc_exp(4, exp)])], words, True
    if kind == "artifact":
        t = pool[rng.choice(sorted(pool))]
        return [_action_give_artifact(1, [t.artifact_id])], b.artifact_name(t), False
    if kind == "resources":
        goods = some_goods(value, rng)
        return [_action_give_material(1, goods)], names.cost_text(lang, dict(enumerate(goods))), False
    if kind == "gold":
        amount = round(value / 500) * 500
        return [_action_give_material(1, [amount])], names.cost_text(lang, {0: amount}), False
    if kind == "experience":
        amount = min(25000, round(value / 500) * 500)
        words = f"{amount} punktów doświadczenia" if lang == "pl" else f"{amount} experience"
        return [_action_inc_exp(4, amount)], words, True
    if kind in HERO_REWARDS:
        bonus = hero_bonus(kind, value, rng)
        return [give_hero_bonus(bonus)], names.bonus_text(lang, bonus), True
    price = {p: PRICES.get(p, _costs(b)[p][1]).get(0, 2500) for p in strong}
    name = pick_outsiders(rng, [p for p in strong if price[p] <= value * 1.2]
                          or [min(price, key=price.get)])
    count, creature = max(1, round(value / price[name])), CREATURE_NAMES.index(name)
    return ([_action_give_creature(0, creature, count)],
            creatures_label(creature, lang, count), False)


def task_hut(b, tmpl, zone, kind: str) -> bytes | None:
    """A hut that wants creatures, supplies, a band beaten or a skilled hero."""
    rng, lang = b.rng, b.rc.language
    price, bar = [], ""
    if kind == "hunt":
        band = _hunt(b, zone, 2.5)
        if band is None:
            return None
        var, creature, count = band
        condition, what = has_won(var), creatures_label(creature, lang)
        value = 2.5 * count * creature_stats(b)[CREATURE_NAMES[creature]]["exp"]
    elif kind == "find":
        lost = _lost_artifact(b, zone)
        if lost is None:
            return None
        condition, price = has_artifact(lost.artifact_id), [take_artifact(lost.artifact_id)]
        what, value = b.artifact_name(lost), rng.randrange(12000, 20001, 2000)
    elif kind == "creatures":
        recruits = [] if b.rc.single_hero else _recruits(b)
        if not recruits:
            return None
        creature = rng.choice(recruits)
        growth, cost = _costs(b)[CREATURE_NAMES[creature]]
        weeks = {1: (6, 9), 2: (4, 7), 3: (3, 5)}[creature_stats(b)[CREATURE_NAMES[creature]]["level"]]
        count = growth * rng.randint(*weeks)
        condition, price = has_creatures(creature, count), [take_creatures(creature, count)]
        what = creatures_label(creature, lang, count)
        value = 2 * count * cost.get(0, 0)
    elif kind in ("tribute", "goods"):
        bar = "gold" if kind == "tribute" else "resources"
        material = 0 if bar == "gold" else rng.choice((rng.randint(1, 2), rng.randint(3, 6)))
        amount = (rng.randrange(10000, 25001, 2500) if material == 0 else
                  rng.randrange(40, 81, 10) if material < 3 else rng.randrange(20, 41, 5))
        condition, price = has_material(material, amount), [take_material(material, amount)]
        what = names.cost_text(lang, {material: amount})
        value = amount * GOODS_VALUE[material]
    elif kind == "skill":
        # One that the heroes of every town in the game can learn.
        known = [KNOWN[f] for f in b.factions] or [("tactics",)]
        skill = rng.choice([s for s in SKILLS if all(s in k for k in known)])
        rank = 2 if b.rc.hero_level < 8 else 3
        condition, what = has_skill(SKILLS.index(skill), rank), names.skill_text(lang, skill, rank)
        value = 7000 * rank
    else:
        if b.rc.hero_level + 4 > TOP_LEVEL:
            return None                # the next levels take longer than the game lasts
        level = max(rng.randint(10, 16), b.rc.hero_level + 4)
        condition, what, value = has_level(level), str(level), 1000 * level
    prize = _task_prize(b, mission_hut_kind(tmpl.model), value, bar=bar)
    if prize is None:
        return None
    rewards, words, hero = prize
    if hero or kind in ("creatures", "find"):
        # Someone must be left to be rewarded once the creatures are gone.
        condition = both(condition, has_hero())
    texts = names.task_texts(lang, kind, what, words)
    if kind == "level":
        b.level_tasks.append((level, lambda n: [ps16(names.task_texts(lang, kind, str(n), words)["task"])]))
    b.var_index += 1
    return make_service_hut(tmpl, 0, 0, 0, texts["title"], task_visit(
        f"H4GenTask{b.var_index}", condition, price, rewards, texts,
        # The other tasks speak of a hero themselves.
        names.hero_only(lang) if hero and kind in ("hunt", "tribute", "goods") else ""))


def _lost_artifact(b, zone):
    """Lay a guarded artifact in ``zone`` for a hut to ask for: one that is
    nowhere else on the map."""
    here = {p.model for p in b.occ.objects if p.type == "artifact"}
    pool = {i: t for level in ("treasure", "minor") for i, t in _hut_artifacts(b, level).items()
            if t.model not in here}
    if not pool:
        return None
    tmpl = pool[b.rng.choice(sorted(pool))]
    p = b.place(tmpl, zone, guarded=True)
    if p is None:
        return None
    b.guard(p, 3)
    return tmpl


def _hut_choice(b, allowed) -> list[str]:
    """What is allowed and not yet in another hut of the same player."""
    return [k for k in allowed if k not in b.hut_seen]


def mission_hut(b, tmpl, zone=None) -> bytes | None:
    """A mission of an allowed kind: guards inside who keep something, or a
    task from ``zone``.  Nothing if no allowed kind works here."""
    left = {k: w for k, w in MISSIONS.items() if k in _hut_choice(b, b.rc.hut_kinds)
            and (k == "fight" or zone is not None)}
    while left:
        kind = b.rng.choices(list(left), list(left.values()))[0]
        raw = fight_hut(b, tmpl) if kind == "fight" else task_hut(b, tmpl, zone, kind)
        if raw is not None:
            b.hut_holds.add(kind)
            return raw
        del left[kind]
    return None


def _choice_exp(gold: int) -> int:
    """The experience one may take instead of the gold."""
    return min(20000, gold * 3 // 4 // 50 * 50)


def _pay(b, lead: str, kind: str, value, spare: int = 3000) -> list[bytes]:
    """Say after ``lead`` what one gets, and give it.  What only a hero can
    take turns to ``spare`` gold for an army without one."""
    lang = b.rc.language
    if kind in ("exp", "bonus"):
        words = (names.bonus_text(lang, value) if kind == "bonus" else
                 f"{value} punktów doświadczenia" if lang == "pl" else f"{value} experience")
        give = give_hero_bonus(value) if kind == "bonus" else _action_inc_exp(4, value)
        return [_if(has_hero(), [_action_text(names.gain_text(lang, lead, words)), give],
                    _pay(b, lead, "gold", spare))]
    if kind == "choice":
        exp = _choice_exp(value)
        ask = names.choice_text(lang, lead, value, exp)
        return [_if(has_hero(), [choice(ask, [_action_give_material(1, [value])], [_action_inc_exp(4, exp)])],
                    _pay(b, lead, "gold", value))]
    if kind == "artifact":
        words = b.artifact_name(next(t for t in b.cat.of_type("artifact") if t.artifact_id == value))
        give = _action_give_artifact(1, [value])
    elif kind == "troops":
        words, give = creatures_label(value[0], lang, value[1]), _action_give_creature(0, *value)
    else:
        goods = [value] if kind == "gold" else value
        words, give = names.cost_text(lang, dict(enumerate(goods))), _action_give_material(1, goods)
    return [_action_text(names.gain_text(lang, lead, words)), give]


def fight_hut(b, tmpl) -> bytes | None:
    """Guards inside who keep something."""
    rng, lang = b.rng, b.rc.language
    # Nobody fights bandits for peasants who can be hired next door.
    hired = any((p.model or "").lower() == "creature generators.hovel" for p in b.occ.objects)
    fight = mission_guard_army(mission_hut_kind(tmpl.model), b.rc.monster_strength, rng,
                               creature_stats(b), skip=("peasant",) if hired else ())
    if fight is None:
        return None
    army, prize, worth = fight
    artifacts = sorted(_hut_artifacts(
        b, "relic" if worth > 8000 else "major" if worth > 2000 else "minor"))
    categories = [k for k in _hut_choice(b, b.rc.hut_rewards) if artifacts or k != "artifact"]
    if not categories:
        return None
    category = rng.choice(categories)
    b.hut_holds = {category}
    # Counted even where the game counts the rest: the guards are always so much
    # stronger than what they keep, and that does not change with the game.
    guard = army[0][0]
    texts = names.mission_texts(lang, creatures_label(guard, lang),
                                creatures_label(guard, lang, sum(n for _, n in army)))
    gold = max(5000, min(40000, round(worth * 2.5 / 500) * 500))
    if category in HERO_REWARDS:
        what = "bonus", hero_bonus(category, worth * 2.5, rng)
    elif category == "artifact":
        what = "artifact", rng.choice(artifacts)
    elif category == "experience":
        what = "exp", max(2000, min(25000, round(worth / 100) * 100))
    elif category == "resources":
        what = "goods", some_goods(gold, rng)
    else:
        what = (category, gold) if category in ("gold", "choice") else ("troops", prize)
    rewards = _pay(b, texts["won"], *what)
    b.var_index += 1
    return make_service_hut(tmpl, 0, 0, 0, texts["title"], mission_visit(
        f"H4GenQuest{b.var_index}", army, rewards, texts,
        names.hero_only(lang) if what[0] in ("exp", "bonus", "choice") else ""))


def _houseboat(b, cells, hire: bool) -> None:
    tmpl = next((t for t in b.cat.of_type("seers_hut") if "houseboat" in t.model.lower()), None)
    if tmpl is None or not hire and "fight" not in b.rc.hut_kinds:
        return
    b.hut_seen = set()                     # shared by everyone who sails
    # Somewhere on the map somebody comes again: here, if not in a cave on land.
    if hire:
        kinds = b.rc.hire_kinds
        steady = "again" in kinds and ("once" not in kinds or not b.steady_hut or b.rng.random() < 0.5)
    raw = hire_hut(b, tmpl, steady=steady)[0] if hire else mission_hut(b, tmpl)
    if raw is None:
        return
    p = b.occ.place_in(tmpl, cells, 0, water=True, raw=raw)
    if p and p.access and hire:              # a mission has its guards inside
        sea_army(b, p.access, 2)


# ---------------------------------------------------------------------------
# creatures for hire
# ---------------------------------------------------------------------------
# Who is hired once comes at the plain price and in a group worth the way:
# between so many weeks of growth by level, much like what a fight in a hut gives.
HIRE_WEEKS = {1: (3, 5), 2: (2, 4), 3: (1.5, 3), 4: (1.5, 3)}


def hire_range(creature: str, costs: dict, stats: dict) -> tuple[int, int, int]:
    """``(fewest, most, days until the next group)``; 0 days when nobody comes after them."""
    if creature in STEADY_HIRES:
        count, days = STEADY_HIRES[creature]
        return count, count, days
    growth = costs.get(creature, (2, {}))[0]
    low, high = HIRE_WEEKS[stats.get(creature, {}).get("level", 4)]
    return math.ceil(growth * low), math.ceil(growth * high), 0


def hire_price(creature: str, count: int, costs: dict) -> dict[int, int]:
    """``{material: amount}`` for so many of them."""
    one = PRICES.get(creature, costs.get(creature, (2, {0: 2500}))[1])
    price = {kind: amount * count for kind, amount in one.items()}
    price[0] = round(price.get(0, 0) / 50) * 50
    return price


def hire_hut(b, tmpl, steady: bool = False) -> tuple[bytes, int]:
    """``(record, guard level)`` of a hut with somebody for hire: once, or
    ``steady``, again and again.  The latter live in two huts only and are shared
    by all, or one player alone would have them."""
    creature = b.rng.choice([c for c in hut_hires(mission_hut_kind(tmpl.model)) if (c in STEADY_HIRES) == steady])
    low, high, days = hire_range(creature, _costs(b), creature_stats(b))
    count = b.rng.randint(low, high)
    price = hire_price(creature, count, _costs(b))
    b.var_index += 1
    kind = CREATURE_NAMES.index(creature)
    lang = b.rc.language
    texts = names.dwelling_texts(lang, creatures_label(kind, lang), creatures_label(kind, lang, count),
                                 price, days)
    raw = make_service_hut(tmpl, 0, 0, 0, texts["title"],
                           dwelling_visit(f"H4GenHire{b.var_index}", kind, count, price, texts, days))
    return raw, min(3, creature_stats(b)[creature]["level"])


# ---------------------------------------------------------------------------
# shore buildings, ferries and bridges
# ---------------------------------------------------------------------------
def _free_land(b, c) -> bool:
    w, occ = b.world, b.occ
    return (w.is_open(0, c) and w.is_firm(0, c) and c not in occ.used[0] and c not in occ.keep[0]
            and c not in occ.blocked[0] and c not in w.border[0])


def _free_water(b, c) -> bool:
    w, occ = b.world, b.occ
    return (c in w.cell_set and w.is_water(0, c) and c not in occ.used[0]
            and c not in occ.keep[0] and c not in occ.blocked[0])


def _roomy(b, cells) -> bool:
    used = b.occ.used[0]
    return not any((x + dx, y + dy) in used for x, y in cells
                   for dx in (-1, 0, 1) for dy in (-1, 0, 1))


def shore_buildings(b, zones) -> None:
    """Mills with their wheel in the water and lighthouses by the sea."""
    rng, w = b.rng, b.world
    wheels = [t for t in b.cat.of_type("weekly_material_generator") if "water wheel" in t.model.lower()]
    lights = b.cat.of_type("lighthouse")
    land = [z for z in zones if z.cells and z.kind == "neutral"]
    rng.shuffle(land)
    left = {"wheel": rng.choice((1, 1, 2)), "light": 1 if rng.random() < 0.7 else 0}
    for z in land:
        coast = [c for c in z.cells if any(w.is_water(0, n) for n in w.neighbours8(c))]
        rng.shuffle(coast)
        if left["wheel"] and coast and wheels:
            left["wheel"] -= any(_mill(b, rng.choice(wheels), c, z) for c in coast[:200])
        if left["light"] and coast and lights:
            left["light"] -= any(_lighthouse(b, lights[0], c, z) for c in coast[:200])


def _mill(b, tmpl, c, zone) -> bool:
    """The wheel hangs on the +x side (on +y for the mirrored model)."""
    mirrored = tmpl.model.lower().endswith(" r")
    x, y = c
    cells = [(x + dx, y + dy) for dx in (0, 1) for dy in (0, 1)]
    wheel = [(x, y + 2), (x + 1, y + 2)] if mirrored else [(x + 2, y), (x + 2, y + 1)]
    doors = [(x + 2, y), (x + 2, y + 1)] if mirrored else [(x, y + 2), (x + 1, y + 2)]
    if not (all(_free_land(b, q) for q in cells) and all(_free_water(b, q) for q in wheel)
            and _roomy(b, cells)):
        return False
    for door in doors:
        if _free_land(b, door) and not b.safe_area(door, 0) and not b.near_guard(door, 0):
            p = b.occ.put(tmpl, x, y, 0, door, zone=zone.index)
            if b.link(zone, door):
                b.occ.keep[0].update(wheel)
                b.guard(p, 2)
                return True
            b.remove(p)
    return False


def _lighthouse(b, tmpl, c, zone) -> bool:
    if not _free_land(b, c):
        return False
    acc = b.occ.fits(tmpl, c[0], c[1], 0)
    if acc is None or b.safe_area(acc, 0):
        return False
    p = b.occ.put(tmpl, c[0], c[1], 0, acc, zone=zone.index)
    if b.link(zone, acc):
        return True
    b.remove(p)
    return False


def _land_zone(b, c):
    i = b.world.zone_of[0].get(c)
    z = b.world.zones[i] if i is not None else None
    return z if z is not None and z.kind == "neutral" else None


def ferries(b) -> int:
    """Two landings facing each other across the water.  A hero walks onto one
    from the land and comes off at the other."""
    w, occ, rng = b.world, b.occ, b.rng
    models = {t.major: t for t in b.cat.of_type("ferry")}
    pairs = {0: ("1", "3"), 1: ("2", "4")}
    done = set()
    for body in water_bodies(b.world):
        for axis, run in straits(b, body, 4, 34):
            if axis in done or rng.random() < 0.3:
                continue
            dx, dy = ((1, 0), (0, 1))[axis]
            a, z = (run[0][0] - dx, run[0][1] - dy), (run[-1][0] + dx, run[-1][1] + dy)
            in_a, in_z = (a[0] - dx, a[1] - dy), (z[0] + dx, z[1] + dy)
            za, zz = _land_zone(b, in_a), _land_zone(b, in_z)
            if za is None or zz is None or set(run) & b.closed_water:
                continue
            spots = [a, z, in_a, in_z]
            if not all(_free_land(b, q) for q in spots) or not _roomy(b, spots):
                continue
            if not (_free_water(b, run[0]) and _free_water(b, run[-1])):
                continue
            # Where a bridge leads across, nobody needs a boat as well.
            if any(w.tile_distance(c, q) < 30 for c in b.bridges for q in (in_a, in_z)):
                continue
            if not _far_on_foot(b, in_a, in_z, len(run) + 6):
                continue
            first = occ.put(models[pairs[axis][0]], a[0], a[1], 0, in_a, zone=za.index)
            second = occ.put(models[pairs[axis][1]], run[-1][0], run[-1][1], 0, in_z, zone=zz.index)
            if not (b.link(za, in_a) and b.link(zz, in_z)):
                b.remove(second)
                b.remove(first)
                continue
            if za is not zz and not b.near_guard(in_a, 0):
                b.guard(first, 2)
            done.add(axis)
            if len(done) == 2:
                return 2
    return len(done)


def _far_on_foot(b, a, z, steps: int) -> bool:
    """Whether the walk from ``a`` to ``z`` by land is longer than ``steps``."""
    w = b.world
    seen, front = {a}, [a]
    for _ in range(steps):
        ahead = []
        for c in front:
            for n in w.neighbours8(c):
                # Zone borders grow over with mountains and forest later.
                if (n not in seen and w.is_open(0, n) and n not in b.occ.blocked[0]
                        and n not in w.border[0]):
                    if n == z:
                        return False
                    seen.add(n)
                    ahead.append(n)
        front = ahead
    return True


def bridges(b, limit: int = 2) -> int:
    """Wooden bridges over narrow water and stone ones over wider water."""
    w, occ, rng = b.world, b.occ, b.rng
    m = by_model(b, "bridge")
    pre = "movement modifiers.bridge."
    made = 0
    for body in water_bodies(w, 12):
        for axis, run in straits(b, body, 2, 8)[:200]:
            if made >= limit:
                return made
            dx, dy = ((1, 0), (0, 1))[axis]
            n = len(run)
            a, z = (run[0][0] - dx, run[0][1] - dy), (run[-1][0] + dx, run[-1][1] + dy)
            wood = n == 2
            in_a = a if wood else (a[0] - dx, a[1] - dy)
            in_z = z if wood else (z[0] + dx, z[1] + dy)
            za, zz = _land_zone(b, in_a), _land_zone(b, in_z)
            ends = {a, z, in_a, in_z}
            if (za is None or zz is None or not all(_free_land(b, q) for q in ends)
                    or not all(_free_water(b, q) for q in run) or not _roomy(b, list(ends) + run)):
                continue
            # A bridge never splits a sea that ships use.
            part = _cut(w, body, run, axis)
            if part is not None and len(part) > 60:
                continue
            if za is not zz and (b.near_guard(in_a, 0) or b.safe_area(in_a, 0)):
                continue
            # Pointless where the shore is as good a way round.
            if not _far_on_foot(b, in_a, in_z, n + 9):
                continue
            if wood:
                parts = [(m[pre + ("wood.l" if axis == 0 else "wood.r")], run[0])]
            else:
                evil = w.terrain[0][in_a][0] in EVIL_GROUND
                if evil:
                    low, high, spans = (("evil.ramp 3", "evil.ramp 1", ("evil.piece 1", "evil.center 1"))
                                        if axis == 0 else
                                        ("evil.ramp 4", "evil.ramp 2", ("evil.piece 2", "evil.center 2")))
                elif axis == 0:
                    low, high, spans = "ramp 2", "ramp 4", ("bridge  2", "bridge 2a")
                else:
                    low, high, spans = "ramp 3", "ramp 1", ("bridge 1", "bridge 1a")
                parts = [(m[pre + low], a), (m[pre + high], run[-1])]
                parts += [(m[pre + spans[i % 2]], c) for i, c in enumerate(run[1:-1])]
            placed = []
            for tmpl, c in parts:
                p = occ.put(tmpl, c[0], c[1], 0, None, zone=za.index)
                occ.blocked[0] -= set(p.blocked)      # walked over, not round
                p.blocked = []
                placed.append(p)
            if not (b.link(za, in_a) and b.link(zz, in_z)):
                for p in placed:
                    b.remove(p)
                continue
            occ.keep[0].update((in_a, in_z))
            b.bridges += [in_a, in_z]
            if za is not zz:
                b.guard(None, 2, cell=(in_a[0], in_a[1], 0))
            made += 1
            break
    return made


# ---------------------------------------------------------------------------
# things on land
# ---------------------------------------------------------------------------
def magi(b, zones) -> None:
    """A hut of the magi with two or three eyes of its colour, or nothing."""
    rng = b.rng
    neutral = [z for z in zones if z.kind == "neutral" and z.cells]
    if not neutral or rng.random() > 0.6:
        return
    huts = {t.major: t for t in b.cat.of_type("hut_of_the_magi")}
    eyes = {t.major: t for t in b.cat.of_type("eye_of_the_magi")}
    colours = sorted(set(huts) & set(eyes))
    if not colours:
        return
    colour = rng.choice(colours)
    placed = []
    for _ in range(rng.choice((2, 3))):
        p = b.place(eyes[colour], rng.choice(neutral))
        if p:
            placed.append(p)
    hut = b.place(huts[colour], rng.choice(neutral), guarded=True) if placed else None
    if hut is None:
        for p in placed:
            b.remove(p)
        return
    b.guard(hut, 2)


def victory_flags(b, player_zone) -> None:
    """A flag lifts the morale of one colour: every player gets one, or none."""
    if b.rng.random() > 0.35:
        return
    words = {0: "red", 1: "blue", 2: "green", 3: "orange", 4: "purple", 5: "teal"}
    flags = {t.major: t for t in b.cat.of_type("victory_flag")}
    placed = []
    for colour, zone in player_zone.items():
        p = b.place(flags.get(words[colour]), zone, near=zone.core, min_dist=4, max_dist=20)
        if p is None:
            for q in placed:
                b.remove(q)
            return
        placed.append(p)


def finds(b, zones) -> None:
    """Pandora's boxes and hidden events, as many of the one as of the other."""
    rng, lang = b.rng, b.rc.language
    texts = names.find_texts(lang)
    neutral = [z for z in zones if z.cells and z.kind == "neutral"]
    if not neutral:
        return

    def some() -> int:
        return (rng.choice((1, 1, 2)) + b.rc.size // 150) * (2 if b.fun else 1)

    wanted = some() if "box" in b.rc.find_kinds else 0
    seen: Counter = Counter()
    for _ in range(wanted + 6):
        if not wanted:
            break
        spot = open_spot(b, rng.choice(neutral), guarded=True)
        if spot is None:
            continue
        wanted -= 1
        name = f"H4Gen box {len(b.placed_events) + 1}"
        raw = make_pandora_box(spot[0], spot[1], 0, name)
        p = b.occ.put_raw(raw, "pandoras_box", PANDORA_MODEL, spot[0], spot[1], 0, keep=True)
        kind = varied(rng, b.rc.box_kinds, seen)
        # Every box is guarded alike, so that nobody can tell an ambush.
        front = next((n for n in ((spot[0] + 1, spot[1]), (spot[0], spot[1] + 1),
                                  (spot[0] - 1, spot[1]), (spot[0], spot[1] - 1))
                      if n in b.occ.keep[0] and n not in b.occ.used[0]), None)
        if front:
            b.guard(None, 3, cell=(front[0], front[1], 0))
        b.placed_events.append(_box(b, name, kind, texts))
        p.guarded = True
    triggers = b.cat.of_type("event_trigger")
    wanted = some() if triggers and "event" in b.rc.find_kinds else 0
    seen = Counter()
    for _ in range(wanted * 4 + 6):
        if not wanted:
            break
        tmpl = rng.choice(triggers)
        zone = rng.choice(neutral)
        c = open_spot(b, zone)
        if c is None:
            continue
        s = b.k.shape(tmpl.model)
        cells = [(c[0] + dx, c[1] + dy) for dx in range(s.width) for dy in range(s.height)]
        if not all(b.world.is_open(0, q) and q not in b.occ.used[0] and q not in b.occ.blocked[0]
                   for q in cells):
            continue
        name = f"H4Gen find {len(b.placed_events) + 1}"
        b.occ.put_raw(make_event_trigger(tmpl, c[0], c[1], 0, name), "event_trigger", tmpl.model,
                      c[0], c[1], 0, blocking=False, keep=True)
        b.occ.used[0].update(cells)
        b.occ.keep[0].update(cells)
        wanted -= 1
        kind, value = _spot_gift(b, seen)
        b.placed_events.append(_give_once(name, _pay(
            b, texts["spot"][kind], kind, value, spare=500)))


def _give_once(name: str, actions: list[bytes]) -> bytes:
    return placed_event(name, _seq([*actions, ps16("rem_this")]))


def _box(b, name: str, kind: str, texts: dict) -> bytes:
    """The event of a box of one of the ``BOX_KINDS``."""
    rng = b.rng
    if kind == "choice":
        return _give_once(name, _pay(b, texts["box"], "choice", rng.randrange(12, 21) * 250))
    if kind == "ambush":
        level = rng.choice((2, 3))
        guard = rng.choice(creatures_of_level(level))
        count = max(3, even_count(b, guard, {2: 30, 3: 14}[level] * max(0.7, b.rc.monster_strength)))
        parts = 1 if count < 9 else 3
        army = [(guard, count // parts + (i < count % parts)) for i in range(parts)]
        pool = sorted(_hut_artifacts(b, "major"))
        prizes = [("gold", rng.randrange(12, 21) * 500), ("exp", rng.randrange(10, 17) * 500)]
        if pool:
            prizes.append(("artifact", rng.choice(pool)))
        return placed_event(name, ambush(
            by_game(b, army), _pay(b, texts["won"], *rng.choice(prizes), spare=6000), texts["ambush"]))
    return _give_once(name, _pay(b, texts["box"], *_gift(b, kind)))


def _gift(b, kind: str) -> tuple:
    """``(kind, value)`` of what a box gives without a fight."""
    rng = b.rng
    pool = sorted(_hut_artifacts(b, "minor"))
    if kind in HERO_REWARDS:
        # Magic and speed share a kind: a box has no room for all four.
        return "bonus", hero_bonus(rng.choice(("magic", "speed")) if kind == "magic" else kind, 0, rng)
    if kind == "artifact" and pool:
        return kind, rng.choice(pool)
    if kind == "goods":
        return kind, _one_material(rng, 8, 14)
    if kind == "exp":
        return kind, rng.randrange(6, 13) * 250
    if kind == "troops":
        level = rng.choice((1, 2, 3))
        creature = rng.choice(creatures_of_level(level))
        return kind, (creature, even_count(b, creature, {1: 20, 2: 9, 3: 4}[level]))
    return "gold", rng.randrange(8, 17) * 250


def _spot_gift(b, seen: Counter) -> tuple:
    """The same for what lies hidden where nobody sees it: smaller than a box."""
    rng = b.rng
    pool = sorted(_hut_artifacts(b, "item"))
    kind = varied(rng, ("gold", "goods", "exp", "troops", "choice") + (("artifact",) if pool else ()), seen)
    if kind == "choice":
        return kind, rng.randrange(2, 5) * 250
    if kind == "artifact":
        return kind, rng.choice(pool)
    if kind == "goods":
        return kind, _one_material(rng, 2, 5)
    if kind == "troops":
        creature = rng.choice(creatures_of_level(1))
        return kind, (creature, even_count(b, creature, 8))
    return kind, rng.randrange(2, 7) * 125


def _one_material(rng, low: int, high: int) -> list[int]:
    amounts = [0] * 7
    amounts[rng.randint(1, 6)] = rng.randint(low, high)
    return amounts


def neutral_hero(b, zones) -> bool:
    """A wandering hero with an army who owes nobody anything."""
    from .generator import CREATURE_GROWTH, FACTION_CLASSES, _hero_template, hero_record
    if b.rc.single_hero or b.rng.random() > 0.6:
        return False
    rng = b.rng
    neutral = sorted((z for z in zones if z.kind == "neutral" and z.cells),
                     key=lambda z: -z.richness)
    tmpl = _hero_template(b.cat, rng)
    if not neutral or tmpl is None:
        return False
    zone = rng.choice(neutral[:3])
    spot = open_spot(b, zone, guarded=True, spacing=2)
    if spot is None:
        return False
    faction = rng.choice(sorted(CREATURES_BY_FACTION_LEVEL))
    hero = hero_record(tmpl, rng.choice(FACTION_CLASSES[faction]), rng.randint(3, 8), rng)
    stacks = []
    for level in (1, 2, 3):
        pool = [k for k in CREATURES_BY_FACTION_LEVEL[faction][level - 1] if k not in SEA_CREATURES]
        kind = rng.choice(pool)
        stacks.append((kind, even_count(b, kind, CREATURE_GROWTH[level] * 4.0 * b.rc.monster_strength)))
    raw = make_army_object(spot[0], spot[1], 0, NEUTRAL, by_game(b, stacks), hero_raw=hero)
    b.occ.put_raw(raw, "__army__", "neutral hero", spot[0], spot[1], 0, blocking=False, keep=True)
    b.guard_spots.append((spot[0], spot[1], 0))
    return True


def signs(b, zones) -> None:
    """Signposts by the towns' roads and skulls where the danger starts."""
    rng, lang = b.rng, b.rc.language
    towns = [p for p in b.occ.objects if id(p) in b.town_owners and p.level == 0 and p.access]
    rng.shuffle(towns)
    for town in towns[:rng.choice((1, 2, 3))]:
        near = [c for c in b.world.cells if 3 <= b.world.tile_distance(c, town.access) <= 7]
        _sign(b, near, names.sign_text(lang, rng), "miscellaneous.Sign")
    # Others stand at the crossroads; signposts.py writes where they point.
    lands = [z for z in zones if z.cells and z.kind == "neutral"]
    for z in rng.sample(lands, min(len(lands), rng.randint(1, 1 + b.rc.size // 76))):
        _sign(b, b.zone_cells(z), names.sign_text(lang, rng), "miscellaneous.Sign")
    wild = [z for z in zones if z.cells and z.kind == "neutral" and z.richness >= 2]
    if wild and rng.random() < 0.6:
        _sign(b, b.zone_cells(rng.choice(wild)), names.danger_text(lang, rng),
              "miscellaneous.Sign Skull")


def _sign(b, cells, text: str, model: str) -> None:
    w, occ = b.world, b.occ
    cells = list(cells)
    b.rng.shuffle(cells)
    # Next to a road or a path, never on it, and read from there.
    front = [e for e in b.k.shape(model).entrance_cells() if e != (0, 0)] or ORTHO
    for c in cells[:400]:
        if (_free_land(b, c) and c not in occ.decor[0] and not w.road[0].get(c)
                and suits(model, w.terrain[0][c][0]) and _roomy(b, [c])
                and any((c[0] + dx, c[1] + dy) in occ.keep[0] for dx, dy in front)):
            occ.put_raw(make_sign(c[0], c[1], 0, text, model), "sign", model, c[0], c[1], 0)
            return


# ---------------------------------------------------------------------------
# ground cover
# ---------------------------------------------------------------------------
def affinity_of(b, model: str) -> dict:
    """Where a decoration stands in the original maps; one they never use
    goes where the rest of its family does."""
    aff = b.k.affinity.get(model)
    if aff:
        return aff
    if b.kin_affinity is None:
        kin: dict[str, Counter] = {}
        for other, uses in b.k.affinity.items():
            kin.setdefault(other.rsplit(".", 1)[0], Counter()).update(uses)
        b.kin_affinity = kin
    uses = b.kin_affinity.get(model.rsplit(".", 1)[0])
    # A modest weight: about as common as a rarely used sibling.
    return {k: max(1, round(4 * n / max(uses.values()))) for k, n in uses.items()} if uses else {}


def _best_ground(aff: dict) -> list[tuple[str, float, int]]:
    """Terrain keys a decoration belongs to: a quarter of its uses, or, for
    one that is spread thin, the ground it is used on most."""
    total = sum(aff.values())
    keys = [(k, n / total, n) for k, n in aff.items() if n / total >= 0.25]
    if not keys and aff:
        k = max(aff, key=aff.get)
        keys = [(k, aff[k] / total, aff[k])]
    return keys


def grounds_of(b, model: str, level: int = 0) -> list[tuple[str, int]]:
    """Terrain keys a decoration may stand on, with how often it does in the
    original maps.  Their few odd ones (a snowy pine in the desert) are left out."""
    aff = affinity_of(b, model)
    if climate(model) is None:
        total = sum(aff.values())
        return [(k, n) for k, n in aff.items() if n >= 0.05 * total
                and scenery_suits(model, int(k.split(".")[0]), level)]
    if aff and not any(suits(model, int(k.split(".")[0])) for k in aff):
        aff = {f"{climate(model)[0]}.0": 1}        # only ever used out of its place
    return [(k, n) for k, n in aff.items() if scenery_suits(model, int(k.split(".")[0]), level)]


WET = ("0.", "9.", "10.", "11.")       # seas and rivers
GREEN = ("flowers", "shrubs.", "moss", "mushrooms")


# Many flowers, few bones and cracks, as in the original maps.
COVER_SHARE = {"flowers": 2.5, "skeletons": 0.3, "cracks-holes": 0.3, "moss": 0.5}


COVER_MOST = 0.3        # the largest part of a ground's cover of one single kind
# Tiles between two of the very same kind: a striking thing seen over and over
# on one screen looks laid by hand.  The rest keep two apart.
COVER_APART = {"skeletons": 9, "rocks": 5, "cracks-holes": 6, "logs": 6, "stumps": 6, "geysers": 6,
               "moss": 4, "shrubs": 3}


def ground_cover(b, density: float) -> None:
    """Flowers, grass, mushrooms, reeds and fields: scenery to walk through."""
    if density <= 0:
        return
    w, occ, rng = b.world, b.occ, b.rng
    pools: dict[str, list] = {}
    # Somebody rakes a garden: no old wood or bones lie about.
    swept = ("logs", "stumps", "skeletons") if b.scene and (
        b.scene.ring == "hedge" or b.scene.barrier == "beds") else ()
    for t in b.cat.of_type("decorative", "nothing"):
        model = t.model.lower()
        shape = b.k.shape(model)
        aff = affinity_of(b, model)
        if swept and model.startswith(swept):
            continue
        if shape.blocked or not aff or is_water_model(t) or model.startswith(("farms.", "walls.", "animals.", HEDGE)):
            continue
        # Nothing green grows on lava, and one that the original maps use mostly
        # in the water or on a ground that does not suit it still has the others.
        right = {k: n for k, n in aff.items() if suits(model, int(k.split(".")[0]))
                 and not k.startswith(WET)
                 and not (k.startswith(("4.", "15.", "16.")) and model.startswith(GREEN))}
        best = [g for g in _best_ground(aff) if g[0] in right] or _best_ground(right)
        if not best and climate(model):
            best = [(f"{climate(model)[0]}.0", 1.0, 1)]
        for key, share, n in best:
            pools.setdefault(key, []).append(
                (t, shape, share * min(30, n) ** 0.5 * COVER_SHARE.get(model.split(".")[0], 1)))
    # Where little else grows, one kind would cover everything.
    for key, pool in pools.items():
        for _ in range(3):
            most = COVER_MOST * sum(p[2] for p in pool)
            pool[:] = [(t, s, min(n, most)) for t, s, n in pool]
    families: dict[tuple, list] = {}
    for key, pool in pools.items():
        for item in pool:
            families.setdefault((key, item[0].model.lower().rsplit(".", 1)[0]), []).append(item)

    lies: dict[tuple, str] = {}

    def lay(lv, c, tmpl, shape) -> bool:
        cells = [(c[0] + dx, c[1] + dy) for dx in range(shape.width) for dy in range(shape.height)]
        apart = COVER_APART.get(tmpl.model.lower().split(".")[0], 2)
        if any(lies.get((lv, x + i, y + j)) == tmpl.model for x, y in cells
               for i in range(-apart, apart + 1) for j in range(-apart, apart + 1)):
            return False
        for q in cells:
            if (not w.is_open(lv, q) or not w.row(q) or q in occ.used[lv] or q in occ.decor[lv]
                    or q in occ.blocked[lv] or w.road[lv].get(q)):
                return False
        raw = struct.pack("<iii", c[0], c[1], lv) + tmpl.raw[12:]
        occ.objects.append(Placed(raw, tmpl.type, tmpl.model, c[0], c[1], lv, None, cells, [],
                                  decor=True))
        occ.decor[lv] |= set(cells)
        lies.update(((lv, *q), tmpl.model) for q in cells)
        return True

    for lv in range(w.levels):
        free = [c for c in w.cells if w.is_open(lv, c) and c not in occ.used[lv]
                and c not in occ.decor[lv] and c not in occ.blocked[lv]]
        target = int(len(free) * density * 1.2)
        placed = tries = 0
        while free and placed < target and tries < target * 4:
            tries += 1
            c = rng.choice(free)
            t, sub = w.terrain[lv][c]
            pool = pools.get(f"{t}.{sub}") or pools.get(f"{t}.0") or pools.get(f"{t}.1") or []
            if w.dark[lv]:                 # no flowers without the sun
                pool = [p for p in pool if scenery_suits(p[0].model, t, 1)]
            if not pool:
                continue
            tmpl, shape, _ = rng.choices(pool, [p[2] for p in pool])[0]
            if not lay(lv, c, tmpl, shape):
                continue
            placed += 1
            # Plants of one kind grow together.
            kin = families.get((f"{t}.{sub}", tmpl.model.lower().rsplit(".", 1)[0]), [])
            for _ in range(rng.randint(0, 4) if kin else 0):
                q = (c[0] + rng.randint(-2, 2), c[1] + rng.randint(-2, 2))
                if q in w.cell_set and w.terrain[lv][q][0] == t:
                    other = rng.choice(kin)
                    placed += lay(lv, q, other[0], other[1])


# The river that suits a ground: lava, ice, otherwise water.
RIVER_KINDS = {4: 10, 16: 10, 10: 10, 5: 11, 12: 11}


def _waterfall(b, run: list) -> bool:
    """The spring of a stream that runs towards the viewer is a waterfall under
    a rock."""
    w, occ = b.world, b.occ
    dx, dy = run[1][0] - run[0][0], run[1][1] - run[0][1]
    if dx + dy < 0:                    # it flows away from the viewer
        return False
    tiles = [run[0]]
    if (run[2][0] - run[1][0], run[2][1] - run[1][1]) == (dx, dy):
        tiles.append(run[1])
    fit = []
    for t in b.cat.of_type("decorative", "nothing"):
        if t.model.lower().startswith("water falls."):
            s = b.k.shape(t.model)
            cells = [(run[0][0] + i, run[0][1] + j) for i in range(s.width) for j in range(s.height)]
            if set(cells) <= set(tiles):
                fit.append((t, cells))
    if not fit:
        return False
    # One tile and two tiles alike, whatever the number of their models.
    size = b.rng.choice(sorted({len(cells) for _, cells in fit}))
    t, cells = b.rng.choice([f for f in fit if len(f[1]) == size])
    raw = struct.pack("<iii", *run[0], 0) + t.raw[12:]
    occ.objects.append(Placed(raw, t.type, t.model, *run[0], 0, None, cells, cells, decor=True))
    x, y = run[0]
    b.springs += [(x - 1, y - 1), (x - 1, y), (x, y - 1)]
    return True


def _footbridge(b, run: list, kind: int, free) -> bool:
    """A wooden bridge over a stream, which widens to two tiles below it."""
    w, occ, rng = b.world, b.occ, b.rng
    models = by_model(b, "bridge")
    spots = [i for i in range(1, len(run) - 1)
             if run[i][0] - run[i - 1][0] == run[i + 1][0] - run[i][0]
             and run[i][1] - run[i - 1][1] == run[i + 1][1] - run[i][1]]
    rng.shuffle(spots)
    for i in spots:
        c = run[i]
        along_x = run[i][0] != run[i - 1][0]
        for sign in rng.sample((-1, 1), 2):
            dx, dy = (0, sign) if along_x else (sign, 0)
            wide = [(q[0] + dx, q[1] + dy) for q in run[i - 1:i + 2]]
            one, two = (c[0] - dx, c[1] - dy), (c[0] + 2 * dx, c[1] + 2 * dy)
            here = w.zone_of[0].get(one)
            # Within one land only, also that of a player.
            if (here is None or here != w.zone_of[0].get(two) or any(q in run or not free(q) for q in wide)
                    or not all(_free_land(b, q) and free(q) for q in (one, two))):
                continue
            # Open ground on both sides, and a real way round to be saved.
            ways = [(q[0] + k * side * dx, q[1] + k * side * dy)
                    for q, side in ((one, -1), (two, 1)) for k in range(4)]
            if (not all(q in w.cell_set and w.is_open(0, q) and q not in occ.blocked[0]
                        and q not in occ.decor[0] and q not in occ.used[0] and q not in w.border[0]
                        for q in ways) or not _far_on_foot(b, one, two, 12)):
                continue
            tmpl = models.get("movement modifiers.bridge.wood." + ("r" if along_x else "l"))
            if tmpl is None:
                return False
            if not (b.link(w.zones[here], one) and b.link(w.zones[here], two)):
                continue
            for q in wide:
                if q in occ.keep[0]:           # the path to the bridge needs it
                    return False
            for q in wide:
                w.terrain[0][q] = (kind, 0)
                occ.blocked[0].add(q)
                occ.decor[0].add(q)
            occ.keep[0].update(ways)
            p = occ.put(tmpl, *min(c, wide[1]), 0, None, zone=here)
            occ.blocked[0] -= set(p.blocked)   # walked over, not round
            p.blocked = []
            return True
    return False


def liquids_of(b, lv: int) -> tuple[str, ...]:
    """Water, lava and ice the player chose for a level."""
    return b.rc.cave_liquids if b.world.dark[lv] else b.rc.liquids


STREAMS = {"river": 9, "lava": 10, "ice": 11}


def rivers(b) -> None:
    """Streams of water, lava or ice winding from a shore or a spring.

    Nobody can wade through one, so a stream keeps a step away from every path
    and object and never cuts anything off.  Caves have those of lava, and
    whatever was chosen for them.
    """
    for lv in range(b.world.levels):
        _rivers(b, lv)


def _rivers(b, lv: int) -> None:
    w, occ, rng = b.world, b.occ, b.rng
    chosen = [STREAMS[k] for k in liquids_of(b, lv) if k in STREAMS]
    dark = w.dark[lv]

    def free(c):
        return (w.is_open(lv, c) and c not in w.rim and c not in w.border[lv]
                and c not in occ.blocked[lv] and c not in occ.decor[lv]
                and not any((c[0] + dx, c[1] + dy) in s for s in (occ.keep[lv], occ.used[lv])
                            for dx in (-1, 0, 1) for dy in (-1, 0, 1)))

    def kind_at(c):
        return RIVER_KINDS.get(w.terrain[lv][c][0], 9)

    def suits(kind, c):
        return kind not in SUITED or w.terrain[lv][c][0] in SUITED[kind]

    ground = [c for c in w.cells if free(c) and (any(suits(k, c) for k in chosen) if chosen
                                                 else not dark or kind_at(c) == 10)]
    if not ground:
        return
    shore = [c for c in ground if any(w.is_water(lv, n) for n in w.neighbours8(c))]
    wanted = rng.randint(0, max(1, len(w.cells) // 4000)) + 1 + len(chosen) * (1 + len(w.cells) // 4000)
    for _ in range(wanted * 12):
        if wanted <= 0:
            return
        c = rng.choice(shore if shore and rng.random() < 0.6 else ground)
        if not free(c):
            continue
        kind = rng.choice([k for k in chosen if suits(k, c)]) if chosen else kind_at(c)
        dx, dy = rng.choice(ORTHO)
        run = [c]
        for _ in range(rng.randint(8, 24)):
            if rng.random() < 0.4:             # a bend, never straight back
                turn = rng.choice((-1, 1))
                ahead = (dy * turn, dx * turn)
            else:
                ahead = (dx, dy)
            n = (run[-1][0] + ahead[0], run[-1][1] + ahead[1])
            if (not free(n) or n in run or not chosen and kind_at(n) != kind or not suits(kind, n)
                    or sum(max(abs(n[0] - q[0]), abs(n[1] - q[1])) <= 1 for q in run) > 2):
                continue
            run.append(n)
        if len(run) < 6:
            continue
        for n in run:
            w.terrain[lv][n] = (kind, 0)
            occ.blocked[lv].add(n)
            occ.decor[lv].add(n)
        if lv == 0 and not dark:
            if kind != 10 and not any(w.is_water(0, n) for n in w.neighbours8(c)):
                _waterfall(b, run)
            if rng.random() < 0.75:
                _footbridge(b, run, kind, free)
        wanted -= 1


# Still pools by the ground they lie in: ``(terrain, grounds, part of them in
# the caves, part on the surface)``.
POOLS = ((10, (4, 16), 0.05, 0.04), (10, (8, 15), 0.006, 0), (11, (5, 12), 0.02, 0.015))
CHOSEN_POOLS = 0.05     # part of the land each chosen kind takes
# Lava and ice keep to grounds they suit; where there is none of them, a lake
# lies in a patch of the first one.
SUITED = {10: (4, 16, 15, 8), 11: (5, 12)}
SUITED_POOLS = 0.12     # part of such ground a chosen kind takes,
PATCH_POOLS = 0.008     # or of all the land, in patches


def pools(b) -> int:
    """Small still lakes: of water in the caves, of lava wherever the ground is
    volcanic, of ice in the snow, and of whatever the player chose.

    Like a stream, a lake keeps a step away from paths, objects and walls, so
    there is always a way round it.
    """
    w, occ, rng = b.world, b.occ, b.rng
    made = 0
    for lv in range(w.levels):
        ter = w.terrain[lv]
        taken = occ.keep[lv] | occ.used[lv] | occ.blocked[lv] | occ.decor[lv]

        def free(c):
            return (w.is_open(lv, c) and c not in w.border[lv]
                    and all((n := (c[0] + dx, c[1] + dy)) in w.cell_set and w.is_open(lv, n)
                            and n not in taken and not w.road[lv].get(n)
                            for dx in (-1, 0, 1) for dy in (-1, 0, 1)))

        ground = {c for c in w.cells if free(c)}
        land = [c for c in w.cells if w.is_open(lv, c)]
        chosen = liquids_of(b, lv)
        todo = []                      # (terrain, where, tiles of it, how large)
        for name, kind in (("lava", 10), ("ice", 11), ("river", 9), ("water", 0), ("deep", 1)):
            if name in chosen:
                room = sum(ter[c][0] in SUITED.get(kind, ()) for c in land)
                if room >= 150:
                    todo.append((kind, SUITED[kind], min(SUITED_POOLS * room, CHOSEN_POOLS * len(land)), (2, 4.4)))
                    continue
                part = PATCH_POOLS if kind in SUITED else CHOSEN_POOLS * (0.4 if name == "river" else 1)
                todo.append((kind, None, part * len(land), (2.4, 5.4) if name == "deep" else (2.2, 4.4)))
        for kind, grounds, below, above in POOLS:
            if {10: "lava", 11: "ice"}[kind] not in chosen:
                part = below if w.dark[lv] else above
                todo.append((kind, grounds, part * sum(ter[c][0] in grounds for c in land), (1.8, 4.2)))
        if w.dark[lv] and not chosen:
            todo.append((0, (1, 2, 3, 5, 6, 7, 8, 12, 13, 14, 15, 17, 18),
                         24 * (rng.randint(1, 2) + len(w.cells) // 4000), (2.2, 4.2)))
        for kind, grounds, left, (small, large) in todo:
            here = sorted(c for c in ground if grounds is None or ter[c][0] in grounds)
            for _ in range(int(left) + 12):
                if left < 6 or not here:
                    break
                middle = rng.choice(here)
                turn, size = rng.uniform(0, 2 * math.pi), rng.uniform(small, large)
                lake = set()
                for dx in range(-8, 9):
                    for dy in range(-8, 9):
                        a = math.atan2(dy, dx)
                        if math.hypot(dx, dy) <= size * (1 + 0.3 * math.sin(2 * a + turn) + 0.15 * math.sin(3 * a)):
                            lake.add((middle[0] + dx, middle[1] + dy))
                lake &= ground
                if grounds is not None:
                    lake = {c for c in lake if ter[c][0] in grounds}
                # No spits and no channels a tile wide.
                for _ in range(4):
                    lake = {c for c in lake if any(
                        all((c[0] + i + k, c[1] + j + m) in lake for k in (0, 1) for m in (0, 1))
                        for i in (-1, 0) for j in (-1, 0))}
                if len(lake) < (6 if kind in (10, 11) else 10) or len(_pieces(w, lake)) > 1:
                    continue
                for c in lake:
                    inner = all((c[0] + i, c[1] + j) in lake for i in (-1, 0, 1) for j in (-1, 0, 1))
                    ter[c] = (0, int(inner)) if kind == 1 else (kind, 0)
                    if kind > 1:       # the game's rivers, lava and ice are ground nobody walks
                        occ.blocked[lv].add(c)
                        occ.decor[lv].add(c)
                if kind in SUITED and grounds is None:
                    for x, y in lake:
                        for n in ((x + dx, y + dy) for dx in range(-2, 3) for dy in range(-2, 3)):
                            if n not in lake and w.is_open(lv, n) and ter[n][0] not in (0, 9, 10, 11):
                                ter[n] = (SUITED[kind][0], 0)
                ground -= {(c[0] + dx, c[1] + dy) for c in lake for dx in range(-3, 4) for dy in range(-3, 4)}
                here = [c for c in here if c in ground]
                left -= len(lake)
                made += 1
    return made


def even_grounds(b, zones) -> int:
    """As much to find on every kind of ground: what has clearly less than the
    others gets more.  What lies near a start is left out, as it is alike already."""
    w, occ, rng = b.world, b.occ, b.rng
    lands = [(z, [c for c in b.zone_cells(z) if z.kind != "player" or not any(
        lv == z.level and w.tile_distance((x, y), c) <= NEAR for x, y, lv in b.starts)])
        for z in zones if z.cells and z.kind != "water"]

    def plain(lv, c):
        t = w.terrain[lv][c][0]
        return BLENDED[t][0] if t in BLENDED else t

    room: Counter = Counter()
    where: dict[int, list] = {}
    for z, cells in lands:
        for c in cells:
            if w.is_open(z.level, c):
                room[plain(z.level, c)] += 1
                where.setdefault(plain(z.level, c), []).append((c, z))
    inside = [set() for _ in range(w.levels)]
    for z, cells in lands:
        inside[z.level].update(cells)
    have = Counter(plain(p.level, (p.x, p.y)) for p in occ.objects
                   if not p.decor and p.type not in ("__army__", "random_monster", "random_random_monster")
                   and (p.x, p.y) in inside[p.level] and not w.is_water(p.level, (p.x, p.y)))
    grounds = [t for t in room if room[t] >= 150]
    if len(grounds) < 2:
        return 0
    goal = max(0.03, sum(have[t] for t in grounds) / sum(room[t] for t in grounds))
    made = 0
    for t in sorted(grounds):
        for _ in range(3 * max(0, round(goal * room[t]) - have[t])):
            if have[t] >= goal * room[t]:
                break
            c, z = rng.choice(where[t])
            what = rng.choices(("pile", "treasure", "visit", "wayside"), (4, 2, 3, 2))[0]
            tmpl = b.pick({"pile": ("material_pile", "random_material_pile"), "treasure": ("treasure",),
                           "visit": b.visitables, "wayside": [*WAYSIDE]}[what], zone=z)
            p = b.place(tmpl, z, near=c, max_dist=3, guarded=True)
            if p is None:
                continue
            if _by_home(b, p):
                b.remove(p)
                continue
            have[plain(p.level, (p.x, p.y))] += 1
            made += 1
            if what in ("treasure", "visit") and rng.random() < 0.6:
                b.guard(p, 1 if z.richness <= 1 else 2)
    return made


def _unique(b, large: float, huge: float) -> bool:
    """Whether a one-off turns up: only on the two largest sizes, and seldom."""
    size = b.rc.size
    return b.rng.random() < (huge if size >= 304 else large if size >= 228 else 0)


def wagon_camp(b, zones) -> None:
    """Travellers' wagons by a road, a rare sight."""
    w, occ, rng = b.world, b.occ, b.rng
    camp = by_model(b, "nothing").get("seer's hut.wagon camp")
    if camp is None or not _unique(b, 0.12, 0.2):
        return
    roads = [c for z in zones if z.kind == "neutral" for c in z.cells
             if w.road[0].get(c) and w.terrain[0][c][0] in (1, 2, 6, 7)]
    for x, y in rng.sample(roads, min(200, len(roads))):
        for dx, dy in ((-3, 0), (0, -3), (2, 0), (0, 2)):
            cells = [(x + dx + i, y + dy + j) for i in (0, 1) for j in (0, 1)]
            if (all(_free_land(b, q) and w.row(q) >= TOP_ROWS and q not in occ.decor[0]
                    and not w.road[0].get(q) for q in cells) and _roomy(b, cells)):
                at = cells[0]
                occ.objects.append(Placed(struct.pack("<iii", *at, 0) + camp.raw[12:], camp.type,
                                          camp.model, *at, 0, None, cells, cells, decor=True))
                occ.decor[0] |= set(cells)
                occ.blocked[0] |= set(cells)
                return


# Who joins the dark castle, one of these a week: the creatures of The
# Gathering Storm, half as many as a dwelling of theirs raises.
RECRUITS = ("goblin knight", "dark champion", "evil sorceress", "gargantuan")
# Who holds it until then: the dead, one group in each of the seven places,
# the weakest first.
UNDEAD = (("skeleton", 1), ("zombie", 1), ("ghost", 2), ("mummy", 2), ("vampire", 3),
          ("bone dragon", 4), ("dark champion", 4))


def dark_castle(b, zones) -> None:
    """A black castle on evil ground, held by the dead: whoever takes it may
    leave troops there, and every week one more joins them.  One of a kind,
    and as far from every player.  Its creatures come by an event, so it is
    there only when wanted."""
    from .generator import CREATURE_GROWTH, _garrison_raw
    if "castle" not in b.rc.passage_kinds:
        return
    rng = b.rng
    tmpl = by_model(b, "garrison").get("miscellaneous.dark_castle")
    lands = [z for z in zones if z.cells and z.kind != "player" and z.richness >= 2
             and b.grounds(z) & set(EVIL_GROUND)]
    if tmpl is None or not lands or not _unique(b, 0.08, 0.15):
        return
    weeks = rng.uniform(4.5, 6.0) * b.rc.monster_strength
    stacks = [(CREATURE_NAMES.index(name), even_count(b, CREATURE_NAMES.index(name),
                                                      CREATURE_GROWTH[lvl] * weeks))
              for name, lvl in UNDEAD]
    stats = creature_stats(b)
    raw = _garrison_raw(tmpl, by_game(b, stacks), [recruits("H4Gen recruits", [
        (CREATURE_NAMES.index(name), max(1, int(stats.get(name, {}).get("growth", 2)) // 2))
        for name in RECRUITS])])
    if raw is None:
        return
    for z in rng.sample(lands, len(lands)):
        p = b.place(tmpl, z, guarded=True)
        if p is None:
            continue
        if b.fair(p) and b.link(z, p.access):
            p.raw = struct.pack("<iii", p.x, p.y, p.level) + raw[12:]
            return
        b.remove(p)


# What drifts on the open sea, and how often.  Ice only near snow, lilies and
# rushes only in the shallows of a green shore, rocks well off the coast and one another.
ADRIFT = {"rocks.water": 10, "water objects.kelp": 4, "water objects.ice flows": 7,
          "water objects.iceberg": 4, "water objects.lily pads": 7, "shrubs.cattails": 4,
          "shrubs.reeds": 4}


def sea_scenery(b, step: int) -> int:
    """Rocks, kelp, ice and lilies all over the seas: nowhere ``step`` tiles of
    water with nothing at all, as in the original maps."""
    w, occ, rng = b.world, b.occ, b.rng
    kinds: dict[str, list] = {}
    for t in b.cat.of_type("decorative", "nothing"):
        kind = t.model.lower().rsplit(".", 1)[0]
        if kind in ADRIFT:
            kinds.setdefault(kind, []).append((t, b.k.shape(t.model)))
    sea = [c for c in w.cells if w.is_water(0, c)]
    if not kinds or not sea or not step:
        return 0
    wet = set(sea)
    shore = {n for c in sea for n in w.neighbours8(c) if n not in wet}
    snow = within(w, [c for c in shore if w.terrain[0][c][0] == 5], 14)
    green = within(w, [c for c in shore if w.terrain[0][c][0] in (1, 2, 3, 7)], 3)
    reedy = within(w, [c for c in shore if w.terrain[0][c][0] in (1, 3, 7)], 1)
    coast, edge = within(w, shore, 3), within(w, shore, 1)
    solid = wet & (occ.blocked[0] | occ.used[0])
    firm, beside = within(w, solid, 4), within(w, solid, 2)     # floes may lie closer
    used: Counter = Counter()
    made = 0

    def lay(c) -> set:
        """The tiles of what now lies on ``c``, or nothing."""
        nonlocal made
        fit = [k for k in kinds if ("ice" not in k or c in snow) and ("lily" not in k or c in green)
               and (k != "rocks.water" or c not in coast) and ("shrubs" not in k or c in reedy)]
        while fit:
            kind = rng.choices(fit, [ADRIFT[k] for k in fit])[0]
            fit.remove(kind)
            pool = sorted(kinds[kind], key=lambda p: (used[p[0].model], rng.random()))[:8]
            for t, s in pool:
                at = (c[0] - s.width // 2, c[1] - s.height // 2)
                cells = [(at[0] + i, at[1] + j) for i in range(s.width) for j in range(s.height)]
                rock = [(at[0] + i, at[1] + j) for i, j in s.blocked]
                if (any(q not in wet or q in occ.used[0] or q in occ.keep[0] or q in occ.decor[0]
                        or q in occ.blocked[0] or w.row(q) < TOP_ROWS for q in cells)
                        or any(q in beside or q in edge if "ice" in kind and len(rock) <= 4 else
                               q in firm or (q in coast and "lily" not in kind) for q in rock)):
                    continue
                occ.objects.append(Placed(struct.pack("<iii", *at, 0) + t.raw[12:], t.type, t.model,
                                          *at, 0, None, cells, rock, decor=True))
                occ.decor[0] |= set(cells)
                occ.blocked[0] |= set(rock)
                firm.update(within(w, rock, 4))
                beside.update(within(w, rock, 2))
                used[t.model] += 1
                made += 1
                return set(cells)
        return set()

    for reach, share in ((step, 1.0), (step - 1, 0.45)):
        near = within(w, shore | (wet & (occ.decor[0] | occ.used[0] | occ.blocked[0])), reach - 1)
        for c in rng.sample(sea, len(sea)):
            if c in near or rng.random() > share:
                continue
            laid = lay(c)
            grows = laid and any(k in occ.objects[-1].model.lower() for k in ("kelp", "cattails", "reeds"))
            for _ in range(rng.randint(0, 2) if grows else 0):
                laid |= lay((c[0] + rng.randint(-2, 2), c[1] + rng.randint(-2, 2)))
            near |= within(w, laid or {c}, reach - 1)
    return made


def _pieces(w, cells: set) -> list[set]:
    left, out = set(cells), []
    while left:
        todo = [left.pop()]
        piece = set(todo)
        while todo:
            for n in w.neighbours8(todo.pop()):
                if n in left:
                    left.discard(n)
                    piece.add(n)
                    todo.append(n)
        out.append(piece)
    return out


def fields(b, zones, density: float) -> None:
    """Farm fields of one crop, some of them fenced, on grass and snow."""
    if density <= 0:
        return
    w, occ, rng = b.world, b.occ, b.rng
    crops: dict[tuple, dict] = {}
    for t in b.cat.of_type("decorative"):
        model = t.model.lower()
        if model.startswith("farms."):
            s = b.k.shape(model)
            crops.setdefault((model.split(".")[1], t.minor), {})[(s.width, s.height)] = t
    fence = {t.model.lower().rsplit(".", 1)[1]: t for t in b.cat.of_type("nothing")
             if t.model.lower().startswith("walls.fence")}
    ground = {"green": (1,), "snow": (5,)}
    wanted = max(1, round(len(w.cells) / 2500 * density / 0.05))
    kinds = sorted(crops)
    for _ in range(wanted * 40):
        if wanted <= 0:
            return
        style = rng.choice(kinds)
        land = [z for z in zones if z.cells and w.terrain[0][z.core or z.cells[0]][0] in ground[style[0]]]
        if not land:
            continue
        x, y = rng.choice(rng.choice(land).cells)
        width, height = rng.randint(3, 6), rng.randint(3, 6)
        area = [(x + dx, y + dy) for dx in range(-1, width + 1) for dy in range(-1, height + 1)]
        if not all(w.is_open(0, c) and w.row(c) >= TOP_ROWS and c not in occ.used[0] and c not in occ.keep[0]
                   and c not in occ.blocked[0] and c not in occ.decor[0] and c not in w.border[0]
                   and w.terrain[0][c][0] in ground[style[0]] for c in area):
            continue
        wanted -= 1
        left = {(x + dx, y + dy) for dx in range(width) for dy in range(height)}

        def lay(tmpl, c, cells, blocked):
            raw = struct.pack("<iii", c[0], c[1], 0) + tmpl.raw[12:]
            occ.objects.append(Placed(raw, tmpl.type, tmpl.model, c[0], c[1], 0, None, cells,
                                      blocked, decor=True))
            occ.decor[0] |= set(cells)
            occ.blocked[0] |= set(blocked)

        for c in sorted(left):
            if c not in left:
                continue
            shapes = [s for s in crops[style] if all((c[0] + i, c[1] + j) in left
                                                     for i in range(s[0]) for j in range(s[1]))]
            if not shapes:
                left.discard(c)
                continue
            s = rng.choice(shapes)
            cells = [(c[0] + i, c[1] + j) for i in range(s[0]) for j in range(s[1])]
            left -= set(cells)
            lay(crops[style][s], c, cells, [])
        if rng.random() < 0.6 and len(fence) >= 8:
            # Each piece runs along one edge of its tile and a post stands in
            # one corner: here those next to the field, so that all meet.
            x0, y0, x1, y1 = x - 1, y - 1, x + width, y + height
            ring = {(x0, y0): "bottom", (x1, y0): "right", (x0, y1): "left", (x1, y1): "top"}
            for i in range(x0 + 1, x1):
                ring[(i, y0)], ring[(i, y1)] = "se", "nw"
            for j in range(y0 + 1, y1):
                ring[(x0, j)], ring[(x1, j)] = "sw", "ne"
            for c, part in ring.items():
                lay(fence[part], c, [c], [c])


# Hedges by their tiles: along x, along y and on a single one.
HEDGE = "shrubs.vines"
HEDGES = {(2, 1): ("14", "16"), (1, 2): ("13", "15"), (1, 1): ("06", "05", "08", "07")}
# Wild vines climb the back of a building in the same way, with gaps.
VINES = {(2, 1): ("10", "12"), (1, 2): ("09", "11"), (1, 1): ("02", "01", "04", "03")}
HEDGED = ("town", "random_town", "creature_dwelling", "shrine", "school", "temple", "academy",
          "sanctuary", "fountain", "conservatory", "random_conservatory", "teacher")


def hedges(b, density: float) -> int:
    """Hedges or wild vines round the back of a town or another building; never
    elsewhere."""
    w, occ, rng = b.world, b.occ, b.rng
    kinds = {t.model.lower(): t for t in b.cat.of_type("decorative", "nothing")
             if t.model.lower().startswith(HEDGE)}
    if density <= 0 or not all(f"{HEDGE}.{n}" in kinds for look in (HEDGES, VINES)
                                 for ns in look.values() for n in ns):
        return 0
    homes = [p for p in occ.objects if p.type in HEDGED and p.access and not w.dark[p.level]]
    rng.shuffle(homes)
    wanted, made = max(2, round(len(w.cells) / 3000 * density / 0.05)), 0
    for p in homes:
        if made >= wanted:
            break
        lv, s = p.level, b.k.shape(p.model)
        x0, y0, x1, y1 = p.x - 1, p.y - 1, p.x + s.width, p.y + s.height
        # Buildings open to +x and +y; the hedge turns the corner on both sides.
        up = [(x0, y) for y in range(y0, y1 + 1)]
        down = [(x, y0) for x in range(x0 + 1, x1 + 1)]
        wild = rng.random() < 0.4
        if not all(c in w.cell_set and w.is_open(lv, c) and w.row(c) >= TOP_ROWS
                   and w.terrain[lv][c][0] in ((1, 2, 3, 7) if wild else (1, 7))
                   and c not in occ.used[lv] and c not in occ.keep[lv] and c not in occ.blocked[lv]
                   and c not in occ.decor[lv] and not w.road[lv].get(c) for c in up + down):
            continue
        low = rng.randrange(2)
        for line, size in ((up, (1, 2)), (down, (2, 1))):
            pieces = [(line[i], size) for i in range(0, len(line) - 1, 2)]
            if len(line) % 2:
                pieces.append((line[-1], (1, 1)))
            for c, (a, d) in pieces:
                if wild and rng.random() < 0.3:
                    continue
                n = (VINES if wild else HEDGES)[a, d][low if a + d > 2 else 2 * low + (line is down)]
                t = kinds[f"{HEDGE}.{n}"]
                cells = [(c[0] + i, c[1] + j) for i in range(a) for j in range(d)]
                occ.objects.append(Placed(struct.pack("<iii", *c, lv) + t.raw[12:], t.type, t.model,
                                          *c, lv, None, cells, [], decor=True))
                occ.decor[lv] |= set(cells)
        made += 1
    return made


def within(w, cells, steps: int) -> set:
    """Everything at most ``steps`` tiles from one of ``cells``."""
    seen, front = set(cells), list(cells)
    for _ in range(steps):
        ahead = []
        for c in front:
            for n in w.neighbours8(c):
                if n not in seen:
                    seen.add(n)
                    ahead.append(n)
        front = ahead
    return seen


def more(b, zones, step: int = 8) -> int:
    """Something to find wherever a zone would be empty: never ``step`` tiles
    of it with nothing at all.  Homes are left out, or they would differ."""
    w, occ, rng = b.world, b.occ, b.rng
    made, near = 0, {}
    for z in zones:
        if not z.cells or z.kind in ("player", "water"):
            continue
        lv = z.level
        cells = b.zone_cells(z)
        if lv not in near:
            near[lv] = within(w, occ.used[lv], step - 1)
        far = {c for c in cells if c not in occ.keep[lv] and c not in near[lv]}
        left = max(2, len(cells) // 150)
        while far and left:
            left -= 1
            x, y = c = rng.choice(sorted(far))
            what = rng.choices(("pile", "treasure", "visit", "bank"), (4, 2, 3, 1))[0]
            tmpl = (b.pick(("material_pile", "random_material_pile")) if what == "pile"
                    else b.pick(("treasure",)) if what == "treasure"
                    else b.pick(b.visitables if what == "visit" else ("creature_bank",), zone=z))
            p = b.place(tmpl, z, near=c, max_dist=4, guarded=True)
            if p:
                made += 1
                if what != "bank":
                    b.guard(p, 2 if what == "treasure" else 1)
                x, y = p.x, p.y
            far -= {(x + i, y + j) for i in range(1 - step, step) for j in range(1 - step, step)}
            far.discard(c)
    return made


# What lies about unguarded in the original maps, with their shares, and the
# small places a hero passes by.
LITTER = (("pile", 28), ("treasure", 16), ("campfire", 6), ("random_potion", 2))
WAYSIDE = {"movement_booster": 8, "fountain": 7.5, "mana_recharger": 6, "corpse": 4,
           "weekly_material_generator": 3.5, "medicine_wagon": 3, "windmill": 2.5}
LITTER_ROOM = 58        # tiles of a zone for each find
WAYSIDE_ROOM = 180      # and for each place
LODGE_APART = 45        # tiles between two huts for the same slow ground
HOARD_ROOM = 700        # tiles of a zone for each guarded artifact


def hoards(b, zones) -> int:
    """Guarded artifacts of the lesser classes, more of them in wider lands."""
    made = 0
    for z in zones:
        if not z.cells or z.kind in ("player", "water"):
            continue
        for _ in range(round(len(b.zone_cells(z)) / HOARD_ROOM)):
            grade = b.rng.choices(("item", "treasure", "minor"), (3, 3, 2))[0]
            p = b.place(b.artifact(grade), z, guarded=True)
            if p and _by_home(b, p):
                b.remove(p)
            elif p:
                b.guard(p, 2 if grade == "minor" else 1)
                made += 1
    return made


# Places worth a visit, about as often as on the original maps: what every hero
# learns something from, sees far from or hires at.
PLACES = {"school": 9, "creature_dwelling": 5, "academy": 4, "shrine": 3.6, "creature_bank": 3,
          "tower": 2.8, "random_shrine": 2.5, "sanctuary": 1.7, "mercenary_camp": 1.6,
          "coliseum": 1.5, "training_grounds": 1.4, "arena": 1.4, "sacred_grove": 1.4,
          "conservatory": 1.2, "temple": 0.9, "blattner_stone": 0.9, "trading_post": 0.8,
          "faerie_ring": 0.8, "clover_field": 0.7, "random_temple": 0.6}
PLACE_ROOM = 200        # tiles of a zone for each
HOME_PLACES = 8         # and no more than so many in a home,
HOME_REACH = 20         # nor further from its middle, so that it counts for its owner;
HOME_WAYSIDE = ("mana_recharger", "windmill")       # where these count as places too
PLACES_APART = 16       # tiles between two of a kind


def places(b, zones) -> int:
    """Schools, shrines, towers, camps and dwellings out in the wild, guarded
    more often than not.  Every home gets the same ones or none does."""
    rng, w, made = b.rng, b.world, 0
    kinds = [k for k in PLACES if k in b.visitables or k.startswith("creature_")]

    def draw(pool):
        return rng.choices(pool, [PLACES.get(k) or WAYSIDE[k] for k in pool])[0]

    def lay(kind, z, level):
        tmpl = (b.dwelling(level, random_kind=False, zone=z) if kind == "creature_dwelling"
                else b.pick((kind,), zone=z))
        home = z.kind == "player"
        p = b.place(tmpl, z, near=z.core if home else None, max_dist=HOME_REACH if home else None, guarded=True)
        if p and ((w.tile_distance((p.x, p.y), z.core) > HOME_REACH if home else _by_home(b, p)) or kind == "creature_dwelling" and b.by_town(p)
                  or any(o is not p and o.type == p.type and o.level == p.level
                         and w.tile_distance((o.x, o.y), (p.x, p.y)) < PLACES_APART for o in b.occ.objects)):
            b.remove(p)
            return None
        return p

    homes = [z for z in zones if z.kind == "player" and z.cells]
    room = min((len(b.zone_cells(z)) for z in homes), default=0) // PLACE_ROOM
    for _ in range(min(HOME_PLACES, room)):
        kind = draw([k for k in kinds if not k.startswith("creature_")] + [*HOME_WAYSIDE])
        found = []
        for z in homes:
            found.append(next((p for _ in range(4) if (p := lay(kind, z, 1))), None))
            if found[-1] is None:
                break
        if None in found:
            for p in found:
                if p:
                    b.remove(p)
            continue
        made += len(found)
        for p in found:
            b.guard(p, 1)
    for z in zones:
        if not z.cells or z.kind in ("player", "water"):
            continue
        for _ in range(round(len(b.zone_cells(z)) / PLACE_ROOM)):
            level = rng.choices((1, 2, 3, 4), (8, 6, 4, 1.5))[0]
            p = next((p for _ in range(3) if (p := lay(draw(kinds), z, level))), None)
            if p is None:
                continue
            made += 1
            if p.type in ("creature_dwelling", "random_creature_dwelling"):
                b.guard(p, level)
            elif p.type != "creature_bank" and rng.random() < 0.6:
                b.guard(p, 1 if z.richness <= 1 else 2)
    return made


def _by_home(b, p) -> bool:
    """Whether ``p`` counts among what a player has near home."""
    return any(lv == p.level and b.world.tile_distance((x, y), (p.x, p.y)) <= NEAR
               for x, y, lv in b.starts)


def litter(b, zones, caves) -> int:
    """Finds without a guard all over the map, as many in every home."""
    homes = [len(b.zone_cells(z)) for z in zones if z.kind == "player" and z.cells]
    kinds, shares = zip(*LITTER)
    # Drawn once, so that nobody starts among more finds than the others, and
    # about as many as in the wild: some grounds are mostly those of homes.
    most = min(homes, default=0) // LITTER_ROOM
    at_home = b.rng.choices(kinds, shares, k=round(most * b.rng.uniform(0.9, 1.6)))
    plain = [k for k in WAYSIDE if k not in PERKS]
    at_home += [(what,) for what in b.rng.sample(plain, min(len(plain), 5, min(homes, default=0) // WAYSIDE_ROOM))]
    made, lodges = 0, []
    for z in [*zones, *caves]:
        if not z.cells or z.kind == "water":
            continue
        home = z.kind == "player"
        if home:
            todo = at_home
        else:
            room = len(b.zone_cells(z))
            todo = [b.rng.choices(kinds, shares)[0] for _ in range(room // LITTER_ROOM)]
            todo += ["wayside"] * round(room / WAYSIDE_ROOM)
            # Slow ground has a hut that makes it easy; on other ground none fits.
            todo.append(("pathfinder",))
        for what in todo:
            if what == "wayside":
                what = b.rng.choices([*WAYSIDE], [*WAYSIDE.values()])[0]
            types = (("material_pile", "random_material_pile") if what == "pile"
                     else what if isinstance(what, tuple) else (what,))
            p = b.place(b.pick(types, zone=z), z)
            if p and p.type == "pathfinder":
                if any(h.level == p.level and h.model == p.model
                       and max(abs(h.x - p.x), abs(h.y - p.y)) < LODGE_APART for h in lodges):
                    b.remove(p)
                    continue
                lodges.append(p)
            if p and p.type in PERKS and _by_home(b, p):
                b.remove(p)            # what counts around a home is shared out evenly
                p = b.place(b.pick([k for k in WAYSIDE if k not in PERKS], zone=z), z)
            made += p is not None
    return made


ROAMER_ROOM = 2500      # tiles of the map for each band of roaming monsters
ROAMERS_APART = 16


def roamers(b, zones) -> int:
    """Monsters that guard nothing and wander about, far enough from every
    start never to come near it."""
    w, occ, rng = b.world, b.occ, b.rng
    spots = [(c, z) for z in zones if z.cells and z.kind not in ("player", "water")
             for c in b.zone_cells(z)]
    rng.shuffle(spots)
    wanted, made = min(12, max(1, round(len(w.cells) * w.levels / ROAMER_ROOM))), []
    for c, z in spots:
        if len(made) >= wanted:
            break
        lv = z.level
        if (c in occ.used[lv] or c in occ.blocked[lv] or not w.is_open(lv, c) or c in w.rim
                or not w.is_firm(lv, c)
                or b.near_guard(c, lv, 5)
                or any(l == lv and w.tile_distance(c, (x, y)) < ROAMERS_APART for x, y, l in made)):
            continue
        # The safe area round a start and a step more stays out of their reach.
        far = min((w.tile_distance(c, (x, y)) for x, y, l in b.starts if l == lv), default=99)
        reach = min(rng.randint(6, 12), int(far) - 11)
        if reach < 5:
            continue
        if b.roamer((*c, lv), max(1, min(3, z.richness)), reach):
            made.append((*c, lv))
    return len(made)


# What columns stand beside: buildings with a straight front and one way in, most
# of them so in the original maps.  Never a random one, as what comes up may be
# round or open on the other side.
FLANKED = {
    "creature bank.temple", "creature bank.labyrinth", "creature bank.crypt",
    "creature bank.pyramid", "creature bank.graveyard", "creature bank.lair",
    "skill enhancer.magic university", "skill enhancer.library", "skill enhancer.war college",
    "skill enhancer.school of war", "skill enhancer.veteran's_guild", "miscellaneous.sanctuary",
    "power ups.sphinx", "creature generators.barracks", "creature generators.monestary",
    "creature generators.temple of the damned", "creature generators.knight's chapter",
}


def front_pairs(x: int, y: int, s) -> list[tuple]:
    """Where two columns frame a building of shape ``s``: level with its front
    or just before it, one on either side.  None where the way in is not on one
    known side, as with round buildings, nor for those too wide for a pair."""
    if s.side_a == s.side_b:
        return []
    if s.side_b:
        return [((x + a, y - 1), (x + a, y + s.height))
                for a in (s.width - 1, s.width)] if s.height <= 4 else []
    return [((x - 1, y + a), (x + s.width, y + a))
            for a in (s.height - 1, s.height)] if s.width <= 4 else []


def columns(b) -> int:
    """Pairs of like columns at both corners of the front of a building: the
    original maps hardly ever show a single one, and none in the open."""
    w, occ, rng = b.world, b.occ, b.rng
    kinds = {t.model.lower(): t for t in b.cat.of_type("decorative")
             if t.model.lower().startswith("columns.")}
    if len(kinds) < 4:
        return 0
    spots = [p for p in occ.objects if p.access and p.model.lower() in FLANKED]
    rng.shuffle(spots)
    wanted = int(len(w.cells) / 8000 + rng.random())      # a rare sight
    made, done, used = 0, [], Counter()

    def free(lv, c):
        return (c in w.cell_set and w.is_open(lv, c) and c not in occ.used[lv]
                and c not in occ.keep[lv] and c not in occ.blocked[lv] and c not in occ.decor[lv]
                and not w.road[lv].get(c))

    for p in spots:
        x, y, lv = p.x, p.y, p.level
        s = b.k.shape(p.model)
        if made >= wanted:
            break
        if any(l == lv and w.tile_distance((x, y), c) < 25 for *c, l in done):
            continue
        pairs = front_pairs(x, y, s)
        rng.shuffle(pairs)
        pair = next((q for q in pairs if all(free(lv, c) for c in q)), None)
        if pair is None:
            continue
        gloomy = w.terrain[lv][(x, y)][0] in (3, 4, 7, 8, 10, 15, 16)
        # Plain ones, low and tall; on gloomy ground those with gargoyles as well.
        t = kinds[varied(rng, sorted(kinds)[:4 if gloomy else 2], used)]
        for c in pair:
            raw = struct.pack("<iii", c[0], c[1], lv) + t.raw[12:]
            occ.objects.append(Placed(raw, "decorative", t.model, c[0], c[1], lv, None, [c], [c],
                                      decor=True))
            occ.blocked[lv].add(c)
            occ.decor[lv].add(c)
        done.append((x, y, lv))
        made += 1
    return made


# Animals: names, the grounds they live on, how many together, how common.
ANIMALS = (
    (("chicken01", "chicken02", "rooster", "rooster2"), (1, 7), (2, 4), 2),
    (("pig",), (1, 7), (1, 3), 1),
    (("reindeer_1", "reindeer_2"), (1, 5), (2, 4), 2),
    (("song bird 01", "song bird 02", "song bird 03", "songbird 04"), (1, 3, 7), (1, 2), 2),
    (("crow 01",), (2, 4, 6, 7), (1, 3), 2),
    (("frog 01", "frog 02", "frog 03"), (3,), (2, 4), 5),
    (("crocodile", "crocodile2"), (3,), (1, 2), 1),
)
# In water: names, grounds of the nearest shore, together, share, open sea only.
SWIMMING = (
    (("fish01", "fish02"), (1, 2, 3, 4, 5, 6, 7), (3, 6), 5, False),
    (("salmon_01", "salmon_02", "salmon_03"), (1, 5, 7), (2, 5), 3, False),
    (("duck", "duck02"), (1, 3, 7), (2, 4), 2, False),
    (("frog 01", "frog 02", "frog 03"), (1, 3), (2, 4), 5, False),
    (("crocodile",), (3, 6), (1, 2), 2, False),
    (("shark",), (1, 2, 3, 4, 6, 7), (1, 2), 2, True),
    (("whale",), (1, 2, 3, 4, 5, 6, 7), (1, 1), 1, True),
)
# Tiles to the shore: these swim about and are painted wider than their tile.
OFFSHORE = {"whale": 2, "shark": 2, "fish01": 1, "fish02": 1,
            "salmon_01": 1, "salmon_02": 1, "salmon_03": 1}


def varied(rng, options, used: Counter, key=lambda o: o, weight=lambda o: 1):
    """One of ``options``; a kind already used is ever less likely to come again."""
    pick = rng.choices(options, [weight(o) / (1 + 2 * used[key(o)]) ** 2 for o in options])[0]
    used[key(pick)] += 1
    return pick


def animals(b, density: float) -> int:
    """Animals where they live: fowl and pigs on meadows, frogs and crocodiles
    in swamps, fish, ducks and whales in the water.  In the bay of the sea
    arena two small groups of different kinds."""
    if density <= 0:
        return 0
    w, occ, rng = b.world, b.occ, b.rng
    kinds = {t.model.lower().split(".", 1)[1]: t for t in b.cat.of_type("decorative", "nothing")
             if t.model.lower().startswith("animals.")}
    made = 0

    def lay(c, name, ground, wet: bool) -> bool:
        t = kinds.get(name)
        if t is None:
            return False
        if wet and shore(c, OFFSHORE.get(name, 0) - bool(bay)):   # a bay is small
            return False
        s, cells, blocked = occ._cells(t.model, *c)
        for q in cells:
            if (q not in w.cell_set or w.row(q) < TOP_ROWS or w.is_water(0, q) != wet or q in occ.used[0]
                    or q in occ.decor[0] or q in occ.blocked[0] or q in occ.keep[0]
                    or w.road[0].get(q)
                    or (not wet and (not w.is_open(0, q) or w.terrain[0][q][0] not in ground))):
                return False
        # One that stands in the way needs room to walk round it.
        if blocked and not _roomy(b, cells):
            return False
        raw = struct.pack("<iii", c[0], c[1], 0) + t.raw[12:]
        occ.objects.append(Placed(raw, t.type, t.model, c[0], c[1], 0, None, cells, blocked,
                                  decor=True))
        occ.decor[0] |= set(cells)
        occ.blocked[0] |= set(blocked)
        return True

    def group(c, names, ground, many, wet: bool) -> int:
        n = 0
        for _ in range(rng.randint(*many)):
            q = (c[0] + rng.randint(-2, 2), c[1] + rng.randint(-2, 2)) if n else c
            n += lay(q, rng.choice(names), ground, wet)
        return n

    def shore(c, reach: int = 4) -> set:
        return {w.terrain[0][q][0] for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
                if (q := (c[0] + dx, c[1] + dy)) in w.cell_set and not w.is_water(0, q)}

    land = [c for c in w.cells if w.is_open(0, c) and c not in occ.used[0]]
    sea = [c for c in w.cells if w.is_water(0, c) and c not in occ.used[0]]
    scale = min(2.0, density / 0.05)
    bay, seen = b.rc.arena, Counter()
    for _ in range(round(len(land) / 500 * scale) if not bay else 0):
        c = rng.choice(land)
        fit = [a for a in ANIMALS if w.terrain[0][c][0] in a[1]]
        if fit:
            names, ground, many, _w = varied(rng, fit, seen, lambda a: a[0], lambda a: a[3])
            made += group(c, names, ground, many, False)
    if bay:
        sea = [c for c in sea if c not in occ.blocked[0] and c not in occ.decor[0]]
    for _ in range((2 if b.scene.sea else 5) if bay else round(len(sea) / 130 * scale)):
        c = rng.choice(sea)
        near, close = shore(c), shore(c, 2)
        fit = [a for a in SWIMMING
               if (not near or near & set(a[1])) and (not close if a[4] else True)
               and (a[4] or near or a[0][0].startswith(("fish", "salmon")))]
        if fit:
            names, ground, many, _w, _deep = varied(rng, fit, seen, lambda a: a[0], lambda a: a[3])
            made += group(c, names, ground, (1, min(3, many[1])) if bay else many, True)
    return made


def zone_grounds(w, zone) -> set[int]:
    """Terrains that make up at least a fifth of a zone."""
    count = Counter(w.terrain[zone.level][c][0] for c in zone.cells[::3])
    total = sum(count.values()) or 1
    return {t for t, n in count.items() if n / total >= 0.2}
