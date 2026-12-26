"""Minimap rendering identical in layout and colours to the map editor's.

The editor draws the map as a square (the isometric diamond turned upright):
every pixel shows the terrain of the tile under it, darker under scenery;
what a player can own is drawn grey over its impassable cells, or in its
owner's colour.  Terrain colours were sampled from the editor minimap of
a map painted with every terrain variant.
"""

from __future__ import annotations

from . import h4map
from .layout import visual_to_storage

TERRAIN_COLORS = {
    (0, 0): "#5284b5", (0, 1): "#426b8c",
    (1, 0): "#426310", (1, 1): "#296308",
    (2, 0): "#7b7b63", (2, 1): "#b5ad94",
    (3, 0): "#394221", (3, 1): "#6b7342",
    (4, 0): "#841808", (4, 1): "#312129",
    (5, 0): "#efeff7", (5, 1): "#bdcef7",
    (6, 0): "#ded694", (6, 1): "#ffce63",
    (7, 0): "#735a42", (7, 1): "#5a4a31",
    (8, 0): "#a59c6b", (8, 1): "#ded6b5",
    (9, 0): "#5284b5", (10, 0): "#de2900", (11, 0): "#bdcef7",
    (12, 0): "#6b6b7b", (13, 0): "#bd7bd6", (14, 0): "#6b52d6",
    (15, 0): "#181829", (16, 0): "#9c2121", (17, 0): "#39c652",
    (18, 0): "#944208",
}
ROCK_COLOR = "#000000"
OBJECT_COLOR = "#a5a5a5"
# What can belong to a player; the editor shows nothing else but scenery.
OWNABLE = {"town", "random_town", "mine", "creature_dwelling", "random_creature_dwelling",
           "garrison", "lighthouse", "shipyard", "weekly_material_generator",
           "random_weekly_material_generator", "windmill"}
PLAYER_COLORS = {
    0: "#e73939", 1: "#1031e7", 2: "#10a510", 3: "#ff9c08", 4: "#d642d6", 5: "#42dede",
}


def _hex(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def _shade(c: str, f: float) -> str:
    r, g, b = _hex(c)
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def _darken(c: str) -> str:
    """The ground under scenery: a quarter off in the editor's 32 steps."""
    steps = [v >> 3 for v in _hex(c)]
    return "#%02x%02x%02x" % tuple(v << 3 | v >> 2 for v in (v - (v >> 2) for v in steps))


def cell_colors(data: dict, level: int, shapes=None) -> dict:
    """Colour of every storage cell of one level, objects included."""
    size = data["size"]
    rows = h4map.row_ranges(size)
    per = sum(e - s for s, e in rows)
    tiles = data["tiles"]
    out = {}
    i = level * per
    for x, (s, e) in enumerate(rows):
        for y in range(s, e):
            t = tiles[i]
            i += 1
            if t.get("rock"):
                out[(x, y)] = ROCK_COLOR
            else:
                out[(x, y)] = TERRAIN_COLORS.get((t["terrain"], t["subtype"]), "#404040")
    for o in data["objects"]:
        if o["level"] != level:
            continue
        typ = o.get("type")
        model = (o.get("model") or "").lower()
        shape = shapes.get(model) if shapes else None
        if typ == "__army__" or typ in ("random_monster", "deletion_marker", "obelisk_marker",
                                        "event_trigger", "nothing", "system_object"):
            if typ == "__army__":
                c = (o["x"], o["y"])
                if c in out:
                    out[c] = PLAYER_COLORS.get(o.get("owner"), OBJECT_COLOR)
            continue
        if typ != "decorative" and typ not in OWNABLE:
            continue
        if shape is not None:
            cells = [(o["x"] + dx, o["y"] + dy) for dx, dy in shape.blocked]
        else:
            cells = [(o["x"], o["y"])]
        if typ == "decorative":
            for c in cells:
                if c in out:
                    out[c] = _darken(out[c])
            continue
        owner = o.get("owner")
        if owner in PLAYER_COLORS:
            color = PLAYER_COLORS[owner]
        else:                          # neutral towns too
            color = OBJECT_COLOR
        for c in cells:
            if c in out:
                out[c] = color
    return out


def render_rows(data: dict, level: int, side: int, shapes=None) -> list[list[str]]:
    """``side`` x ``side`` pixels, row by row, like the editor minimap."""
    size = data["size"]
    colors = cell_colors(data, level, shapes)
    rows = []
    for py in range(side):
        v = (py + 0.5) / side
        row = []
        for px in range(side):
            u = (px + 0.5) / side
            x, y = visual_to_storage(u, v, size)
            c = colors.get((int(round(x)), int(round(y))))
            if c is None:
                c = colors.get((int(x), int(y)), "#000000")
            row.append(c)
        rows.append(row)
    return rows
