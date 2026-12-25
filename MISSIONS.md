# Chaty misji

Wszystko, co generator może wylosować w chacie misji na mapie. Liczby policzono z kodu
dla zwykłej siły potworów (1,0) i statystyk stworzeń z gry. Nazwy stworzeń, magii i artefaktów są takie jak w Jaskini Behemota.
Wyjątki: wyglądy chat w pierwszej tabeli i „relikt” (najsilniejsze artefakty) to nazwy opisowe.

## Kiedy pojawia się chata misji

- Opcja **Chaty misji** je włącza, wyłącza albo losuje. Niżej wybiera się, co może być w chatach
  (walka, werbunek, dostawa, polowanie, poziom bohatera, najem, sklep) i jakie mogą być nagrody.
- Na każdego gracza przypada tyle samo chat na lądzie: jedna na małej i średniej mapie, do dwóch na dużej
  i do trzech na bardzo dużej. Gdy brakuje miejsca albo możliwości do wyboru, jest ich mniej.
- Chaty jednego gracza **nie powtarzają misji ani nagrody**. U różnych graczy mogą być takie same.
- Stoją w neutralnych strefach najbliżej gracza, a gdy ich nie ma, w jego własnej.
- **65%** chat to misja z jednorazową nagrodą, **35%** to usługa (najem albo sklep).
- Na większym morzu może stanąć jedna wspólna chata misji na wodzie: pół na pół misja albo najem.
- Wygląd chaty zależy od terenu, a wygląd decyduje, kto w niej siedzi. Liczy się miejsce, nie frakcja:
  w jaskini mieszkają smoki z Azylu, Rezerwatu i Nekropolis, a w grzybie istoty z Rezerwatu i Azylu.

Gra ma 17 wyglądów: 16 na lądzie i 1 na wodzie. Generator używa wszystkich.

| Wygląd | Teren | Kogo można wygrać w walce |
|---|---|---|
| Igloo | śnieg | Zła czarownica, Naga, Dziki zębacz, Ogrzy mag |
| Wielki grzyb | trawa, bagno, ziemia | Satyr, Czarodziejski smok, Żywiołak wody, Modliszka, Obserwator, Hydra, Troll |
| Skała z kryształami | wulkany, pustynia, trudny teren | Gargantuan, Smoczy golem, Obserwator, Gobliński rycerz, Żywiołak ziemi |
| Obsydianowa skała | wulkany, ziemia, trudny teren | Lodowy demon, Diabeł, Żywiołak ognia, Gargulec, Feniks |
| Gospodarstwo | trawa, ziemia | Chłop, Krzyżowiec, Gryf, Satyr, Jednorożec |
| Domek z kominem | trawa, pustynia, ziemia | Krzyżowiec, Chłop, Katapulta, Dżinn, Pirat |
| Domek | trawa, pustynia, ziemia | Krzyżowiec, Katapulta, Chłop, Dżinn, Naga |
| Zrujnowany domek | trawa, trudny teren, ziemia | Pirat, Gargulec, Mumia, Troll, Wampir |
| Dwór | trawa, ziemia | Czempion, Mroczny czempion, Wampir, Zła czarownica, Anioł |
| Piętrowy dom | trawa, trudny teren, ziemia | Katapulta, Smoczy golem, Dżinn, Naga |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Demosmok, Czarny smok, Czarodziejski smok, Kościany smok, Gobliński rycerz, Troll, Behemot |
| Gliniana chata pod liśćmi | ziemia, trawa, pustynia | Ogrzy mag, Dziki zębacz, Cyklop, Ptak gromu, Satyr, Żywiołak ziemi, Jednorożec |
| Chata z kości | wulkany, ziemia, podziemia | Mumia, Kościany smok, Dziki zębacz, Behemot, Ptak gromu |
| Mroczna świątynia | wulkany, ziemia, bagno | Mroczny czempion, Lodowy demon, Obserwator, Gobliński rycerz, Zła czarownica, Diabeł |
| Świątynia słońca | pustynia, trudny teren | Anioł, Feniks, Dżinn, Mumia, Ptak gromu |
| Wieża światła | każdy teren | Żywiołak powietrza, Żywiołak ognia, Żywiołak wody, Zła czarownica, Tytan |
| Chata na wodzie | morze | Syrena, Potwór morski |

## Rodzaje misji

