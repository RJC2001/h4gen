import h4map, os, struct, gzip, sys
MAPS = r'E:\3DO\Heroes of Might and Magic IV - Zlota Edycja\maps'
SRC = os.path.join(MAPS, 'Conquest of Four lakes.h4c')
OUT = os.path.join(MAPS, 'OpenCode', 'OpenCode.h4c')

def main():
    raw = open(OUT, 'rb').read()
    assert raw[:10] == b'H4CAMPAIGN'
    assert struct.unpack('<I', raw[10:14])[0] == 0x16
    assert raw[14] == 0
    decomp = gzip.decompress(raw[15:])
    print('file size', len(raw), 'decompressed', len(decomp))

    m = h4map.parse(OUT)
    s = h4map.parse(SRC)
    print('name:', repr(m['name']))
    print('version', m['version'], 'expansion', m['expansion'], 'size', m['size'], 'levels', m['levels'], 'seed', hex(m['seed']))
    print('players:', m['players'])
    print('teams:', m['teams'], 'diff', m['diff'], 'flags', m['flags'])
    print('desc:', m['desc'][:80])
    print('notes:', m['notes'])
    print('objects:', len(m['objects']), 'tiles:', len(m['tiles']), 'heights:', len(m['heights']))

    assert m['name'] == 'OpenCode'
    assert m['size'] == s['size'] and m['levels'] == s['levels'] and m['seed'] == s['seed']
    assert [p['color'] for p in m['players']] == [0,1,2,3]
    assert all(p['playable'] for p in m['players'])
    assert m['teams'] == [1,2,4,8]
    # teams validity
    for c in range(6):
        present = any(p['color']==c for p in m['players'])
        cnt = sum(1 for t in m['teams'] if t & (1<<c))
        assert cnt == int(present), (c, cnt, present)

    # terrain must be byte-identical to the source
    assert m['data'][m['tiles_start']:] == s['data'][s['tiles_start']:], 'tiles/heights differ'
    print('terrain/heights identical to source: OK')

    # gameplay checks
    for color in range(4):
        towns = [o for o in m['objects'] if o['type']=='town' and o.get('owner')==color]
        heroes = [o for o in m['objects'] if o['type']=='__army__' and o.get('owner')==color
                  and any(st[0]=='hero' for st in o.get('army', []))]
        mines = [o for o in m['objects'] if o['type']=='mine' and o.get('owner')==color]
        print(f'player {color}: towns={len(towns)} heroes={len(heroes)} owned_mines={len(mines)}')
        assert len(towns) == 1 and len(heroes) == 1 and len(mines) == 2

    # town names
    print('towns:')
    for o in m['objects']:
        if o['type']=='town':
            print(' ', o['major'], o['minor'], 'owner', o['owner'], 'name', repr(o['town_name']), 'xy', o['x'], o['y'])

    # signs
    signs = [o for o in m['objects'] if o['type']=='sign']
    print('signs:', len(signs))
    for o in signs:
        print(' ', o['x'], o['y'], o['model'])

    # key objects
    print('start mines:')
    for o in m['objects']:
        if o['type']=='mine' and o.get('owner') in (0,1,2,3):
            print(' ', o['model'], 'owner', o['owner'], 'xy', o['x'], o['y'])

    # check all owner fields in range
    for o in m['objects']:
        if o.get('owner') is not None:
            assert 0 <= o['owner'] <= 6, o
    print('\nALL CHECKS PASSED')

if __name__ == '__main__':
    main()
