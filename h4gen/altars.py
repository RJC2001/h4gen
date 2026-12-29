"""Altars, shrines and schools that suit the players living beside them.

A town knows the skills of its own heroes and of those from the neighbouring
towns; the others it can hardly ever use.  :data:`KNOWN` lists them.  On a
finished map :func:`suit_altars` swaps what stands near a home and teaches
something else for the like that suits it; where the faction is only rolled in
the game, a random altar, shrine, temple or conservatory tied to the player
takes its place.
:func:`level_perks` then sees to it that nobody has many more such places
around home than the others.  Far from any home everything may stand.
"""

from __future__ import annotations

import random

from . import h4map
from .doors import _write
from .mines import _Field, mine_kind
from .objects import FACTION_WORDS, patch_position, player_link, with_random_link

NEAR = 30           # steps from a town within which things count as a player's
SKILLS = ("tactics", "combat", "scouting", "nobility", "life", "order", "death", "chaos", "nature")
MIGHT = SKILLS[:4]
KNOWN = {
    "life": ("tactics", "combat", "nobility", "life", "order", "nature"),
    "order": ("tactics", "nobility", "order", "life", "death"),
    "death": ("tactics", "scouting", "nobility", "death", "order", "chaos"),
    "chaos": ("tactics", "combat", "scouting", "chaos", "death", "nature"),
    "nature": ("tactics", "combat", "scouting", "nature", "life", "chaos"),
    "might": MIGHT,
}
TEACHERS = {"tactician": "tactics", "trainer": "combat", "scout": "scouting", "noble": "nobility",
            "priest": "life", "scholar": "order", "lich": "death", "sorcerer": "chaos",
            "druid": "nature"}
MAGIC_SCHOOLS = ("witchs_hut", "school_of_magic", "library", "magic_university")
HUTS = ("witchs_hut", "beastmasters_hut")       # teach one skill drawn by the game
MIGHT_ALTARS = 2    # shrines near a Stronghold that turn into altars; the rest bring luck
LUCK = {1: "moral-luck boosters.adventurers totem", 2: "moral-luck boosters.luck stone"}

# What places near home are worth against each other.
PERKS = {"teacher": 3, "sphinx": 1, "random_teacher": 3, "school": 3, "tree_of_knowledge": 4, "shrine": 1,
         "random_shrine": 1, "arena": 3, "creature_bank": 3, "random_artifact": 3, "artifact": 3,
         "temple": 1, "random_temple": 1, "mana_recharger": 1, "weekly_material_generator": 2,
         "random_weekly_material_generator": 2, "windmill": 2, "training_grounds": 3,
         "mercenary_camp": 3}
SPREAD, SMALL = 0.3, 4
TRIES = 12          # places tried for one altar
MOST = 6            # altars one player may get
APART = (14, 9, 6)  # tiles between two places of a kind, as many as there is room for


def _homes(field: _Field) -> dict[int, str | None]:
    """Colour -> faction (``None`` when the game rolls it)."""
    out = {}
    for o in field.objs:
        if o["type"] in ("town", "random_town") and o["owner"] in field.colours:
            word = (o.get("model") or "").lower()
            faction = None if o["type"] == "random_town" else next(
                (f for f, words in FACTION_WORDS.items() if words[0].lower() in word), None)
            out.setdefault(o["owner"], faction)
    return out


def _nearest(field: _Field, o: dict) -> tuple[int, int]:
    """``(steps, colour)`` of the player whose town is nearest."""
    cells = [(o["level"], o["x"], o["y"]), *field.doors(o)]
    return min((min(field.dist[c].get(cell, 999) for cell in cells), c) for c in field.colours)


def _stand(tmpl, x: int, y: int, level: int, raw: bytes | None = None) -> dict:
    return dict(type=tmpl.type, model=tmpl.model, major=tmpl.major, minor=tmpl.minor, owner=None,
                x=x, y=y, level=level, raw=patch_position(raw or tmpl.raw, x, y, level))


