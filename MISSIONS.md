# Chaty misji

Wszystko, co generator może wylosować w chacie misji na mapie. Liczby policzono z kodu
dla zwykłej siły potworów (1,0) i statystyk istot z gry. Nazwy istot, magii i artefaktów są takie jak w Jaskini Behemota.
Wyjątki: wyglądy chat w pierwszej tabeli i „relikt” (najsilniejsze artefakty) to nazwy opisowe.

## Kiedy pojawia się chata misji

- Opcja **Chaty misji** je włącza, wyłącza albo losuje. Niżej wybiera się, co może być w chatach
  (walka, przyprowadzenie istot, dostawa, polowanie, poziom bohatera, najem, sklep, szkolenie) i jakie mogą być nagrody.
- Na każdego gracza przypada tyle samo chat na lądzie: jedna na małej i średniej mapie, do dwóch na dużej
  i do trzech na bardzo dużej. Gdy brakuje miejsca albo możliwości do wyboru, jest ich mniej.
- Chaty jednego gracza **nie powtarzają misji ani nagrody**. U różnych graczy mogą być takie same.
- Stoją w neutralnych strefach najbliżej gracza, a gdy ich nie ma, w jego własnej.
- **65%** chat to misja z jednorazową nagrodą, **35%** to usługa (najem, sklep albo szkolenie).
- Na większym morzu może stanąć jedna wspólna chata misji na wodzie: pół na pół misja albo najem.
- Wygląd chaty zależy od terenu, a wygląd decyduje, kto w niej siedzi. Liczy się miejsce, nie frakcja:
  chata pasuje do strażników, bo oni w niej mieszkają, a więźniowie mogą być skądkolwiek.

Gra ma 17 wyglądów: 16 na lądzie i 1 na wodzie. Generator używa wszystkich.
Nazwa terenu obejmuje obie jego odmiany z gry, np. trawę suchą i bujną.

| Wygląd | Teren | Strażnicy | Kogo można wygrać |
|---|---|---|---|
| Igloo | śnieg | Berserker, Lodowy demon | Biały tygrys, Żywiołak ognia |
| Wielki grzyb | trawa, bagno, ziemia | Leprekaun, Rusałka, Satyr, Osetnica | Złoty golem, Jednorożec, Czarodziejski smok, Modliszka |
| Skalna pustelnia | wulkany, pustynia, trudny teren | Krasnolud, Harpia, Gryf | Żywiołak ziemi, Żywiołak powietrza, Ptak gromu |
| Obsydianowa skała | wulkany, ziemia, trudny teren | Chochlik, Ifrit | Cerber, Feniks |
| Gospodarstwo | trawa, ziemia | Bandyta, Niziołek | Chłop, Tytan |
| Leśniczówka | trawa, pustynia, ziemia | Kusznik, Elf | Wilk, Troll |
| Chałupa | trawa, pustynia, ziemia | Pikinier | Zmora |
| Rudera | trawa, trudny teren, ziemia | Szkielet, Zombie | Duch, Mumia |
| Dwór | trawa, ziemia | Giermek, Krzyżowiec, Wampir | Czempion, Kościany smok, Anioł |
| Zajazd | trawa, trudny teren, ziemia | Nomad, Balista | Dżinn, Katapulta |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Troglodyta, Jadowity pomiot, Czarny smok | Obserwator, Hydra, Demosmok |
| Lepianka | ziemia, trawa, pustynia | Centaur, Ork | Minotaur, Behemot |
| Kościane leże | wulkany, ziemia, podziemia | Ogrzy mag, Cyklop | Dziki zębacz, Gargantuan |
| Mroczna świątynia | wulkany, ziemia, bagno | Meduza, Gobliński rycerz | Naga, Mroczny czempion |
| Świątynia słońca | pustynia, trudny teren | Mnich | Diabeł |
| Wieża maga | każdy teren | Mag, Gargulec | Zła czarownica, Smoczy golem |
| Dom na wodzie | morze | Pirat, Żywiołak wody | Syrena, Potwór morski |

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

Dotyczą wszystkich misji poza walką w chacie. Każda ma równą szansę (1 na 8):

