import gzip, struct, sys, os

class R:
    def __init__(self, data, pos=0):
        self.d = data
        self.pos = pos
    def take(self, n):
        if n > len(self.d) - self.pos:
            raise Exception(f"need {n} at {self.pos:#x}, have {len(self.d)-self.pos}")
        s = self.d[self.pos:self.pos+n]; self.pos += n; return s
    def u8(self): return self.take(1)[0]
    def u16(self): return struct.unpack('<H', self.take(2))[0]
    def u32(self): return struct.unpack('<I', self.take(4))[0]
    def i32(self): return struct.unpack('<i', self.take(4))[0]
    def i16(self): return struct.unpack('<h', self.take(2))[0]
    def s16(self):
        n = self.u16(); return self.take(n).decode('cp1251', errors='replace')
    def text(self): return self.s16()

def zero_ver(r, what=''):
    v = r.u16()
    if v != 0: raise Exception(f"{what}: version {v} at {r.pos-2:#x}")

def read_artifact(r):
    at = r.pos
    k = r.u16()
    if k >= 249: raise Exception(f"artifact {k} at {at:#x}")
    if k in (0x7c, 0xa6): r.u16()
    return k

def read_spell_set(r):
    v = r.u8()
    n = 23 if v == 0 else 24 if v in (1,2) else None
    if n is None: raise Exception(f"spell set ver {v} at {r.pos-1:#x}")
    return r.take(n)

def read_skill_set(r):
    v = r.u8()
    if v != 0: raise Exception(f"skill set ver {v}")
    return r.take(5)

def read_artifact_list(r):
    n = r.u16()
    return [read_artifact(r) for _ in range(n)]

# ---------------- scripts ----------------
def read_script(r):
    v = r.u16()
    read_action(r, v)

def read_sequence(r, version):
    for _ in range(r.u16()):
        read_action(r, version)

def read_action(r, version):
    at = r.pos
    kind = r.s16()
    if kind in ("build","change_owner","clear_lc_text","clear_l_msg","clear_vc_text","clear_v_msg",
                "disable_vc","enable_vc","lose","win"):
        r.u8()
    elif kind == "combat":
        r.u8(); read_army(r); read_action(r, version); read_action(r, version)
    elif kind == "if":
        read_boolean(r); read_action(r, version); read_action(r, version)
    elif kind in ("dec_mana","inc_mana","dec_pop","inc_pop","give_spell"):
        r.u8(); r.u16()
    elif kind in ("dec_damage","dec_max_hp","dec_max_mana","dec_speed","inc_damage","inc_max_hp","inc_max_mana","inc_speed"):
        r.u8(); r.u16(); r.u8()
    elif kind in ("dec_luck","dec_morale","inc_luck","inc_morale","inc_move","inc_level"):
        r.u8(); r.u8()
    elif kind in ("detonate","gosub"):
        r.text()
    elif kind == "text":
        r.text()
        if version >= 1: read_sequence(r, version)
    elif kind in ("give_artifact","rem_artifact"):
        r.u8(); n=r.u16()
        for _ in range(n): read_artifact(r)
    elif kind in ("give_creature","take_creature"):
        r.u8(); r.u16(); r.u16()
    elif kind in ("give_material","take_material"):
        r.u8()
        for _ in range(7): r.i32()
    elif kind in ("give_skill","inc_skill"):
        r.u8(); r.u8(); r.u8()
    elif kind == "inc_exp":
        r.u8(); r.u32()
    elif kind in ("no_op","rem_event","rem_this"):
        pass
    elif kind == "ask":
        r.text(); read_action(r, version); read_action(r, version)
    elif kind == "seq":
        read_sequence(r, version)
    elif kind == "set_bool":
        r.text(); read_boolean(r)
    elif kind == "set_num":
        r.text(); read_numeric(r)
    elif kind in ("set_lc_text","set_l_msg","set_vc_text","set_v_msg"):
        r.u8(); r.text()
    else:
        raise Exception(f"unknown action {kind!r} at {at:#x}")
    return kind

