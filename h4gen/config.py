"""Generation options, validation and persistence-friendly (de)serialisation.

The GUI and the CLI both operate on :class:`GenerationConfig`.  Every option
that can reasonably be random has a ``"random"``/``None`` sentinel.  The
:func:`resolve` step turns a config into concrete values using a seeded RNG,
so a given seed always produces the same map.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field, fields
from typing import Any

from .arena import ARENA_TERRAINS, EXTRA_OPTIONS, resolve_extras
from .scenes import ARENA_SCENES, LAND_SCENES, SEA_SCENES
from .layout import storage_to_visual
from .skills import ORDER as SKILL_ORDER, fits, points

SIZES = {
    "small": 76,
    "medium": 152,
    "large": 228,
    "extra_large": 304,
}
# Smaller than any map of the editor, but the game plays it well: the closed
# field and the scenery behind it.
ARENA_SIZE = 50
SIZE_LABELS = {
    "small": ("Small", "Mała"),
    "medium": ("Medium", "Średnia"),
    "large": ("Large", "Duża"),
    "extra_large": ("Extra Large", "Bardzo duża"),
}
DIFFICULTY_LABELS = {
    0: ("Easy", "Początkujący"),
    1: ("Normal", "Średni"),
    2: ("Hard", "Zaawansowany"),
    3: ("Expert", "Ekspert"),
    4: ("Impossible", "Czempion"),
}
# How strong the monsters may be, apart from the difficulty: that is only the
# helmet on the list of maps.  1.0 stands for as many as the game itself puts.
MONSTER_LEVELS = {
    0.7: ("Low", "Mała"),
    1.0: ("Normal", "Normalna"),
    1.3: ("High", "Duża"),
    1.6: ("Very high", "Bardzo duża"),
    2.0: ("Huge", "Ogromna"),
}
TEMPLATES = (
    "random", "diamond", "circle", "plus", "corners", "ring",
    "edges", "cross", "square", "star", "clock", "lines", "pairs",
    "scattered",
)
TEMPLATE_LABELS = {
    "random": ("Random", "Losowy"),
    "diamond": ("A", "A"),
    "circle": ("B", "B"),
    "plus": ("C", "C"),
    "corners": ("D", "D"),
    "ring": ("E", "E"),
    "edges": ("F", "F"),
    "cross": ("G", "G"),
    "square": ("H", "H"),
    "star": ("I", "I"),
    "clock": ("J", "J"),
    "lines": ("K", "K"),
    "pairs": ("L", "L"),
    "scattered": ("M", "M"),
}
WATER_MODES = ("random", "none", "normal", "islands")
WATER_LABELS = {
    "random": ("Random", "Losowa"),
    "none": ("None", "Brak"),
    "normal": ("Normal", "Normalna"),
    "islands": ("Islands", "Wyspy"),
}
# The game's own limit: a hero given a higher one stands there at level 70.
MAX_HERO_LEVEL = 70
GENERATOR_MODES = ("balanced", "fun", "random")
MODE_LABELS = {
    "random": ("Random", "Losowe"),
    "balanced": ("Normal", "Normalne"),
    "fun": ("Rich", "Obfite"),
}
# Every switch has three states: the feature is on, off, or left to chance.
# What a hut may ask for, once, and what it may give for that.  Any of the first
# goes with any of the second, so nothing here may be both, as a shop would be.
# In pairs, as shown, and in the same order as at the gates and in the boxes below; the four statistics of a hero stand two by two.
HUT_KINDS = ("fight", "hunt", "creatures", "find", "level", "skill", "tribute", "goods")
HUT_REWARDS = ("units", "artifact", "gold", "resources", "experience", "choice",
               "attack", "defence", "magic", "speed")
# Who is for hire in huts of their own: once near every player, or again and
# again in one place for all.  May be empty.
HIRE_KINDS = ("once", "again")
# What older settings called them.
OLD_HUT_WORDS = {"hut_kinds": {"shop": "tribute", "train": "tribute"},
                 "hut_rewards": {"wealth": "gold", "level": "experience"}}
# What may hold a passage or stand near one, and what the grey gates ask for.
PASSAGE_KINDS = ("quest", "key", "garrison", "castle")
GATE_TASKS = ("hunt", "level", "toll", "wealth", "goods", "stores")
# What may lie about to be found, and what a Pandora's box may hold.
FIND_KINDS = ("box", "event")
BOX_KINDS = ("troops", "artifact", "gold", "goods", "exp", "choice", "attack", "defence", "magic", "ambush")

TRI_STATES = ("no", "yes", "random")
DECORATION_LEVELS = ("none", "sparse", "normal", "dense", "random")
BIOMES = ("grass", "rough", "swamp", "volcanic", "snow", "sand", "dirt")
# Every single ground of the map editor: its key and the biome whose creatures,
# huts and scenery go with it.
GROUNDS = {
    "grass_dry": ((1, 0), "grass"), "grass_lush": ((1, 1), "grass"),
    "rough_rocky": ((2, 0), "rough"), "rough_dry": ((2, 1), "rough"),
    "swamp_deep": ((3, 0), "swamp"), "swamp_shallow": ((3, 1), "swamp"),
    "volcanic_hot": ((4, 0), "volcanic"), "volcanic_cool": ((4, 1), "volcanic"),
    "snow_soft": ((5, 0), "snow"), "snow_ice": ((5, 1), "snow"),
    "sand_beach": ((6, 0), "sand"), "sand_desert": ((6, 1), "sand"),
    "dirt_bare": ((7, 0), "dirt"), "dirt_overgrown": ((7, 1), "dirt"),
    "cave_soil": ((8, 0), "dirt"), "cave_rock": ((8, 1), "dirt"),
    "magic_plains": ((12, 0), "snow"), "magic_life": ((13, 0), "grass"),
    "magic_order": ((14, 0), "dirt"), "magic_death": ((15, 0), "volcanic"),
    "magic_chaos": ((16, 0), "volcanic"), "magic_nature": ((17, 0), "grass"),
    "magic_might": ((18, 0), "rough"),
}
# What nobody walks on: lakes and streams in whatever ground there is.
LIQUIDS = ("water", "deep", "river", "lava", "ice")
# The grounds the original maps use above or below, rather than any at all.
USUAL = "default"
BIOME_CHOICES = (USUAL, *BIOMES, *GROUNDS, *LIQUIDS)
# In the order of the player colours: red, blue, green, orange, purple, teal.
FACTION_CHOICES = ("random", "might", "order", "nature", "chaos", "life", "death")
WINDOWS_FORBIDDEN = '\\/:*?"<>|'
WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
HERO_CLASS_CHOICES = (
    "random",
    # The 11 starting classes.  Advanced classes are earned in game by
    # combining skills, so they cannot be assigned to a map hero.
    # In the order of the factions.
    "barbarian", "lord", "mage", "archer", "druid", "thief", "sorcerer",
    "knight", "priest", "death_knight", "necromancer",
)



def filename_errors(name: str) -> list[str]:
    """Return machine-readable problems with a Windows file name."""
    raw = str(name or "")
    clean = raw.strip()
    if not clean:
        return ["required"]
    errors: list[str] = []
    if any(ch in raw for ch in WINDOWS_FORBIDDEN):
        errors.append("forbidden")
    if raw != raw.strip(" ") or clean.endswith("."):
        errors.append("trailing")
    if clean.split(".", 1)[0].strip().upper() in WINDOWS_RESERVED:
        errors.append("reserved")
    if len(clean) > 120:
        errors.append("too_long")
    return errors


def tri(value: Any, default: str = "no") -> str:
    """``value`` as "yes", "no" or "random"; older settings stored booleans."""
    if value is None or value == "":
        return default
    if isinstance(value, bool) or value in (0, 1):
        return "yes" if value else "no"
    text = str(value).strip().lower()
    return {"true": "yes", "false": "no"}.get(text, text)


def _roll(value: str, rng: random.Random) -> bool:
    """A three-state switch turned into a decision."""
    return rng.random() < 0.5 if value == "random" else value == "yes"


def _coerce_int(value: Any, default=None):
    if value is None or value == "":
        return default
    return int(value)


@dataclass
class PlayerConfig:
    """Per-slot overrides.  Slots not listed use generated defaults.

    ``color`` may be an explicit game colour (0..5) or the string ``"random"``;
    colours are assigned once the player count is known.
    """

    color: Any = "random"          # game colour index or "random"
    slot: Any = None                # player slot (0-based); None = list position
    enabled: bool = True
    human: Any = False              # True, False or "random"
    faction: str = "random"
    towns: Any = None              # int, "random" or None = as set for its kind
    hero_class: str = "random"
    hero_name: str = ""
    # Arena only: creatures by level ("1".."4"), each a list of creature ids
    # or "random" (first stack, then the extra stack of that level).
    arena_units: dict = field(default_factory=dict)
    arena_hero: str = "random"      # arena only: "might", "magic" or "random"
    # Arena only: {"might" / "magic": {skill: rank 1-5}} for two heroes, {"one": ...}
    # for a single hero of any class; ranks left over are given out by the generator.
    arena_skills: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PlayerConfig":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class GenerationConfig:
    # identity / output
    seed: Any = None                    # int or None (= random)
    title: str = ""                     # in-map title (optional until save)
    filename: str = ""                  # output file name (optional until save)
    description: str = ""
    notes: str = ""
    language: str = "pl"                # language of in-map text

    # Classic or compact arena.  Single hero is a Classic option, not
    # a mode: "yes", "no" or "random".
    map_mode: str = "classic"
    single_hero: Any = "no"
    # Arena: land or water duel, and the two free army slots (the same for
    # both players): "hero", a creature level "1".."4", or "random".
    arena_terrain: str = "random"
    arena_scene: str = "random"     # landscape, one of ARENA_SCENES
    arena_extra: list = field(default_factory=lambda: ["random", "random"])

    # map shape
    size: str = "random"                # key of SIZES or "random"
    underground: str = "random"         # yes (both) / no / only / random
    # The helmet on the list of maps: 0..4 or "random".
    difficulty: Any = 1
    water: str = "random"               # random/none/normal/islands/percent
    water_percent: Any = None           # optional 0..100, overrides water mode
    # Biomes, grounds and liquids of the surface and of the caves: USUAL alone
    # for what is usual there, none chosen = any of them by chance.
    biomes: list = field(default_factory=lambda: [USUAL])
    cave_biomes: list = field(default_factory=lambda: [USUAL])

    # players / teams
    player_count: Any = None            # 2-6, None = random
    human_count: Any = None             # None = random
    faction_mode: str = "random_town"   # random_town / concrete / random
    ffa: Any = True                     # True / False (see teams) / "random"
    teams: Any = None                   # list[list[int]] or None
    players: list[PlayerConfig] = field(default_factory=list)

    # layout
    template: str = "random"
    custom_positions: Any = None        # list[[x, y]] when template == custom
    custom_positions_norm: Any = None   # list[[fx, fy]] in 0..1, scaled to size
    start_distance: Any = None          # minimum tile distance, None = auto

    # content
    human_towns: Any = 1                # towns of every person (int or "random")
    computer_towns: Any = 1             # and of every computer player
    hero_level: Any = 1                 # 1-70 or "random" (1-6), the same for all
    generator_mode: str = "balanced"    # balanced / fun / random
    quest_gates: Any = "yes"            # gates, garrisons and the dark castle: yes / no / random
    passage_kinds: list = field(default_factory=lambda: list(PASSAGE_KINDS))
    gate_tasks: list = field(default_factory=lambda: list(GATE_TASKS))
    pandora: Any = "yes"                # Pandora's boxes and hidden finds: yes / no / random
    find_kinds: list = field(default_factory=lambda: list(FIND_KINDS))
    box_kinds: list = field(default_factory=lambda: list(BOX_KINDS))
    mission_huts: Any = "yes"           # yes / no / random
    hire_kinds: list = field(default_factory=lambda: list(HIRE_KINDS))
    hut_kinds: list = field(default_factory=lambda: list(HUT_KINDS))
    hut_rewards: list = field(default_factory=lambda: list(HUT_REWARDS))
    # Arsenals: the town building that sells potions (each faction has its own
    # name for it) and its adventure-map version.  yes / no / random
    blacksmith: Any = "yes"
    # Some buildings forbidden in the towns of all players, the same for each.
    town_bans: Any = "no"
    # Neutral towns with random buildings, some forbidden; else the default ones.
    neutral_variety: Any = "yes"
    protect_events: bool = True
    # "game" leaves the size of the armies to the game, which draws it at every
    # start by the level the players choose; a number and "random" (one of
    # MONSTER_LEVELS) write it into the map.
    monster_strength: Any = "game"
    mixed_monsters: bool = True
    decoration: str = "normal"          # none / sparse / normal / dense / random
    max_objects: Any = None

    def __post_init__(self):
        # Single hero used to be its own mode; normalise old configs to the
        # Classic option so saved settings keep loading.
        if self.map_mode == "single_hero":
            self.map_mode = "classic"
            self.single_hero = "yes"
        # A random map type is gone: the settings of the two have little in common.
        if self.map_mode == "random":
            self.map_mode = "classic"
        self.single_hero = tri(self.single_hero, "no")
        self.mission_huts = tri(self.mission_huts, "yes")
        self.quest_gates = tri(self.quest_gates, "yes")
        self.pandora = tri(self.pandora, "yes")
        self.blacksmith = tri(self.blacksmith, "yes")
        self.town_bans = tri(self.town_bans, "no")
        self.neutral_variety = tri(self.neutral_variety, "yes")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["players"] = [p.to_dict() for p in self.players]
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "GenerationConfig":
        data = dict(data or {})
        raw_players = data.pop("players", []) or []
        if "hero_level" not in data and data.get("hero_level_mode") in ("veteran", "random"):
            data["hero_level"] = "random"      # settings saved by older versions
        if data.get("biome_mode") == "one" and data.get("biome", "random") != "random":
            data.setdefault("biomes", [data["biome"]])
        if "cave_biomes" not in data:              # one list for both, and none was the usual ones
            chosen = list(data.get("biomes") or [USUAL])
            data.update(biomes=chosen, cave_biomes=chosen if data.get("underground") == "only" else [USUAL])
        if "events" in data:                       # one switch for both, once
            data.setdefault("quest_gates", data["events"])
            data.setdefault("pandora", data["events"])
        if "town_count" in data:                   # one number for both, once
            data.setdefault("human_towns", data["town_count"])
            data.setdefault("computer_towns", data["town_count"])
            raw_players = [dict(p, towns=None) if p.get("towns") == "random" else p
                           for p in raw_players]
        kinds = data.get("hut_kinds") or ()
        if "hire" in kinds:                        # once one of the missions
            data["hut_kinds"] = [k for k in kinds if k != "hire"] or list(HUT_KINDS)
        if data.pop("hire", "yes") == "no":        # once a switch
            data["hire_kinds"] = []
        if "bonus" in (data.get("box_kinds") or ()):       # once one kind
            data["box_kinds"] = [n for k in data["box_kinds"]
                                 for n in (("attack", "defence", "magic") if k == "bonus" else (k,))]
        for key, now in OLD_HUT_WORDS.items():
            if data.get(key):
                data[key] = list(dict.fromkeys(now.get(k, k) for k in data[key]))
        known = {f.name for f in fields(cls)}
        cfg = cls(**{k: v for k, v in data.items() if k in known})
        cfg.players = [PlayerConfig.from_dict(p) for p in raw_players]
        return cfg

    def validate(self) -> list[str]:
        errors: list[str] = []
        messages = {
            "required": "map file name is required",
            "forbidden": 'map file name contains a character not allowed on '
                         'Windows: \\ / : * ? " < > |',
            "trailing": "map file name cannot end with a dot or space",
            "reserved": "map file name is a reserved Windows device name",
            "too_long": "map file name is too long",
        }
        if str(self.filename or "").strip():
            errors.extend(messages[code] for code in filename_errors(self.filename))
        if self.language not in ("pl", "en"):
            errors.append(f"unknown language: {self.language!r}")
        if self.map_mode not in ("classic", "arena"):
            errors.append(f"unknown map mode: {self.map_mode!r}")
        # Settings saved by older versions: a Dream Teacher is no passage.
        if isinstance(self.passage_kinds, (list, tuple)) and "dreams" in self.passage_kinds:
            self.passage_kinds = [k for k in self.passage_kinds if k != "dreams"] or list(PASSAGE_KINDS)
        for key, known in (("hut_kinds", HUT_KINDS), ("hut_rewards", HUT_REWARDS),
                           ("passage_kinds", PASSAGE_KINDS), ("gate_tasks", GATE_TASKS),
                           ("find_kinds", FIND_KINDS), ("box_kinds", BOX_KINDS)):
            chosen = getattr(self, key)
            if not isinstance(chosen, (list, tuple)) or not chosen or set(chosen) - set(known):
                errors.append(f"{key} must list some of: {', '.join(known)}")
        if not isinstance(self.hire_kinds, (list, tuple)) or set(self.hire_kinds) - set(HIRE_KINDS):
            errors.append(f"hire_kinds may list: {', '.join(HIRE_KINDS)}")
        for key in ("single_hero", "quest_gates", "pandora", "blacksmith", "mission_huts",
                    "town_bans", "neutral_variety"):
            value = tri(getattr(self, key))
            setattr(self, key, value)
            if value not in TRI_STATES:
                errors.append(f"{key} must be yes, no or random, not {value!r}")
        for biome in (*self.biomes, *self.cave_biomes):
            if biome not in BIOME_CHOICES:
                errors.append(f"unknown biome: {biome!r}")
        if self.single_hero == "yes" and self.map_mode == "arena":
            errors.append("single-hero cannot be combined with an arena map")
        if self.arena_terrain not in ARENA_TERRAINS:
            errors.append(f"unknown arena terrain: {self.arena_terrain!r}")
        if self.arena_scene not in ARENA_SCENES:
            errors.append(f"unknown arena landscape: {self.arena_scene!r}")
        elif self.arena_scene != "random" and self.arena_terrain in ("land", "water") and \
                (self.arena_scene in SEA_SCENES) != (self.arena_terrain == "water"):
            errors.append(f"the {self.arena_scene} arena is not a {self.arena_terrain} one")
        extras = list(self.arena_extra or [])
        if len(extras) > 2 or any(str(e) not in (*EXTRA_OPTIONS, "random") for e in extras):
            errors.append(f"invalid arena extra slots: {extras!r}")
        elif len(extras) == 2 and extras[0] == extras[1] and extras[0] != "random":
            errors.append("the two extra arena slots must differ")
        if self.size not in (*SIZES, "random"):
            errors.append(f"unknown map size: {self.size!r}")
        if self.underground not in ("yes", "no", "only", "random"):
            errors.append(f"unknown underground value: {self.underground!r}")
        if self.difficulty in ("auto", "game"):      # older settings
            self.difficulty = 1
        if not (self.difficulty == "random" or
                (isinstance(self.difficulty, int) and 0 <= self.difficulty <= 4)):
            errors.append(f"invalid difficulty: {self.difficulty!r}")
        if self.water in ("auto", "percent"):
            self.water = "random"
        if self.water not in WATER_MODES:
            errors.append(f"unknown water mode: {self.water!r}")
        if self.water_percent not in (None, "", "random"):
            try:
                pct = int(self.water_percent)
                if not 0 <= pct <= 100:
                    errors.append("water_percent must be between 0 and 100")
            except (TypeError, ValueError):
                errors.append("water_percent must be a number or 'random'")
        if self.hero_level != "random":
            try:
                if not 1 <= int(self.hero_level) <= MAX_HERO_LEVEL:
                    errors.append(f"hero_level must be between 1 and {MAX_HERO_LEVEL}")
            except (TypeError, ValueError):
                errors.append("hero_level must be a number or 'random'")
        if self.player_count is not None:
            try:
                n = int(self.player_count)
                if not 2 <= n <= 6:
                    errors.append("player_count must be between 2 and 6")
            except (TypeError, ValueError):
                errors.append("player_count must be a number")
        if self.human_count is not None:
            try:
                h = int(self.human_count)
                if not 0 <= h <= 6:
                    errors.append("human_count must be between 0 and 6")
            except (TypeError, ValueError):
                errors.append("human_count must be a number")
        if self.faction_mode not in ("random_town", "concrete", "random"):
            errors.append(f"unknown faction mode: {self.faction_mode!r}")
        if self.template not in TEMPLATES:
            self.template = "random"
        if self.generator_mode not in GENERATOR_MODES:
            errors.append(f"unknown generator mode: {self.generator_mode!r}")
        if self.monster_strength not in (None, "game", "random"):
            try:
                ms = float(self.monster_strength)
                if not 0.2 <= ms <= 4.0:
                    errors.append("monster_strength must be between 0.2 and 4.0")
            except (TypeError, ValueError):
                errors.append("monster_strength must be a number, 'game' or 'random'")
        if self.decoration not in DECORATION_LEVELS:
            errors.append(f"unknown decoration level: {self.decoration!r}")
        if self.ffa not in (True, False, "random"):
            errors.append(f"ffa must be true, false or 'random', not {self.ffa!r}")
        if not self.ffa and self.teams:
            seen_team_slots = set()
            for group in self.teams:
                if not isinstance(group, (list, tuple)) or not group:
                    errors.append("each team must be a non-empty list of player slots")
                    continue
                for slot in group:
                    if not isinstance(slot, int) or not 0 <= slot <= 5:
                        errors.append(f"invalid player slot in team: {slot!r}")
                    elif slot in seen_team_slots:
                        errors.append(f"player slot {slot} appears in more than one team")
                    else:
                        seen_team_slots.add(slot)
        for p in self.players:
            if p.color not in ("random", None, ""):
                try:
                    color = int(p.color)
                except (TypeError, ValueError):
                    color = None
                if color is None or not 0 <= color <= 5:
                    errors.append(f"invalid player colour: {p.color!r}")
            if p.faction not in FACTION_CHOICES:
                errors.append(f"invalid faction for player: {p.faction!r}")
            if p.arena_hero not in ("random", "might", "magic"):
                errors.append(f"invalid arena hero: {p.arena_hero!r}")
            for ranks in (p.arena_skills or {}).values():
                level = MAX_HERO_LEVEL if self.hero_level == "random" else int(self.hero_level)
                if set(ranks) - set(SKILL_ORDER) or not fits(ranks) or sum(ranks.values()) > points(level, p.faction == "might"):
                    errors.append(f"skills no hero can have: {ranks!r}")
            if p.hero_class not in HERO_CLASS_CHOICES:
                errors.append(f"invalid hero class for player: {p.hero_class!r}")
        return errors


@dataclass
class ResolvedConfig:
    seed: int
    size: int
    levels: int
    cave_only: bool                     # one level, all of it underground
    title: str
    description: str
    notes: str
    language: str
    difficulty: int
    water: str
    water_percent: int
    player_count: int
    human_count: int
    faction_mode: str
    template: str
    generator_mode: str
    single_hero: bool
    hero_level: int
    passage_kinds: tuple            # none when the switch is off
    gate_tasks: tuple
    pandora: bool
    find_kinds: tuple
    box_kinds: tuple
    mission_huts: bool
    hire_kinds: tuple
    hut_kinds: tuple
    hut_rewards: tuple
    blacksmith: bool
    town_bans: bool
    neutral_variety: bool
    biomes: tuple                   # (ground or None, biome) pairs of the first level, none = the usual
    cave_biomes: tuple              # the same for the caves below it
    liquids: tuple                  # some of LIQUIDS wanted on the surface
    cave_liquids: tuple             # and underground
    protect_events: bool
    monster_strength: float
    game_counts: bool               # the game decides how many monsters there are
    mixed_monsters: bool
    decoration: str
    arena: bool
    arena_water: bool
    arena_scene: str                # "" when there is no arena
    arena_extra: list[str]
    player_specs: list[dict]
    teams: list[int]
    custom_positions: list[tuple[float, float]] | None


def _rand_choice(rng: random.Random, seq):
    return rng.choice(list(seq))


def _grounds(keys, rng: random.Random) -> tuple[list, tuple]:
    """``(biomes and grounds, liquids)`` of a level; no grounds are the usual ones."""
    if not keys:
        keys = rng.sample(sorted(GROUNDS), 1 if rng.random() < 0.2 else rng.randint(3, 8))
        keys += [k for k in LIQUIDS if rng.random() < 0.25]
    keys = dict.fromkeys(keys)
    return ([k for k in keys if k != USUAL and k not in LIQUIDS],
            tuple(k for k in LIQUIDS if k in keys))


def resolve(cfg: GenerationConfig, *, seed: int | None = None) -> ResolvedConfig:
    """Turn a possibly-random config into concrete values."""
    errors = cfg.validate()
    if errors:
        raise ValueError("; ".join(errors))

    if seed is None:
        seed = int(cfg.seed) if cfg.seed not in (None, "") else random.SystemRandom().randint(0, 0xFFFFFFFF)
    seed = int(seed) & 0xFFFFFFFF
    rng = random.Random(seed)
    # The three-state switches roll on their own stream, so turning one of
    # them on or off does not change the rest of the map's settings.
    dice = random.Random(seed ^ 0x3D5A7E11)
    rolled = {key: _roll(tri(getattr(cfg, key)), dice)
              for key in ("single_hero", "quest_gates", "pandora", "blacksmith")}
    # Left to chance, some maps are all of one biome; most mix many of them.
    one_biome, biome = dice.random() < 0.25, dice.choice(BIOMES)
    drawn = random.Random(seed ^ 0x62D1A3C7)
    chosen, liquids = _grounds(cfg.biomes, drawn)
    caves, cave_liquids = _grounds(cfg.cave_biomes, drawn)
    chosen = chosen or ([biome] if one_biome else [])
    random_teams = cfg.ffa == "random" and dice.random() < 0.5
    generator_mode = cfg.generator_mode
    if generator_mode == "random":
        generator_mode = dice.choice(("balanced", "fun"))
    decoration = cfg.decoration
    if decoration == "random":
        decoration = dice.choice(("none", "sparse", "normal", "dense"))
    faction_mode = cfg.faction_mode
    if faction_mode == "random":
        faction_mode = dice.choice(("random_town", "concrete"))
    mission_huts = _roll(tri(cfg.mission_huts), dice)
    # The later switches roll last, for the same reason.
    late = random.Random(seed ^ 0x5B1D9C27)
    town_bans, neutral_variety = (_roll(tri(getattr(cfg, key)), late)
                                  for key in ("town_bans", "neutral_variety"))

    size_key = cfg.size
    if size_key == "random":
        size_key = _rand_choice(rng, SIZES)
    size = SIZES[size_key]

    difficulty = rng.randrange(5) if cfg.difficulty == "random" else cfg.difficulty
    strength = cfg.monster_strength
    if strength == "random":
        strength = rng.choice(list(MONSTER_LEVELS))
    game_counts = strength in (None, "game")
    monster_strength = 1.0 if game_counts else float(strength)

    arena_mode = cfg.map_mode == "arena"
    single_hero = rolled["single_hero"] and not arena_mode

    hero_level = 1
    if cfg.hero_level != 1:
        hero_level = rng.randint(1, 6) if cfg.hero_level == "random" else int(cfg.hero_level)

    arena_water = False
    arena_scene = ""
    arena_extra: list[str] = []
    if arena_mode:
        terrain = cfg.arena_terrain
        arena_scene = cfg.arena_scene
        if terrain == "random":
            terrain = "water" if rng.random() < 0.35 else "land"
            if arena_scene != "random":
                terrain = "water" if arena_scene in SEA_SCENES else "land"
        arena_water = terrain == "water"
        arena_extra = resolve_extras(cfg.arena_extra, rng)
        if arena_scene == "random":
            arena_scene = dice.choice(SEA_SCENES if arena_water else LAND_SCENES)
        size = ARENA_SIZE
        levels, cave_only = 1, False
        template_forced = "corners"
        water = "none"
        water_percent = 0
        player_count = 2
        human_count = 1
    else:
        template_forced = None
        depth = cfg.underground
        if depth == "random":
            depth = rng.choice(("no", "only", "yes"))
        levels, cave_only = 2 if depth == "yes" else 1, depth == "only"

        # Caves alone have no sea, only the small lakes every cave may have.
        water = "none" if cave_only else cfg.water
        water_percent = cfg.water_percent
        if water in ("auto", "random", "percent"):
            water = rng.choice(["none", "normal", "normal", "normal", "islands"])
        if water_percent in (None, "", "random"):
            if water == "none":
                water_percent = 0
            elif water == "islands":
                water_percent = rng.randint(40, 65)
            else:
                water_percent = rng.randint(8, 30)
        else:
            water_percent = 0 if water == "none" else int(water_percent)
        if water_percent <= 0:
            water = "none"

        player_count = cfg.player_count
        if player_count is None:
            player_count = rng.randint(2, 4 if size <= 76 else 6)
        player_count = max(2, min(6, int(player_count)))
        human_count = cfg.human_count
        if human_count is None:
            human_count = 1
        human_count = max(0, min(player_count, int(human_count)))

    # Colours.  Each player slot may pin a concrete colour; otherwise the
    # remaining colours are drawn at random once the player count is known.
    # This keeps the colour set fresh for small maps while still honouring
    # explicit choices made in the player cards.
    all_colors = [0, 1, 2, 3, 4, 5]
    slot_overrides: dict[int, PlayerConfig] = {}
    for pos, p in enumerate(cfg.players):
        if not p.enabled:
            continue
        slot = int(p.slot) if p.slot not in (None, "") else pos
        slot_overrides[slot] = p

    if arena_mode:
        colors = [0, 1]
    else:
        colors: list[Any] = [None] * player_count
        used: set[int] = set()
        for slot in range(player_count):
            override = slot_overrides.get(slot)
            wanted = override.color if override else "random"
            if wanted not in (None, "random", ""):
                wanted = int(wanted)
                if wanted in all_colors and wanted not in used:
                    colors[slot] = wanted
                    used.add(wanted)
        free = [c for c in all_colors if c not in used]
        rng.shuffle(free)
        for slot in range(player_count):
            if colors[slot] is None:
                colors[slot] = free.pop(0)

    def towns_of(count: Any) -> int:
        return rng.randint(1, 3) if count == "random" else max(1, min(4, int(count)))

    # Drawn once for all people and once for all computers: neither is luckier.
    kind_towns = {True: towns_of(cfg.human_towns), False: towns_of(cfg.computer_towns)}
    player_specs = []
    thrown: list[int] = []             # players left to chance: person or computer
    for slot in range(player_count):
        color = colors[slot]
        override = slot_overrides.get(slot)
        faction = override.faction if override else "random"
        hero_class = override.hero_class if override else "random"
        human = override.human if override else slot < human_count
        if human == "random":
            thrown.append(slot)
            human = rng.random() < 0.5
        player_specs.append(dict(
            color=color,
            human=bool(human),
            faction=faction,
            towns=override.towns if override else None,
            hero_class=hero_class,
            hero_name=override.hero_name if override else "",
            arena_units=dict(override.arena_units or {}) if override else {},
            arena_hero=override.arena_hero if override else "random",
            arena_skills=dict(override.arena_skills or {}) if override else {},
        ))

    # Somebody has to play: one of those left to chance, before anybody else.
    if thrown and not any(p["human"] for p in player_specs):
        player_specs[rng.choice(thrown)]["human"] = True
    if human_count and not any(p["human"] for p in player_specs):
        for p in player_specs[:human_count]:
            p["human"] = True
    for p in player_specs:
        if arena_mode:
            p["towns"] = 1
        else:
            p["towns"] = kind_towns[p["human"]] if p["towns"] in (None, "") else towns_of(p["towns"])

    # Teams: FFA by default; otherwise group the players.
    teams: list[int]
    if random_teams and len(colors) >= 3 and not arena_mode:
        # Two or three teams of (nearly) equal size.
        order = list(colors)
        dice.shuffle(order)
        n_teams = 3 if len(order) >= 6 and dice.random() < 0.5 else 2
        teams = [sum(1 << c for c in order[i::n_teams]) for i in range(n_teams)]
    elif cfg.ffa or not cfg.teams:
        teams = [1 << p["color"] for p in player_specs]
    else:
        used_slots: set[int] = set()
        teams = []
        for group in cfg.teams:
            mask = 0
            for item in group:
                slot = int(item)
                if not 0 <= slot < player_count or slot in used_slots:
                    continue
                mask |= 1 << colors[slot]
                used_slots.add(slot)
            if mask:
                teams.append(mask)
        for slot in range(player_count):
            if slot not in used_slots:
                teams.append(1 << colors[slot])
        if len(teams) == 1 and len(colors) > 1:
            # Without an enemy there is no game: two halves instead.
            teams = [sum(1 << c for c in colors[i::2]) for i in range(2)]

    template = template_forced or cfg.template
    if template == "random":
        template = _rand_choice(rng, [
            "scattered", "diamond", "circle", "plus", "corners", "ring",
            "edges", "cross", "square", "star", "clock", "lines", "pairs",
        ])

    title = cfg.title.strip()
    if not title:
        # A name is needed in the map header, but the user does not have to
        # supply one just to generate.  The save dialog requires the real
        # title and rewrites this placeholder.
        default_titles = {"pl": "Mapa losowa", "en": "Random Map"}
        title = f"{default_titles.get(cfg.language, 'Random Map')} {seed:08X}"

    custom_positions = None
    if cfg.custom_positions_norm:
        # Visual square coordinates, kept normalized; the layout module
        # converts them to storage cells once, after terrain exists.
        custom_positions = [
            (max(0.0, min(1.0, float(fx))), max(0.0, min(1.0, float(fy))))
            for fx, fy in cfg.custom_positions_norm
        ]
    elif cfg.custom_positions:
        # Legacy storage-cell coordinates are converted to the visual square
        # so both input forms follow the same path.
        custom_positions = [
            storage_to_visual(float(x), float(y), size)
            for x, y in cfg.custom_positions
        ]

    return ResolvedConfig(
        seed=seed,
        size=size,
        levels=levels,
        cave_only=cave_only,
        title=title,
        description=cfg.description,
        notes=cfg.notes,
        language=cfg.language,
        difficulty=difficulty,
        water=water,
        water_percent=water_percent,
        player_count=player_count,
        human_count=human_count,
        faction_mode=faction_mode,
        template=template,
        generator_mode=generator_mode,
        single_hero=single_hero,
        hero_level=hero_level,
        passage_kinds=tuple(k for k in PASSAGE_KINDS if rolled["quest_gates"] and k in cfg.passage_kinds),
        gate_tasks=tuple(k for k in GATE_TASKS if k in cfg.gate_tasks),
        pandora=rolled["pandora"],
        find_kinds=tuple(k for k in FIND_KINDS if k in cfg.find_kinds),
        box_kinds=tuple(k for k in BOX_KINDS if k in cfg.box_kinds),
        mission_huts=mission_huts,
        hire_kinds=tuple(k for k in HIRE_KINDS if k in cfg.hire_kinds) if mission_huts else (),
        hut_kinds=tuple(k for k in HUT_KINDS if k in cfg.hut_kinds),
        hut_rewards=tuple(k for k in HUT_REWARDS if k in cfg.hut_rewards),
        blacksmith=rolled["blacksmith"],
        town_bans=town_bans,
        neutral_variety=neutral_variety,
        # Left to chance, caves are made of cave floor and not of a meadow.
        biomes=tuple(GROUNDS.get(key, (None, key)) for key in (caves if cave_only else chosen)),
        cave_biomes=tuple(GROUNDS.get(key, (None, key)) for key in caves),
        liquids=liquids, cave_liquids=cave_liquids,
        protect_events=cfg.protect_events,
        monster_strength=monster_strength,
        game_counts=game_counts,
        mixed_monsters=bool(cfg.mixed_monsters),
        decoration=decoration,
        arena=arena_mode,
        arena_water=arena_water,
        arena_scene=arena_scene,
        arena_extra=arena_extra,
        player_specs=player_specs,
        teams=teams,
        custom_positions=custom_positions,
    )