- **Istoty** 3 lub 4 poziomu, których pilnują w tej chacie, trzy razy częściej te spoza zamków. Nie ma ich w chatach ze słabszymi więźniami.
- **Artefakt**: główny, a przy misji wartej co najmniej 16000 złota relikt.
- **Złoto**: 8000–40000 (nie ma go, gdy chata sama chce złota).
- **Surowce**: jeden rodzaj o tej samej wartości, 20–135 sztuk (nie ma ich, gdy chata sama chce surowca).
- **Doświadczenie**: 8000–25000.
- **Awans bohatera**, **atak lub obrona** albo **punkty magii**: patrz niżej.

Nagroda jest warta więcej niż to, co oddajesz: dwa razy tyle co istoty i o jedną czwartą więcej niż złoto, a zawsze co najmniej 8000 złota.

### Nagrody dla bohatera

Atak, obrona i punkty magii zostają na stałe. Wielkość zależy od wartości misji:

| Nagroda | Do 12000 złota | Do 20000 złota | Powyżej |
|---|---|---|---|
| Atak | +10 | +20 | +30 |
| Obrona | +10 | +20 | +30 |
| Punkty magii | +20 | +30 | +50 |
| Awans | 1 poziom | 2 poziomy | 3 poziomy |

## Walka w chacie

Przebieg jest zawsze taki sam:

1. *„Wnętrza strzegą: Troll (38). Walczyć?”* Możesz odmówić i wrócić później.
2. Po wygranej dostajesz nagrodę. Po przegranej lub ucieczce możesz spróbować jeszcze raz.
3. Potem chata jest pusta: *„Wnętrze jest puste. Strażnicy zostali już pokonani.”*

### Co można dostać

| Nagroda | Szansa | Ile |
|---|---|---|
| Istoty | 1 na 8 | lepsze istoty z tej samej pary, tabele niżej |
| Artefakt | 1 na 8 | pomniejszy, przy strażnikach wartych ponad 2000 doświadczenia główny, a ponad 8000 relikt |
| Złoto | 1 na 8 | 5000–30000 |
| Surowce | 1 na 8 | jeden rodzaj o wartości takiej jak złoto, 10–100 sztuk |
| Doświadczenie | 1 na 8 | 2000–25000, mniej więcej tyle, ile są warci strażnicy |
| Awans bohatera | 1 na 8 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Atak lub obrona | 1 na 8 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Punkty magii | 1 na 8 | jak wyżej; armia bez bohatera dostaje 3000 złota |

### Wielkość misji

Są cztery wielkości z szansą 40%, 30%, 20% i 10%. Siła istoty to pierwiastek z
*średnie obrażenia × atak × życie × obrona*, a strzelcy liczą się o 20% mocniej
(dziki zębacz nie strzela, choć tabela gry daje mu strzały).
Czarującym liczy się co najmniej tyle, ile wojownikom dającym tyle samo doświadczenia. Zdolności
specjalne, takie jak podwójny cios, nie są wliczone.

- Chata ma od jednej do czterech par: tyle, ilu strażników do niej pasuje. Nagrody **pogrubione** w tabelach to
  istoty, których nie ma w żadnym zamku. Gdy w chacie są różne, para z istotą z zamku wypada trzy razy rzadziej.
- **Każda istota jest tylko w jednej parze**, jako strażnik albo jako więzień, a każda para tylko w jednej chacie.
- Każda para ma swój powód, podany w tabelach. Frakcja nie ma znaczenia.
- Strażnicy są tego samego poziomu co więźniowie albo niższego, najwyżej o trzy, i wtedy jest ich dużo więcej.
- Strażnicy są razem co najmniej cztery razy silniejsi od nagrody, a przy różnicy
  dwóch poziomów trzy razy, trzech poziomów dwa razy.
- Przy innej sile potworów strażników jest od 0,85 do 1,6 raza tyle; nagroda w istotach się nie zmienia.
- **Bandyci pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Najmniejsza misja daje więcej niż jedną porcję istot, żeby walka się opłacała; wyjątkiem są demosmok
i pary, w których strażnicy są o trzy poziomy słabsi.

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 istoty. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast istot
(od najmniejszej do największej misji).

#### Igloo

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Berserker | Biały tygrys | myśliwi z północy złapali tygrysy | 109 → 6, 163 → 9, 218 → 12, 272 → 15 | 2000–2200 | 5000–5500 |
| Lodowy demon | **Żywiołak ognia** | lód więzi ogień | 12 → 6, 18 → 9, 24 → 12, 30 → 15 | 2000–4700 | 5000–12000 |