def read_numeric(r):
    at = r.pos
    kind = r.s16()
    if kind in ("day","dow","month","week","wom"):
        pass
    elif kind in ("/","-","+","%","*"):
        read_numeric(r); read_numeric(r)
    elif kind == "neg":
        read_numeric(r)
    elif kind == "creatures":
        r.u8(); r.u16()
    elif kind in ("exp_level","player","total_creatures","total_heroes"):
        r.u8()
    elif kind in ("mastery","materials"):
        r.u8(); r.u8()
    elif kind == "lit":
        r.i32()
    elif kind == "rand":
        r.i32(); r.i32()
    elif kind == "var":
        r.text()
    else:
        raise Exception(f"unknown numeric {kind!r} at {at:#x}")
    return kind

def read_boolean(r):
    at = r.pos
    kind = r.s16()
    if kind in ("and","or"):
        read_boolean(r); read_boolean(r)
    elif kind == "not":
        read_boolean(r)
    elif kind in ("==",">",">=","<","<="):
        read_numeric(r); read_numeric(r)
    elif kind in ("true","false"):
        pass
    elif kind in ("has_alignment","is_alignment","is_color"):
        r.u8(); r.u8()
    elif kind in ("has_hero","owns_hero","owns_town"):
        r.u8(); r.text()
    elif kind == "give_skill?":
        r.u8(); r.u8(); r.u8()
    elif kind == "has_artifact":
        r.u8(); r.u8(); read_artifact(r)
    elif kind in ("is_dead","is_imprisoned","var"):
        r.text()
    elif kind in ("is_computer","is_eliminated","is_human"):
        r.u8()
    else:
        raise Exception(f"unknown boolean {kind!r} at {at:#x}")
    return kind

def read_versioned_boolean(r):
    r.u16(); read_boolean(r)

# ---------------- events ----------------
def read_discrete(r):
    read_script(r); r.text()
    for _ in range(7): r.i32()

def read_built_in(r):
    zero_ver(r, 'built_in'); read_discrete(r); r.u8(); r.u8()

def read_owned_timed(r):
    for _ in range(r.u16()):
        zero_ver(r, 'owned timed'); read_discrete(r); r.text(); r.u16(); r.u16(); r.u8(); r.u8()

def read_owned_triggerable(r):
    for _ in range(r.u16()):
        zero_ver(r, 'owned trig'); read_discrete(r); r.text(); r.u8(); r.u8()

def read_owned_continuous(r):
    for _ in range(r.u16()):
        zero_ver(r, 'owned cont'); read_script(r); r.text(); r.u8(); r.u8(); r.u8()

def read_owned_events(r, built_in):
    for _ in range(built_in): read_built_in(r)
    read_owned_timed(r); read_owned_triggerable(r); read_owned_continuous(r)

def read_global_events(r):
    for _ in range(r.u16()):
        zero_ver(r, 'timed'); read_discrete(r); r.text(); r.u16(); r.u16(); r.u8(); r.u8()
    for _ in range(r.u16()):
        zero_ver(r, 'trigger'); read_discrete(r); r.text()
    for _ in range(r.u16()):
        zero_ver(r, 'continuous'); read_script(r); r.text()
    for _ in range(r.u16()):
        v = r.u16()
        if v > 1: raise Exception(f"placed event ver {v}")
        read_discrete(r)
        if v >= 1: r.u8(); r.u8()
        r.text()

# ---------------- armies/heroes ----------------
def read_hero(r):
    at = r.pos
    v = r.u16()
    if not (8 <= v <= 10): raise Exception(f"hero ver {v} at {at:#x}")
    portrait = r.i16(); cls = r.u8(); gender = r.u8(); r.u8()
    if v < 10: r.u16(); r.u16()
    else: r.u8(); r.u8()
    r.u8(); r.u8()
    name = r.text(); bio = r.text()
    if r.u8() != 0: r.take(36)
    read_spell_set(r)
    eq = 0
    for _ in range(14):
        if r.u8() != 0: read_artifact(r); eq += 1
    backpack = read_artifact_list(r)
    read_owned_events(r, 3)
    if v >= 9: r.u8()
    return dict(version=v, portrait=portrait, cls=cls, gender=gender, name=name, equipped=eq, backpack=len(backpack))

def read_stack(r):
    at = r.pos
    k = r.u8()
    if k == 0xff: return ('empty',)
    if k == 0:
        v = r.u16()
        if v > 1: raise Exception(f"creature stack ver {v}")
        kind = r.i16(); count = r.i16()
        if v >= 1: read_artifact_list(r)
        return ('creatures', kind, count)
    elif k == 1:
        return ('hero', read_hero(r))
    else:
        raise Exception(f"stack kind {k} at {at:#x}")

