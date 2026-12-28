"""Post-generation validation and map inspection helpers."""

from __future__ import annotations

import re

from . import h4map
from .cavewalls import bare_edges
from .data import NO_BOAT, SWIMMERS, Template
from .placement import is_water_model
from .sailing import closed_shipyards
from .terrain import TerrainMap


def _components(grid: TerrainMap, level: int = 0) -> list[list[tuple[int, int]]]:
    land = set(grid.land_cells(level))
    seen = set()
    comps = []
    for start in land:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        comp = []
        while stack:
            x, y = stack.pop()
            comp.append((x, y))
            for nx, ny in grid.neighbours(x, y):
                if (nx, ny) in land and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def grid_from_map(m: dict) -> TerrainMap:
    grid = TerrainMap(size=m["size"], levels=m["levels"], rows=h4map.row_ranges(m["size"]))
    per = sum(e - s for s, e in grid.rows)
    for level in range(m["levels"]):
        for i, (x, y) in enumerate(grid.iter_cells(level)):
            grid.cells[level][(x, y)] = m["tiles"][level * per + i]["terrain"]
    return grid


def spaced_variables(data: bytes) -> set[str]:
    out = set()
    for found in re.finditer(rb"(?:\x07\x00set_num|\x08\x00set_bool|\x03\x00var)(..)", data, re.S):
        name = data[found.end():found.end() + int.from_bytes(found[1], "little")]
        if b" " in name and len(name) < 60:
            out.add(name.decode("latin-1"))
    return out