#### Wielki grzyb

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Leprekaun | Złoty golem | nie odchodzą od swojego złota | 210 → 6, 315 → 9, 420 → 12, 525 → 15 | 2000–3700 | 5000–9000 |
| Rusałka | Jednorożec | opiekują się jednorożcami | 265 → 4, 398 → 6, 530 → 8, 663 → 10 | 2000–4600 | 5000–11500 |
| Satyr | Czarodziejski smok | zwabiły smoka muzyką | 90 → 2, 135 → 3, 180 → 4, 224 → 5 | 3500–8700 | 9000–22000 |
| Osetnica | **Modliszka** | roślina, która łapie owady | 37 → 2, 55 → 3, 73 → 4, 91 → 5 | 3900–9600 | 9500–24000 |

#### Skalna pustelnia

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Krasnolud | **Żywiołak ziemi** | wykopały je ze skały | 91 → 4, 136 → 6, 182 → 8, 227 → 10 | 2000 | 5000 |
| Harpia | **Żywiołak powietrza** | trzymają wiatr w gniazdach | 43 → 6, 64 → 9, 86 → 12, 107 → 15 | 2000–4200 | 5000–10500 |
| Gryf | Ptak gromu | walczą z ptakami gromu o gniazda | 23 → 2, 34 → 3, 46 → 4, 57 → 5 | 3500–8800 | 9000–22000 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Chochlik | Cerber | pilnują piekielnych psów | 130 → 6, 195 → 9, 260 → 12, 325 → 15 | 2000 | 5000 |
| Ifrit | Feniks | trzymają ognistego ptaka w ogniu | 34 → 2, 50 → 3, 67 → 4, 83 → 5 | 5500–13400 | 13500–30000 |

#### Gospodarstwo

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Bandyta | **Chłop** | napadli na gospodarstwo i okradają chłopów | 232 → 72, 348 → 108, 464 → 144, 580 → 180 | 2000–3500 | 5000–8500 |
| Niziołek | Tytan | to Zabójcy olbrzymów: zadają większe obrażenia istotom 4 poziomu | 174 → 1, 348 → 2, 521 → 3, 695 → 4 | 2000–4900 | 5000–12000 |

#### Leśniczówka

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Kusznik | Wilk | upolowali wilki | 100 → 30, 149 → 45, 199 → 60, 248 → 75 | 2000–2200 | 5000–5500 |
| Elf | **Troll** | schwytały trolle, które niszczyły las | 50 → 6, 74 → 9, 99 → 12, 123 → 15 | 2200–5300 | 5500–13000 |

#### Chałupa

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Pikinier | Zmora | długie piki zatrzymują konie | 84 → 4, 126 → 6, 168 → 8, 209 → 10 | 2900–7300 | 7500–18500 |

#### Rudera

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Szkielet | Duch | umarli pilnują umarłych | 78 → 8, 117 → 12, 155 → 16, 194 → 20 | 2000 | 5000 |
| Zombie | **Mumia** | umarli pilnują umarłych | 92 → 8, 137 → 12, 183 → 16, 229 → 20 | 2000–2300 | 5000–5500 |

#### Dwór

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Giermek | Czempion | strzegą rycerzy, którym służą | 68 → 1, 135 → 2, 203 → 3, 270 → 4 | 2000 | 5000 |
| Krzyżowiec | Kościany smok | pokonali smoka i trzymają go pod strażą | 46 → 2, 68 → 3, 91 → 4, 113 → 5 | 5700–14000 | 14500–30000 |
| Wampir | Anioł | ciemność więzi światło | 28 → 2, 42 → 3, 56 → 4, 70 → 5 | 5700–14400 | 14500–30000 |

#### Zajazd

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Nomad | Dżinn | znaleźli dżinny na pustyni | 53 → 6, 80 → 9, 106 → 12, 133 → 15 | 2800–6900 | 7000–17500 |
| Balista | **Katapulta** | załoga balist pilnuje cięższych machin | 62 → 2, 93 → 3, 123 → 4, 154 → 5 | 2700–6800 | 7000–17000 |