def read_army(r):
    zero_ver(r, 'army')
    return [read_stack(r) for _ in range(7)]

def read_map_army(r):
    at = r.pos
    info = dict(type='__army__')
    v = r.u16()
    if v == 0 or v > 9: raise Exception(f"map army ver {v} at {at:#x}")
    if v >= 2:
        info['owner_off'] = r.pos
        info['owner'] = r.u8()
    if v < 3: raise Exception(f"map army ver {v}")
    info['army'] = read_army(r)
    if v == 4 or (v >= 5 and r.u8() != 0):
        r.u8(); r.u8()
    if v >= 6: read_owned_events(r, 3)
    for x in range(7, 10):
        if v >= x: r.u8()
    return info

# ---------------- placed objects ----------------
PLAIN = {"academy","arena","artifact_pile","blacksmith","blattner_stone","border_gate","border_guard",
"bridge","buoy","campfire","cartographer","chain","clover_field","coliseum","corpse","creature_bank",
"decorative","dolphin_school","exhausted_mine","eye_of_the_magi","faerie_ring","flotsam","fountain",
"hut_of_the_magi","idol_of_fortune","kelp_beds","keymaster_tent","magic_gem","mana_recharger",
"material_pile","medicine_wagon","mercenary_camp","movement_booster","nothing","obelisk","oyster",
"path_arrow","pathfinder","port","rainbow","random_artifact","random_material_pile","random_potion",
"random_staff","random_tome","sacred_grove","sanctuary","selection_ring","ship","shipwreck_survivor",
"sphinx","stagecoach","system_object","tavern","temple","tower","trading_post","training_grounds",
"treasure","tree_of_knowledge","vein","victory_flag"}
NAMED = {"deletion_marker","event_trigger","ferry","gateway","ocean_bottle","pandoras_box","sign",
"subterranean_gate","teleporter_entrance","teleporter_exit","whirlpool"}
SCRIPTABLE = {"creature_dwelling","lighthouse","random_weekly_material_generator","shipyard",
"weekly_material_generator","windmill"}

def ver(r, mx, what):
    at = r.pos; v = r.u16()
    if v > mx: raise Exception(f"{what}: version {v} at {at:#x}")
    return v

def read_random_kind(r):
    zero_ver(r, 'random kind')
    k = r.s16()
    if k == 'none': return ('none',)
    if k == 'player': return ('player', r.u8())
    if k == 'town': return ('town', r.text())
    raise Exception(f"random kind {k!r}")

def read_owned_scriptable(r, v):
    off = None; owner = None
    if v >= 1:
        off = r.pos; owner = r.u8()
    if v >= 2: read_owned_triggerable(r)
    return owner, off

def read_garrisonable(r):
    off = None; owner = None
    v = ver(r, 2, 'garrisonable')
    if v >= 1:
        off = r.pos; owner = r.u8()
    else:
        owner = 6
    if v >= 2 and owner != 6: r.u8()
    if v >= 2:
        for _ in range(4): read_built_in(r)
    read_owned_continuous(r); read_owned_timed(r); read_owned_triggerable(r)
    if v >= 2 and r.u8() != 0: read_army(r)
    return owner, off

def read_town_data(r):
    at = r.pos; v = r.u16()
    if not (6 <= v <= 8): raise Exception(f"town data ver {v} at {at:#x}")
    off = r.pos; owner = r.u8()
    noff = r.pos; tname = r.text()
    if r.u8() != 0: read_army(r)
    if r.u8() != 0: r.take(12)
    else: r.u8()
    for _ in range(4): read_built_in(r)
    read_owned_timed(r); read_owned_triggerable(r); read_owned_continuous(r)
    if v >= 7 and r.u8() != 0: read_skill_set(r); read_skill_set(r)
    if v >= 8: r.u8()
    return owner, off, tname, noff

def read_quest_site(r, t):
    mx = 1 if t == 'quest_gate' else 2
    v = ver(r, mx, t)
    if v == 0: return
    for _ in range(4): r.text()
    read_script(r); read_versioned_boolean(r)
    if t == 'quest_guard':
        r.text()
        if v >= 2: read_script(r)
    elif t == 'seers_hut':
        r.text()
        if v >= 2: read_script(r)
        r.text()
        if v < 2: read_script(r)

