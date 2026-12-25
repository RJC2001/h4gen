# Chaty misji

Wszystko, co generator może wylosować w chacie misji na mapie. Liczby policzono z kodu
dla zwykłej siły potworów (1,0) i statystyk istot z gry. Nazwy istot, magii i artefaktów są takie jak w Jaskini Behemota.
Wyjątki: wyglądy chat w pierwszej tabeli i „relikt” (najsilniejsze artefakty) to nazwy opisowe.

## Kiedy pojawia się chata misji

- Opcja **Chaty misji** je włącza, wyłącza albo losuje. Niżej wybiera się, co może być w chatach
  (walka, przyprowadzenie istot, dostawa, polowanie, poziom bohatera, najem, sklep) i jakie mogą być nagrody.
- Na każdego gracza przypada tyle samo chat na lądzie: jedna na małej i średniej mapie, do dwóch na dużej
  i do trzech na bardzo dużej. Gdy brakuje miejsca albo możliwości do wyboru, jest ich mniej.
- Chaty jednego gracza **nie powtarzają misji ani nagrody**. U różnych graczy mogą być takie same.
- Stoją w neutralnych strefach najbliżej gracza, a gdy ich nie ma, w jego własnej.
- **65%** chat to misja z jednorazową nagrodą, **35%** to usługa (najem albo sklep).
- Na większym morzu może stanąć jedna wspólna chata misji na wodzie: pół na pół misja albo najem.
- Wygląd chaty zależy od terenu, a wygląd decyduje, kto w niej siedzi. Liczy się miejsce, nie frakcja:
  chata pasuje do strażników, bo oni w niej mieszkają, a więźniowie mogą być skądkolwiek.

Gra ma 17 wyglądów: 16 na lądzie i 1 na wodzie. Generator używa wszystkich.

| Wygląd | Teren | Strażnicy | Kogo można wygrać |
|---|---|---|---|
| Igloo | śnieg | Biały tygrys, Krasnolud | Dziki zębacz, Niziołek |
| Wielki grzyb | trawa, bagno, ziemia | Leprekaun, Osetnica | Satyr, Modliszka |
| Skała z kryształami | wulkany, pustynia, trudny teren | Gargulec, Złoty golem | Żywiołak ziemi, Smoczy golem |
| Obsydianowa skała | wulkany, ziemia, trudny teren | Chochlik, Żywiołak ognia | Lodowy demon, Feniks |
| Gospodarstwo | trawa, ziemia | Nomad, Jednorożec | Zmora, Czarodziejski smok |
| Domek z kominem | trawa, pustynia, ziemia | Giermek, Krzyżowiec | Pikinier, Czempion |
| Domek | trawa, pustynia, ziemia | Bandyta, Balista | Chłop, Katapulta |
| Zrujnowany domek | trawa, trudny teren, ziemia | Zombie, Wampir | Mumia, Kościany smok |
| Dwór | trawa, ziemia | Szkielet, Gobliński rycerz | Duch, Mroczny czempion |
| Piętrowy dom | trawa, trudny teren, ziemia | Kusznik, Mag | Elf, Zła czarownica |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Czarny smok, Troglodyta, Jadowity pomiot | Demosmok, Obserwator, Hydra |
| Gliniana chata pod liśćmi | ziemia, trawa, pustynia | Centaur, Cyklop | Minotaur, Gargantuan |
| Chata z kości | wulkany, ziemia, podziemia | Ork, Ogrzy mag | Troll, Behemot |
| Mroczna świątynia | wulkany, ziemia, bagno | Cerber, Meduza | Diabeł, Naga |
| Świątynia słońca | pustynia, trudny teren | Mnich, Gryf | Anioł, Ptak gromu |
| Wieża światła | każdy teren | Rusałka, Dżinn | Żywiołak powietrza, Tytan |
| Chata na wodzie | morze | Pirat, Żywiołak wody | Syrena, Potwór morski |