#### Jaskinia

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Troglodyta | **Obserwator** | są ślepe, więc nie boją się wzroku obserwatorów | 87 → 6, 130 → 9, 173 → 12, 217 → 15 | 2000 | 5000 |
| Jadowity pomiot | Hydra | pilnują większego gada | 17 → 2, 26 → 3, 34 → 4, 42 → 5 | 3400–8400 | 8500–21000 |
| Czarny smok | **Demosmok** | smoki pilnują smoków | 8 → 1, 16 → 2, 23 → 3, 31 → 4 | 9900–25000 | 24500–30000 |

#### Lepianka

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Centaur | Minotaur | półludzie pilnują półludzi | 59 → 6, 88 → 9, 117 → 12, 147 → 15 | 2000–2600 | 5000–6500 |
| Ork | Behemot | plemię oswoiło behemota | 153 → 1, 305 → 2, 457 → 3, 610 → 4 | 2000–6100 | 5000–15000 |

#### Kościane leże

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Ogrzy mag | **Dziki zębacz** | oswoili dziką bestię | 64 → 2, 95 → 3, 127 → 4, 158 → 5 | 6500–16000 | 16000–30000 |
| Cyklop | **Gargantuan** | olbrzymy pilnują olbrzymów | 26 → 2, 39 → 3, 52 → 4, 64 → 5 | 5300–13000 | 13000–30000 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Meduza | Naga | wężowe kobiety pilnują nag | 64 → 4, 95 → 6, 127 → 8, 159 → 10 | 3300–8300 | 8500–20500 |
| Gobliński rycerz | **Mroczny czempion** | służą mrocznym rycerzom | 36 → 2, 54 → 3, 72 → 4, 90 → 5 | 5700–14100 | 14000–30000 |

#### Świątynia słońca

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mnich | Diabeł | zamknęli diabły w świętym miejscu | 41 → 2, 61 → 3, 81 → 4, 101 → 5 | 4400–10800 | 11000–27000 |

#### Wieża maga

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mag | **Zła czarownica** | uwięzili zbuntowaną czarownicę | 113 → 2, 169 → 3, 225 → 4, 281 → 5 | 4300–10700 | 10500–26500 |
| Gargulec | Smoczy golem | kamienne straże wieży pilnują golemów | 131 → 2, 196 → 3, 261 → 4, 326 → 5 | 5000–12400 | 12500–30000 |

#### Dom na wodzie

| Strażnicy | Nagroda | Dlaczego | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Pirat | **Syrena** | złowili syreny na morzu | 183 → 8, 274 → 12, 365 → 16, 456 → 20 | 2000–3200 | 5000–8000 |
| Żywiołak wody | **Potwór morski** | pilnują potwora z głębin | 83 → 2, 125 → 3, 166 → 4, 208 → 5 | 6100–15200 | 15000–30000 |

## Usługa: najem istot

Połowa chat z usługą (w jaskini 75%) sprzedaje grupę istot. Można odmówić. *„Gryf (4) za 3850 sztuk złota. Nająć?”*
Nająć można tylko **istoty podane w tabeli niżej**. Istoty będące nagrodą trzeba zdobyć w walce albo
dostać za misję. Dzięki temu najem i walka dają co innego, a nagroda z walki pozostaje rzadka.
Grupa to dokładnie tygodniowy przyrost z gry, a następna przychodzi 7 dni po zakupie (czarny smok 8 dni),
więc nie da się nająć więcej istot, niż przybywa w zwykłym siedlisku.
Cena to cena z gry i 10–30% więcej, w każdej chacie inaczej.

Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują istoty morskie.

