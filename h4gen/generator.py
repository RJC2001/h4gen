"""High-level map generation pipeline."""

from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass

from . import h4map, names
from .config import GenerationConfig, ResolvedConfig, resolve
from .data import (
    Catalog,
    load_or_scan_catalog,
    load_roster,
)
from .h4map import FACTION_BITS, FACTION_KEYS
from .layout import choose_start_positions, visual_anchors, visual_to_storage
from .objects import (
    FACTION_CLASSES,
    Placer,
    choose_guard,
    choose_hero_template,
    choose_mine_template,
    choose_mission_hut,
    choose_town_template,
    coast_ok,
    arena_starting_army,
    group_guards,
    hero_bytes,
    is_coast_template,
    is_water_template,
    make_army_object,
    make_mission_guard,
    make_seer_hut,
    make_sign,
    make_town,
    mission_guard_army,
    mission_hut_faction,
    mission_reward,
    monster_army,
    starting_army,
    template_footprint,
)
from .terrain import FACTION_TERRAIN, generate_terrain, paint_biomes

PLAYER_TEXT = {
    "pl": {0: "Czerwony", 1: "Niebieski", 2: "Zielony", 3: "Pomarańczowy", 4: "Fioletowy", 5: "Morski"},
    "en": {0: "Red", 1: "Blue", 2: "Green", 3: "Orange", 4: "Purple", 5: "Teal"},
}

START_MINE_MODELS = ("mine.Sawmill", "mine.ore pit")


@dataclass
class GenerationResult:
    path: str
    seed: int
    size: int
    levels: int
    title: str
    player_count: int
    object_count: int
    elapsed: float
    warnings: list[str]


def _faction_for_rng(rng: random.Random) -> str:
    return rng.choice(FACTION_KEYS)


def _towns_mask(faction: str, random_town: bool) -> int:
    if random_town:
        return 0x3F
    return FACTION_BITS.get(faction, 0x3F)


def _spot_for(placer: Placer, tmpl, level: int, *, radius: int = 1,
              near=None, max_radius=None, predicate=None) -> tuple[int, int] | None:
    """Find a spot that fits the model's real footprint on the right surface."""
    water = is_water_template(tmpl)
    coast = is_coast_template(tmpl)
    return placer.find_spot(
        level, radius, near=near, max_radius=max_radius, predicate=predicate,
        water=water, coast=coast, footprint=template_footprint(tmpl),
    )


def _place_many(placer: Placer, templates, count: int, *, level: int, radius: int,
                rng: random.Random, near=None, max_radius=None,
                owner=None, predicate=None, unique: bool = False):
    """Place up to ``count`` objects and return the placed records.

    Water and shoreline templates are routed to the correct surface, so a
    shipwreck or a buoy can no longer appear in the middle of a field.
    """
    placed = []
    used = set()
    for _ in range(count):
        pool = templates
        if unique:
            pool = [t for t in templates if (t.type, t.model) not in used]
        if not pool:
            break
        chosen = None
        for _attempt in range(min(8, len(pool))):
            tmpl = rng.choice(pool)
            if unique and (tmpl.type, tmpl.model) in used:
                continue
            spot = _spot_for(placer, tmpl, level, radius=radius, near=near,
                             max_radius=max_radius, predicate=predicate)
            if spot is None:
                continue
            obj = placer.add_template(tmpl, spot[0], spot[1], level,
                                      owner=owner, radius=radius)
            placed.append(obj)
            used.add((tmpl.type, tmpl.model))
            chosen = tmpl
            break
        if chosen is None:
            continue
    return placed


def _guard_object(placer: Placer, obj, guards: dict, strength: float,
                  rng: random.Random, footprint: int = 0) -> bool:
    """Place one random-monster guard directly beside a valuable object."""
    if not guards:
        return False
    tier = int(round(strength + rng.uniform(-0.9, 0.9)))
    tmpl = choose_guard(guards, tier, rng)
    if tmpl is None:
        return False
    spot = placer.find_adjacent(obj)
    if spot is None:
        return False
    placer.add_template(tmpl, spot[0], spot[1], obj.level, radius=footprint)
    return True