## Rodzaje misji

| Misja | Szansa | Co trzeba zrobić |
|---|---|---|
| Walka w chacie | 50% | pokonać strażników w środku |
| Przyprowadź istoty | 15% | przyprowadzić z bohaterem istoty, które mają siedlisko na tej mapie: przyrost 6–9 tygodni dla 1 poziomu, 4–7 dla 2, 3–5 dla 3 |
| Dostawa | 15% | oddać 10000–25000 złota, 40–80 drewna lub rudy albo 20–40 innego surowca |
| Polowanie | 15% | pokonać bandę istot 2 lub 3 poziomu, która stoi w okolicy chaty, np. 70 obserwatorów |
| Próba doświadczenia | 5% | wrócić z bohaterem 10–16 poziomu (co najmniej 4 powyżej startowego) |

Szanse dotyczą chat na lądzie; w chacie na wodzie misją jest zawsze walka. Gdy dla wylosowanego
polowania nie ma miejsca, chata losuje inną misję. Gdy na mapie nie ma pasujących siedlisk albo
gra się jednym bohaterem, nie ma tej misji. Szanse zmieniają się, gdy część misji wyłączysz.

Chata od razu mówi, czego chce i co da: *„Przyprowadź z bohaterem: Elf (35). Nagroda: 13500 sztuk złota.”*
Każdą misję można wykonać raz.

### Nagrody za zadania

Dotyczą wszystkich misji poza walką w chacie. Każda ma równą szansę (20%):

- **Istoty** 3 lub 4 poziomu, których pilnują w tej chacie, trzy razy częściej te spoza zamków.
- **Artefakt**: główny, a przy misji wartej co najmniej 16000 złota relikt.
- **Złoto**: 8000–40000 (nie ma go, gdy chata sama chce złota).
- **Doświadczenie**: 8000–25000.
- **Trwałe wzmocnienie bohatera**: patrz niżej.

Nagroda jest warta więcej niż to, co oddajesz: dwa razy tyle co istoty i o jedną czwartą więcej niż złoto, a zawsze co najmniej 8000 złota.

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
| Istoty | 20% | lepsze istoty z tej samej pary, tabele niżej |
| Artefakt | 20% | pomniejszy, przy strażnikach wartych ponad 2000 doświadczenia główny, a ponad 8000 relikt |
| Surowce | 20% | 5000–30000 złota i co najmniej 5 sztuk kryształu, siarki, rtęci albo klejnotów |
| Doświadczenie | 20% | 2000–25000, mniej więcej tyle, ile są warci strażnicy |
| Trwałe wzmocnienie bohatera | 20% | jak wyżej; armia bez bohatera dostaje 3000 złota |

### Wielkość misji

Są cztery wielkości z szansą 40%, 30%, 20% i 10%. Siła istoty to pierwiastek z
*średnie obrażenia × atak × życie × obrona*, a strzelcy liczą się o 20% mocniej
(dziki zębacz nie strzela, choć tabela gry daje mu strzały).
Czarującym liczy się co najmniej tyle, ile wojownikom dającym tyle samo doświadczenia. Zdolności
specjalne, takie jak podwójny cios, nie są wliczone.

- Każda chata ma dwie pary, jaskinia trzy. Nagrody **pogrubione** w tabelach to istoty, których nie ma w żadnym
  zamku. Gdy w chacie są obie, para z istotą z zamku wypada trzy razy rzadziej.
- **Każda istota jest tylko w jednej parze**, jako strażnik albo jako więzień, a każda para tylko w jednej chacie.
- Strażnicy i więźniowie są do siebie podobni, ale mogą być z różnych frakcji: zwierzęta pilnują zwierząt,
  rycerze rycerzy, a czarujący czarujących.
