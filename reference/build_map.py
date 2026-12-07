import struct, gzip, os, shutil, zlib
import h4map

MAPS = r'E:\3DO\Heroes of Might and Magic IV - Zlota Edycja\maps'
SRC = os.path.join(MAPS, 'Conquest of Four lakes.h4c')
OUT_DIR = os.path.join(MAPS, 'OpenCode')
OUT = os.path.join(OUT_DIR, 'OpenCode.h4c')

def s16(s, enc='cp1250'):
    b = s.encode(enc)
    return struct.pack('<H', len(b)) + b

def u8(v): return struct.pack('<B', v)
def u16(v): return struct.pack('<H', v)
def u32(v): return struct.pack('<I', v)

def make_sign(x, y, level, text):
    # object header: x, y, level, kind=0
    out = bytearray(struct.pack('<iiiB', x, y, level, 0))
    out += s16('miscellaneous.Sign')
    out += u16(0)          # type version
    out += u16(0x52)       # type id
    out += s16('sign')
    out += u16(0) + s16('')  # major id + name
    out += u16(0) + s16('')  # minor id + name
    out += u16(1)          # body version (name present)
    out += s16(text)
    return bytes(out)

def find_owned_template(path, model, owner=None):
    m = h4map.parse(path)
    for o in m['objects']:
        if o.get('model') == model and o.get('owner') not in (None, 6):
            if owner is None or o['owner'] == owner:
                raw = bytearray(m['data'][o['start']:o['end']])
                return raw, o['owner_off'] - o['start'], o
    raise SystemExit(f'template not found: {model} in {path}')