def _spawn_hero(placer: Placer, catalog: Catalog, roster, spec: dict,
                spot: tuple[int, int], *, cfg: GenerationConfig,
                rng: random.Random, used_portraits: set[int],
                level: int = 1, preconfigured: bool = False,
                arena: bool = False) -> bool:
    faction = spec["faction"]
    class_name = spec["hero_class"]
    allowed = FACTION_CLASSES.get(faction, ())
    if preconfigured and (class_name == "random" or class_name not in allowed):
        class_name = allowed[0] if allowed else "random"
    elif class_name != "random" and allowed and class_name not in allowed:
        # A hero must belong to the faction whose town it defends.
        class_name = rng.choice(allowed)
    htmpl = choose_hero_template(catalog, class_name, rng)
    if htmpl is None:
        return False
    hb = hero_bytes(
        htmpl,
        class_name=class_name,
        faction=faction,
        roster=roster,
        rng=rng,
        used_portraits=used_portraits,
        name=spec.get("hero_name", ""),
        level=8 if arena else level,
    )
    if arena:
        army = arena_starting_army(faction, rng)
    else:
        army = starting_army(faction, 0, rng)
    raw = make_army_object(spot[0], spot[1], 0, spec["color"], army, hb)
    placer.add(raw, "__army__", spot[0], spot[1], 0, radius=1)
    return True


def _find_gate_pair(cat: Catalog):
    groups: dict[str, list] = {}
    for t in cat.of_type("subterranean_gate"):
        groups.setdefault(t.source, []).append(t)
    for source, items in groups.items():
        by_level = {}
        for t in items:
            by_level.setdefault(t.level, t)
        if len(by_level) >= 2:
            levels = sorted(by_level)
            return by_level[levels[0]], by_level[levels[1]]
    return None


def _seer_style(cat: Catalog) -> tuple[str, str, str]:
    for tmpl in cat.of_type("seers_hut"):
        if tmpl.model:
            return tmpl.model, tmpl.major or "earthly", tmpl.minor or ""
    return "Seer's hut.Earthy", "earthly", ""


def _place_mission_hut(placer: Placer, catalog: Catalog, starts, *,
                       index: int, strength: float, rng: random.Random,
                       size: int, language: str = "pl",
                       artifact_ids: list[int] | None = None,
                       used_models: set[str] | None = None) -> bool:
    """Place a named guard army and a one-time mission hut.

    The hut is placed first and the guard on an access cell touching its
    footprint, so the neutral stack really blocks the mission target.  Exactly
    one reward category (resources, artifact, units or experience) is written.
    """
    texts = names.mission_texts(language)
    for _ in range(80):
        spot = placer.find_spot(0, 2)
        if spot is None:
            break
        if placer.distance_to_all(spot[0], spot[1], starts) < max(10, size * 0.14):
            continue
        tmpl = choose_mission_hut(catalog, placer.grid.get(spot[0], spot[1], 0), rng,
                                  exclude=used_models)
        if tmpl is None:
            return False
        footprint = template_footprint(tmpl) or (2, 2)
        probe = type("Probe", (), {"x": spot[0], "y": spot[1], "level": 0,
                                    "footprint": footprint})()
        guard_spot = placer.find_adjacent(probe)
        if guard_spot is None:
            continue
        terrain = placer.grid.get(spot[0], spot[1], 0)
        faction = mission_hut_faction(tmpl.model, rng)
        stacks, reward_creature = mission_guard_army(
            faction, terrain, strength, rng)
        var_name = f"H4GenQuest{index + 1}"
        category = rng.choice(("resources", "artifact", "units", "experience"))
        if category == "artifact" and not artifact_ids:
            category = "units"
        reward = mission_reward(
            stacks, faction, rng, reward_text=texts["reward"],
            category=category, reward_creature=reward_creature,
            artifact_ids=artifact_ids,
        )
        hut_raw = make_seer_hut(
            spot[0], spot[1], 0, model=tmpl.model,
            major=tmpl.major or "earthly", minor=tmpl.minor or "",
            title=texts["title"], quest_text=texts["quest"],
            intro_text=texts["intro"], waiting_text=texts["waiting"],
            var_name=var_name, reward_actions=reward,
            final_text=texts["final"],
        )
        placer.add(hut_raw, "seers_hut", spot[0], spot[1], 0,
                   footprint=footprint)
        # Recompute the access cell now that the hut footprint is reserved.
        hut = placer.objects[-1]
        guard_spot = placer.find_adjacent(hut)
        if guard_spot is None:
            placer.objects.pop()
            placer.occupied.difference_update(
                (spot[0] + dx, spot[1] + dy, 0)
                for dx in range(footprint[0]) for dy in range(footprint[1]))
            continue
        guard_raw = make_mission_guard(
            guard_spot[0], guard_spot[1], 0, stacks, var_name, texts["guard"],
        )
        placer.add(guard_raw, "__army__", guard_spot[0], guard_spot[1], 0,
                   radius=0)
        if used_models is not None:
            used_models.add(tmpl.model)
        return True
    return False



