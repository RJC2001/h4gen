# h4gen

Random map generator for **Heroes of Might and Magic IV** (`.h4c`), with a
desktop GUI styled after the game's editor and a Windows installer that does
not require Python.

![h4gen icon](assets/icon.png)

## Features

- Small, medium, large and extra-large maps (76/152/228/304), with or without
  an underground level.
- 1–6 players; humans vs AI, free-for-all or teams assigned in a slot/team
  table; all players are prevented from ending up in one team. Player colours
  are rolled at random for the chosen player count, and any player may pin a
  concrete in-game colour instead. Per-player settings appear only for a
  concrete player count.
- Random or concrete player factions, random towns or concrete faction towns,
  random or fixed town counts with a hero per town. Balanced maps give every
  player the same number of towns and heroes.
- Random hero class by default, or a concrete starting class. Starting
  classes are the game's 11 base classes; advanced classes are earned during
  play, as in the original game. Random classes are rolled inside the player's
  faction.
- Seed-based deterministic generation: the same seed and options always
  produce the same map. The title defaults to the seed and can be overwritten.
- Visual template gallery with square thumbnails (corners, diagonals, plus,
  circle, random symmetric), scattered starts, and custom layouts drawn
  graphically in a reusable template editor.
- Water: automatic, none, normal, islands, or an explicit percentage with
  integer spin controls; random choices use a dice button.
- Difficulty: automatic or explicit (Easy … Impossible).
- Balanced or object-heavy "fun" mode, configurable monster strength,
  decoration density, mines, resource piles, treasures, artifacts, creature
  banks/dwellings and one-time events.
- Separate map modes: normal, 1 vs 1 duel, and arena. Duel and arena maps have
  no towns, start with a pre-built army, and use island starts.
- PL/EN interface using the game's own terminology; settings and custom
  templates are persisted between sessions.
- Normal resizable window sized to the screen (Esc closes). Generation shows a
  preview first; the map is written only when the player chooses Save, or
  deleted on Discard. The preview can be hidden so generation does not spoil
  the map. The default output folder is the game's `maps` folder;
  if that folder is not writable, h4gen falls back to `%LOCALAPPDATA%\h4gen`.
- Terrain is cleaned of isolated single-tile biome specks, and object
  footprints are reserved so objects do not overlap.

## How it works

The generator does not ship any game assets. On first use it scans the maps
that come with the player's own Heroes IV installation, extracts compact
object templates and caches them in `%LOCALAPPDATA%\h4gen`. Object records are
then re-used with patched positions, owners and names. Terrain is generated
procedurally; the format does not require explicit transition records.

The map format implementation was validated by parsing all 111 maps shipped
with *Heroes of Might and Magic IV: Complete* and by round-tripping generated
maps through the same parser.

## Running from source

```powershell
python -m h4gen generate --game-dir "C:\...\HoMM 4 Complete" --size small --players 4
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
`dist\h4gen-0.1.0-setup.exe` and `dist\SHA256SUMS.txt`.

## Known limitations

- Advanced hero classes cannot be assigned at map start: in Heroes IV a hero
  class follows from the hero portrait and the skills learned during play.
  h4gen therefore offers the 11 starting classes.
- Single-hero mode only places one hero per player and does not place taverns
  or inns on the adventure map. Taverns inside existing town templates cannot
  be removed without map scripts.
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
