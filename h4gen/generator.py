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
from .layout import choose_start_positions
from .objects import (
    FACTION_CLASSES,
    Placer,
    choose_hero_template,
    choose_mine_template,
    choose_town_template,
    duel_starting_army,
    hero_bytes,
    make_army_object,
    make_sign,
    make_town,
    monster_army,
    starting_army,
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


def _place_many(placer: Placer, templates, count: int, *, level: int, radius: int,
                rng: random.Random, near=None, max_radius=None,
                owner=None, predicate=None, unique: bool = False):
    placed = 0
    used = set()
    for _ in range(count):
        pool = templates
        if unique:
            pool = [t for t in templates if (t.type, t.model) not in used]
        if not pool:
            break
        tmpl = rng.choice(pool)
        spot = placer.find_spot(level, radius, near=near, max_radius=max_radius,
                                predicate=predicate)
        if spot is None:
            break
        placer.add_template(tmpl, spot[0], spot[1], level, owner=owner, radius=radius)
        used.add((tmpl.type, tmpl.model))
        placed += 1
    return placed


def _spawn_hero(placer: Placer, catalog: Catalog, roster, spec: dict,
                spot: tuple[int, int], *, cfg: GenerationConfig,
                rng: random.Random, used_portraits: set[int],
                preconfigured: bool = False) -> bool:
    faction = spec["faction"]
    class_name = spec["hero_class"]
    if preconfigured and class_name == "random":
        class_name = FACTION_CLASSES.get(faction, ("random",))[0]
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
        level=8 if cfg.arena else 1,
    )
    if cfg.duel or cfg.arena:
        army = duel_starting_army(faction, rng)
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
    if cfg.duel or cfg.arena:
        rc.player_count = 2
        rc.human_count = 1
        rc.template = "corners"
        rc.levels = 1
        rc.water = "islands"
        rc.water_percent = max(35, rc.water_percent)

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
        size=rc.size, levels=rc.levels, water_percent=rc.water_percent, seed=rc.seed,
    )

    starts = choose_start_positions(
        grid, rc.player_count, template=rc.template, seed=rc.seed,
        custom=rc.custom_positions,
        min_distance=max(8, int(rc.size * 0.17)) if not (rc.duel or rc.arena) else int(rc.size * 0.34),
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
    town_positions: dict[int, list[tuple[int, int]]] = {}
    hero_count_by_color: dict[int, int] = {}
    used_hero_portraits: set[int] = set()
    for spec in specs:
        color = spec["color"]
        faction = spec["faction"]
        start = spec["start"]
        town_positions[color] = []
        if cfg.duel or cfg.arena:
            # Duel and arena maps start with a hero and a four-tier army, not
            # a town.  The heroes are placed at the opposite anchors.
            hspot = placer.find_spot(0, 1, near=start, max_radius=5)
            if hspot is None:
                hspot = start
            if not _spawn_hero(placer, catalog, roster, spec, hspot, cfg=cfg,
                               rng=rng, used_portraits=used_hero_portraits,
                               preconfigured=cfg.arena):
                warnings.append("No hero army template found in the installed maps.")
            else:
                hero_count_by_color[color] = 1
            continue
        for n in range(spec["towns"]):
            if n == 0:
                spot = placer.find_spot(0, 3, near=start, max_radius=8)
            else:
                spot = placer.find_spot(0, 3, near=start, max_radius=max(12, rc.size // 3))
            if spot is None:
                warnings.append(f"Could not place all towns for colour {color}.")
                continue
            random_town = (cfg.faction_mode == "random_town"
                           and spec.get("faction_random", False))
            tmpl = choose_town_template(catalog, faction, random_town=random_town, rng=rng)
            if tmpl is None:
                warnings.append("No town template found in the installed maps.")
                continue
            tname = names.town_name(rng, faction)
            raw = make_town(tmpl, spot[0], spot[1], 0, color, tname)
            placer.add(raw, "town", spot[0], spot[1], 0, radius=3)
            town_positions[color].append(spot)

            # One hero per town; single-hero mode places just the first one.
            if rc.single_hero and hero_count_by_color.get(color, 0) >= 1:
                continue
            hspot = placer.find_spot(0, 1, near=spot, max_radius=7)
            if hspot is None:
                warnings.append(f"Could not place a hero for colour {color}.")
                continue
            if not _spawn_hero(placer, catalog, roster, spec, hspot, cfg=cfg,
                               rng=rng, used_portraits=used_hero_portraits):
                warnings.append("No hero army template found in the installed maps.")
                break
            hero_count_by_color[color] = hero_count_by_color.get(color, 0) + 1

    # Balanced maps must give every player the same number of towns and heroes,
    # even if a start region was cramped.  Top up the shortfall.
    if rc.generator_mode == "balanced" and not (cfg.duel or cfg.arena):
        target_towns = max((len(v) for v in town_positions.values()), default=0)
        for spec in specs:
            color = spec["color"]
            faction = spec["faction"]
            town_positions.setdefault(color, [])
            while len(town_positions[color]) < target_towns:
                spot = placer.find_spot(0, 3, near=spec["start"],
                                        max_radius=max(12, rc.size // 2))
                if spot is None:
                    break
                random_town = (cfg.faction_mode == "random_town"
                               and spec.get("faction_random", False))
                tmpl = choose_town_template(catalog, faction,
                                            random_town=random_town, rng=rng)
                if tmpl is None:
                    break
                raw = make_town(tmpl, spot[0], spot[1], 0, color,
                                names.town_name(rng, faction))
                placer.add(raw, "town", spot[0], spot[1], 0, radius=3)
                town_positions[color].append(spot)
        target_heroes = max(hero_count_by_color.values(), default=0)
        if target_heroes == 0:
            target_heroes = 1
        for spec in specs:
            color = spec["color"]
            while hero_count_by_color.get(color, 0) < target_heroes:
                hspot = placer.find_spot(0, 1, near=spec["start"],
                                         max_radius=max(10, rc.size // 2))
                if hspot is None:
                    break
                if not _spawn_hero(placer, catalog, roster, spec, hspot, cfg=cfg,
                                   rng=rng, used_portraits=used_hero_portraits):
                    break
                hero_count_by_color[color] = hero_count_by_color.get(color, 0) + 1
        for spec in specs:
            color = spec["color"]
            if len(town_positions.get(color, [])) < target_towns:
                warnings.append(f"Balanced map: colour {color} has fewer towns.")
            if hero_count_by_color.get(color, 0) < target_heroes:
                warnings.append(f"Balanced map: colour {color} has fewer heroes.")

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
    if rc.start_mines:
        for spec in specs:
            start = spec["start"]
            for model in START_MINE_MODELS:
                tmpl = choose_mine_template(catalog, model, owned=True, rng=rng)
                if tmpl is None:
                    tmpl = choose_mine_template(catalog, model, owned=False, rng=rng)
                if tmpl is None:
                    continue
                spot = placer.find_spot(0, 2, near=start, max_radius=9)
                if spot:
                    placer.add_template(tmpl, spot[0], spot[1], 0,
                                        owner=spec["color"], radius=2)

    # ---- neutral mines ----------------------------------------------------
    mine_templates = [t for t in catalog.of_type("mine")
                      if t.owner in (None, 6)]
    if not mine_templates:
        mine_templates = catalog.of_type("mine")
    land0 = len(grid.land_cells(0))
    base_scale = max(1.0, land0 / 3000.0)
    mode_mult = 2.5 if rc.generator_mode == "fun" else 1.0

    mine_count = max(3, int(base_scale * 7 * (0.7 + rc.monster_strength * 0.5)))
    placed_mines = _place_many(placer, mine_templates, mine_count, level=0, radius=2,
                               rng=rng, owner=6)

    # ---- neutral monster armies -----------------------------------------
    monster_count = max(4, int(base_scale * 8 * mode_mult))
    monster_positions = []
    for _ in range(monster_count):
        spot = placer.find_spot(0, 1)
        if spot is None:
            break
        if (cfg.duel or cfg.arena) and placer.distance_to_all(spot[0], spot[1], starts) < 10:
            continue
        faction = rng.choice(FACTION_KEYS)
        army = monster_army(rc.difficulty, rc.monster_strength, rng, faction)
        raw = make_army_object(spot[0], spot[1], 0, 6, army)
        placer.add(raw, "__army__", spot[0], spot[1], 0, radius=1)
        monster_positions.append(spot)

    # Guards near some mines.
    for _ in range(min(placed_mines // 2, 20)):
        # pick a rough location: use a random already placed mine
        mine_objs = [o for o in placer.objects if o.type == "mine"]
        if not mine_objs:
            break
        mo = rng.choice(mine_objs)
        spot = placer.find_spot(0, 1, near=(mo.x, mo.y), max_radius=4)
        if spot:
            faction = rng.choice(FACTION_KEYS)
            army = monster_army(rc.difficulty, rc.monster_strength, rng, faction)
            raw = make_army_object(spot[0], spot[1], 0, 6, army)
            placer.add(raw, "__army__", spot[0], spot[1], 0, radius=1)

    # ---- resources / treasures / artifacts -------------------------------
    resource_templates = catalog.of_type("material_pile", "random_material_pile")
    _place_many(placer, resource_templates, max(6, int(base_scale * 12 * mode_mult)),
                level=0, radius=1, rng=rng)

    treasure_templates = catalog.of_type("treasure")
    _place_many(placer, treasure_templates, max(3, int(base_scale * 6 * mode_mult)),
                level=0, radius=1, rng=rng)

    artifact_templates = catalog.of_type("artifact", "random_artifact")
    _place_many(placer, artifact_templates, max(3, int(base_scale * 5 * mode_mult)),
                level=0, radius=1, rng=rng)

    # ---- creature banks and dwellings ------------------------------------
    bank_templates = catalog.of_type("creature_bank")
    _place_many(placer, bank_templates, max(1, int(base_scale * 2 * mode_mult)),
                level=0, radius=2, rng=rng)

    dwelling_templates = catalog.of_type("creature_dwelling", "random_creature_dwelling")
    _place_many(placer, dwelling_templates, max(1, int(base_scale * 3 * mode_mult)),
                level=0, radius=2, rng=rng)

    # ---- special objects / events ---------------------------------------
    if rc.events:
        event_types = (
            "pandoras_box", "seers_hut", "sphinx", "arena", "coliseum", "academy",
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
        _place_many(placer, event_templates, count, level=0, radius=2, rng=rng,
                    unique=rc.protect_events)

    # ---- decoration ------------------------------------------------------
    deco_budget = {
        "none": 0,
        "sparse": land0 // 40,
        "normal": land0 // 10,
        "dense": land0 // 4,
    }.get(rc.decoration, land0 // 10)
    if rc.generator_mode == "fun":
        deco_budget = int(deco_budget * 1.8)
    if deco_budget:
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
            pool = [t for t in catalog.of_type("decorative") if t.terrain == terrain]
            if not pool:
                pool = catalog.of_type("decorative")
            if not pool:
                break
            tmpl = rng.choice(pool)
            placer.add_template(tmpl, x, y, 0, radius=0)
            placed_deco += 1

    # ---- underground gates (best effort) --------------------------------
    if rc.levels > 1:
        pair = _find_gate_pair(catalog)
        if pair:
            t0, t1 = pair
            for _ in range(min(3, max(1, rc.player_count // 2))):
                spot0 = placer.find_spot(0, 2)
                spot1 = placer.find_spot(1, 2)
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
    if cfg.duel or cfg.arena:
        teams = [1 << specs[0]["color"], 1 << specs[1]["color"]]

    loss = names.loss_text(lang)
    victory = (names.duel_victory_text(lang)
               if (cfg.duel or cfg.arena) else names.victory_text(lang))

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