| Misja | Szansa | Co trzeba zrobić |
|---|---|---|
| Walka w chacie | 50% | pokonać strażników w środku |
| Werbunek | 15% | przyprowadzić z bohaterem stworzenia, które mają siedlisko na tej mapie: przyrost 6–9 tygodni dla 1 poziomu, 4–7 dla 2, 3–5 dla 3 |
| Dostawa | 15% | oddać 10000–25000 złota, 40–80 drewna lub rudy albo 20–40 innego surowca |
| Polowanie | 15% | pokonać bandę stworzeń 2 lub 3 poziomu, która stoi w okolicy chaty, np. 70 obserwatorów |
| Próba doświadczenia | 5% | wrócić z bohaterem 10–16 poziomu (co najmniej 4 powyżej startowego) |

Szanse dotyczą chat na lądzie; w chacie na wodzie misją jest zawsze walka. Gdy dla wylosowanego
polowania nie ma miejsca, chata losuje inną misję. Gdy na mapie nie ma pasujących siedlisk albo
gra się jednym bohaterem, nie ma werbunku. Szanse zmieniają się, gdy część misji wyłączysz.

Chata od razu mówi, czego chce i co da: *„Przyprowadź z bohaterem: Elf (35). Nagroda: 13500 sztuk złota.”*
Każdą misję można wykonać raz.

### Nagrody za zadania

Dotyczą wszystkich misji poza walką w chacie. Każda ma równą szansę (20%):

- **Stworzenia** 3 lub 4 poziomu z tej chaty (z jej par i najmu), trzy razy częściej te spoza zamków.
- **Artefakt**: główny, a przy misji wartej co najmniej 16000 złota relikt.
- **Złoto**: 8000–40000 (nie ma go, gdy chata sama chce złota).
- **Doświadczenie**: 8000–25000.
- **Trwałe wzmocnienie bohatera**: patrz niżej.

Nagroda jest warta więcej niż to, co oddajesz: dwa razy tyle co stworzenia i o jedną czwartą więcej niż złoto, a zawsze co najmniej 8000 złota.

### Trwałe wzmocnienie bohatera

Jedno z trzech, po równo. Wielkość zależy od wartości misji:

| Wzmocnienie | Do 12000 złota | Do 20000 złota | Powyżej |
|---|---|---|---|
| Atak | +10 | +20 | +30 |
| Obrona | +10 | +20 | +30 |
| Punkty magii | +20 | +30 | +50 |

## Walka w chacie

Przebieg jest zawsze taki sam:

1. *„Wnętrza strzegą: Troll (38). Walczyć?”* Możesz odmówić i wrócić później.
2. Po wygranej dostajesz nagrodę. Po przegranej lub ucieczce możesz spróbować jeszcze raz.
3. Potem chata jest pusta: *„Wnętrze jest puste. Strażnicy zostali już pokonani.”*

### Co można dostać

| Nagroda | Szansa | Ile |
|---|---|---|
| Stworzenia | 20% | lepsze stworzenia z tej samej pary, tabele niżej |
| Artefakt | 20% | pomniejszy, przy strażnikach wartych ponad 2000 doświadczenia główny, a ponad 8000 relikt |
| Surowce | 20% | 5000–30000 złota i co najmniej 5 sztuk kryształu, siarki, rtęci albo klejnotów |
| Doświadczenie | 20% | 2000–25000, mniej więcej tyle, ile są warci strażnicy |
| Trwałe wzmocnienie bohatera | 20% | jak wyżej; armia bez bohatera dostaje 3000 złota |

### Wielkość misji

Są cztery wielkości z szansą 40%, 30%, 20% i 10%. Siła stworzenia to pierwiastek z
*średnie obrażenia × atak × życie × obrona*, a strzelcy liczą się o 20% mocniej
(dziki zębacz nie strzela, choć tabela gry daje mu strzały).
Czarującym liczy się co najmniej tyle, ile wojownikom dającym tyle samo doświadczenia. Zdolności
specjalne, takie jak podwójny cios, nie są wliczone.

- Każda chata na lądzie ma od pięciu do siedmiu par. Nagrodą są głównie stworzenia, których nie ma w żadnym zamku
  (w tabelach **pogrubione**). Stworzenia z zamków tylko uzupełniają chaty, do których pasuje mało
  takich spoza zamku, i taka para wypada trzy razy rzadziej.
  Na morzu są tylko trzy pary, bo gra ma trzy stworzenia morskie.