class _Swap:
    def __init__(self, field: _Field, catalog, rng):
        self.field, self.cat, self.rng, self.homes = field, catalog, rng, _homes(field)
        self.used: dict[int, list] = {c: [] for c in field.colours}      # altars by a home

    def linked(self, type_: str, major: str | None, colour: int):
        """A random altar or shrine that suits whatever faction the player gets."""
        link = player_link(colour)
        for t in self.cat.of_type(type_):
            if major is None or t.major == major:
                raw = with_random_link(t.raw, link)
                if raw is None and type_ == "random_conservatory" and t.raw[-2:] == b"\0\0":
                    # The bare record: version 1 adds the link and nothing else.
                    raw = t.raw[:-2] + b"\1\0" + link
                if raw is not None:
                    return t, raw
        return None

    def altar(self, colour: int, only=SKILLS):
        """An altar of a skill the home knows, preferably one not there yet."""
        faction = self.homes[colour]
        if faction is None:
            return self.linked("random_teacher", None, colour)
        used = self.used[colour]
        fits = [t for t in self.cat.of_type("teacher")
                if TEACHERS.get(t.major) in KNOWN[faction] and TEACHERS[t.major] in only]
        if not fits:
            return None
        least = min(used.count(TEACHERS[t.major]) for t in fits)
        t = self.rng.choice([t for t in fits if used.count(TEACHERS[t.major]) == least])
        used.append(TEACHERS[t.major])
        return t, None

    def shrine(self, faction: str, level: str, type_: str = "shrine"):
        pool = [t for t in self.cat.of_type(type_)
                if (t.major in KNOWN[faction] if type_ in ("temple", "conservatory")
                    else t.minor in KNOWN[faction] and t.major == level)]
        return (self.rng.choice(pool), None) if pool else None

    def like(self, o: dict, colour: int):
        """What stands in the place of ``o``; ``None`` leaves it."""
        faction = self.homes[colour]
        kind = o["type"]
        if kind == "teacher":
            skill = TEACHERS.get(o["major"])
            if faction is None:
                return self.linked("random_teacher", None, colour)
            if skill is None or skill in KNOWN[faction]:
                self.used[colour].append(skill)
                return None
            return self.altar(colour, MIGHT if skill in MIGHT else SKILLS[4:]) \
                or self.altar(colour)
        if kind == "random_teacher":
            return None if o["random_link"] != ("none",) else self.linked(kind, None, colour)
        if kind in ("shrine", "random_shrine"):
            if faction == "might":
                if len(self.used[colour]) < MIGHT_ALTARS and o["major"] in ("level_1", "level_2"):
                    return self.altar(colour)
                size = 1 if o["major"] in ("level_1", "level_2") else 2
                luck = [t for ts in self.cat.templates.values() for t in ts
                        if t.model.lower() == LUCK[size]]
                return (luck[0], None) if luck else None
            if faction is None or kind == "random_shrine":
                if kind == "random_shrine" and o["random_link"] != ("none",):
                    return None
                return self.linked("random_shrine", o["major"], colour)
            return None if o["minor"] in KNOWN[faction] else self.shrine(faction, o["major"])
        if kind in ("temple", "random_temple", "conservatory", "random_conservatory"):
            plain = kind.removeprefix("random_")
            if faction is None:
                linked = (o["random_link"] or ("none",)) != ("none",)
                return None if linked else self.linked("random_" + plain, None, colour)
            if faction == "might" or kind == plain and o["major"] in KNOWN[faction]:
                return None            # no temple or conservatory is a barbarian's own
            return self.shrine(faction, "", plain)
        if kind == "school":
            if faction == "might" and o["major"] in MAGIC_SCHOOLS:
                if o["major"] == "library":
                    guild = [t for t in self.cat.of_type("school") if t.major == "war_institute"]
                    return (guild[0], None) if guild else None
                return self.altar(colour)
            if faction and o["major"] in HUTS:
                raw = _taught(o["raw"], KNOWN[faction])
                return ("same", raw) if raw and raw != o["raw"] else None
        return None


def _taught(raw: bytes, known) -> bytes | None:
    """A hut that teaches only skills out of ``known``: the game keeps them as
    bits in the order of :data:`SKILLS`."""
    at = len(raw) - 12
    if raw[at] != 0 or raw[at + 6] != 0:
        return None
    bits = int.from_bytes(raw[at + 1:at + 6], "little")
    keep = sum(1 << i for i, s in enumerate(SKILLS) if s in known)
    if bits & ~0x1FF or not bits & keep:
        return None
    return raw[:at + 1] + (bits & keep).to_bytes(5, "little") + raw[at + 6:]


def suit_altars(path: str, catalog, knowledge) -> int:
    """Swap what a home cannot use; tells how many places changed."""
    field = _Field(h4map.parse(path), knowledge)
    swap, changed = _Swap(field, catalog, random.Random(field.m["seed"])), 0
    near = []
    for o in field.objs:
        if o["type"] in ("teacher", "random_teacher", "shrine", "random_shrine", "temple",
                         "random_temple", "conservatory", "random_conservatory", "school"):
            steps, colour = _nearest(field, o)
            if steps <= NEAR and colour in swap.homes:
                near.append((steps, o["x"], o["y"], colour, o))
    # What suits already is counted before anything new is chosen.
    near.sort(key=lambda n: (n[4]["type"] != "teacher", *n[:3]))
    for *_, colour, o in near:
        new = swap.like(o, colour)
        if new is None:
            continue
        tmpl, raw = new
        changed += 1
        if tmpl == "same":
            o["raw"] = raw
        else:
            o.update(_stand(tmpl, o["x"], o["y"], o["level"], raw))
    if changed:
        _write(path, field.m, [o["raw"] for o in field.objs])
    return changed


def _perk(o: dict) -> bool:
    """Whether ``o`` counts here; a woodcutter counts among the mines."""
    return o["type"] in PERKS and mine_kind(o) is None


def _perks(field: _Field, colours) -> dict[int, int]:
    sums = dict.fromkeys(colours, 0)
    for o in field.objs:
        if _perk(o):
            steps, c = _nearest(field, o)
            if steps <= NEAR and c in sums:
                high = o["type"] in ("shrine", "random_shrine") and (o.get("major") or "")[-1:] in "345"
                sums[c] += PERKS[o["type"]] + high
    return sums


