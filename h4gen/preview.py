"""Minimap rendering identical in layout and colours to the map editor's.

The editor draws the map as a square (the isometric diamond turned upright):
every pixel shows the terrain of the tile under it, visitable objects are
drawn grey over their impassable cells, and towns and other owned objects in
their owner's colour.  Terrain colours were sampled from the editor minimap of
a map painted with every terrain variant.
"""

from __future__ import annotations

from . import h4map
from .layout import visual_to_storage

TERRAIN_COLORS = {
    (0, 0): "#5184b3", (0, 1): "#406a8b",
    (1, 0): "#41630f", (1, 1): "#286307",
    (2, 0): "#797b62", (2, 1): "#b3ab94",
    (3, 0): "#384220", (3, 1): "#6a7440",
    (4, 0): "#831806", (4, 1): "#302128",
    (5, 0): "#eeeef8", (5, 1): "#bccef5",
    (6, 0): "#dcd593", (6, 1): "#fece62",
    (7, 0): "#725a40", (7, 1): "#58492f",
    (8, 0): "#a49d69", (8, 1): "#dcd6b4",
    (9, 0): "#5183b3", (10, 0): "#dc2801", (11, 0): "#bccef6",
    (12, 0): "#696b7a", (13, 0): "#bb7bd5", (14, 0): "#6952d4",
    (15, 0): "#161827", (16, 0): "#9b2020", (17, 0): "#36c650",
    (18, 0): "#924207",
}
ROCK_COLOR = "#2a2622"
OBJECT_COLOR = "#a5a5a5"
PLAYER_COLORS = {
    0: "#e0281e", 1: "#0f31db", 2: "#21b821", 3: "#f08a1e", 4: "#9a32d0", 5: "#30ebce",
}
NEUTRAL_COLOR = "#d8d8d8"


def _hex(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def _shade(c: str, f: float) -> str:
    r, g, b = _hex(c)
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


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
            if typ == "__army__" and o.get("owner") in PLAYER_COLORS:
                c = (o["x"], o["y"])
                if c in out:
                    out[c] = PLAYER_COLORS[o["owner"]]
            continue
        if shape is not None:
            cells = [(o["x"] + dx, o["y"] + dy) for dx, dy in shape.blocked]
        else:
            cells = [(o["x"], o["y"])]
        if typ == "decorative":
            for c in cells:
                if c in out:
                    out[c] = _shade(out[c], 0.72)
            continue
        owner = o.get("owner")
        if owner in PLAYER_COLORS:
            color = PLAYER_COLORS[owner]
        elif typ in ("town", "random_town"):
            color = NEUTRAL_COLOR
        else:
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