- Strażnicy i nagroda zawsze mają ze sobą coś wspólnego, np. latający pilnują latających, a czarujący czarujących.
- **Słabsi pilnują silniejszych:** strażnicy są razem co najmniej cztery razy silniejsi od nagrody.
- **Silniejsi pilnują słabszych** (krzyżowcy i chłopi, potwór morski i syreny): tu też strażnicy są cztery razy silniejsi.
- Przy innej sile potworów strażników jest od 0,85 do 1,6 raza tyle; nagroda w stworzeniach się nie zmienia.
- **Krzyżowcy pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Najmniejsza misja daje więcej niż jedną porcję stworzeń, żeby walka się opłacała; wyjątkiem jest demosmok.

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 stworzenia. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast stworzeń
(od najmniejszej do największej misji).

#### Igloo

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Mag | **Zła czarownica** | 150 → 2, 225 → 3, 300 → 4, 374 → 5 | 5700–14200 | 14000–30000 |
| Złoty golem | **Zła czarownica** | 91 → 2, 136 → 3, 181 → 4, 226 → 5 | 5100–12700 | 12500–30000 |
| Krasnolud | Naga | 118 → 2, 177 → 3, 236 → 4, 294 → 5 | 2000–2400 | 5000–6000 |
| Biały tygrys | **Dziki zębacz** | 129 → 2, 193 → 3, 257 → 4, 322 → 5 | 6800–17100 | 17000–30000 |
| Berserker | Ogrzy mag | 148 → 4, 222 → 6, 296 → 8, 369 → 10 | 2000–3000 | 5000–7500 |

#### Wielki grzyb

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Leprekaun | **Satyr** | 173 → 8, 260 → 12, 346 → 16, 432 → 20 | 2000–3000 | 5000–7500 |
| Elf | Czarodziejski smok | 174 → 2, 260 → 3, 347 → 4, 434 → 5 | 7500–18700 | 18500–30000 |
| Satyr | **Żywiołak wody** | 45 → 6, 67 → 9, 89 → 12, 112 → 15 | 2000–4400 | 5000–11000 |
| Osetnica | **Modliszka** | 37 → 2, 55 → 3, 73 → 4, 91 → 5 | 3900–9600 | 9500–24000 |
| Troglodyta | **Obserwator** | 87 → 6, 130 → 9, 173 → 12, 217 → 15 | 2000 | 5000 |
| Meduza | Hydra | 105 → 2, 157 → 3, 210 → 4, 262 → 5 | 5500–13600 | 13500–30000 |
| Ork | **Troll** | 128 → 6, 192 → 9, 256 → 12, 320 → 15 | 2000–3200 | 5000–8000 |

#### Skała z kryształami

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Żywiołak ziemi | **Gargantuan** | 69 → 2, 103 → 3, 137 → 4, 171 → 5 | 5300–13200 | 13500–30000 |
| Złoty golem | Smoczy golem | 77 → 2, 115 → 3, 153 → 4, 191 → 5 | 4300–10700 | 11000–26500 |
| Meduza | **Obserwator** | 23 → 6, 35 → 9, 46 → 12, 57 → 15 | 2000–3000 | 5000–7500 |
| Minotaur | **Gobliński rycerz** | 74 → 4, 110 → 6, 147 → 8, 184 → 10 | 3900–9800 | 10000–24500 |
| Krasnolud | **Żywiołak ziemi** | 121 → 4, 182 → 6, 242 → 8, 303 → 10 | 2000–2400 | 5000–6000 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Chochlik | **Lodowy demon** | 232 → 2, 348 → 3, 464 → 4, 580 → 5 | 2000–2900 | 5000–7000 |
| Cerber | **Lodowy demon** | 86 → 4, 129 → 6, 172 → 8, 215 → 10 | 3800–9500 | 9500–23500 |
| Cerber | Diabeł | 152 → 2, 227 → 3, 303 → 4, 378 → 5 | 6700–16600 | 16500–30000 |
| Elf | **Żywiołak ognia** | 74 → 6, 111 → 9, 148 → 12, 185 → 15 | 3200–8000 | 8000–20000 |
| Duch | **Gargulec** | 50 → 8, 75 → 12, 100 → 16, 125 → 20 | 2000–4100 | 5000–10500 |
| Żywiołak ognia | Feniks | 59 → 2, 89 → 3, 118 → 4, 147 → 5 | 4400–11000 | 11000–27500 |