- Berserker, wilk, harpia i ifrit nie mają pary i można ich tylko nająć.
- Strażnicy są razem co najmniej cztery razy silniejsi od nagrody.
- Przy innej sile potworów strażników jest od 0,85 do 1,6 raza tyle; nagroda w istotach się nie zmienia.
- **Bandyci pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Najmniejsza misja daje więcej niż jedną porcję istot, żeby walka się opłacała; wyjątkiem jest demosmok.

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 istoty. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast istot
(od najmniejszej do największej misji).

#### Igloo

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Biały tygrys | **Dziki zębacz** | 129 → 2, 193 → 3, 257 → 4, 322 → 5 | 6800–17100 | 17000–30000 |
| Krasnolud | Niziołek | 127 → 46, 191 → 69, 254 → 92, 318 → 115 | 2000–2500 | 5000–6500 |

#### Wielki grzyb

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Leprekaun | **Satyr** | 173 → 8, 260 → 12, 346 → 16, 432 → 20 | 2000–3000 | 5000–7500 |
| Osetnica | **Modliszka** | 37 → 2, 55 → 3, 73 → 4, 91 → 5 | 3900–9600 | 9500–24000 |

#### Skała z kryształami

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Gargulec | **Żywiołak ziemi** | 70 → 6, 105 → 9, 140 → 12, 174 → 15 | 2700–6600 | 6500–16500 |
| Złoty golem | Smoczy golem | 77 → 2, 115 → 3, 153 → 4, 191 → 5 | 4300–10700 | 11000–26500 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Chochlik | **Lodowy demon** | 232 → 2, 348 → 3, 464 → 4, 580 → 5 | 2000–2900 | 5000–7000 |
| Żywiołak ognia | Feniks | 59 → 2, 89 → 3, 118 → 4, 147 → 5 | 4400–11000 | 11000–27500 |

#### Gospodarstwo

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Nomad | Zmora | 60 → 4, 89 → 6, 119 → 8, 149 → 10 | 3100–7700 | 8000–19500 |
| Jednorożec | Czarodziejski smok | 37 → 2, 56 → 3, 74 → 4, 93 → 5 | 4400–11200 | 11000–28000 |

#### Domek z kominem

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Giermek | Pikinier | 121 → 8, 182 → 12, 242 → 16, 303 → 20 | 2000–2100 | 5000–5500 |
| Krzyżowiec | Czempion | 42 → 4, 62 → 6, 83 → 8, 103 → 10 | 5200–12800 | 13000–30000 |

#### Domek

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Bandyta | **Chłop** | 232 → 72, 348 → 108, 464 → 144, 580 → 180 | 2000–3500 | 5000–8500 |
| Balista | **Katapulta** | 82 → 2, 123 → 3, 164 → 4, 205 → 5 | 3600–9000 | 9000–22500 |

#### Zrujnowany domek

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Zombie | **Mumia** | 92 → 8, 137 → 12, 183 → 16, 229 → 20 | 2000–2300 | 5000–5500 |
| Wampir | Kościany smok | 30 → 2, 44 → 3, 59 → 4, 74 → 5 | 6200–15200 | 15500–30000 |

#### Dwór

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Szkielet | Duch | 78 → 8, 117 → 12, 155 → 16, 194 → 20 | 2000 | 5000 |
| Gobliński rycerz | **Mroczny czempion** | 36 → 2, 54 → 3, 72 → 4, 90 → 5 | 5700–14100 | 14000–30000 |

#### Piętrowy dom

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Kusznik | Elf | 62 → 6, 92 → 9, 123 → 12, 154 → 15 | 2000 | 5000 |
| Mag | **Zła czarownica** | 150 → 2, 225 → 3, 300 → 4, 374 → 5 | 5700–14200 | 14000–30000 |

#### Jaskinia

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Czarny smok | **Demosmok** | 8 → 1, 16 → 2, 23 → 3, 31 → 4 | 9900–25000 | 24500–30000 |
| Troglodyta | **Obserwator** | 87 → 6, 130 → 9, 173 → 12, 217 → 15 | 2000 | 5000 |
| Jadowity pomiot | Hydra | 17 → 2, 26 → 3, 34 → 4, 42 → 5 | 3400–8400 | 8500–21000 |