def read_placed(r):
    model = r.s16()
    zero_ver(r, 'object type'); r.u16(); t = r.s16(); r.u16(); major = r.s16(); r.u16(); minor = r.s16()
    owner = None; ooff = None; tname = None; noff = None; rlink = None
    if t in PLAIN:
        zero_ver(r, t)
    elif t in NAMED:
        if ver(r, 1, t) >= 1: r.text()
    elif t in SCRIPTABLE:
        v = ver(r, 2, t); owner, ooff = read_owned_scriptable(r, v)
    elif t in ('school','teacher'):
        if ver(r, 1, t) >= 1: read_skill_set(r); read_skill_set(r)
    elif t in ('mine','garrison'):
        owner, ooff = read_garrisonable(r)
    elif t == 'abandoned_mine':
        v = ver(r, 1, t)
        if v >= 1:
            for _ in range(4): read_built_in(r)
        read_owned_continuous(r); read_owned_timed(r); read_owned_triggerable(r)
        if v >= 1 and r.u8() != 0: read_army(r)
    elif t == 'artifact':
        if ver(r, 1, t) >= 1: r.u32()
    elif t == 'conservatory':
        if ver(r, 1, t) >= 1: read_spell_set(r); read_spell_set(r)
    elif t == 'obelisk_marker':
        if ver(r, 1, t) >= 1: r.u16()
    elif t == 'outpost':
        if ver(r, 1, t) >= 1:
            ooff = r.pos; owner = r.u8()
    elif t == 'prison':
        if ver(r, 1, t) >= 1: read_hero(r)
    elif t == 'carryover_hero':
        v = ver(r, 2, t)
        if v >= 1:
            ooff = r.pos; owner = r.u8(); r.text()
            if v >= 2 and r.u8() != 0: r.u8(); r.u8()
            read_owned_events(r, 3)
    elif t == 'random_creature_dwelling':
        v = ver(r, 3, t)
        base = 0 if v == 0 else 1 if v in (1,2) else 2
        owner, ooff = read_owned_scriptable(r, base)
        if v >= 2: rlink = read_random_kind(r)
    elif t == 'random_conservatory':
        v = ver(r, 2, t)
        if v == 2: read_spell_set(r); read_spell_set(r)
        if v >= 1: rlink = read_random_kind(r)
    elif t in ('random_monster','random_random_monster'):
        v = ver(r, 4, t)
        if v >= 3 and r.u8() != 0: r.u8(); r.u8()
        if v >= 2: read_owned_events(r, 3)
        if v >= 1: rlink = read_random_kind(r)
        if v >= 4:
            mn = r.i32()
            if mn >= 0: r.i32()
    elif t == 'random_shrine':
        v = ver(r, 3, t)
        if v == 1: r.take(23)
        elif v >= 2: read_spell_set(r)
        if v >= 3: rlink = read_random_kind(r)
    elif t == 'shrine':
        v = ver(r, 2, t)
        if v == 1: r.take(23)
        elif v == 2: read_spell_set(r)
    elif t == 'random_teacher':
        if ver(r, 1, t) >= 1:
            r.u16(); rlink = read_random_kind(r)
    elif t == 'random_temple':
        if ver(r, 1, t) >= 1: rlink = read_random_kind(r)
    elif t in ('quest_gate','quest_guard','seers_hut'):
        read_quest_site(r, t)
    elif t == 'random_town':
        at = r.pos; v = r.u16()
        if v != 7: raise Exception(f"random town ver {v} at {at:#x}")
        rlink = read_random_kind(r); owner, ooff, tname, noff = read_town_data(r)
    elif t == 'town':
        at = r.pos; v = r.u16()
        if v != 4: raise Exception(f"town ver {v} at {at:#x}")
        read_spell_set(r); read_spell_set(r); owner, ooff, tname, noff = read_town_data(r)
    else:
        raise Exception(f"object type {t!r} model {model!r} no reader at {r.pos:#x}")
    return dict(model=model, type=t, major=major, minor=minor, owner=owner,
                owner_off=ooff, town_name=tname, name_off=noff, random_link=rlink)