#### Gospodarstwo

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Krzyżowiec | **Chłop** | 20 → 100, 30 → 150, 40 → 200, 50 → 250 | 2500–6200 | 6000–15500 |
| Giermek | Krzyżowiec | 211 → 4, 316 → 6, 421 → 8, 526 → 10 | 2000–3700 | 5000–9000 |
| Wilk | Gryf | 132 → 2, 197 → 3, 263 → 4, 328 → 5 | 2000–3600 | 5000–9000 |
| Leprekaun | **Satyr** | 173 → 8, 260 → 12, 346 → 16, 432 → 20 | 2000–3000 | 5000–7500 |
| Biały tygrys | Jednorożec | 58 → 6, 87 → 9, 116 → 12, 145 → 15 | 3100–7700 | 7500–19000 |

#### Domek z kominem

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Giermek | Krzyżowiec | 211 → 4, 316 → 6, 421 → 8, 526 → 10 | 2000–3700 | 5000–9000 |
| Krzyżowiec | **Chłop** | 20 → 100, 30 → 150, 40 → 200, 50 → 250 | 2500–6200 | 6000–15500 |
| Pikinier | **Katapulta** | 106 → 2, 158 → 3, 211 → 4, 263 → 5 | 3700–9200 | 9500–23000 |
| Mag | Dżinn | 66 → 6, 98 → 9, 131 → 12, 163 → 15 | 2500–6200 | 6500–15500 |
| Bandyta | **Pirat** | 184 → 48, 276 → 72, 368 → 96, 460 → 120 | 2000–2800 | 5000–7000 |

#### Domek

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Giermek | Krzyżowiec | 211 → 4, 316 → 6, 421 → 8, 526 → 10 | 2000–3700 | 5000–9000 |
| Balista | **Katapulta** | 82 → 2, 123 → 3, 164 → 4, 205 → 5 | 3600–9000 | 9000–22500 |
| Krzyżowiec | **Chłop** | 20 → 100, 30 → 150, 40 → 200, 50 → 250 | 2500–6200 | 6000–15500 |
| Mag | Dżinn | 66 → 6, 98 → 9, 131 → 12, 163 → 15 | 2500–6200 | 6500–15500 |
| Krasnolud | Naga | 118 → 2, 177 → 3, 236 → 4, 294 → 5 | 2000–2400 | 5000–6000 |

#### Zrujnowany domek

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Bandyta | **Pirat** | 184 → 48, 276 → 72, 368 → 96, 460 → 120 | 2000–2800 | 5000–7000 |
| Duch | **Gargulec** | 50 → 8, 75 → 12, 100 → 16, 125 → 20 | 2000–4100 | 5000–10500 |
| Zombie | **Mumia** | 92 → 8, 137 → 12, 183 → 16, 229 → 20 | 2000–2300 | 5000–5500 |
| Ork | **Troll** | 128 → 6, 192 → 9, 256 → 12, 320 → 15 | 2000–3200 | 5000–8000 |
| Szkielet | Wampir | 194 → 2, 291 → 3, 388 → 4, 485 → 5 | 2000–2900 | 5000–7500 |

#### Dwór

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Krzyżowiec | Czempion | 42 → 4, 62 → 6, 83 → 8, 103 → 10 | 5200–12800 | 13000–30000 |
| Wampir | **Mroczny czempion** | 43 → 2, 64 → 3, 85 → 4, 107 → 5 | 8800–21900 | 22000–30000 |
| Duch | Wampir | 80 → 2, 120 → 3, 160 → 4, 200 → 5 | 2600–6600 | 6500–16500 |
| Mag | **Zła czarownica** | 150 → 2, 225 → 3, 300 → 4, 374 → 5 | 5700–14200 | 14000–30000 |
| Mnich | Anioł | 43 → 2, 64 → 3, 86 → 4, 107 → 5 | 4600–11400 | 11500–28500 |

