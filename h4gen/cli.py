"""Command line interface: ``python -m h4gen ...``."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import h4map
from .config import (
    BIOME_CHOICES,
    DECORATION_LEVELS,
    GENERATOR_MODES,
    GenerationConfig,
    BOX_KINDS,
    FIND_KINDS,
    GATE_TASKS,
    HIRE_KINDS,
    HUT_KINDS,
    HUT_REWARDS,
    MAX_HERO_LEVEL,
    PASSAGE_KINDS,
    PlayerConfig,
    SIZES,
    TEMPLATES,
    TRI_STATES,
    WATER_MODES,
)
from .data import GameMapsError, catalog_summary, find_game_dir, load_or_scan_catalog, maps_dir
from .i18n import tr
from .generator import generate
from .scenes import ARENA_SCENES
from .paths import app_data_dir, load_json, sanitize_filename, save_json, settings_path
from .validate import validate_map


def _build_config(args) -> GenerationConfig:
    if args.config:
        cfg = GenerationConfig.from_dict(load_json(args.config, {}))
    else:
        cfg = GenerationConfig()
    if args.seed is not None:
        cfg.seed = args.seed
    if args.title is not None:
        cfg.title = args.title
    if args.filename is not None:
        cfg.filename = args.filename
    if args.language:
        cfg.language = args.language
    if args.description is not None:
        cfg.description = args.description
    if args.notes is not None:
        cfg.notes = args.notes
    if args.size:
        cfg.size = args.size
    if args.underground:
        cfg.underground = args.underground
    if args.difficulty is not None:
        cfg.difficulty = args.difficulty
    if args.water:
        cfg.water = args.water
    if args.water_percent is not None:
        cfg.water_percent = args.water_percent
    if args.players is not None:
        cfg.player_count = args.players
    if args.humans is not None:
        cfg.human_count = args.humans
    if args.faction_mode:
        cfg.faction_mode = args.faction_mode
    if args.ffa:
        cfg.ffa = True
    if args.template:
        cfg.template = args.template
    if args.towns is not None:
        cfg.human_towns = cfg.computer_towns = args.towns
    if args.human_towns is not None:
        cfg.human_towns = args.human_towns
    if args.computer_towns is not None:
        cfg.computer_towns = args.computer_towns
    if args.map_mode:
        if args.map_mode == "single_hero":
            cfg.map_mode = "classic"
            cfg.single_hero = "yes"
        else:
            cfg.map_mode = args.map_mode
    if args.arena_terrain:
        cfg.arena_terrain = args.arena_terrain
    if args.arena_scene:
        cfg.arena_scene = args.arena_scene
    if args.arena_extra:
        cfg.arena_extra = list(args.arena_extra)
    if args.hero_level:
        cfg.hero_level = args.hero_level if args.hero_level == "random" else int(args.hero_level)
    if args.mode:
        cfg.generator_mode = args.mode
    if args.monsters is not None:
        cfg.monster_strength = args.monsters
    if args.decoration:
        cfg.decoration = args.decoration
    if args.no_events:
        cfg.quest_gates = cfg.pandora = "no"
    if args.hire_kinds:
        cfg.hire_kinds = [k for k in args.hire_kinds if k != "none"]
    for key in ("quest_gates", "pandora", "blacksmith", "town_bans", "neutral_variety", "single_hero", "biomes",
                "cave_biomes",
                "mission_huts", "hut_kinds", "hut_rewards", "passage_kinds", "gate_tasks", "find_kinds", "box_kinds"):
        value = getattr(args, key)
        if value:
            setattr(cfg, key, [k for k in value if k != "random"] if key.endswith("biomes") else value)
    if args.random_teams:
        cfg.ffa = "random"
    if args.team:
        groups = []
        for spec in args.team:
            groups.append([int(x) for x in spec.split(",") if x != ""])
        cfg.teams = groups
        cfg.ffa = False
    return cfg


def _output_path(args, cfg: GenerationConfig, game_dir: str) -> str:
    base_name = sanitize_filename(cfg.filename or cfg.title)
    if not base_name:
        seed = cfg.seed if isinstance(cfg.seed, int) else 0
        base_name = f"h4gen_{seed & 0xFFFFFFFF:08X}"
    if args.out:
        out = Path(args.out)
        if out.is_dir() or str(args.out).endswith(("\\", "/")):
            return str(out / f"{base_name}.h4c")
        if out.suffix.lower() != ".h4c":
            out = out.with_suffix(".h4c")
        return str(out)
    return str(Path.cwd() / "output" / f"{base_name}.h4c")


def cmd_generate(args) -> int:
    settings = load_json(settings_path(), {})
    game_dir = find_game_dir(args.game_dir or settings.get("game_dir"))
    if not game_dir:
        print("error: could not find a Heroes of Might and Magic IV installation.", file=sys.stderr)
        print("Use --game-dir to point at the folder containing heroes4.exe.", file=sys.stderr)
        return 2
    cfg = _build_config(args)
    errors = cfg.validate()
    if errors:
        for e in errors:
            print(f"config error: {e}", file=sys.stderr)
        return 2
    out = _output_path(args, cfg, game_dir)
    Path(out).parent.mkdir(parents=True, exist_ok=True)

    def progress(stage, done, total):
        if not args.quiet:
            if stage == "catalog":
                if done and total:
                    sys.stderr.write(f"\rcatalog {done}/{total}")
                    if done == total:
                        sys.stderr.write("\n")
            elif stage in ("terrain", "writing", "done"):
                sys.stderr.write(f"{stage}\n")

    try:
        result = generate(
            cfg, game_dir=game_dir, output_path=out, app_data_dir=app_data_dir(),
            seed=args.seed, progress=progress,
        )
    except GameMapsError:
        print(tr(cfg.language, "game_maps"), file=sys.stderr)
        return 2
    issues = validate_map(out)
    print(f"wrote {result.path}")
    print(f"  title: {result.title}")
    print(f"  seed:  {result.seed} ({result.seed:08X})")
    print(f"  size:  {result.size} ({result.levels} level(s))")
    print(f"  players: {result.player_count}")
    print(f"  objects: {result.object_count}")
    for w in result.warnings:
        print(f"  warning: {w}")
    if issues:
        print("validation issues:")
        for i in issues:
            print(f"  - {i}")
    else:
        print("validation: OK")
    if not args.no_remember:
        settings["game_dir"] = game_dir
        save_json(settings_path(), settings)
    return 0 if not issues else 1


def cmd_info(args) -> int:
    settings = load_json(settings_path(), {})
    game_dir = find_game_dir(args.game_dir or settings.get("game_dir"))
    if not game_dir:
        print("game: not found")
        return 2
    print(f"game: {game_dir}")
    root = maps_dir(game_dir)
    count = sum(1 for dp, dn, fn in os.walk(root) for f in fn if f.lower().endswith(".h4c"))
    print(f"installed maps: {count}")
    try:
        cat = load_or_scan_catalog(game_dir, app_data_dir())
    except GameMapsError:
        print(tr("en", "game_maps"))
        return 2
    print("template catalog:")
    for k, v in catalog_summary(cat).items():
        print(f"  {k}: {v}")
    return 0


def cmd_validate(args) -> int:
    issues = validate_map(args.map)
    if issues:
        for i in issues:
            print(f"- {i}")
        return 1
    print("validation: OK")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="h4gen", description="Random map generator for Heroes of Might and Magic IV")
    sub = p.add_subparsers(dest="command", required=True)

    g = sub.add_parser("generate", help="generate a map")
    g.add_argument("--config", help="JSON config file to start from")
    g.add_argument("--out", help="output .h4c file or directory")
    g.add_argument("--game-dir")
    g.add_argument("--seed", type=int)
    g.add_argument("--title")
    g.add_argument("--filename")
    g.add_argument("--language", choices=["pl", "en"])
    g.add_argument("--description")
    g.add_argument("--notes")
    g.add_argument("--size", choices=[*SIZES, "random"])
    g.add_argument("--underground", choices=["yes", "no", "only", "random"],
                   help="yes: both levels, no: the surface alone, only: the underground alone")
    g.add_argument("--difficulty", choices=["random", "0", "1", "2", "3", "4"],
                   help="the helmet on the list of maps")
    g.add_argument("--water", choices=list(WATER_MODES))
    g.add_argument("--water-percent", type=int)
    g.add_argument("--players", type=int, metavar="2-6")
    g.add_argument("--humans", type=int)
    g.add_argument("--faction-mode", choices=["random_town", "concrete", "random"])
    g.add_argument("--ffa", action="store_true")
    g.add_argument("--random-teams", action="store_true",
                   help="roll between free-for-all and random teams")
    g.add_argument("--team", action="append",
                   help="team colours, e.g. --team 0,1 --team 2,3")
    g.add_argument("--template", choices=list(TEMPLATES))
    towns = dict(type=lambda n: n if n == "random" else int(n), metavar="1-4|random")
    g.add_argument("--towns", help="towns of every player", **towns)
    g.add_argument("--human-towns", help="towns of every person", **towns)
    g.add_argument("--computer-towns", help="towns of every computer player", **towns)
    g.add_argument("--map-mode", choices=["classic", "single_hero", "arena"])
    g.add_argument("--single-hero", choices=list(TRI_STATES),
                   help="one hero per player, no way to get another; losing it loses the game")
    g.add_argument("--blacksmith", choices=list(TRI_STATES),
                   help="arsenals (potion sellers) in towns and on the map")
    g.add_argument("--town-bans", choices=list(TRI_STATES),
                   help="forbid a few buildings, the same for every player")
    g.add_argument("--neutral-variety", choices=list(TRI_STATES),
                   help="neutral towns with random buildings, some forbidden")
    for flag, where in (("--biomes", "the surface is"), ("--cave-biomes", "the caves are")):
        g.add_argument(flag, nargs="+", choices=["random", *BIOME_CHOICES], metavar="BIOME",
                       help=f"what {where} made of: the usual grounds (default), any (random) or some of: "
                            + ", ".join(BIOME_CHOICES[1:]))
    g.add_argument("--arena-terrain", choices=["random", "land", "water"],
                   help="arena: duel on land or on boats on a lake")
    g.add_argument("--arena-scene", choices=ARENA_SCENES, help="arena: landscape; those at sea need no --arena-terrain")
    g.add_argument("--arena-extra", nargs=2, metavar=("SLOT", "SLOT"),
                   choices=["random", "hero", "1", "2", "3", "4"],
                   help="arena: the two free army slots (a second hero or a "
                        "second stack of a creature level), the same for both "
                        "players; creatures per level go in --config "
                        "(players[].arena_units)")
    g.add_argument("--hero-level", choices=["random", *map(str, range(1, MAX_HERO_LEVEL + 1))],
                   metavar=f"1-{MAX_HERO_LEVEL}|random")
    g.add_argument("--mode", choices=list(GENERATOR_MODES))
    g.add_argument("--monsters", metavar="game|random|0.2-4.0",
                   help="strength of the monsters; game (the default): the game "
                        "decides at every start")
    g.add_argument("--decoration", choices=list(DECORATION_LEVELS))
    g.add_argument("--quest-gates", choices=list(TRI_STATES),
                   help="gates and guards of passages, garrisons, the dark castle")
    for name, known, what in (("--passage-kinds", PASSAGE_KINDS, "what may hold a passage"),
                              ("--gate-tasks", GATE_TASKS, "what quest gates and guards ask for"),
                              ("--find-kinds", FIND_KINDS, "what lies about to be found"),
                              ("--box-kinds", BOX_KINDS, "what Pandora's boxes may hold")):
        g.add_argument(name, nargs="+", choices=list(known), metavar="KIND",
                       help=f"{what}: " + ", ".join(known))
    g.add_argument("--pandora", choices=list(TRI_STATES),
                   help="Pandora's boxes and hidden events")
    g.add_argument("--mission-huts", choices=list(TRI_STATES),
                   help="huts near every player with a mission or a service")
    g.add_argument("--hire-kinds", nargs="+", choices=[*HIRE_KINDS, "none"], metavar="KIND",
                   help="creatures for hire in the huts: " + ", ".join(HIRE_KINDS) + " or none")
    g.add_argument("--hut-kinds", nargs="+", choices=list(HUT_KINDS), metavar="KIND",
                   help="what the huts may hold: " + ", ".join(HUT_KINDS))
    g.add_argument("--hut-rewards", nargs="+", choices=list(HUT_REWARDS), metavar="REWARD",
                   help="what missions may give: " + ", ".join(HUT_REWARDS))
    g.add_argument("--no-events", action="store_true", help="no gates, garrisons or Pandora's boxes")
    g.add_argument("--no-remember", action="store_true")
    g.add_argument("--quiet", action="store_true")
    g.set_defaults(func=cmd_generate)

    i = sub.add_parser("info", help="show game installation and template catalog")
    i.add_argument("--game-dir")
    i.set_defaults(func=cmd_info)

    v = sub.add_parser("validate", help="validate a .h4c map")
    v.add_argument("map")
    v.set_defaults(func=cmd_validate)
    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "difficulty", None) not in (None, "random"):
        args.difficulty = int(args.difficulty)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