| Istoty | W grupie | Cena | Następna grupa | Chata |
|---|---|---|---|---|
| Czarny smok | 1 | 8800–10400 sztuk złota i 4 siarki | 8 dni | Jaskinia |
| Cyklop | 3 | 2475–2925 sztuk złota | 7 dni | Kościane leże |
| Gobliński rycerz | 4 | 4400–5200 sztuk złota | 7 dni | Mroczna świątynia |
| Gryf | 4 | 3525–4150 sztuk złota | 7 dni | Skalna pustelnia |
| Ifrit | 4 | 3750–4425 sztuk złota | 7 dni | Obsydianowa skała |
| Jadowity pomiot | 3 | 3625–4300 sztuk złota | 7 dni | Jaskinia |
| Krzyżowiec | 5 | 3575–4225 sztuk złota | 7 dni | Dwór |
| Lodowy demon | 4 | 3750–4425 sztuk złota | 7 dni | Igloo |
| Mnich | 6 | 3625–4300 sztuk złota | 7 dni | Świątynia słońca |
| Ogrzy mag | 6 | 2300–2725 sztuk złota | 7 dni | Kościane leże |
| Osetnica | 6 | 3625–4300 sztuk złota | 7 dni | Wielki grzyb |
| Wampir | 3 | 3625–4300 sztuk złota | 7 dni | Dwór |
| Żywiołak wody | 6 | 2300–2725 sztuk złota | 7 dni | Dom na wodzie |
| Balista | 7 | 1475–1725 sztuk złota | 7 dni | Zajazd |
| Elf | 7 | 1475–1725 sztuk złota | 7 dni | Leśniczówka |
| Gargulec | 8 | 1400–1675 sztuk złota | 7 dni | Wieża maga |
| Harpia | 8 | 975–1150 sztuk złota | 7 dni | Skalna pustelnia |
| Mag | 8 | 1400–1675 sztuk złota | 7 dni | Wieża maga |
| Meduza | 6 | 1450–1725 sztuk złota | 7 dni | Mroczna świątynia |
| Nomad | 6 | 1000–1175 sztuk złota | 7 dni | Zajazd |
| Pikinier | 9 | 1475–1750 sztuk złota | 7 dni | Chałupa |
| Satyr | 8 | 1500–1775 sztuk złota | 7 dni | Wielki grzyb |
| Bandyta | 26 | 575–675 sztuk złota | 7 dni | Gospodarstwo |
| Berserker | 19 | 425–500 sztuk złota | 7 dni | Igloo |
| Centaur | 9 | 400–475 sztuk złota | 7 dni | Lepianka |
| Chochlik | 28 | 550–650 sztuk złota | 7 dni | Obsydianowa skała |
| Giermek | 21 | 600–700 sztuk złota | 7 dni | Dwór |
| Krasnolud | 18 | 550–650 sztuk złota | 7 dni | Skalna pustelnia |
| Kusznik | 16 | 575–675 sztuk złota | 7 dni | Leśniczówka |
| Leprekaun | 22 | 575–675 sztuk złota | 7 dni | Wielki grzyb |
| Niziołek | 23 | 550–650 sztuk złota | 7 dni | Gospodarstwo |
| Ork | 16 | 600–700 sztuk złota | 7 dni | Lepianka |
| Pirat | 24 | 575–675 sztuk złota | 7 dni | Dom na wodzie |
| Rusałka | 23 | 550–650 sztuk złota | 7 dni | Wielki grzyb |
| Szkielet | 25 | 600–725 sztuk złota | 7 dni | Rudera |
| Troglodyta | 19 | 575–700 sztuk złota | 7 dni | Jaskinia |
| Zombie | 15 | 575–675 sztuk złota | 7 dni | Rudera |

## Usługa: sklep z artefaktami

Co czwarta chata z usługą to sklep. Ma na półce trzy albo cztery losowe artefakty, sprzedawane po kolei:
następny widać dopiero po kupieniu poprzedniego. Towar się nie odnawia. Każdy zestaw ma szansę 1/3:

| Zestaw | Klasy artefaktów po kolei | Razem złota |
|---|---|---|
| Tani | przedmiot (750), skarb (1500), pomniejszy (3000) | 5250 |
| Średni | skarb (1500), pomniejszy (3000), główny (7000) | 11500 |
| Drogi | przedmiot (750), pomniejszy (3000), główny (7000), relikt (16000) | 26750 |

Do sklepów i nagród nie trafiają zwoje z zaklęciami ani Graal.

## Usługa: szkolenie

Co czwarta chata z usługą szkoli bohatera za złoto. Można odmówić, a następne szkolenie jest 7 dni po poprzednim.
Każda cena ma szansę 1/3:

| Złoto | Doświadczenie |
|---|---|
| 3000 | 2000 |
| 4500 | 3000 |
| 6000 | 4000 |

W jaskini najem trafia się częściej (75%), a sklep i szkolenie rzadziej.