def main():
    m = h4map.parse(SRC)
    data = m['data']
    print('source:', m['name'], 'size', m['size'], 'levels', m['levels'], 'objects', len(m['objects']))

    # --- templates for owned start mines (neutral mines cannot simply get an owner byte) ---
    saw_l, saw_l_rel, _ = find_owned_template(
        os.path.join(MAPS, 'Ice Age.h4c'), 'mine.Sawmill', owner=0)
    saw_r, saw_r_rel, _ = find_owned_template(
        os.path.join(MAPS, 'Bandits of the Rifen Maze.h4c'), 'mine.Sawmill R', owner=0)
    ore_l, ore_l_rel, _ = find_owned_template(
        os.path.join(MAPS, 'Field of Life.h4c'), 'mine.ore pit', owner=4)
    ore_r, ore_r_rel, _ = find_owned_template(
        os.path.join(MAPS, 'Bandits of the Rifen Maze.h4c'), 'mine.Ore Pit R', owner=0)
    mine_templates = {
        'mine.Sawmill': (saw_l, saw_l_rel),
        'mine.Sawmill R': (saw_r, saw_r_rel),
        'mine.ore pit': (ore_l, ore_l_rel),
        'mine.Ore Pit R': (ore_r, ore_r_rel),
    }
    print('owned templates:', {k: len(v[0]) for k, v in mine_templates.items()})

    # --- layout ---
    towns = {
        (10, 82):  (0, 'Codehaven'),
        (70, 12):  (1, 'Bytewood'),
        (133, 74): (2, 'Syntax Spire'),
        (71, 135): (3, 'Query Keep'),
    }
    heroes = {(18, 85): 0, (77, 15): 1, (137, 82): 2, (74, 143): 3}
    owned_mines = {
        (15, 81):  ('sawmill', 0),
        (18, 80):  ('ore', 0),
        (83, 11):  ('sawmill', 1),
        (75, 4):   ('ore', 1),
        (126, 76): ('sawmill', 2),
        (143, 75): ('ore', 2),
        (79, 134): ('sawmill', 3),
        (73, 147): ('ore', 3),
    }
    sign_specs = [
        (9, 82, 'shrubs.Snow.12', 'OpenCode\nCzerwony gracz\nPowodzenia!'),
        (70, 11, 'trees.Pine.CedrusDeodara01', 'OpenCode\nNiebieski gracz\nPowodzenia!'),
        (133, 75, 'trees.Autumn.20', 'OpenCode\nZielony gracz\nPowodzenia!'),
        (70, 135, 'rocks.Rough.01', 'OpenCode\nPomaranczowy gracz\nPowodzenia!'),
        (76, 76, 'trees.Pine.Podocarpus02',
         'Witaj na mapie OpenCode!\nMapa testowa stworzona przez AI.\nCztery jeziora, cztery zamki,\njeden zwyciezca!'),
    ]
    sign_remove = {(x, y, model): text for x, y, model, text in sign_specs}
    # positions that get a freshly placed mine instead of a source mine
    extra_mine_models = {(15, 81): 'mine.Sawmill'}
    extra_remove = {(15, 81, 'trees.Grass.Oak 6')}

    objects = []
    removed_sign_decos = 0
    owned_replaced = 0
    town_patched = 0
    hero_patched = 0
    owned_mine_models = {}

    for o in m['objects']:
        raw = bytearray(data[o['start']:o['end']])
        t = o['type']
        pos = (o['x'], o['y'])

        if t == 'town' and pos in towns:
            new_owner, new_name = towns[pos]
            rel = o['owner_off'] - o['start']
            raw[rel] = new_owner
            # replace the town name (length-prefixed) without disturbing the rest
            noff = o['name_off'] - o['start']
            old_len = struct.unpack('<H', raw[noff:noff+2])[0]
            nb = new_name.encode('cp1250')
            raw = raw[:noff] + struct.pack('<H', len(nb)) + nb + raw[noff+2+old_len:]
            town_patched += 1
            objects.append(bytes(raw))
            continue

        if t == '__army__' and pos in heroes:
            rel = o['owner_off'] - o['start']
            raw[rel] = heroes[pos]
            hero_patched += 1
            objects.append(bytes(raw))
            continue

        if t in ('mine', 'garrison') and pos in owned_mines:
            # replaced below with a real owned-mine record of the same model
            owned_mine_models[pos] = o['model']
            owned_replaced += 1
            continue

        if t == 'decorative' and ((o['x'], o['y'], o['model']) in sign_remove
                                  or (o['x'], o['y'], o['model']) in extra_remove):
            removed_sign_decos += 1
            continue

        objects.append(bytes(raw))

    # add owned starting mines, keeping each spot's original mine model/orientation
    for (x, y), (kind, owner) in owned_mines.items():
        model = owned_mine_models.get((x, y)) or extra_mine_models[(x, y)]
        raw, rel = mine_templates[model]
        raw = bytearray(raw)
        struct.pack_into('<iii', raw, 0, x, y, 0)
        raw[rel] = owner
        objects.append(bytes(raw))

    # add signs
    for x, y, model, text in sign_specs:
        objects.append(make_sign(x, y, 0, text))

    print('towns patched', town_patched, 'heroes patched', hero_patched,
          'source mines replaced', owned_replaced, 'decorations->signs', removed_sign_decos)
    print('new object count', len(objects))

    # --- header ---
    players = [
        (0, 1, 0, 0, 1),    # red, playable, Life
        (1, 1, 0, 0, 16),   # blue, Nature
        (2, 1, 0, 0, 2),    # green, Order
        (3, 1, 0, 0, 8),    # orange, Chaos
    ]
    name = 'OpenCode'
    desc = ('Cztery jeziora, cztery zamki i jedna mapa testowa stworzona przez OpenCode AI. '
            'Zbieraj surowce, rozwijaj miasta i walcz o dominację!')
    notes = 'OpenCode v1.0 - mapa testowa 4 graczy. Autor: OpenCode AI.'

    h = bytearray()
    h += u16(29)          # map version (same as source)
    h += u16(0)           # expansion: base game
    h += u16(m['size'])
    h += u8(m['levels'])
    h += u32(m['seed'])
    h += u8(len(players))
    for color, playable, unknown, town_ver, towns_mask in players:
        h += u8(color); h += u8(playable); h += u8(unknown)
        h += u8(town_ver); h += u8(towns_mask)
    h += s16(name)
    h += u8(1)            # difficulty
    h += s16(desc)
    h += u16(0)           # teams version
    h += u8(len(players))
    for p in players:
        h += u8(1 << p[0])  # free-for-all: one color per team
    h += u8(0)            # loss text: default
    h += u8(0)            # victory text: default
    h += u8(1)            # unknown flag A (source has true)
    h += u8(0) + u8(0)    # two cut scenes absent
    h += s16(notes)
    h += u8(0)            # unknown flag B

    # --- player data for the new colors ---
    pdata = bytearray()
    for p in players:
        pdata += u8(p[0]) + u8(0) + u8(0)

    # --- object block ---
    obj = bytearray(u32(len(objects)))
    for r in objects:
        obj += r

    # --- assemble: header | source events+obelisks | new player data |
    #               source allowed/AI | new objects | source tiles+heights ---
    out_data = bytearray()
    out_data += h
    out_data += data[m['header_end']:m['off_obelisk_end']]
    out_data += pdata
    out_data += data[m['off_playerdata_end']:m['objects_start']]
    out_data += obj
    out_data += data[m['body_end']:]

    # --- gzip + H4CAMPAIGN prefix ---
    # Build the gzip stream by hand so the header matches the one the game itself
    # writes (XFL=0, OS=0x0b, mtime=0) instead of Python's defaults (XFL=2, OS=255).
    co = zlib.compressobj(9, zlib.DEFLATED, 31)
    gz = co.compress(bytes(out_data)) + co.flush()
    gz = gz[:8] + b'\x00' + b'\x0b' + gz[10:]
    blob = b'H4CAMPAIGN' + struct.pack('<I', 0x16) + b'\x00' + gz

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, 'wb') as f:
        f.write(blob)
    print('wrote', OUT, len(blob), 'bytes; decompressed', len(out_data))

if __name__ == '__main__':
    main()
