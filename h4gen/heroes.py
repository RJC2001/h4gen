"""The game's own heroes: portrait number, name, class and biography.

A map stores a hero's portrait as a place in the game's internal list, not as
a row of its text table; a number that does not fit the hero's class and
gender makes the game call the map damaged.
"""
from __future__ import annotations

import gzip
from pathlib import Path

from .data import h4r_entries, parse_string_table

# Keywords in the order of the list inside heroes4.exe.
_ORDER = """aidan, ajit, ajwar, althea, andria, atella, calistar, charzir, dace, darkstorm, devin,
Flaren, flaym, Gretchin, gruezak, gundross, hafir, helice, Hoogula, iboz, isa, jael,
jeddite, kardd, kaspar, kineta, lorelei, maddox, madmarik, mastero, mayweda, mered, nazibar,
nefafareen, norzok, octavia, pythia, rana, ritzil, rufus, sephinroth, sizz, tacitia,
ungoliant, valynne, xyron, yorpix, yoru, aglion, aislinn, archilus, arkenvoss, ash, ayden,
calh, castrata, charna, damala, docata, draezerak, endan, felina, fiona, gargareen, grok,
harkenraz, hastner, hexx, hsine, jarvis, jessika, kurtos, lamentia, luna, malafar, malustar,
masqua, mezizto, moander, oddrema, panur, paskovich, rab, reeva, sandro, sark, shriek,
straker, tamika, thessa, vidomina, vilexica, winsela, xerxon, yxia, zaajuu, sleeping, dead,
adelaide, araja, archimemnon, bakrus, bloomberg, caitlin, christian, corita, dallas, dalt,
dorine, frini, gail, ingham, jerwall, julia, karth, kathleen, lemmar, leslie, marcius,
maureen, michael, mierna, mirlanda, nanette, nevon, olwa, orlain, orrin, oyssin, pirvian,
proetho, rex mundi, rion, sanya, sigrid, sir mullich, sorsha, tamara, thera, tyris, valli,
valoryn, verdish, virgil, winifred, zambu, abegga, bofmog, bron, colwa, crag hack,
dogwoggle, drenka, hagnar, jadne, khorrun, krellion, lanya, mick, nef, oroon, ranella,
shiva, tazar, toadeater, trome, vix, wegg, yog, yutena, aeris, aleta, anium, arebell,
avanine, blackdog, braebar, brook, callis, coronius, derden, eleece, Elleshar, enathrae,
erensar, farnivon, fatrim, gem, gill, gue, gwedmyr, ignatius, ilia, iscandel, ivor, jenova,
kaliki, kamiana, kyrre, labetha, lindette, lowell, melodia, mephala, merlith, neska, oris,
pyral, regina, ryland, saleena, sannah, shyn, theritos, tonwen, trinni, vialle, yesterfox,
abagael, aenain, aine, alem, astral, aycora, brendemar, brissa, calyphona, cyra, danika,
daremyth, davius, fafner, fynelda, grindan, grum, grunkie, gurvilin, hally, hedegraus, iona,
jubal, malcom, melody, merrox, minasli, mudgeon, neela, nobblenot, oaryn, olivaster, petula,
piquedram, qubar, raven, redwar, rissa, segwen, sharah, solymr, suzieque, teddor, theodorus,
tina, ufretin, urnaka, verno, tawni_balfour, cyrca, pete_girly, elwin, gramin, lord_harke,
emilia_nighthaven, gavin_magnus, tharj, genevieve, pherlon, lord_lysander, desette,
kentaine, worton, waerjak, suraze, gauldoth, kalibarr, swift, snowjay, kel, ferret, mardigo,
nathaniel, equila, isabeau, gathran, sylas zanj, paulus, baenefa, norticus, varduum,
scorage, erica fade, shaera, bohb, agraynel, kozuss, alita eventide, dogwoggle_campaign,
spazz_maticus, baron_tarkin, mongo, erutan_revol""".lower().replace("\n", " ").split(", ")


def load_heroes(game_dir: str) -> list[dict]:
    """Heroes the game hands out by default, texts in its own language."""
    for archive in ("updates.h4r", "text.h4r"):
        path = Path(game_dir) / "Data" / archive
        if not path.exists():
            continue
        try:
            table = next(gzip.decompress(payload) for name, alias, payload in h4r_entries(path)
                         if not alias and name.lower() == "table.heroes.h4d")
            cols, rows = parse_string_table(table)
        except (StopIteration, ValueError, OSError):
            continue
        at = {c.strip().lower(): i for i, c in enumerate(cols)}
        number = {key: i for i, key in enumerate(_ORDER)}
        out = []
        for row in rows:
            if len(row) < 6 or row[at["allowed by default"]].strip().upper() != "X":
                continue
            portrait = number.get(row[at["keyword"]].strip().lower())
            if portrait is None:
                continue
            out.append(dict(
                portrait=portrait, name=row[at["name"]].strip(),
                male=row[at["sex"]].strip().lower() == "male",
                cls=row[at["class"]].strip().lower().replace(" ", "_"),
                biography=row[at["biography"]].strip()))
        if out:
            return out
    return []
