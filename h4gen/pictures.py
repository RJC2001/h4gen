"""Pictures from the installed game: creatures, seers' huts, goods.

Nothing is shipped with the program: every picture is read from the player's
own copy of the game, and without one there simply is no picture.

A picture file holds layers.  A layer is four bytes, a palette of 256 colours
(blue, green, red), a name, a type, its rectangle, a table of rows (first
column, one past the last, offset) and one palette index a pixel.  Type 1 is
opaque; in type 4 half a byte of opacity for every pixel follows, low half first.
"""

from __future__ import annotations

import gzip
import os
import struct
import zlib
from pathlib import Path

from .sounds import CLICK, as_wave

# The second expansion first: only its files have the right pictures of its own
# creatures; those of the older files show another creature in their place.
ARCHIVES = ("x2_override.h4r", "x2.h4r", "storm_override.h4r", "updates.h4r", "storm.h4r",
            "heroes4.h4r")
LAYER = b"\x00\x01\x01\x00"
# The first bytes of a whole tile of ground: the length of its columns.
TILE = struct.pack("<I", 1152)
TEXTURES = {(t, s): f"{name}.{s + 1}.1" for t, name in enumerate(
    ("grass", "rough", "swamp", "lava", "snow", "sand", "dirt", "subterranean"), 1) for s in (0, 1)}
TEXTURES.update({(12, 0): "magic.all", (13, 0): "magic.life", (14, 0): "magic.order",
                 (15, 0): "magic.death.1", (16, 0): "magic.chaos.1", (17, 0): "magic.nature.1",
                 (18, 0): "special.personal_combat.1"})
TEXTURES.update({(0, 0): "water.1.1", (0, 1): "water.2.1", (9, 0): "river.water.1",
                 (10, 0): "river.lava.1", (11, 0): "river.ice.1"})
# Small views of a map, 44 x 34: ``(ground, pools of the other kind, side of a
# tree, trees by their foot)``.  A pool is ``(x, y, half width, half height)``.
_OAK, _WILLOW, _PINE, _FIR = "grass.oak 5", "grass.willow 2", "pine.picea03", "pine.picea12"
_SEA, _GRASS, _SAND = (0, 0), (1, 1), (6, 0)
VIEW = (44, 34)
VIEWS = {
    "water_none": (_GRASS, (), 0, ()),
    "water_normal": (_GRASS, ((22, 17, 13, 8),), 0, ()),
    "water_islands": (_SEA, ((12, 11, 8, 6), (32, 12, 7, 5), (22, 26, 9, 5)), 0, ()),
    "trees_none": (_SAND, (), 0, ()),
    "trees_sparse": (_SAND, (), 22, ((22, 28, _OAK),)),
    "trees_normal": (_SAND, (), 20, ((10, 20, _PINE), (36, 20, _FIR), (24, 30, _OAK))),
    "trees_dense": (_SAND, (), 18, tuple(
        (x, y, (_OAK, _PINE, _FIR, _WILLOW)[(i + j) % 4])
        for j, y in enumerate((14, 23, 33)) for i, x in enumerate((6, 15, 24, 33, 40)))),
}
# Mouse pointers: ``(entry, layer, where it clicks)``.
POINTERS = {
    "arrow": ("combat.normal", "", (-1, -1)),
    "hand": ("combat.displacement", "north_northwest", (0, -1)),
    "write": ("sample_animated_cursor", "", (-1, 1)),
    "wait": ("wait", "", None),
    "blocked": ("blocked", "", None),
    "ask": ("combat.info", "", None),
    "slide": ("exchange", "", None),
}
# Buildings that look unfinished without their fire or light.
LIVELY = ("sun_temple", "point of power")


def _index(path: Path) -> dict[str, tuple[str, int, int]]:
    """Lower-case entry name -> (alias, offset, size), without reading entries."""
    out: dict[str, tuple[str, int, int]] = {}
    try:
        with open(path, "rb") as handle:
            handle.seek(4)
            handle.seek(struct.unpack("<I", handle.read(4))[0])
            data = handle.read()
        pos = 4
        for _ in range(struct.unpack_from("<I", data, 0)[0]):
            offset, size = struct.unpack_from("<II", data, pos)
            pos += 16
            words = []
            for _ in range(3):
                n = struct.unpack_from("<H", data, pos)[0]
                words.append(data[pos + 2:pos + 2 + n].decode("cp1251", "replace").lower())
                pos += 2 + n
            pos += 4
            out[words[0]] = (words[2], offset, size)
    except (OSError, struct.error):
        pass
    return out