#### Gliniana chata pod liśćmi

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Centaur | Minotaur | 59 → 6, 88 → 9, 117 → 12, 147 → 15 | 2000–2600 | 5000–6500 |
| Cyklop | **Gargantuan** | 26 → 2, 39 → 3, 52 → 4, 64 → 5 | 5300–13000 | 13000–30000 |

#### Chata z kości

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Ork | **Troll** | 128 → 6, 192 → 9, 256 → 12, 320 → 15 | 2000–3200 | 5000–8000 |
| Ogrzy mag | Behemot | 59 → 2, 89 → 3, 118 → 4, 147 → 5 | 6000–14800 | 15000–30000 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Cerber | Diabeł | 152 → 2, 227 → 3, 303 → 4, 378 → 5 | 6700–16600 | 16500–30000 |
| Meduza | Naga | 64 → 4, 95 → 6, 127 → 8, 159 → 10 | 3300–8300 | 8500–20500 |

#### Świątynia słońca

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Mnich | Anioł | 43 → 2, 64 → 3, 86 → 4, 107 → 5 | 4600–11400 | 11500–28500 |
| Gryf | Ptak gromu | 23 → 2, 34 → 3, 46 → 4, 57 → 5 | 3500–8800 | 9000–22000 |

#### Wieża światła

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Rusałka | **Żywiołak powietrza** | 142 → 4, 212 → 6, 283 → 8, 354 → 10 | 2000–2500 | 5000–6000 |
| Dżinn | Tytan | 50 → 2, 75 → 3, 99 → 4, 124 → 5 | 5200–13000 | 13000–30000 |

#### Chata na wodzie

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Pirat | **Syrena** | 183 → 8, 274 → 12, 365 → 16, 456 → 20 | 2000–3200 | 5000–8000 |
| Żywiołak wody | **Potwór morski** | 83 → 2, 125 → 3, 166 → 4, 208 → 5 | 6100–15200 | 15000–30000 |

## Usługa: najem istot

Połowa chat z usługą (w jaskini 75%) sprzedaje grupę istot. Można odmówić. *„Gryf (4) za 3850 sztuk złota. Nająć?”*
Nająć można **strażników** tej chaty i samotników, którzy w niej mieszkają. Więźniów trzeba zdobyć w walce albo
dostać za misję. Dzięki temu najem i walka dają co innego, a nagroda z walki pozostaje rzadka.
Grupa to przyrost z gry: tygodniowy dla 3 i 4 poziomu, z dwóch tygodni dla 2 i z czterech dla 1.
Po tylu samo tygodniach przychodzi następna, a czarny smok po 8 dniach.
Cena to cena z gry i 10–30% więcej, w każdej chacie inaczej.

Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują istoty morskie.

