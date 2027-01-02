# h4gen

Random map generator for **Heroes of Might and Magic IV** (`.h4c`), with a
desktop GUI styled after the game's editor and a Windows installer that does
not require Python.

Choose the size, the number of players, water, monsters and so on, and h4gen
draws a new map, ready to play in the game. No two maps are the same.

**Po polsku:** h4gen to generator losowych map do gry **Heroes of Might and
Magic IV**. Wybierasz rozmiar, liczbę graczy, wodę, istoty i inne ustawienia,
a program tworzy nową mapę, w którą od razu można zagrać.
[Instalacja](#installation) i [pierwsza mapa](#your-first-map) są opisane niżej.

![h4gen icon](assets/icon.png)

## Installation

**[Download the installer: h4gen-setup.exe](https://github.com/RJC2001/h4gen/releases/latest/download/h4gen-setup.exe)**
and run it. No Python and no administrator rights are needed; Windows 10 or 11
(64-bit) and an installed copy of Heroes of Might and Magic IV are. To update,
download and run the installer again.

The installer is not signed, so Windows may show "Windows protected your PC":
choose *More info*, then *Run anyway*.

**Po polsku:** pobierz [instalator h4gen-setup.exe](https://github.com/RJC2001/h4gen/releases/latest/download/h4gen-setup.exe)
i go uruchom. Python nie jest potrzebny, wystarczy zainstalowana gra. Jeśli
Windows pokaże okno „System Windows ochronił ten komputer”, kliknij *Więcej
informacji*, a potem *Uruchom mimo to*.

## Your first map

1. Start **h4gen** from the Start menu. It finds the game by itself; if it does
   not, point it to the game's folder.
2. Type a **Map title** and a **File name**. Everything else may stay as it is.
3. Click **Generate map**, look at the preview, then click **Save map**.
4. In the game choose *New Game*, then *Scenarios*, and pick your map.

The disk beside **Generate map** saves all chosen options to a file, the folder loads them
again, and the arrow brings the defaults back.

**Po polsku:**

1. Uruchom **h4gen** z menu Start. Program sam znajdzie grę, a jeśli nie,
   wskaż mu jej folder.
2. Wpisz **Tytuł mapy** i **Nazwę pliku**. Reszta może zostać bez zmian.
3. Kliknij **Generuj mapę**, obejrzyj podgląd i kliknij **Zapisz mapę**.
4. W grze wybierz *Nowa Gra*, potem *Scenariusze* i swoją mapę z listy.

Dyskietka obok **Generuj mapę** zapisuje wszystkie wybrane opcje do pliku, folder je
wczytuje, a strzałka przywraca domyślne.

## Features

- Small, medium, large and extra-large maps (76/152/228/304), of the
  surface, the underground or both: tick the levels you want, or leave it to
  chance.
- 2–6 players; humans vs AI, free-for-all or teams assigned in a slot/team
  table. A slot is for a person, for the computer or left to
  chance. One marked as human can be taken by a person or the computer
  when the game starts; any other slot is played by the computer only, as
  in the original scenario maps (at least one slot always stays open); there are always at
  least two teams. Teams of unequal size are made equal in force: a player of
  the smaller one starts with extra towns, each with its hero, for every whole
  missing ally (two at most: in 3 against 2 against 1 the lone player has three
  towns), all of one faction and far apart, and with materials every week. What is left over, and everything on
  maps with a single hero or no room for more towns, comes as a larger army,
  supplies and weekly troops. Player colours
  are rolled at random for the chosen player count, and any player may pin a
  concrete in-game colour instead. Per-player settings appear only for a
  concrete player count.
- Random or concrete player factions, random towns or concrete faction towns,
  random or fixed town counts. Towns are distributed around the map rather
  than clustered by owner, and neutral towns fill the wilderness like neutral
  mines. People and computers have town counts of their own (1–4 or random, one
  each by default), so the computers may be given more towns; a single player's
  card may say otherwise. All people get as many, and so do all computers; every
  town comes with a hero (without taverns only the first one). Where a small map has no room for all the towns asked
  for, everybody of that kind gets fewer.
  Neutral towns, random ones too, have buildings of their own: a dwelling may
  stand there without the ones it needs, and some buildings may be forbidden.
- Random hero class by default, or a concrete starting class. Starting
  classes are the game's 11 base classes; advanced classes are earned during
  play, as in the original game. Random classes are rolled inside the player's
  faction, and heroes never spawn on rocks or blocked tiles.
- Hero starting level is fixed at 1 by default, or rolled once and applied to
  every player equally, so no player starts at a large advantage.
- Every map is new. On the command line `--seed` repeats a map: the same seed
  and options give the same map in the same version of h4gen. The player must enter both a map title and a file
  name; neither is filled in automatically.
- Visual gallery of start layouts: Random (a random template, shown as dice),
  and templates A–M (regular figures for any number of players; M puts the towns
  at random positions), with square
  thumbnails in the style of the game minimap that follow the chosen player
  and town counts.
- Almost every setting is a three-state choice: off, on or random (heroes,
  arsenals, biomes, quest gates, Pandora's boxes, mission huts, factions, hero levels, teams,
  generator mode, decoration).
- Biomes, apart for the surface and for the caves: the usual ones for that
  level (the default), any at all by chance, or any number of them picked by hand
  from all 28 of the map editor: both kinds of grass,
  rough, swamp, volcanic, snow, sand, dirt and cave floor, the seven magic
  grounds, and shallow and deep water, rivers, lava and ice, which make lakes and
  streams. They are shown with the game's own textures. Every ground has about as
  much to find on it as the others. Creature banks, dwellings,
  huts and movement modifiers appear only on ground they belong to, so a swamp
  hut never stands in the snow.
- Forbidden buildings: off by default. Switched on, two to four buildings cannot be
  built in the players' towns, the same for everybody. The tavern and the
  blacksmith are never among them: they have switches of their own.
- Neutral towns: random buildings, some of them forbidden (the default), or the plain
  fort the players start with. The game itself garrisons them with creatures of
  their own faction.
- Tavern: with it players hire many heroes; without it everybody has a single
  hero, by the first town, however many towns there are. In single-hero mode there is no
  tavern in any town, no tavern, prison or neutral hero on the map, and losing
  the hero loses the game.
- Arsenals (potion sellers) can be left out, in every town and on the map:
  Order of Paladins, Alchemist, Armoury, Rogues' Guild, Hunters' Guild,
  Arsenal and the Blacksmith of the adventure map.
- Heroes start at level 1, at any level up to 70, the highest in the game, or at a random one (1–6), the
  same for everybody.
- A map of the underground alone has everything a surface map has: homes,
  mines, guarded passes and equal ways, with walls of rock between the areas.
  On about one such map in three no home has a tunnel: every player leaves
  through a guarded two-way monolith of their own. Every player can always get
  to every other, without any key or task.
- On maps with both levels the caves hold neutral towns, a mission hut and
  more mines, dwellings and places to visit.
- The underground is a ring of caves with spokes, a web or a branching tree of
  tunnels, with a few small lakes that never bar the way.
- Heroes keep their own portrait, name and biography from the game.
- Water: random, none, normal or islands, with an optional amount of water in percent
  (empty = random). Islands give every player an island; shipyards are added
  only where a player's towns cannot build one themselves.
  About a third of the shores are cliffs: rocks above deep water, with no shallows.
- Map difficulty: one of the five helmets on the game's list of maps, or a random one.
  It says how hard the map is meant to be and changes nothing on it.
- Creature strength: default (as on the original maps: the game draws
  the size of every guard when the map is started, by the level the players choose),
  one of five strengths (x0.7, 1, 1.3, 1.6 and 2 times what the game itself would put
  there, written into the map) or a random one of them. The level chosen at the start
  still counts on top of a written strength: the game takes two thirds of it at the
  lowest level and three times as much at the highest. This goes for everybody who
  fights: guards, garrisons, the Dark Castle, crews, bands, neutral heroes
  and ambushes in boxes; for mission huts see below.
- Starting heroes have the editor's "default army": at every start the game gives them
  troops of the player's faction. Only the larger army of a smaller team is written
  into the map (when its faction is known).
- Balanced or object-heavy "fun" mode, decoration density, mines,
  resource piles, treasures, artifacts, creature banks/dwellings and one-time
  events. Mines always start neutral and guarded: players capture them. Everybody has a
  sawmill, ore pit, gold mine and rare mine about as near home as the others,
  or nobody has. Everything of value is guarded by one level-tagged random monster
  (now and then the editor's general "Random Monster"); the guard size follows
  the value of the object, so a relic is guarded several times more strongly
  than a minor artifact. Nothing guarded stands within 9 tiles of a player's
  town or starting hero. Only a sawmill, an ore pit and the starting hero with
  an army are certain by a town; dwellings, a rare mine, loot, artifacts and
  places to visit are a matter of chance, drawn once for all players.
  Dwellings in a player's home and
  near any town belong to that town's faction; further out they are of any
  kind. Every player starts with the same town buildings (hall, fort, tavern,
  mage guild, first dwellings; a Stronghold has no mage guild), an equally
  strong army and about as many piles, chests, altars and other useful
  places around home; a prison with its hero is near nobody or near everybody.
  Gems (which raise a hero's stats for good) and trees of knowledge are counted
  exactly: as many of each kind on everybody's land.
  Piles, chests and campfires also lie about without a guard, as many in every home.
  Only wood and ore are certain by a town. Now and then a woodcutter's cottage stands in
  for the sawmill or a miners' guild for the ore pit (10 wood or ore and 500 gold a week);
  by the towns every player gets the same. A rare mine may likewise be an imp pit
  (sulfur), an apprentice's lab (mercury), a leprechaun (gems) or a crystal pool:
  5 of the material and 500 gold a week. All six also stand further out as places
  of their own.
  On islands too small for a mine and its guard they stand closer to the town, for
  everybody; a small map is redrawn until all have wood and ore.
  Fountains, stables, totems and luck stones are counted too: who has clearly fewer
  gets more. Where a hero would walk far past nothing at all, a pile, a chest or a
  campfire is added (`h4gen/boosts.py`).
  Artifacts are drawn by the game at every start; only relics (the game has no random
  one) and those a mission asks for are certain ones.
  Altars, shrines and schools by a home teach skills its faction knows (those
  of its own heroes and of the neighbouring factions'; a Stronghold only the
  four might skills); where the faction is random, the altar, shrine, temple or conservatory is tied to the
  player and suits whatever faction the game draws. Rarer objects (prison, tavern, abandoned mines, keymaster tents with
  border gates and guards, huts of the magi, conservatories, potions, staffs,
  tomes) are part of the pools as well.
- Guards do what the players choose before the game: stand still or move about.
  A few other bands guard nothing and always wander, never near a start.
- Guards inside a mission hut are always counted, about three times as strong as the creatures
  they keep, even where the game draws the size of all others.
- Mission huts keep their guards inside: creatures that suit the look of the hut
  (a tiger or a black dragon in a cave) hold their enemies, rivals or opposites, never their own
  kind: vampires archangels, efreet genies, water elementals fire elementals. A creature
  is kept by one kind of guards only, who may keep several. The weaker
  keep the stronger and come in great numbers; equals only as a true pair (elementals, genies).
  Besides that a hut may ask for creatures, gold, resources, a hunt, a hero's level or skill, or an
  artifact lost nearby. Any task may bring any reward.
- Pandora's boxes hold creatures, an artifact, gold, resources, experience, a choice of
  gold or experience, attack, defence, magic or speed for a hero, or an ambush: a fight at once, without a warning, for a
  greater reward. All are guarded alike, so nobody can tell which is which. Hidden events,
  as many as boxes, give smaller gifts of the same sort; either may be switched off.
  A scroll beside the quest gates, Pandora's boxes and mission huts opens a window that
  tells what to expect of them.
  Abandoned mines are held by Chaos or Death creatures the game picks itself.
  Quest and border guards stand in a one-tile passage between mountains, trees
  or walls and face along it, so nobody can walk round them.
- Map modes: Classic (with an optional Single hero rule) and Arena. Arena is
  a 1v1 duel with nothing to explore, on land (a small island) or at sea
  (a small bay closed in by rocks or ice, both heroes start on ships and there
  is no shore to land on). The map is tiny, a few steps from hero to hero, and fits
  on the screen. The two heroes start close to each other, separated by
  a barrier that is blown up on day 2, and the game is won as soon as the
  other player is eliminated.
  - Army: the hero and one creature of each level 1-4 take 5 of the 7 slots.
    The two free slots are chosen in the settings and are the same for both
    players, so neither side gets the stronger mix: a second hero (then one
    hero is a fighter and the other a spellcaster of the faction) or a second
    stack of a level. Each slot is chosen differently, and two stacks of one
    level are always two different creatures (Stronghold level 1: berserker
    and centaur), so they never merge in battle.
  - Creatures: random or picked per level, from the town's own creatures and
    the faction's creatures from outside towns (Asylum level 1: bandit, orc,
    pirate, troglodyte; Stronghold level 2: harpy, mermaid, nomad). Every
    stack is equally strong whatever its creature and level.
  - Hero: of might or of magic, at any level. The game asks nothing about the
    skills of a hero created above level 1, so the app does: any of the nine
    trees, whatever the faction. A barbarian has one rank more than the others, as
    in the game. What is left the generator gives out. A spellcaster knows every spell of each school up to
    the level of that school.
- Mission huts near every player (one, or up to three on larger maps) and at
  most one at sea. Huts of one player never repeat a mission or a reward. What
  they may hold and give can be chosen, or the huts switched off. A window in
  the app shows, for every hut you click, its fights and hirelings with pictures read from the
  installed game; the arena armies are picked by the same icons.
- Arena: a duel in a small closed field, on land or on boats, in one of 48
  landscapes, such as farmland behind a fence, a town square, a cave, a volcano,
  a harbour or a lake of water lilies (`--arena-scene`). A barrier keeps the heroes apart until the
  second player begins the first day.
- One-time missions: beat the guards inside, bring creatures,
  gold or resources, beat the creatures nearby or come with a hero of some level or skill. Each grants
  exactly one kind of reward: creatures, an artifact, gold, resources, experience, a choice
  of gold or experience, or lasting attack, defence, spell points or speed for the hero.
- Creatures for hire (`--hire-kinds`), apart from the missions: near every player a hut whose guards can be
  hired once, and one cave for all where mega dragons, which have no dwelling in the game, come again
  and again. At sea mermaids and sea monsters do.
- Quest gates and quest guards that ask for a level, gold, resources or a won
  battle. What may hold the passages, what the gates ask for and what the boxes
  hold can be chosen like the contents of the huts.  A level asked for never exceeds what the monsters
  within reach can teach at the highest difficulty. Also Pandora's boxes, map events, signs and obelisks. Linked objects
  (magi huts and eyes, ferries, whirlpools, teleporters, keymaster tents with
  their gates and guards) are placed together or not at all.
- At sea: keyed border guards on chains, a pair of whirlpools on every wide sea, sea life and plants of varied kinds, ferries, bridges where
  the way round is long, wrecks with the bow on the shore, lighthouses,
  cartographers, sea sanctuaries, sea treasure and ships: pirates mostly, now and
  then a crew of another faction or a mixed one, by the treasures and on the open sea.
  Flotsam, chests and castaways also drift in hoards of two to five; the better
  the find, the stronger the guard, and sea monsters keep to the best.
- A chained strait always closes off the only way into a bay with something in it.
  A ship built in a town or a shipyard can nearly always be boarded from the shore.
- Places only a monolith leads to: a ring of mountains, a yard behind walls with
  towers, an islet or a hole in the rock, with a guarded prize inside. The way is
  two-way, or one-way with another one-way monolith leading out.
- Signposts and bottles tell what lies to the north, south, east or west of them.
- Schools, shrines, towers, camps and dwellings out in the wild, none of the
  kinds on the game's own maps left out; every home gets the same or none.
- Zone-based layout: every player has a home zone, neutral zones in between
  and guarded passages; some passages are held by a garrison (or a keyed
  border gate) with walls running to the mountains and ending in a tower,
  a mountain or a tall tree. A garrison is mostly of one faction, now and then
  with friends from a neighbouring one or with barbarians, never with its
  opposites; two to six stacks of any level. Roads vary
  like in the original maps: some maps have none, some only link the
  towns, some reach every passage; they never cross impassable ground.
  Each zone is filled from the same recipe, and paths
  from town gates to every object and passage are reserved before
  decorations are placed, so everything stays reachable on foot.
  Scenery that walls anything off is taken away. As a last step, mines, dwellings, shrines and other buildings that block
  a narrow passage between two open areas, or stand across the way between
  towns, gates and bridges, are moved off it, together with their guards.
  The new spot must block no other way and keep its door reachable; a few
  trees or a loose pickup may be cleared or nudged to make room. Buildings
  that merely stand beside a way stay where they are.
- Mountain ranges mix many different mountains, trees and rocks, and one
  guard watches over things lying side by side instead of one for each.
- [MISSIONS.md](MISSIONS.md) (in Polish) lists every mission a
  hut can offer.
- Terrain transitions, rock walls and object placement probabilities are
  learned from the maps shipped with the game, so biome borders blend like in
  hand-made maps. Mountains, forests and farms grow in groups, walls only
  appear with a garrison, and the underground uses both kinds of cave walls;
  caverns are always separated by cave rock and joined only by tunnels, and
  every edge of the rock carries a wall piece, as in the original maps.
- Every player can walk, sail or use a portal to every enemy, or the map is
  drawn again. Shipyards open onto the main sea, through water at least three
  tiles wide. At sea only mermaids and sea monsters swim; other creatures sail
  in a boat of their faction.
- Subterranean gates always come in pairs: the gate down stands exactly above
  the gate up. The gate down, both ends of a two-way monolith and the entrance
  of a one-way one are guarded, none of them within 9 tiles of a start.
- PL/EN interface using the game's own terminology; settings, the
  volume of the clicks and custom templates are persisted between sessions.
- Normal resizable window opened maximized (Esc closes). Generation shows a
  preview first; the map is written only when the player chooses Save;
  generating again or closing the window drops it. The preview can be hidden so generation does not spoil
  the map. The default output folder is the game's `maps` folder;
  if that folder is not writable, h4gen falls back to `%LOCALAPPDATA%\h4gen`.
  Paths are displayed in normal Windows form.
- The preview reproduces the editor's minimap (same orientation and terrain
  colours), for the surface and the underground. Object footprints are
  reserved and objects keep a gap of two tiles.

## Bonus maps

`maps\Claude` holds ten hand-made maps. Each was drawn as a character
picture (terrain, rivers, ridges, forests, cave rock and passes), with
towns, mines, dwellings, artifacts and guards placed by hand and roads only
where a road makes sense. Each takes its idea from two or three original
Heroes IV maps. Titles and descriptions are in Polish.

Trees, mountains and rocks suit the ground they stand on, here and on
generated maps (`h4gen/biomes.py`, `h4gen/scenery.py`), and columns come in
pairs, only beside buildings with a straight front and a known way in.

On the maps with even starts the way to the middle is guarded against every
player, by equally strong monsters, or against nobody (`h4gen/ways.py`).

In six maps (Caravan Trails, Corsair Isles, Sea Serpent, Six Valleys,
Thicket, Thorn Maze) every player starts with a random town and a hero of
any class, so the faction is chosen when the game starts. The other four
keep their factions, because the map is built around them.

| File | Title | Players | Size | Idea | Inspired by |
|---|---|---|---|---|---|
| Wetlands | Rozlewiska | 2, fixed factions | medium | Meandering rivers around an island, crossings only at guarded fords, no roads | River Crossing, Beyond the Lake |
| Storm Ridge | Grzbiet Burz | 2, fixed factions | small | A wavy ridge with one main pass held by a random-size army and a long detour | Rock and a Hard Place, Gold Rush |
| Corsair Isles | Archipelag Korsarzy | 4 | medium | Home islands with shipyards, a skull island with a relic, a dragon volcano | Marauders of the High Seas, Skull and Crossbones, Siren's Song |
| Caravan Trails | Szlaki Karawan | 3 | medium | Desert with rock basins, a neutral oasis town, caravan roads on some routes only | Sandstorm, Land of the Lamp |
| Dwarven Deeps | Krasnoludzkie Głębiny | 2, fixed factions | medium + underground | Valleys split by a massif; caves walled by rock and joined by tunnels | Dungeon Crawl, Barbarians from Below |
| Thorn Maze | Labirynt Cierni | 4 | medium | A forest maze with loot in dead ends and a town in the centre | Bandits of the Rifen Maze, Jungle Fever |
| Fire and Frost | Ogień i Szron | 4, fixed factions | large | Ash and lava against snow, an inland sea with two islands, two land bridges | Fire and Ice |
| Sea Serpent | Morski Wąż | 3 | medium | The land is a serpent coiled in the sea; its head is reached only by ship | Head of the Dragon, Knight's Gauntlet |
| Six Valleys | Sześć Dolin | 6 | large | Six rivers from a central lake split six valleys; deltas behind forest gaps | Six Lords at War, Valleys of the Damned, Magic Middle |
| Thicket | Gąszcz | 3 | small | Dense forest, clearings linked by narrow guarded paths, a keep in the middle | Danger in the Trees, Forest Frenzy |

### Story maps

Three more maps in `maps\Claude` are scenarios against the computer. The
human player starts weaker (a village in two of them), the computer
lords have a fort in every town and mostly more towns, and slots not
meant for people are computer-only. Day-by-day messages tell the story, and
on a set day a wall vanishes and opens a new front, like the barrier of the
arena mode. The goal is the usual one: take every enemy town and defeat
every enemy hero.

| File | Title | Players | Size | Story |
|---|---|---|---|---|
| Last Bastion | Ostatni Bastion | 1 human vs 2 allied AI | medium | A Life lord with one village against two necromancers; the bone wall in the north falls on day 28 |
| Exile | Wygnaniec | 1 human + AI ally vs 2 AI | medium | Landing on a hostile coast with only a tiny settlement for a refuge; barbarian clans fight on your side; a glacier melts on day 35 |
| Two Crowns | Przymierze Dwóch Koron | 2 allied humans vs 3 AI | medium | Co-op against two chaos warlords and a demon lord whose crater seal breaks on day 21 |

The installer copies them to `maps\Claude` in the program folder; copy them
into the game's `maps` folder to play.

### Maps by OpenCode

All players of these maps start alike: the same town buildings, the game's default
army for every hero, no artifacts on the first heroes and similar loot near home.
Marching on foreign ground counts too: factions stand on ground that slows nobody
much more than the others.

`maps\OpenCode` holds 14 maps made by another agent (OpenCode), checked and
touched up with the same rules as the maps above: artifacts are guarded by
class, empty ground gets the small change (resource piles, chests, small
visitables, some of them guarded) and decoration in groups up to the
density of the original maps, never where it would cut a path, and
diagonal gaps that led past a guard are sealed. Objects stacked on each other
(a sawmill on a town, piles on mines) are moved apart, and signs that only
repeated the map's name or talked about players are gone; the rest tell
the story of the place. No monster stands within 9 steps of a player's
starting hero or town, so nobody is attacked before moving; monsters that
stood closer were moved a little further away. Mines, dwellings and other buildings that blocked
a narrow passage or a way between two places are moved off it, as in the
hand-made and generated maps. Their layouts, towns,
heroes and stories are left as OpenCode drew them.

On the hand-made and OpenCode maps everybody, computers too, starts with heroes
of level 1 with the skills of the class, the game's default army, nobody inside
the towns and the same town buildings with a fort; only the villages of Last
Bastion and Exile belong to the story. All human players have about as much
loot, gems and altars near home. Computers may have more towns.

## How it works

The generator does not ship any game assets. On first use it scans the maps
that come with the player's own Heroes IV installation, extracts compact
object templates and caches them in `%LOCALAPPDATA%\h4gen`. Damaged
maps are left out and read again once they have been repaired. Object records are
then re-used with patched positions, owners and names. Terrain is generated
procedurally; the format does not require explicit transition records.

The map format implementation was validated by parsing all 111 maps shipped
with *Heroes of Might and Magic IV: Complete* and by round-tripping generated
maps through the same parser.

## Running from source

```powershell
python -m h4gen generate --game-dir "C:\...\HoMM 4 Complete" --size small --players 4 --title "My map" --filename "my_map"
python -m h4gen info
python run_gui.py
```

Requires Python 3.11+ and Tkinter (included with the python.org Windows
installer).

The game folder can also be set with the `H4GEN_GAME_DIR` environment variable
or on the command line. Common GOG/3DO locations are detected automatically.

## Building the installer

```powershell
python -m pip install pyinstaller
winget install JRSoftware.InnoSetup
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

The script produces `dist\h4gen.exe`,
`dist\h4gen-setup.exe` and `dist\SHA256SUMS.txt`.

The files in `dist` are replaced only once the new ones are ready.

There are no version numbers: every change of the program on `main` makes GitHub
build the installer, try it out and put it under the download link above
(`.github/workflows/release.yml`).

## Known limitations

- Advanced hero classes cannot be assigned at map start: in Heroes IV a hero
  class follows from the hero portrait and the skills learned during play.
  h4gen therefore offers the 11 starting classes.
- Additional languages: only Polish and English are offered, because only
  their in-game terms are available to the generator.
- Mission huts use combat objectives, and quest gates ask for a level,
  resources or a won battle. A quest that requires a specific artifact is not
  generated yet, because it would first have to guarantee that artifact exists
  on the map.
- Standard victory/loss descriptions are written to the map header. The
  game's built-in end conditions still apply; a fully scripted "capture all
  towns" condition is not generated yet.
- Maps with two or more players are marked as intended for multiplayer in the
  header. A separate carryover ("transfer") description is a campaign-only
  field in the game's campaign container; single-scenario `.h4c` files store
  only the map description and author notes, so h4gen does not expose one.
- Some rare objects only exist in specific expansions; the generator uses
  whatever is present in the installed maps.
- Maps are generated for the currently installed game version. The default
  output is version 29 with expansion 2 (Complete).

## Licence

MIT. Heroes of Might and Magic IV is a trademark of its respective owners.
This project is not affiliated with or endorsed by Ubisoft, 3DO or New World
Computing.