class Layer:
    """One layer: its rectangle and, on demand, its pixels as RGBA."""

    def __init__(self, data: bytes, start: int, colours: int = 256):
        self._data, self._palette, self._colours = data, start + 4, colours
        head = start + 4 + 3 * colours
        pos = head + 2 + struct.unpack_from("<H", data, head)[0]
        length = pos - head - 2
        self.name = data[head + 2:pos].decode("cp1251").lower()
        self.kind = data[pos]
        left, top, right, bottom = struct.unpack_from("<4i", data, pos + 1)
        self.left, self.top = left, top
        self.width, self.height = right - left, bottom - top
        if not (0 < length < 64 and 0 < self.width <= 2048 and 0 < self.height <= 2048
                and self.kind in (0, 1, 4)):
            raise ValueError("not a layer")
        pos += 17
        self._rows = [struct.unpack_from("<HHI", data, pos + 8 * y) for y in range(self.height)]
        self._pixels = pos + 8 * self.height
        if any(not a <= b <= self.width for a, b, _ in self._rows):
            raise ValueError("not a layer")
        self._count = sum(b - a for a, b, _ in self._rows)
        self.end = self._pixels + self._count

    def rgba(self) -> bytearray:
        data, at = self._data, self._palette
        colours = [bytes((data[at + 3 * i + 2], data[at + 3 * i + 1], data[at + 3 * i]))
                   for i in range(self._colours)]
        out, seen = bytearray(4 * self.width * self.height), 0
        for y, (a, b, offset) in enumerate(self._rows):
            for k in range(b - a):
                alpha = 255
                if self.kind == 4:
                    alpha = (data[self.end + (seen >> 1)] >> (4 * (seen & 1)) & 15) * 17
                seen += 1
                at = 4 * (y * self.width + a + k)
                out[at:at + 3] = colours[data[self._pixels + offset + k]]
                out[at + 3] = alpha
        return out


def _cut(width: int, height: int, pixels: bytearray) -> tuple[int, int, bytearray]:
    """The picture without its empty edges."""
    rows = [y for y in range(height) if any(pixels[4 * y * width + 3:4 * (y + 1) * width:4])]
    cols = [x for x in range(width) if any(pixels[4 * x + 3::4 * width])]
    if not rows or not cols:
        return width, height, pixels
    x0, x1, out = cols[0], cols[-1] + 1, bytearray()
    for y in range(rows[0], rows[-1] + 1):
        out += pixels[4 * (y * width + x0):4 * (y * width + x1)]
    return x1 - x0, rows[-1] + 1 - rows[0], out