| Istoty | W grupie | Cena | Następna grupa | Chata |
|---|---|---|---|---|
| Czarny smok | 1 | 8800–10400 sztuk złota i 4 siarki | 8 dni | Jaskinia |
| Cyklop | 3 | 2475–2925 sztuk złota | 7 dni | Gliniana chata pod liśćmi |
| Dżinn | 6 | 3625–4300 sztuk złota | 7 dni | Wieża światła |
| Gobliński rycerz | 4 | 4400–5200 sztuk złota | 7 dni | Dwór |
| Gryf | 4 | 3525–4150 sztuk złota | 7 dni | Świątynia słońca |
| Ifrit | 4 | 3750–4425 sztuk złota | 7 dni | Obsydianowa skała |
| Jadowity pomiot | 3 | 3625–4300 sztuk złota | 7 dni | Jaskinia |
| Jednorożec | 5 | 3575–4225 sztuk złota | 7 dni | Gospodarstwo |
| Krzyżowiec | 5 | 3575–4225 sztuk złota | 7 dni | Domek z kominem |
| Mnich | 6 | 3625–4300 sztuk złota | 7 dni | Świątynia słońca |
| Ogrzy mag | 6 | 2300–2725 sztuk złota | 7 dni | Chata z kości |
| Osetnica | 6 | 3625–4300 sztuk złota | 7 dni | Wielki grzyb |
| Wampir | 3 | 3625–4300 sztuk złota | 7 dni | Zrujnowany domek |
| Żywiołak ognia | 6 | 2300–2725 sztuk złota | 7 dni | Obsydianowa skała |
| Żywiołak wody | 6 | 2300–2725 sztuk złota | 7 dni | Chata na wodzie |
| Balista | 14 | 2925–3450 sztuk złota | 14 dni | Domek |
| Biały tygrys | 12 | 2900–3425 sztuk złota | 14 dni | Igloo |
| Cerber | 14 | 2925–3450 sztuk złota | 14 dni | Mroczna świątynia |
| Gargulec | 16 | 2825–3325 sztuk złota | 14 dni | Skała z kryształami |
| Harpia | 16 | 1925–2300 sztuk złota | 14 dni | Gliniana chata pod liśćmi |
| Mag | 16 | 2825–3325 sztuk złota | 14 dni | Piętrowy dom |
| Meduza | 12 | 2900–3425 sztuk złota | 14 dni | Mroczna świątynia |
| Nomad | 12 | 1975–2350 sztuk złota | 14 dni | Gospodarstwo |
| Złoty golem | 12 | 3175–3750 sztuk złota | 14 dni | Skała z kryształami |
| Bandyta | 104 | 2300–2700 sztuk złota | 28 dni | Domek |
| Berserker | 76 | 1675–1975 sztuk złota | 28 dni | Igloo |
| Centaur | 36 | 1575–1875 sztuk złota | 28 dni | Gliniana chata pod liśćmi |
| Chochlik | 112 | 2225–2625 sztuk złota | 28 dni | Obsydianowa skała |
| Giermek | 84 | 2400–2850 sztuk złota | 28 dni | Domek z kominem |
| Krasnolud | 72 | 2225–2625 sztuk złota | 28 dni | Igloo |
| Kusznik | 64 | 2250–2650 sztuk złota | 28 dni | Piętrowy dom |
| Leprekaun | 88 | 2325–2750 sztuk złota | 28 dni | Wielki grzyb |
| Ork | 64 | 2400–2825 sztuk złota | 28 dni | Chata z kości |
| Pirat | 96 | 2325–2750 sztuk złota | 28 dni | Chata na wodzie |
| Rusałka | 92 | 2225–2625 sztuk złota | 28 dni | Wieża światła |
| Szkielet | 100 | 2425–2850 sztuk złota | 28 dni | Dwór |
| Troglodyta | 76 | 2350–2775 sztuk złota | 28 dni | Jaskinia |
| Wilk | 60 | 2375–2800 sztuk złota | 28 dni | Igloo |
| Zombie | 60 | 2300–2725 sztuk złota | 28 dni | Zrujnowany domek |

## Usługa: sklep z artefaktami

Pozostałe chaty z usługą mają na półce trzy albo cztery losowe artefakty, sprzedawane po kolei:
następny widać dopiero po kupieniu poprzedniego. Towar się nie odnawia. Każdy zestaw ma szansę 1/3:

| Zestaw | Klasy artefaktów po kolei | Razem złota |
|---|---|---|
| Tani | przedmiot (750), skarb (1500), pomniejszy (3000) | 5250 |
| Średni | skarb (1500), pomniejszy (3000), główny (7000) | 11500 |
| Drogi | przedmiot (750), pomniejszy (3000), główny (7000), relikt (16000) | 26750 |

Do sklepów i nagród nie trafiają zwoje z zaklęciami ani Graal.