#### Piętrowy dom

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Balista | **Katapulta** | 82 → 2, 123 → 3, 164 → 4, 205 → 5 | 3600–9000 | 9000–22500 |
| Pikinier | **Katapulta** | 106 → 2, 158 → 3, 211 → 4, 263 → 5 | 3700–9200 | 9500–23000 |
| Złoty golem | Smoczy golem | 77 → 2, 115 → 3, 153 → 4, 191 → 5 | 4300–10700 | 11000–26500 |
| Mag | Dżinn | 66 → 6, 98 → 9, 131 → 12, 163 → 15 | 2500–6200 | 6500–15500 |
| Krasnolud | Naga | 118 → 2, 177 → 3, 236 → 4, 294 → 5 | 2000–2400 | 5000–6000 |

#### Jaskinia

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Czarny smok | **Demosmok** | 8 → 1, 16 → 2, 23 → 3, 31 → 4 | 9900–25000 | 24500–30000 |
| Czarodziejski smok | Czarny smok | 18 → 2, 27 → 3, 36 → 4, 45 → 5 | 11000–25000 | 27500–30000 |
| Żywiołak powietrza | Czarodziejski smok | 93 → 2, 139 → 3, 185 → 4, 231 → 5 | 6900–17100 | 17000–30000 |
| Mumia | Kościany smok | 137 → 2, 205 → 3, 273 → 4, 342 → 5 | 5300–13300 | 13500–30000 |
| Minotaur | **Gobliński rycerz** | 74 → 4, 110 → 6, 147 → 8, 184 → 10 | 3900–9800 | 10000–24500 |
| Ork | **Troll** | 128 → 6, 192 → 9, 256 → 12, 320 → 15 | 2000–3200 | 5000–8000 |
| Cyklop | Behemot | 30 → 2, 44 → 3, 59 → 4, 74 → 5 | 6100–15000 | 15000–30000 |

#### Gliniana chata pod liśćmi

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Berserker | Ogrzy mag | 148 → 4, 222 → 6, 296 → 8, 369 → 10 | 2000–3000 | 5000–7500 |
| Ogrzy mag | **Dziki zębacz** | 64 → 2, 95 → 3, 127 → 4, 158 → 5 | 6500–16000 | 16000–30000 |
| Centaur | Cyklop | 91 → 2, 136 → 3, 182 → 4, 227 → 5 | 2000–4100 | 5000–10000 |
| Harpia | Ptak gromu | 114 → 2, 170 → 3, 227 → 4, 284 → 5 | 4400–11100 | 11000–27500 |
| Leprekaun | **Satyr** | 173 → 8, 260 → 12, 346 → 16, 432 → 20 | 2000–3000 | 5000–7500 |
| Elf | **Żywiołak ziemi** | 72 → 6, 108 → 9, 144 → 12, 180 → 15 | 3100–7700 | 7500–19500 |
| Biały tygrys | Jednorożec | 58 → 6, 87 → 9, 116 → 12, 145 → 15 | 3100–7700 | 7500–19000 |

#### Chata z kości

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Szkielet | **Mumia** | 167 → 8, 250 → 12, 334 → 16, 417 → 20 | 2000–2500 | 5000–6500 |
| Zombie | **Mumia** | 92 → 8, 137 → 12, 183 → 16, 229 → 20 | 2000–2300 | 5000–5500 |
| Mumia | Kościany smok | 137 → 2, 205 → 3, 273 → 4, 342 → 5 | 5300–13300 | 13500–30000 |
| Ogrzy mag | **Dziki zębacz** | 64 → 2, 95 → 3, 127 → 4, 158 → 5 | 6500–16000 | 16000–30000 |
| Cyklop | Behemot | 30 → 2, 44 → 3, 59 → 4, 74 → 5 | 6100–15000 | 15000–30000 |
| Harpia | Ptak gromu | 114 → 2, 170 → 3, 227 → 4, 284 → 5 | 4400–11100 | 11000–27500 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Wampir | **Mroczny czempion** | 43 → 2, 64 → 3, 85 → 4, 107 → 5 | 8800–21900 | 22000–30000 |
| Chochlik | **Lodowy demon** | 232 → 2, 348 → 3, 464 → 4, 580 → 5 | 2000–2900 | 5000–7000 |
| Meduza | **Obserwator** | 23 → 6, 35 → 9, 46 → 12, 57 → 15 | 2000–3000 | 5000–7500 |
| Minotaur | **Gobliński rycerz** | 74 → 4, 110 → 6, 147 → 8, 184 → 10 | 3900–9800 | 10000–24500 |
| Mag | **Zła czarownica** | 150 → 2, 225 → 3, 300 → 4, 374 → 5 | 5700–14200 | 14000–30000 |
| Cerber | Diabeł | 152 → 2, 227 → 3, 303 → 4, 378 → 5 | 6700–16600 | 16500–30000 |

