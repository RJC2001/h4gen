"""Where a ship can sail.

Water tiles beside land are partly covered by the shore.  A channel one or two
tiles wide is all shore, so it looks closed and is no way out for a ship, even
though its tiles touch.  Only water at least three tiles wide counts here.
"""

from __future__ import annotations

N8 = ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))


def seas(water: set) -> list[set]:
    """Bodies of water joined by channels three or more tiles wide, largest first.

    Each body includes the shore tiles along its open water.
    """
    deep = {c for c in water if all((c[0] + dx, c[1] + dy) in water for dx, dy in N8)}
    out = []
    seen: set = set()
    for start in deep:
        if start in seen:
            continue
        seen.add(start)
        body, stack = {start}, [start]
        while stack:
            x, y = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n in deep and n not in seen:
                    seen.add(n)
                    body.add(n)
                    stack.append(n)
        out.append(body | {(x + dx, y + dy) for x, y in body for dx, dy in N8})
    return sorted(out, key=len, reverse=True)


def closed_shipyards(m: dict) -> list[tuple[int, int]]:
    """Shipyards of a parsed map with no open sea beside them."""
    from . import h4map
    yards = [(o["x"], o["y"]) for o in m["objects"] if o["type"] == "shipyard" and o["level"] == 0]
    if not yards:
        return []
    cells = ((x, y) for x, (s, e) in enumerate(h4map.row_ranges(m["size"])) for y in range(s, e))
    water = {c for c, t in zip(cells, m["tiles"]) if t["terrain"] == h4map.WATER_TERRAIN}
    bodies = seas(water)
    sea = bodies[0] if bodies else set()
    # Two to three tiles of building, then the harbour.
    return [(x, y) for x, y in yards
            if not any((x + dx, y + dy) in sea for dx in range(-1, 5) for dy in range(-1, 5))]