def read_obelisk(r):
    zero_ver(r, 'obelisk'); has = r.u8(); r.u16()
    if has:
        for _ in range(r.u16()):
            zero_ver(r, 'obelisk reward')
            t = r.s16()
            if t == 'artifact': read_artifact(r); r.u32()
            elif t == 'material': r.u8(); r.u32()
            else: raise Exception(f"obelisk reward {t!r}")

def read_player_data(r, version, players):
    if version <= 15: return
    for _ in players:
        c = r.u8()
        if c not in players: raise Exception(f"player data color {c}")
        if r.u8() != 0: r.u16()
        if version >= 23: r.u8()

def read_artifact_set(r):
    zero_ver(r, 'artifact set'); bits = r.u16(); r.take((bits+7)//8)

def read_allowed(r, version):
    if version > 17:
        if r.u8() != 0: read_artifact_set(r)
        if r.u8() != 0:
            n = r.u16(); r.take(n)
    if version >= 18 and r.u8() != 0: read_skill_set(r)
    if version > 17 and r.u8() != 0:
        bits = r.u16()
        if bits > 188: raise Exception(f"spells {bits}")
        r.take((bits+7)//8)
    if version >= 22:
        read_artifact_set(r); read_artifact_set(r)

def read_ai_importance(r, version):
    if version < 23: return
    for what, lim in (('artifact',248),('spell',189),('spell',189)):
        zero_ver(r, 'ai importance')
        for _ in range(r.u16()):
            i = r.u16(); imp = r.u8()
            if i >= lim or not (1 <= imp <= 2): raise Exception(f"ai {what} {i}:{imp}")

def read_objects(r):
    count = r.u32()
    objs = []
    for _ in range(count):
        start = r.pos
        x = r.i32(); y = r.i32(); level = r.i32()
        is_army = r.u8() != 0
        info = None
        if is_army:
            info = read_map_army(r)
        else:
            info = read_placed(r)
        info.update(x=x, y=y, level=level, is_army=is_army, start=start, end=r.pos, size=r.pos-start)
        objs.append(info)
    return objs

# ---------------- header / tiles ----------------
def row_ranges(size):
    def cdiv(a, b):
        q = abs(a)//abs(b)
        return -q if (a < 0) != (b < 0) else q
    w = size; h = 64
    view_x = cdiv(w*h*2, 2); view_y = cdiv(w*h, 2)
    h2 = 2*h
    a = cdiv(w*h - view_y, 2)
    b = cdiv(h2*w - view_x, 2) - cdiv(h2*w, 2)
    down = cdiv(h - 1 + (view_y + a)*2, h)
    up = cdiv(h2 - 1 + (view_x + b)*2, h2) + 1
    first_start = cdiv(a*2, h) - 1 - down
    second_start = cdiv(b*2 - h2 + 1, h2) - up
    rows = []
    for _ in range(size):
        start = first_start + down
        if start < 0:
            start = max(second_start + up, 0)
        end = min(w, down) if w < up else up
        rows.append((start, end))
        up += 1; down -= 1
    return rows

def vertex_row_ranges(size):
    tiles = row_ranges(size)
    rows = [(tiles[0][0], tiles[0][1]+1)]
    for i in range(1, size):
        rows.append((min(tiles[i-1][0], tiles[i][0]), max(tiles[i-1][1], tiles[i][1])+1))
    rows.append((tiles[-1][0], tiles[-1][1]+1))
    return rows

def read_tile(r, ver):
    t = r.u8(); st = r.u8()
    if t >= 19 or st >= (2 if t <= 8 else 1): raise Exception(f"bad terrain {t}/{st} at {r.pos-2:#x}")
    road = r.u8()
    if road > 3: raise Exception("bad road")
    rock = r.u8(); rockt = r.u8()
    if rock > 2 or rockt > 1: raise Exception("bad rock")
    vis = r.u32() if ver == 4 else None
    if ver == 4 and (vis & 0xFFFC0000) != 0x80000:
        raise Exception(f"bad visibility {vis:#x} at {r.pos-4:#x}")
    n = r.u8()
    for _ in range(n):
        tt = r.u8(); ss = r.u8()
        if tt >= 19 or ss >= (2 if tt <= 8 else 1): raise Exception("bad trans")
        r.u16(); r.u8()
    m = r.u8()
    for _ in range(m):
        rr = r.u8()
        if rr > 3: raise Exception("bad road trans")
        r.u16(); r.u8()
    return dict(terrain=t, subtype=st, road=road, rock=rock, rockt=rockt, vis=vis, n=n, m=m)

def unpack(path):
    data = open(path,'rb').read()
    assert data[:10] == b'H4CAMPAIGN', data[:10]
    fv = struct.unpack('<I', data[10:14])[0]
    multi = data[14]
    return gzip.decompress(data[15:])

def parse(path):
    d = unpack(path)
    r = R(d)
    version = r.u16()
    if not (20 <= version <= 29): raise Exception(f"map ver {version}")
    expansion = r.u16() if version >= 28 else 0
    size = r.u16(); levels = r.u8(); seed = r.u32()
    n = r.u8()
    if not (1 <= n <= 6): raise Exception(f"players {n}")
    players = []
    for _ in range(n):
        c = r.u8(); play = r.u8(); unk = r.u8()
        tv = r.u8(); mask = r.u8()
        if tv != 0: raise Exception(f"town set ver {tv}")
        players.append(dict(color=c, playable=play, unknown=unk, towns=mask & 0x3f))
    name = r.s16(); diff = r.u8()
    if diff > 4: raise Exception(f"diff {diff}")
    desc = r.s16()
    tv = r.u16()
    if tv != 0: raise Exception(f"teams ver {tv}")
    tc = r.u8(); teams = list(r.take(tc))
    # validate team membership
    for c in range(6):
        present = any(p['color']==c for p in players)
        cnt = sum(1 for t in teams if t & (1<<c))
        if cnt != int(present): raise Exception(f"color {c} in {cnt} teams")
    loss = r.s16() if r.u8() else None
    victory = r.s16() if r.u8() else None
    flag_a = None
    if version >= 25: flag_a = r.u8() != 0
    cuts = [None,None]
    if version >= 24:
        for i in range(2):
            if r.u8():
                cv = r.u16()
                if cv != 0: raise Exception("cut scene ver")
                cuts[i] = (r.s16(), r.s16(), r.s16())
    notes = r.s16() if version >= 27 else ''
    flag_b = None
    if version >= 29: flag_b = r.u8() != 0
    header_end = r.pos
    # body
    read_global_events(r)
    off_events_end = r.pos
    for _ in range(12): read_obelisk(r)
    off_obelisk_end = r.pos
    read_player_data(r, version, [p['color'] for p in players])
    off_playerdata_end = r.pos
    read_allowed(r, version)
    off_allowed_end = r.pos
    read_ai_importance(r, version)
    objects_start = r.pos
    objects = read_objects(r)
    body_end = r.pos
    # tiles
    tilever = 4 if version >= 26 else 3
    per_level = sum(e-s for s,e in row_ranges(size))
    ntiles = per_level * levels
    tiles = [read_tile(r, tilever) for _ in range(ntiles)]
    verts = sum(e-s for s,e in vertex_row_ranges(size)) * levels
    heights = r.take(verts)
    if r.pos != len(d):
        raise Exception(f"leftover {len(d)-r.pos} bytes (body_end {body_end:#x})")
    return dict(version=version, expansion=expansion, size=size, levels=levels, seed=seed,
                players=players, name=name, diff=diff, desc=desc, teams=teams, notes=notes,
                flags=(flag_a, flag_b), cuts=cuts, header_end=header_end, body_end=body_end,
                off_events_end=off_events_end, off_obelisk_end=off_obelisk_end,
                off_playerdata_end=off_playerdata_end, off_allowed_end=off_allowed_end,
                objects_start=objects_start, tiles_start=body_end,
                objects=objects, tiles=tiles, heights=heights, data=d)

if __name__ == '__main__':
    root = r'E:\3DO\Heroes of Might and Magic IV - Zlota Edycja\maps'
    files = []
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.lower().endswith('.h4c'):
                files.append(os.path.join(dp,f))
    ok = 0; fail = 0
    for f in files:
        try:
            m = parse(f)
            ok += 1
            if len(sys.argv) > 1:
                print(f"OK {os.path.basename(f)} | {m['name']!r} v{m['version']} size {m['size']} lv {m['levels']} players {[(p['color'],p['playable']) for p in m['players']]} objs {len(m['objects'])}")
        except Exception as e:
            fail += 1
            print(f"FAIL {os.path.basename(f)}: {e}")
    print(f"\n{ok} ok, {fail} fail / {len(files)}")