#### Świątynia słońca

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Mnich | Anioł | 43 → 2, 64 → 3, 86 → 4, 107 → 5 | 4600–11400 | 11500–28500 |
| Żywiołak ognia | Feniks | 59 → 2, 89 → 3, 118 → 4, 147 → 5 | 4400–11000 | 11000–27500 |
| Mag | Dżinn | 66 → 6, 98 → 9, 131 → 12, 163 → 15 | 2500–6200 | 6500–15500 |
| Szkielet | **Mumia** | 167 → 8, 250 → 12, 334 → 16, 417 → 20 | 2000–2500 | 5000–6500 |
| Nomad | Ptak gromu | 69 → 2, 104 → 3, 138 → 4, 173 → 5 | 3600–9000 | 9000–22500 |

#### Wieża światła

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Rusałka | **Żywiołak powietrza** | 142 → 4, 212 → 6, 283 → 8, 354 → 10 | 2000–2500 | 5000–6000 |
| Elf | **Żywiołak ognia** | 74 → 6, 111 → 9, 148 → 12, 185 → 15 | 3200–8000 | 8000–20000 |
| Satyr | **Żywiołak wody** | 45 → 6, 67 → 9, 89 → 12, 112 → 15 | 2000–4400 | 5000–11000 |
| Mag | **Zła czarownica** | 150 → 2, 225 → 3, 300 → 4, 374 → 5 | 5700–14200 | 14000–30000 |
| Dżinn | Tytan | 50 → 2, 75 → 3, 99 → 4, 124 → 5 | 5200–13000 | 13000–30000 |

#### Chata na wodzie

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Pirat | **Syrena** | 183 → 8, 274 → 12, 365 → 16, 456 → 20 | 2000–3200 | 5000–8000 |
| Syrena | **Potwór morski** | 155 → 2, 232 → 3, 310 → 4, 387 → 5 | 6000–15100 | 15000–30000 |
| Potwór morski | **Syrena** | 8 → 40, 12 → 60, 16 → 75, 20 → 95 | 5000–12500 | 12500–30000 |

## Usługa: najem stworzeń

Połowa chat z usługą (w jaskini 75%) sprzedaje grupę stworzeń. Można odmówić. *„Naga (4) za 4075 sztuk złota. Nająć?”*
Grupa to tygodniowy przyrost z gry, a cena to cena z gry i 10–30% więcej, w każdej chacie inaczej.
Tylko demosmok ma własną cenę, bo gra wycenia go tak samo jak słabszego czarnego smoka.
Następna grupa przychodzi 7 dni po zakupie, czarny smok po 8 dniach, a demosmok po 28.

Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują stworzenia morskie.