def _arena_start_positions(grid, size: int,
                            rng: random.Random) -> list[tuple[int, int]]:
    """Two opposite starts placed close together for a fast arena duel."""
    c = (size - 1) // 2
    d = max(6, size // 10)
    pairs = [
        ((c - d, c), (c + d, c)),
        ((c, c - d), (c, c + d)),
        ((c - d, c - d), (c + d, c + d)),
        ((c - d, c + d), (c + d, c - d)),
    ]
    rng.shuffle(pairs)
    for a, b in pairs:
        if all(grid.get(x, y, 0) != 0 for x, y in (a, b)):
            return [a, b]
    # Fall back to any land cells near the middle.
    land = [cell for cell in grid.land_cells(0)
            if abs(cell[0] - c) + abs(cell[1] - c) <= size // 6]
    rng.shuffle(land)
    return land[:2] if len(land) >= 2 else land


def generate(
    cfg: GenerationConfig,
    *,
    game_dir: str,
    output_path: str,
    app_data_dir: str,
    seed: int | None = None,
    catalog: Catalog | None = None,
    progress=None,
) -> GenerationResult:
    started = time.time()
    warnings: list[str] = []
    rc = resolve(cfg, seed=seed)

    rng = random.Random(rc.seed ^ 0x9E3779B9)

    if progress:
        progress("catalog", 0, 1)
    if catalog is None:
        catalog = load_or_scan_catalog(
            game_dir, app_data_dir,
            progress=lambda a, b, name: progress("catalog", a, b) if progress else None,
        )
    roster = load_roster(game_dir, app_data_dir)
    if not roster:
        warnings.append("The game's hero roster could not be read; heroes will be random.")

    if progress:
        progress("terrain", 0, 1)
    grid = generate_terrain(
        size=rc.size, levels=rc.levels, water_percent=rc.water_percent,
        seed=rc.seed, water_mode=rc.water,
    )

    if rc.arena:
        starts = _arena_start_positions(grid, rc.size, rng)
    else:
        starts = choose_start_positions(
            grid, rc.player_count, template=rc.template, seed=rc.seed,
            custom=rc.custom_positions,
            min_distance=max(8, int(rc.size * 0.17)),
        )
    if len(starts) < rc.player_count:
        warnings.append("Not enough separate land for all requested players; "
                        "some start positions are closer than ideal.")

    # Assign concrete factions (random ones are rolled per player).
    specs = []
    for idx, spec in enumerate(rc.player_specs):
        faction = spec["faction"]
        faction_random = faction == "random"
        if faction_random:
            faction = _faction_for_rng(rng)
        specs.append(dict(spec, faction=faction, faction_random=faction_random,
                          start=starts[idx] if idx < len(starts) else (0, 0)))

    player_terrains = {s["color"]: FACTION_TERRAIN.get(s["faction"], 1) for s in specs}
    start_by_color = {s["color"]: s["start"] for s in specs}
    paint_biomes(grid, player_terrains=player_terrains,
                 start_positions=start_by_color, seed=rc.seed)

    placer = Placer(grid, rng)
    lang = "pl"

    # ---- towns and heroes -------------------------------------------------
    land0 = len(grid.land_cells(0))
    base_scale = max(1.0, land0 / 3000.0)

    town_positions: dict[int, list[tuple[int, int]]] = {}
    hero_count_by_color: dict[int, int] = {}
    used_hero_portraits: set[int] = set()
    all_town_spots: list[tuple[int, int]] = []

    def place_town(spec: dict, *, near=None, max_radius=None,
                   owner: int | None = None) -> tuple[int, int] | None:
        faction = spec["faction"]
        # Player towns are always a concrete faction town so the defending hero
        # (and its class) matches what the player actually starts with.  Only
        # neutral wilderness towns may stay as the editor's random-town object.
        random_town = (owner == 6 and cfg.faction_mode == "random_town"
                       and spec.get("faction_random", False))
        tmpl = choose_town_template(catalog, faction, random_town=random_town, rng=rng)
        if tmpl is None:
            return None
        spot = _spot_for(placer, tmpl, 0, radius=3, near=near,
                         max_radius=max_radius)
        if spot is None:
            return None
        town_owner = spec["color"] if owner is None else owner
        raw = make_town(tmpl, spot[0], spot[1], 0, town_owner,
                        names.town_name(rng, faction))
        placer.add(raw, "town", spot[0], spot[1], 0,
                   footprint=template_footprint(tmpl))
        all_town_spots.append(spot)
        return spot

    def place_hero(spec: dict, anchor: tuple[int, int], *,
                   max_radius: int) -> bool:
        # A hero is an army on land.  Try the requested radius first, then widen
        # the search; never fall back to the town cell itself, because that would
        # stack the hero on top of the town.
        hspot = None
        for radius in (max_radius, max_radius * 2, max(12, rc.size // 3)):
            hspot = placer.find_spot(0, 1, near=anchor, max_radius=radius)
            if hspot is not None:
                break
        if hspot is None:
            hspot = placer.find_spot(0, 1)
        if hspot is None:
            warnings.append("Could not find land for a hero.")
            return False
        if not _spawn_hero(placer, catalog, roster, spec, hspot, cfg=cfg,
                           rng=rng, used_portraits=used_hero_portraits,
                           level=rc.hero_level):
            warnings.append("No hero army template found in the installed maps.")
            return False
        hero_count_by_color[spec["color"]] = (
            hero_count_by_color.get(spec["color"], 0) + 1)
        return True

    if rc.arena:
        for spec in specs:
            start = spec["start"]
            hspot = placer.find_spot(0, 1, near=start, max_radius=5)
            if hspot is None:
                hspot = start
            if not _spawn_hero(placer, catalog, roster, spec, hspot, cfg=cfg,
                               rng=rng, used_portraits=used_hero_portraits,
                               preconfigured=True, arena=True):
                warnings.append("No hero army template found in the installed maps.")
            else:
                hero_count_by_color[spec["color"]] = 1
    else:
        # Home town near every start.
        for spec in specs:
            color = spec["color"]
            town_positions[color] = []
            start = spec["start"]
            placed = place_town(spec, near=start, max_radius=8)
            if placed is None:
                warnings.append("No town template found in the installed maps.")
                continue
            town_positions[color].append(placed)
            if not place_hero(spec, placed, max_radius=7):
                break

        # Additional towns are distributed around the map and their owners
        # are interleaved (round-robin), so two or three towns per player are
        # spread like clock positions instead of forming one cluster.
        planned: list[dict] = []
        remaining = {spec["color"]: max(0, int(spec["towns"]) - 1)
                     for spec in specs}
        while any(remaining.values()):
            for spec in specs:
                color = spec["color"]
                if remaining.get(color, 0) > 0:
                    planned.append(spec)
                    remaining[color] -= 1
        if planned:
            anchors = visual_anchors("circle", len(planned), rng)
            for spec, (u, v) in zip(planned, anchors):
                sx, sy = visual_to_storage(u, v, rc.size)
                placed = place_town(
                    spec, near=(int(round(sx)), int(round(sy))),
                    max_radius=max(8, rc.size // 8))
                if placed is None:
                    placed = place_town(spec, near=spec["start"],
                                        max_radius=max(12, rc.size // 3))
                if placed is None:
                    warnings.append(
                        f"Could not place all towns for colour {spec['color']}.")
                    continue
                town_positions.setdefault(spec["color"], []).append(placed)
                if not rc.single_hero:
                    place_hero(spec, placed, max_radius=8)

        # Neutral towns fill the wilderness exactly like neutral mines.
        neutral_count = max(1, int(round(base_scale * 1.2)))
        for _ in range(neutral_count):
            neutral_spec = dict(specs[rng.randrange(len(specs))])
            neutral_spec["faction_random"] = True
            placed = place_town(neutral_spec, owner=6)
            if placed is None:
                break

    # Only top up a player that ended up with no home town or hero at all;
    # equal counts are already planned, so this is a safety net.
    if not rc.arena:
        target_towns = max((len(v) for v in town_positions.values()), default=0)
        for spec in specs:
            color = spec["color"]
            town_positions.setdefault(color, [])
            if not town_positions[color]:
                while len(town_positions[color]) < max(1, target_towns):
                    placed = place_town(
                        spec, near=spec["start"],
                        max_radius=max(12, rc.size // 2))
                    if placed is None:
                        break
                    town_positions[color].append(placed)
            if hero_count_by_color.get(color, 0) == 0:
                place_hero(spec, spec["start"], max_radius=max(10, rc.size // 2))
        for spec in specs:
            color = spec["color"]
            if len(town_positions.get(color, [])) < target_towns:
                warnings.append(f"Balanced map: colour {color} has fewer towns.")


    # ---- welcome signs ----------------------------------------------------
    for spec in specs:
        start = spec["start"]
        spot = placer.find_spot(0, 1, near=start, max_radius=8)
        if spot:
            pname = PLAYER_TEXT["pl"].get(spec["color"], str(spec["color"]))
            text = f"{rc.title}\n{pname}\nPowodzenia!"
            placer.add(make_sign(spot[0], spot[1], 0, text), "sign",
                       spot[0], spot[1], 0, radius=1)

    # ---- start mines (optional) ------------------------------------------
    if rc.start_mines and not rc.arena:
        for spec in specs:
            start = spec["start"]
            for model in START_MINE_MODELS:
                tmpl = choose_mine_template(catalog, model, owned=True, rng=rng)
                if tmpl is None:
                    tmpl = choose_mine_template(catalog, model, owned=False, rng=rng)
                if tmpl is None:
                    continue
                spot = _spot_for(placer, tmpl, 0, radius=2, near=start, max_radius=9)
                if spot:
                    placer.add_template(tmpl, spot[0], spot[1], 0,
                                        owner=spec["color"], radius=2)

    # ---- neutral mines ----------------------------------------------------
    mine_templates = [t for t in catalog.of_type("mine")
                      if t.owner in (None, 6)]
    if not mine_templates:
        mine_templates = catalog.of_type("mine")
    mode_mult = 2.5 if rc.generator_mode == "fun" else 1.0

    guards = group_guards(catalog)
    if not guards:
        warnings.append("No random-monster records found in the installed maps; "
                        "neutral guards will be omitted.")

    mine_count = max(3, int(base_scale * 7 * (0.7 + rc.monster_strength * 0.5)))
    placed_mines = _place_many(placer, mine_templates,
                               mine_count if not rc.arena else 0,
                               level=0, radius=2, rng=rng, owner=6)
    for obj in placed_mines:
        _guard_object(placer, obj, guards, rc.monster_strength, rng)

    # ---- wilderness guards ----------------------------------------------
    monster_count = max(4, int(base_scale * 6 * mode_mult))
    if rc.arena:
        monster_count = 0
    for _ in range(monster_count):
        spot = placer.find_spot(0, 1)
        if spot is None:
            break
        if rc.arena and placer.distance_to_all(
                spot[0], spot[1], starts) < 10:
            continue
        tier = int(round(rc.monster_strength - 0.4 + rng.uniform(-0.8, 0.8)))
        tmpl = choose_guard(guards, tier, rng)
        if tmpl is None:
            break
        placer.add_template(tmpl, spot[0], spot[1], 0, radius=0)

    # ---- resources / treasures / artifacts -------------------------------
    resource_templates = catalog.of_type("material_pile", "random_material_pile")
    resources = _place_many(placer, resource_templates,
                            max(6, int(base_scale * 12 * mode_mult))
                            if not rc.arena else 0,
                            level=0, radius=1, rng=rng)
    for obj in resources:
        if rng.random() < 0.35:
            _guard_object(placer, obj, guards, rc.monster_strength, rng)

    treasure_templates = catalog.of_type("treasure")
    treasures = _place_many(placer, treasure_templates,
                            max(3, int(base_scale * 6 * mode_mult))
                            if not rc.arena else 0,
                            level=0, radius=1, rng=rng)
    for obj in treasures:
        if rng.random() < 0.75:
            _guard_object(placer, obj, guards, rc.monster_strength, rng)

    artifact_templates = catalog.of_type("artifact", "random_artifact")
    artifacts = _place_many(placer, artifact_templates,
                            max(3, int(base_scale * 5 * mode_mult))
                            if not rc.arena else 0,
                            level=0, radius=1, rng=rng)
    for obj in artifacts:
        _guard_object(placer, obj, guards, rc.monster_strength, rng)

    # ---- creature banks and dwellings ------------------------------------
    bank_templates = catalog.of_type("creature_bank")
    _place_many(placer, bank_templates,
                max(1, int(base_scale * 2 * mode_mult)) if not rc.arena else 0,
                level=0, radius=2, rng=rng)

    dwelling_templates = catalog.of_type("creature_dwelling", "random_creature_dwelling")
    dwellings = _place_many(placer, dwelling_templates,
                            max(1, int(base_scale * 3 * mode_mult))
                            if not rc.arena else 0,
                            level=0, radius=2, rng=rng)
    for obj in dwellings:
        if rng.random() < 0.6:
            _guard_object(placer, obj, guards, rc.monster_strength, rng)

    # ---- special objects / events ---------------------------------------
    if rc.events and not rc.arena:
        event_types = (
            "pandoras_box", "sphinx", "arena", "coliseum", "academy",
            "school", "teacher", "shrine", "random_shrine", "temple", "random_temple",
            "tree_of_knowledge", "fountain", "magic_gem", "mana_recharger",
            "movement_booster", "idol_of_fortune", "faerie_ring", "clover_field",
            "sacred_grove", "sanctuary", "windmill", "weekly_material_generator",
            "random_weekly_material_generator", "lighthouse", "shipyard",
            "mercenary_camp", "trading_post", "blacksmith", "cartographer",
        )
        event_templates = catalog.of_type(*event_types)
        if rc.protect_events:
            event_templates = [t for t in event_templates if t.type != "pandoras_box"]
        count = max(3, int(base_scale * 8 * mode_mult))
        events = _place_many(placer, event_templates, count, level=0, radius=2,
                             rng=rng, unique=rc.protect_events)
        for obj in events:
            if obj.type in ("sphinx", "pandoras_box") and rng.random() < 0.6:
                _guard_object(placer, obj, guards, rc.monster_strength, rng,
                              footprint=2)

        # One-time combat missions: kill a named guard, return for exactly one
        # reward category that is weaker than the defeated force.
        mission_count = min(16, max(2, int(round(base_scale * 3.0))))
        artifact_ids = [t.artifact_id for t in catalog.of_type("artifact")
                        if t.artifact_id is not None]
        used_hut_models: set[str] = set()
        for i in range(mission_count):
            if not _place_mission_hut(placer, catalog, starts, index=i,
                                      strength=rc.monster_strength, rng=rng,
                                      size=rc.size, language=lang,
                                      artifact_ids=artifact_ids,
                                      used_models=used_hut_models):
                warnings.append("Could not place all mission huts.")
                break

    # ---- decoration ------------------------------------------------------
    deco_budget = {
        "none": 0,
        "sparse": land0 // 40,
        "normal": land0 // 10,
        "dense": land0 // 4,
    }.get(rc.decoration, land0 // 10)
    if rc.arena:
        deco_budget = land0 // 80
    if rc.generator_mode == "fun":
        deco_budget = int(deco_budget * 1.8)
    if deco_budget:
        all_deco = catalog.of_type("decorative")
        land_deco = [t for t in all_deco if not is_water_template(t)]
        water_deco = [t for t in all_deco if is_water_template(t)]
        placed_deco = 0
        attempts = 0
        while placed_deco < deco_budget and attempts < deco_budget * 4:
            attempts += 1
            if not placer.land[0]:
                break
            x, y = rng.choice(placer.land[0])
            if not placer.is_free(x, y, 0, 0):
                continue
            terrain = grid.get(x, y, 0)
            pool = [t for t in land_deco if t.terrain == terrain]
            if not pool:
                pool = land_deco
            if not pool:
                break
            tmpl = rng.choice(pool)
            fp = template_footprint(tmpl) or (1, 1)
            if not placer.rect_free(x, y, 0, fp[0], fp[1]):
                continue
            placer.add_template(tmpl, x, y, 0, radius=0)
            placed_deco += 1

        # Water decorations belong on water, never on land.
        if water_deco and placer.water.get(0):
            _place_many(placer, water_deco, max(4, deco_budget // 30),
                        level=0, radius=0, rng=rng)

    # ---- underground gates (best effort) --------------------------------
    if rc.levels > 1:
        pair = _find_gate_pair(catalog)
        if pair:
            t0, t1 = pair
            for _ in range(min(3, max(1, rc.player_count // 2))):
                spot0 = _spot_for(placer, t0, 0, radius=2)
                spot1 = _spot_for(placer, t1, 1, radius=2)
                if spot0 and spot1:
                    placer.add_template(t0, spot0[0], spot0[1], 0, radius=2)
                    placer.add_template(t1, spot1[0], spot1[1], 1, radius=2)
        else:
            warnings.append("No subterranean gate pair available; the underground "
                            "level may be unreachable.")

    # ---- header ----------------------------------------------------------
    players_header = []
    for spec in specs:
        random_town = (cfg.faction_mode == "random_town"
                       and spec.get("faction_random", False))
        players_header.append(dict(
            color=spec["color"], playable=1, unknown=0,
            towns=_towns_mask(spec["faction"], random_town),
        ))

    teams = rc.teams
    if rc.arena:
        teams = [1 << specs[0]["color"], 1 << specs[1]["color"]]

    loss = names.loss_text(lang)
    victory = (names.arena_victory_text(lang)
               if rc.arena else names.victory_text(lang))

    objects = [o.raw for o in placer.objects]
    if progress:
        progress("writing", 0, 1)
    h4map.save_map(
        output_path,
        size=rc.size,
        levels=rc.levels,
        seed=rc.seed,
        players=players_header,
        name=rc.title,
        difficulty=rc.difficulty,
        description=rc.description,
        teams=teams,
        notes=rc.notes,
        loss=loss,
        victory=victory,
        flag_a=True,
        flag_b=len(players_header) > 1,
        objects=objects,
        tiles=grid.ordered_tiles(),
        heights=grid.flat_heights(),
    )

    # Parse the result again; this catches structural mistakes immediately.
    check = h4map.parse(output_path)
    if len(check["objects"]) != len(objects):
        warnings.append("Object count changed after round-trip.")
    if len(check["tiles"]) != len(grid.ordered_tiles()):
        warnings.append("Tile count mismatch after round-trip.")

    elapsed = time.time() - started
    if progress:
        progress("done", 1, 1)
    return GenerationResult(
        path=output_path, seed=rc.seed, size=rc.size, levels=rc.levels,
        title=rc.title, player_count=rc.player_count,
        object_count=len(objects), elapsed=elapsed, warnings=warnings,
    )
