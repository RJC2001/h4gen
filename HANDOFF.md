# h4gen — handoff

## Cel projektu

Generator losowych map do **Heroes of Might and Magic IV** (`.h4c`).
Aplikacja **desktopowa** (Tkinter albo Qt — decyzja jeszcze przed nami), interfejs **PL/EN**.
Repo: <https://github.com/RJC2001/h4gen>
Lokalnie: `E:\python\h4gen`

## Decyzje

- Core: **Python** — reużywamy zwalidowanego parsera/writera `.h4c`.
- UI: **desktop** (Tkinter/Qt), nie aplikacja przeglądarkowa.
- Licencja: **MIT**.
- Hash repo: **SHA-1** (GitHub, 40-znakowe commity).
- Sumy kontrolne w Releases: **SHA-256** (`SHA256SUMS.txt`).
- Nazwa wewnętrzna mapy testowej: `OpenCode`.

## Co już działa

W `reference/` leżą prototypy — **nie są jeszcze częścią docelowego pakietu**:

- `reference/h4map.py` — parser/writer formatu `.h4c`. Przechodzi **110/110** zainstalowanych map.
- `reference/build_map.py` — przykładowy generator: bierze `Conquest of Four lakes.h4c`, patchuje właścicieli miast/bohaterów, dodaje kopalnie i znaki, zapisuje `OpenCode.h4c`.
- `reference/validate.py` — walidacja wygenerowanej mapy (nagłówek, gracze, miasta, kopalnie, teren).

Wygenerowana mapa testowa:
`E:\3DO\Heroes of Might and Magic IV - Zlota Edycja\maps\OpenCode\OpenCode.h4c`
(4 graczy, FFA, 152×152, 1 poziom, miasta Life/Nature/Order/Chaos, po 2 kopalnie na start).

## Format `.h4c` — skrót

- Prefix: `H4CAMPAIGN` + `u32 0x16` + `u8 0` + strumień **gzip**.
- Nagłówek:
  - `u16 version` (20..29; użyto 29)
  - `u16 expansion` (v>=28)
  - `u16 size`, `u8 levels`, `u32 seed`
  - `u8 player_count` (2..6)
  - per player: `u8 color`, `u8 playable`, `u8 unknown`, `u8 town_type_version=0`, `u8 town_mask`
  - `str16 name`, `u8 difficulty`, `str16 desc`
  - `u16 teams_version=0`, `u8 team_count`, `team_count × u8` (bitmaski kolorów)
  - `u8 flag + str16 loss`, `u8 flag + str16 victory`
  - `u8 flag_a` (v>=25)
  - 2× `u8 present` (+ cutscene, gdy present)
  - `str16 notes` (v>=27)
  - `u8 flag_b` (v>=29)
- Body: 4 globalne listy eventów → 12 obelisków → dane per-player → allowed artifacts/skills/spells → AI importance → `u32 object_count` → obiekty → kafelki → wysokości.
- Obiekt: `i32 x`, `i32 y`, `i32 level`, `u8 is_army`; jeśli army → body map-army; inaczej `str16 model`, rekord typu, body zależne od typu.
- Kafelki (v4): `u8 terrain`, `u8 subtype`, `u8 road`, `u8 rock`, `u8 rock_transition`, `u32 visibility` (warunek: `(vis & 0xFFFC0000) == 0x80000`), przejścia terenu, przejścia dróg.
- `x = row`, `y = column`.
- Kolory graczy: **0 red, 1 blue, 2 green, 3 orange, 4 purple, 5 teal**.
- Maska miast: **life=1, order=2, death=4, chaos=8, nature=16, might=32**.
- Kolejność obiektów w pliku **nie ma znaczenia** — prawdziwe mapy nie są posortowane.

## Gotchas

- **Neutralna kopalnia** ma `owner = 6` i nie ma dodatkowego bajtu; **posiadana kopalnia** ma `owner != 6` i dodatkowy `u8` po ownerze. Nie patchuj neutralnej w miejscu — podmień cały rekord na szablon posiadanej kopalni.
- Offset ownera miasta i offset nazwy miasta są liczone przez parser; nazwa to `str16`.
- Kafelki i wysokości muszą pasować do terenu. Nie stawiaj obiektów na wodzie/górach bez sprawdzenia.
- Nagłówek gzip: źródło używa `XFL=0`, `OS=0x0b`; Python domyślnie daje inne wartości — warto je dopasować.
- Nie commitować assetów gry (`*.h4c` z instalacji, `Data/*.h4r`). Mapa `OpenCode.h4c` jest pochodną mapy z gry — trzymaj ją poza repo.

## Następne kroki

1. Przenieść `reference/h4map.py` do docelowego pakietu core.
2. Dodać CLI: `h4gen generate --seed 123 --config ...`.
3. Dodać walidator jako bibliotekę (parse output + invariants).
4. Dodać generator: szablony terenu + reguły rozmieszczania + pętla retry.
5. UI (Tkinter/Qt), i18n PL/EN.
6. Pakowanie `.exe`, Release z `SHA256SUMS.txt`.

## Pierwszy prompt do nowej sesji

> Pracujemy nad `h4gen` w `E:\python\h4gen`. Przeczytaj `HANDOFF.md` i `reference/h4map.py`. Kontynuujemy: najpierw przenieś parser do pakietu core i dodaj CLI z deterministycznym seedem, bez UI.