| Stworzenia | W grupie | Cena | Następna grupa | Chaty |
|---|---|---|---|---|
| Anioł | 2 | 8800–10400 sztuk złota i 4 kryształów | 7 dni | Świątynia słońca |
| Behemot | 2 | 6050–7150 sztuk złota i 4 kryształów | 7 dni | Chata z kości |
| Czarny smok | 1 | 8800–10400 sztuk złota i 4 siarki | 8 dni | Jaskinia |
| Czarodziejski smok | 2 | 8800–10400 sztuk złota i 4 klejnotów | 7 dni | Wielki grzyb, Jaskinia |
| Czempion | 4 | 8800–10400 sztuk złota i 8 drewna i 8 rudy | 7 dni | Dwór |
| Demosmok | 1 | 16000 sztuk złota i 8 siarki | 28 dni | Jaskinia |
| Diabeł | 2 | 8800–10400 sztuk złota i 4 siarki | 7 dni | Obsydianowa skała, Mroczna świątynia |
| Feniks | 2 | 8800–10400 sztuk złota i 4 rtęci | 7 dni | Świątynia słońca, Wieża światła |
| Hydra | 2 | 8800–10400 sztuk złota i 4 rtęci | 7 dni | Wielki grzyb, Jaskinia |
| Kościany smok | 2 | 8800–10400 sztuk złota i 4 kryształów | 7 dni | Jaskinia, Chata z kości |
| Modliszka | 2 | 8800–10400 sztuk złota i 4 klejnotów | 7 dni | Wielki grzyb |
| Potwór morski | 2 | 6050–7150 sztuk złota | 7 dni | Chata na wodzie |
| Ptak gromu | 3 | 5950–7025 sztuk złota i 6 rtęci | 7 dni | Gliniana chata pod liśćmi |
| Smoczy golem | 2 | 8800–10400 sztuk złota i 8 rudy | 7 dni | Skała z kryształami, Piętrowy dom |
| Tytan | 2 | 8800–10400 sztuk złota i 4 klejnotów | 7 dni | Wieża światła |
| Cyklop | 3 | 2475–2925 sztuk złota | 7 dni | Jaskinia, Gliniana chata pod liśćmi |
| Dżinn | 6 | 3625–4300 sztuk złota | 7 dni | Igloo, Skała z kryształami, Domek z kominem, Domek, Piętrowy dom, Świątynia słońca |
| Gryf | 4 | 3525–4150 sztuk złota | 7 dni | Gospodarstwo, Gliniana chata pod liśćmi |
| Ifrit | 4 | 3750–4425 sztuk złota | 7 dni | Skała z kryształami, Obsydianowa skała, Mroczna świątynia |
| Jadowity pomiot | 3 | 3625–4300 sztuk złota | 7 dni | Obsydianowa skała, Zrujnowany domek, Chata z kości, Mroczna świątynia |
| Jednorożec | 5 | 3575–4225 sztuk złota | 7 dni | Gospodarstwo, Gliniana chata pod liśćmi |
| Krzyżowiec | 5 | 3575–4225 sztuk złota | 7 dni | Gospodarstwo, Domek z kominem, Domek, Piętrowy dom |
| Lodowy demon | 4 | 3750–4425 sztuk złota | 7 dni | Obsydianowa skała, Mroczna świątynia |
| Mnich | 6 | 3625–4300 sztuk złota | 7 dni | Domek z kominem, Domek, Dwór, Świątynia słońca |
| Naga | 4 | 3750–4425 sztuk złota | 7 dni | Igloo, Domek, Piętrowy dom, Świątynia słońca |
| Ogrzy mag | 6 | 2300–2725 sztuk złota | 7 dni | Igloo, Gliniana chata pod liśćmi, Chata z kości |
| Osetnica | 6 | 3625–4300 sztuk złota | 7 dni | Wielki grzyb |
| Wampir | 3 | 3625–4300 sztuk złota | 7 dni | Zrujnowany domek, Dwór, Chata z kości |
| Zmora | 4 | 3525–4150 sztuk złota | 7 dni | Zrujnowany domek, Dwór, Mroczna świątynia |
| Żywiołak ognia | 6 | 2300–2725 sztuk złota | 7 dni | Obsydianowa skała, Wieża światła |
| Żywiołak powietrza | 6 | 2300–2725 sztuk złota | 7 dni | Wieża światła |
| Żywiołak wody | 6 | 2300–2725 sztuk złota | 7 dni | Igloo, Wieża światła |
| Żywiołak ziemi | 6 | 2475–2925 sztuk złota | 7 dni | Skała z kryształami, Gliniana chata pod liśćmi, Wieża światła |
| Syrena | 8 | 975–1150 sztuk złota | 7 dni | Chata na wodzie |
| Pirat | 24 | 575–675 sztuk złota | 7 dni | Chata na wodzie |

## Usługa: sklep z artefaktami

Pozostałe chaty z usługą mają na półce trzy albo cztery losowe artefakty, sprzedawane po kolei:
następny widać dopiero po kupieniu poprzedniego. Towar się nie odnawia. Każdy zestaw ma szansę 1/3:

| Zestaw | Klasy artefaktów po kolei | Razem złota |
|---|---|---|
| Tani | przedmiot (750), skarb (1500), pomniejszy (3000) | 5250 |
| Średni | skarb (1500), pomniejszy (3000), główny (7000) | 11500 |
| Drogi | przedmiot (750), pomniejszy (3000), główny (7000), relikt (16000) | 26750 |

Do sklepów i nagród nie trafiają zwoje z zaklęciami ani Graal.