def _stack(layers: list[Layer]) -> tuple[int, int, bytearray]:
    """Layers one on another, each in its own place."""
    left, top = min(l.left for l in layers), min(l.top for l in layers)
    width = max(l.left + l.width for l in layers) - left
    height = max(l.top + l.height for l in layers) - top
    out = bytearray(4 * width * height)
    for layer in layers:
        pixels = layer.rgba()
        for i in range(0, len(pixels), 4):
            alpha = pixels[i + 3]
            if not alpha:
                continue
            y, x = divmod(i // 4, layer.width)
            at = 4 * ((y + layer.top - top) * width + x + layer.left - left)
            under = out[at + 3] * (255 - alpha) // 255
            for c in range(3):
                out[at + c] = (pixels[i + c] * alpha + out[at + c] * under) // (alpha + under)
            out[at + 3] = alpha + under
    return width, height, out


def _shrink(width: int, height: int, pixels: bytearray, side: int) -> tuple[int, int, bytearray]:
    """Made to fit a square of ``side``, every pixel an average of its area."""
    scale = max(width, height) / side
    if scale <= 1:
        return width, height, pixels
    w, h = max(1, round(width / scale)), max(1, round(height / scale))
    out = bytearray(4 * w * h)
    for y in range(h):
        ys = range(y * height // h, max(y * height // h + 1, (y + 1) * height // h))
        for x in range(w):
            red = green = blue = alpha = n = 0
            for sy in ys:
                for sx in range(x * width // w, max(x * width // w + 1, (x + 1) * width // w)):
                    at = 4 * (sy * width + sx)
                    a = pixels[at + 3]
                    red += pixels[at] * a
                    green += pixels[at + 1] * a
                    blue += pixels[at + 2] * a
                    alpha += a
                    n += 1
            if alpha:
                at = 4 * (y * w + x)
                out[at:at + 4] = bytes((red // alpha, green // alpha, blue // alpha, alpha // n))
    return w, h, out


def _png(width: int, height: int, pixels: bytes) -> bytes:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))
    rows = b"".join(b"\0" + pixels[4 * y * width:4 * (y + 1) * width] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def _cursor(width: int, height: int, pixels: bytes, spot: tuple[int, int] | None) -> bytes:
    """A cursor file of 32 x 32.  It clicks with the pixel furthest in the
    direction of ``spot``, or with its middle."""
    seen = [(x, y) for y in range(height) for x in range(width) if pixels[4 * (y * width + x) + 3] > 127]
    hot = (max(seen, key=lambda c: c[0] * spot[0] + c[1] * spot[1]) if spot
           else (width // 2, height // 2))
    rows = bytearray(4 * 32 * 32)          # blue, green, red, alpha from the bottom up
    for y in range(height):
        for x in range(width):
            at, to = 4 * (y * width + x), 4 * ((31 - y) * 32 + x)
            rows[to:to + 4] = bytes((pixels[at + 2], pixels[at + 1], pixels[at], pixels[at + 3]))
    # The mask is for screens without transparency.
    mask = b"".join(sum((rows[4 * (y * 32 + x) + 3] < 128) << (31 - x) for x in range(32)).to_bytes(4, "big")
                    for y in range(32))
    image = struct.pack("<IiiHHIIiiII", 40, 32, 64, 1, 32, 0, len(rows), 0, 0, 0, 0) + rows + mask
    return struct.pack("<HHHBBBBHHII", 0, 2, 1, 32, 32, 0, 0, *hot, len(image), 22) + image


def _floor(data: bytes, width: int, height: int) -> bytes:
    """RGBA pixels of ground laid with whole tiles.

    A tile is a diamond of 64 columns, 1 to 31 pixels high and centred: four
    bytes of length, then for each column an unused byte, a count and as many
    palette indices.  The palette (blue, green, red) ends the file.
    """
    tiles, at = [], 0
    while len(tiles) < 8 and (at := data.find(TILE, at)) >= 0:
        columns, pos = [], at + 4
        while len(columns) < 64 and pos + 2 <= len(data):
            columns.append(data[pos + 2:pos + 2 + data[pos + 1]])
            pos += 2 + data[pos + 1]
        if pos == at + 4 + 1152:
            tiles.append(columns)
            at = pos
        else:
            at += 1
    if not tiles:
        raise ValueError("no ground")
    palette = data[-768:]
    out = bytearray(b"\0\0\0\xff" * (width * height))
    for row in range(-1, height // 16 + 2):
        for across in range(-1, width // 64 + 2):
            tile = tiles[(row * 7 + across * 3) % len(tiles)]
            left, top = across * 64 + row % 2 * 32 - 32, row * 16 - 16
            for dx, column in enumerate(tile):
                x = left + dx
                if not 0 <= x < width:
                    continue
                for y, colour in enumerate(column, top + (31 - len(column)) // 2):
                    if 0 <= y < height:
                        o = 4 * (y * width + x)
                        out[o:o + 3] = palette[3 * colour:3 * colour + 3][::-1]
    return bytes(out)


class Pictures:
    """Pictures of one game folder as PNG files in memory; ``None`` if missing."""

    def __init__(self, game_dir: str | os.PathLike):
        self._data = Path(game_dir) / "Data"
        self._indexes: dict[str, dict] = {}
        self._layers: dict[str, dict[str, Layer]] = {}
        self._made: dict[tuple, bytes | None] = {}

    def _entry(self, name: str) -> bytes:
        name = name.lower()
        for _ in range(4):                 # an alias may lead to another one
            for archive in ARCHIVES:
                if archive not in self._indexes:
                    self._indexes[archive] = _index(self._data / archive)
                found = self._indexes[archive].get(name)
                if found is None:
                    continue
                alias, offset, size = found
                if alias:
                    name = alias
                    break
                with open(self._data / archive, "rb") as handle:
                    handle.seek(offset)
                    raw = handle.read(size)
                return gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
            else:
                break
        raise KeyError(name)

    def layers(self, name: str) -> dict[str, Layer]:
        """Every layer of an entry by its name; the first of a name counts."""
        if name not in self._layers:
            data, out, pos = self._entry(name), {}, 0
            while (pos := data.find(LAYER, pos)) >= 0:
                try:
                    layer = Layer(data, pos)
                except (ValueError, struct.error, IndexError):
                    pos += 1
                    continue
                out.setdefault(layer.name, layer)
                pos = layer.end
            self._layers[name] = out
        return self._layers[name]

    def _whole(self, entry: str) -> list[Layer]:
        layers = self.layers(entry)
        moving = [l for n, l in layers.items() if n.startswith("frame")]
        found = [l for n, l in layers.items() if n == "base_frame"]
        if not found or any(word in entry for word in LIVELY):
            found += moving[len(moving) // 2:][:1]
        return found

    def png(self, entry: str, layer: str | None, side: int) -> bytes | None:
        """A layer of an entry within ``side``.  Without a name it is the whole
        thing: its base, with one frame of what moves on it where that matters."""
        key = (entry, layer, side)
        if key not in self._made:
            try:
                found = [self.layers(entry)[layer]] if layer else self._whole(entry)
                shape = _cut(*_stack(found))
                self._made[key] = _png(*_shrink(*shape, side))
            except (KeyError, OSError, ValueError, IndexError, struct.error,
                    EOFError, zlib.error):
                self._made[key] = None
        return self._made[key]

    def pointer(self, name: str) -> bytes | None:
        """A mouse pointer of the game as a Windows cursor file."""
        key = ("pointer", name)
        if key not in self._made:
            entry, layer, spot = POINTERS[name]
            try:
                if layer:
                    first = self.layers(f"layers.cursor.{entry}.h4d")[layer]
                else:                  # frames with a palette as long as needed
                    data = self._entry(f"layers.cursor.{entry}.h4d")
                    first = Layer(data, 2, struct.unpack_from("<H", data, 2)[0])
                self._made[key] = _cursor(*_shrink(*_cut(*_stack([first])), 24 if name == "hand" else 32), spot)
            except (KeyError, OSError, ValueError, IndexError, struct.error, EOFError, zlib.error):
                self._made[key] = None
        return self._made[key]

    def creature(self, name: str, side: int = 52) -> bytes | None:
        size = 52 if side <= 52 else 82
        return self.png(f"layers.icons.creatures.{size}.h4d", name, side)

    def emblem(self, name: str, side: int = 32) -> bytes | None:
        """The sign of a faction, of a team (``team_1``) or of a random choice."""
        return self.png(f"layers.icons.flags.{38 if side <= 34 else 55}.h4d", name, side)

    def ground(self, terrain: int, subtype: int, width: int, height: int) -> bytes | None:
        """A piece of ground as the game paints it."""
        key = ("ground", terrain, subtype, width, height)
        if key not in self._made:
            try:
                self._made[key] = _png(width, height, _floor(
                    self._entry(f"terrain.{TEXTURES[terrain, subtype]}.h4d"), width, height))
            except (KeyError, OSError, EOFError, ValueError, IndexError, zlib.error):
                self._made[key] = None
        return self._made[key]

    def mix(self, grounds: tuple, width: int, height: int) -> bytes | None:
        """Slanted strips of several grounds."""
        key = ("mix", grounds, width, height)
        if key not in self._made:
            try:
                floors = [_floor(self._entry(f"terrain.{TEXTURES[g]}.h4d"), width, height) for g in grounds]
                out, across = bytearray(), width + height // 2
                for at in range(width * height):
                    y, x = divmod(at, width)
                    out += floors[(x + (height - y) // 2) * len(floors) // (across + 1)][4 * at:4 * at + 4]
                self._made[key] = _png(width, height, bytes(out))
            except (KeyError, OSError, EOFError, ValueError, IndexError, zlib.error):
                self._made[key] = None
        return self._made[key]

    def view(self, name: str) -> bytes | None:
        """A small view of a map with much or little water, or trees."""
        key = ("view", name)
        if key not in self._made:
            ground, pools, side, trees = VIEWS[name]
            width, height = VIEW
            try:
                out, other = (bytearray(_floor(self._entry(f"terrain.{TEXTURES[t]}.h4d"), width, height))
                              for t in (ground, _GRASS if ground == _SEA else _SEA))
                for at in range(width * height):
                    y, x = divmod(at, width)
                    # How much of the pixel lies in a pool, for a smooth shore.
                    part = sum(any(((x + (i + 0.5) / 4 - px) / rx) ** 2 + ((y + (j + 0.5) / 4 - py) / ry) ** 2 <= 1
                                   for px, py, rx, ry in pools) for i in range(4) for j in range(4))
                    for c in range(4 * at, 4 * at + 3):
                        out[c] = (other[c] * part + out[c] * (16 - part)) // 16
                for x, y, tree in trees:
                    shape = _stack(self._whole(f"adv_object.trees.{tree}.h4d"))
                    w, h, pixels = _shrink(*_cut(*shape), side)
                    left = max(0, min(width - w, x - w // 2))
                    top = max(0, min(height - h, y - h))
                    for i in range(w * h):
                        alpha = pixels[4 * i + 3]
                        at = 4 * ((top + i // w) * width + left + i % w)
                        for c in range(3):
                            out[at + c] = (pixels[4 * i + c] * alpha + out[at + c] * (255 - alpha)) // 255
                self._made[key] = _png(width, height, bytes(out))
            except (KeyError, OSError, EOFError, ValueError, IndexError, struct.error, zlib.error):
                self._made[key] = None
        return self._made[key]

    def click(self, volume: int = 100) -> bytes | None:
        """The sound of the game's buttons as a WAV file."""
        key = ("click", volume)
        if key not in self._made:
            try:
                self._made[key] = as_wave(self._entry(CLICK), volume)
            except (KeyError, OSError, EOFError, zlib.error):
                self._made[key] = None
        return self._made[key]

    def hut(self, model: str, side: int = 96) -> bytes | None:
        """A seer's hut by its model, as in the catalogue."""
        return self.png(f"adv_object.{model}.h4d", None, side)