def validate_map(path: str) -> list[str]:
    issues: list[str] = []
    try:
        m = h4map.parse(path)
    except Exception as exc:
        return [f"cannot parse map: {exc}"]

    if not m["name"]:
        issues.append("map has no title")
    if not (1 <= len(m["players"]) <= 6):
        issues.append("invalid player count")
    colours = [p["color"] for p in m["players"]]
    if len(set(colours)) != len(colours):
        issues.append("duplicate player colours")
    for c in colours:
        if not 0 <= c <= 5:
            issues.append(f"invalid colour {c}")
        if sum(1 for t in m["teams"] if t & (1 << c)) != 1:
            issues.append(f"colour {c} is not in exactly one team")
    if len(m["players"]) > 1 and len(m["teams"]) < 2:
        issues.append("all players are in one team")

    # The map editor crashes on a variable with a space in its name.
    for name in sorted(spaced_variables(m["data"])):
        issues.append(f"variable with a space in its name: {name}")

    expected_tiles = h4map.tile_count(m["size"], m["levels"])
    if len(m["tiles"]) != expected_tiles:
        issues.append("tile count does not match map size")
    expected_heights = h4map.vertex_count(m["size"], m["levels"])
    if len(m["heights"]) != expected_heights:
        issues.append("height count does not match map size")

    # Cave rock belongs underground (a map may be all caves).  On the surface the game draws it as plain
    # ground that cannot be entered, or as a black hole.
    surface = expected_tiles // max(1, m["levels"])
    rock = sum(1 for t in m["tiles"][:surface] if t["rock"])
    if rock and not h4map.is_dark(m, 0):
        issues.append(f"{rock} cave rock tiles on the surface (black holes)")

    for x, y in closed_shipyards(m):
        issues.append(f"shipyard at {x},{y} has no way out to the open sea")

    bare = bare_edges(m)
    if bare:
        issues.append(f"{bare} cave edges without a wall (bare black edges)")

    grid = grid_from_map(m)
    for level in range(m["levels"]):
        comps = _components(grid, level)
        if level == 0:
            # A sea duel (the water arena) has no land and no towns at all.
            sea_duel = not any(o["type"] == "town" for o in m["objects"])
            if not comps:
                if not sea_duel:
                    issues.append("surface level has no land")
            else:
                land_total = len(grid.land_cells(0))
                largest = len(comps[0])
                # A normal map is dominated by one continent.  An archipelago
                # (islands water mode) may instead be a handful of sizeable
                # pieces; only flag fragmentation when the pieces are small.
                surface_total = sum(1 for _ in grid.iter_cells(0))
                water_share = (1 - land_total / surface_total) if surface_total else 0
                archipelago = len(comps) >= 2 and (
                    water_share >= 0.3
                    or (largest >= land_total * 0.15 and len(comps[1]) >= largest * 0.4)
                )
                if len(comps) > 1 and not archipelago and largest < max(50, land_total * 0.7):
                    issues.append("surface land is highly fragmented")

    # Objects on water.  Water decorations and treasures such as sea chests
    # are intentionally placed on water; shoreline buildings straddle the
    # coast.  Armies sail (the original maps put neutral armies at sea, and
    # an arena hero may start on a boat), and the markers that blow up water
    # rocks stand on those rocks.  Everything else must sit on land.
    water_types = {
        "buoy", "dolphin_school", "kelp_beds", "oyster", "ship", "whirlpool",
        "flotsam", "ocean_bottle", "sea_monster", "shipwreck_survivor",
        "__army__", "deletion_marker", "pandoras_box", "bridge", "chain", "ferry", "port",
    }
    shore_types = {"shipyard", "lighthouse", "ferry"}
    bridges = [(o["x"], o["y"]) for o in m["objects"] if "bridge" in (o.get("model") or "").lower()]
    for o in m["objects"]:
        # Only mermaids and sea monsters swim; anyone else needs a boat.
        if ((o.get("army") or "monster" in o["type"]) and o["type"] != "sea_monster"
                and o["level"] == 0 and grid.in_bounds(o["x"], o["y"])
                and grid.get(o["x"], o["y"], 0) == h4map.WATER_TERRAIN
                and not any(0 <= o["x"] - x <= 8 and 0 <= o["y"] - y <= 8 for x, y in bridges)):
            crew = [s for s in o.get("army") or [("any",)] if s[0] != "empty"]
            if o.get("boat", NO_BOAT) == NO_BOAT and any(
                    s[0] != "creatures" or s[1] not in SWIMMERS for s in crew):
                issues.append(f"army on water without a boat at {o['x']},{o['y']}")
        if o["type"] in water_types:
            continue
        model = (o.get("model") or "").lower()
        # Ice, water lilies and pirate islands float; on dry land they look
        # stranded.  Lilies also grow in a swamp, and a piece may touch the shore.
        if (model.startswith(("water objects", "creature bank.pirate islands"))
                and grid.in_bounds(o["x"], o["y"])
                and not ("lily pads" in model and grid.get(o["x"], o["y"], o["level"]) == 3)
                and not any(grid.in_bounds(o["x"] + dx, o["y"] + dy)
                            and grid.get(o["x"] + dx, o["y"] + dy, o["level"])
                            in (h4map.WATER_TERRAIN, 9)
                            for dx in range(-1, 4) for dy in range(-1, 4))):
            issues.append(f"{model} on dry land at {o['x']},{o['y']}")
            continue
        if model.startswith(("water objects", "rocks.water")) or is_water_model(
                Template(type=o["type"], model=o.get("model") or "", raw=b"")):
            continue
        if not grid.in_bounds(o["x"], o["y"]):
            issues.append(f"object {o['type']} outside map at {o['x']},{o['y']}")
            continue
        terrain = grid.get(o["x"], o["y"], o["level"])
        if (terrain == h4map.WATER_TERRAIN
                and o["type"] not in {"decorative", "nothing"} | set(shore_types)):
            issues.append(f"object {o['type']} on water at {o['x']},{o['y']}")
        elif terrain != h4map.WATER_TERRAIN and o["type"] in shore_types:
            # Shipyards and lighthouses need water near their footprint even if
            # their own anchor cell is inland; check a small ring around it.
            near_water = any(
                grid.get(o["x"] + dx, o["y"] + dy, o["level"])
                == h4map.WATER_TERRAIN
                for dx in range(-2, 6) for dy in range(-2, 6)
            )
            if not near_water:
                issues.append(f"shore object {o['type']} has no water at "
                              f"{o['x']},{o['y']}")

    # Every player should at least have a town and a hero in Classic and
    # Single-hero scenarios.  Arena maps deliberately start without towns, so
    # only demand a hero there.
    map_has_towns = any(o["type"] in ("town", "random_town") for o in m["objects"])
    for p in m["players"]:
        c = p["color"]
        towns = [o for o in m["objects"] if o["type"] in ("town", "random_town")
                 and o.get("owner") == c]
        heroes = [o for o in m["objects"] if o["type"] == "__army__"
                  and o.get("owner") == c
                  and any(st[0] == "hero" for st in o.get("army", []))]
        # Story maps may start a player with a hero and no town, as several
        # original scenarios do; a player with neither cannot play at all.
        if map_has_towns and not towns and not heroes:
            issues.append(f"player {c} has no town and no hero")
        elif not heroes and not towns:
            issues.append(f"player {c} has no hero")

    # Mines, towns or armies of a colour nobody plays make no sense.
    for o in m["objects"]:
        owner = o.get("owner")
        if owner is not None and owner != 6 and owner not in colours:
            issues.append(f"{o['type']} at {o['x']},{o['y']} belongs to colour {owner}, "
                          "which is not in the game")

    # Overlapping object origins are a strong signal of a placement bug.  Cave
    # walls (system objects) lie over decorations on the original maps too.
    seen = set()
    for o in m["objects"]:
        key = (o["x"], o["y"], o["level"])
        if key in seen and o["type"] not in ("decorative", "nothing", "deletion_marker",
                                               "system_object"):
            issues.append(f"two objects share position {key}")
        seen.add(key)
    return issues