def _even(sums: dict) -> bool:
    return max(sums.values()) - min(sums.values()) <= max(SMALL, SPREAD * max(sums.values()))


def put(field: _Field, thing: dict, colour: int, wish: int, high: int = NEAR - 4, seen=None) -> bool:
    """Stand ``thing`` about ``wish`` steps from the home of ``colour``, away
    from others of its kind, and where ``seen(x, y, level)`` holds if given."""
    return any(_put(field, thing, colour, wish, high, apart, seen) for apart in APART)


def same_kind(a: dict, b: dict) -> bool:
    return (a["type"], a.get("major")) == (b["type"], b.get("major"))


def _put(field: _Field, thing: dict, colour: int, wish: int, high: int, apart: int,
         seen=None) -> bool:
    walks, tries = field.walks(), 0
    alike = [(o["level"], o["x"], o["y"]) for o in field.objs if same_kind(o, thing)]
    for x, y, lv, _door, _stands in field.spots(thing, colour, 5, high, wish, False):
        if (x, y) in field.origins[lv] or any(
                g == lv and max(abs(x - a), abs(y - b)) < apart for g, a, b in alike) or (
                seen and not seen(x, y, lv)):
            continue
        tries += 1
        if tries > TRIES:
            break
        thing.update(x=x, y=y, level=lv, raw=patch_position(thing["raw"], x, y, lv))
        field.objs.append(thing)
        field.update()
        # Nobody walks further to a mine because of it.
        after = field.walks()
        if all(after.get(k, d) <= d + 1 for k, d in walks.items()):
            return True
        field.objs.pop()
        field.update()
    return False


def level_perks(path: str, catalog, knowledge, colours=None) -> int:
    """Give altars to those who have few such places around home."""
    field = _Field(h4map.parse(path), knowledge)
    rng = random.Random(field.m["seed"])
    swap = _Swap(field, catalog, rng)
    colours = [c for c in swap.homes if colours is None or c in colours]
    if len(colours) < 2:
        return 0
    for o in field.objs:
        if o["type"] == "teacher":
            steps, c = _nearest(field, o)
            if steps <= NEAR:
                swap.used[c].append(TEACHERS.get(o["major"]))
    got, full = dict.fromkeys(colours, 0), set()
    while True:
        sums = _perks(field, colours)
        poor = [c for c in colours if c not in full and got[c] < MOST]
        if _even(sums) or not poor:
            break
        c = min(poor, key=sums.get)
        if _even({0: max(sums.values()), 1: sums[c]}):
            break
        new = swap.altar(c)
        if new is None or not put(field, _stand(new[0], 0, 0, 0, new[1]), c, rng.randint(10, 22)):
            full.add(c)
            continue
        got[c] += 1
    gone = _thin(field, colours, rng)
    if gone or any(got.values()):
        _write(path, field.m, [o["raw"] for o in field.objs])
    return sum(got.values()) + gone


# What a player with more of everything may lose first.
SPARED = ("artifact", "random_artifact", "tree_of_knowledge", "teacher", "random_teacher", "school")


def _thin(field: _Field, colours, rng) -> int:
    """Where a poor one has no room for another altar, the richest loses a
    place near home, with the monsters that keep only it."""
    from .starts import _keepers

    gone = 0
    while True:
        sums = _perks(field, colours)
        if _even(sums):
            return gone
        rich = max(sums, key=sums.get)
        gap = sums[rich] - min(sums.values())
        things = [o for o in field.objs if _perk(o) and b"H4Gen" not in o["raw"]
                  and PERKS[o["type"]] <= gap and (lambda s, c: s <= NEAR and c == rich)(*_nearest(field, o))]
        things = [o for o in things if o["type"] not in SPARED] or [
            o for o in things if o["type"] in SPARED[3:]]
        if not things:
            return gone
        o = rng.choice(things)
        out = {id(o), *map(id, _keepers(field, o))}
        field.objs = [q for q in field.objs if id(q) not in out]
        field.__dict__.pop("kept", None)
        field.update()
        gone += 1


def uneven_perks(path: str, knowledge, colours=None) -> dict | None:
    """What everybody has near home if that is uneven, for checks."""
    field = _Field(h4map.parse(path), knowledge)
    sums = _perks(field, [c for c in _homes(field) if colours is None or c in colours])
    return None if len(sums) < 2 or _even(sums) else sums


def unsuited(path: str, knowledge) -> list[str]:
    """Altars, shrines and magic schools a nearby home cannot use, for checks."""
    field, out = _Field(h4map.parse(path), knowledge), []
    homes = _homes(field)
    for o in field.objs:
        skill = (TEACHERS.get(o["major"]) if o["type"] == "teacher" else
                 o["minor"] if o["type"] == "shrine" else None)
        if skill is None:
            continue
        steps, c = _nearest(field, o)
        faction = homes.get(c)
        if steps <= NEAR and faction and skill not in KNOWN[faction]:
            out.append(f"{skill} {steps} steps from {faction}")
    return out
