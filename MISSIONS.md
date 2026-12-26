# Chaty misji

Wszystko, co generator może wylosować w chacie misji na mapie. Liczby policzono z kodu
dla średniego poziomu trudności (1,0) i statystyk istot z gry. Nazwy istot, magii i artefaktów są takie jak w Jaskini Behemota.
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
- Gdy mapa ma powierzchnię i podziemia, w jaskiniach stoi jeszcze jedna chata, wspólna dla wszystkich.
- Wygląd chaty zależy od terenu, a wygląd decyduje, kto w niej siedzi. Liczy się miejsce, nie frakcja:
  chata pasuje do strażników, bo oni w niej mieszkają, a więźniowie mogą być skądkolwiek.

Gra ma 17 wyglądów: 16 na lądzie i 1 na wodzie. Generator używa wszystkich.
Nazwa terenu obejmuje obie jego odmiany z gry, np. trawę suchą i bujną.

| Wygląd | Teren | Strażnicy | Kogo można wygrać |
|---|---|---|---|
| Igloo | śnieg | Wilk, Lodowy demon | Biały tygrys, Diabeł |
| Wielki grzyb | trawa, bagno, ziemia, podziemia | Leprekaun, Rusałka, Satyr, Osetnica | Złoty golem, Czarodziejski smok, Jednorożec, Modliszka |
| Skalna pustelnia | wulkany, pustynia, trudny teren, podziemia | Gargulec, Harpia, Ptak gromu, Żywiołak ziemi | Żywiołak ziemi, Gryf, Feniks, Żywiołak powietrza |
| Obsydianowa skała | wulkany, ziemia, trudny teren, podziemia | Chochlik, Cerber, Ifrit | Cerber, Zmora, Dżinn, Żywiołak ognia |
| Gospodarstwo | trawa, ziemia | Bandyta, Niziołek | Chłop, Tytan |
| Leśniczówka | trawa, pustynia, ziemia | Kusznik | Elf, Balista |
| Chałupa | trawa, pustynia, ziemia | Giermek, Pikinier | Pikinier, Krzyżowiec |
| Rudera | trawa, trudny teren, ziemia | Zombie, Duch | Duch, Wampir |
| Dwór | trawa, ziemia | Wampir | Kościany smok |
| Warsztat | trawa, trudny teren, ziemia | Krasnolud, Złoty golem, Balista | Smoczy golem, Katapulta |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Troglodyta, Cyklop, Jadowity pomiot, Czarny smok | Obserwator, Gargantuan, Hydra, Demosmok |
| Lepianka | ziemia, trawa, pustynia | Centaur, Ork, Berserker | Minotaur, Ogrzy mag, Behemot |
| Kościane leże | wulkany, ziemia, podziemia | Szkielet, Troll | Kościany smok, Dziki zębacz |
| Mroczna świątynia | wulkany, ziemia, bagno, podziemia | Meduza, Gobliński rycerz | Naga, Czempion |
| Świątynia słońca | pustynia, trudny teren | Mnich, Krzyżowiec, Nomad | Anioł, Mroczny czempion, Mumia |
| Wieża maga | każdy teren | Mag, Dżinn | Zła czarownica, Ifrit |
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
| Złoto | 1 na 8 | 5000–40000 |
| Surowce | 1 na 8 | jeden rodzaj o wartości takiej jak złoto, 10–135 sztuk |
| Doświadczenie | 1 na 8 | 2000–25000, mniej więcej tyle, ile są warci strażnicy, a co najmniej 2000, 3000, 4000 albo 6000 zależnie od wielkości |
| Awans bohatera | 1 na 8 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Atak lub obrona | 1 na 8 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Punkty magii | 1 na 8 | jak wyżej; armia bez bohatera dostaje 3000 złota |

### Wielkość misji

Są cztery wielkości z szansą 30%, 30%, 30% i 10%, jak w skarbcach istot w Heroes III. Największa jest zwykle trzy razy większa od najmniejszej, tak samo nagroda. Siła istoty to pierwiastek z
*średnie obrażenia × atak × życie × obrona*, a strzelcy liczą się o 20% mocniej
(dziki zębacz nie strzela, choć tabela gry daje mu strzały).
Czarującym liczy się co najmniej tyle, ile wojownikom dającym tyle samo doświadczenia. Zdolności
specjalne, takie jak podwójny cios, nie są wliczone.

- Chata ma od jednej do czterech par: tyle, ilu strażników do niej pasuje. Nagrody **pogrubione** w tabelach to
  istoty, których nie ma w żadnym zamku. Gdy w chacie są różne, para z istotą z zamku wypada trzy razy rzadziej.
- Istota może być w kilku parach, jeśli to pasuje: dżinn pilnuje ifritów, a ifrit dżinnów. Każda para jest tylko w jednej chacie.
- Strażnicy i więźniowie mają widoczną wspólną cechę, podaną w tabelach. Frakcja nie ma znaczenia.
- Strażnicy są tego samego poziomu co więźniowie albo niższego, najwyżej o trzy, i wtedy jest ich dużo więcej.
- Strażnicy są razem co najmniej cztery razy silniejsi od nagrody, a przy różnicy
  dwóch poziomów trzy razy, trzech poziomów dwa razy.
- Poziom trudności zmienia liczbę strażników od 0,7 do 2 razy; nagroda w istotach się nie zmienia. Przy „Według gry” liczby są takie jak w tabelach.
- **Bandyci pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Najmniejsza misja daje więcej niż jedną porcję istot, żeby walka się opłacała; wyjątkiem są demosmok
i pary, w których strażnicy są o trzy poziomy słabsi.

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 istoty. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast istot
(od najmniejszej do największej misji).

#### Igloo

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wilk | Biały tygrys | drapieżniki ze śniegów | 145 → 6, 218 → 9, 290 → 12, 435 → 18 | 2000–6000 | 5000–15000 |
| Lodowy demon | Diabeł | demony: lodowy i ognisty | 29 → 2, 43 → 3, 57 → 4, 85 → 6 | 4600–13300 | 11500–33500 |

#### Wielki grzyb

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Leprekaun | Złoty golem | nie odchodzą od swojego złota | 210 → 6, 315 → 9, 420 → 12, 629 → 18 | 2000–6000 | 5000–15000 |
| Rusałka | Czarodziejski smok | baśniowe istoty ze skrzydłami motyla | 204 → 1, 408 → 2, 611 → 3, 815 → 4 | 2000–6000 | 5000–15000 |
| Satyr | Jednorożec | mieszkańcy zaczarowanego lasu | 78 → 6, 117 → 9, 156 → 12, 233 → 18 | 3000–9100 | 7500–22500 |
| Osetnica | **Modliszka** | roślina i owad | 37 → 2, 55 → 3, 73 → 4, 109 → 6 | 3900–11400 | 9500–28500 |

#### Skalna pustelnia

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Gargulec | **Żywiołak ziemi** | istoty z kamienia | 70 → 6, 105 → 9, 140 → 12, 209 → 18 | 2700–7900 | 6500–20000 |
| Harpia | Gryf | skrzydlate, z gniazd na skałach | 81 → 4, 121 → 6, 161 → 8, 241 → 12 | 3200–9400 | 8000–23500 |
| Ptak gromu | Feniks | wielkie ptaki: burzy i ognia | 13 → 2, 19 → 3, 25 → 4, 37 → 6 | 5300–15000 | 13000–37500 |
| Żywiołak ziemi | **Żywiołak powietrza** | żywiołaki: ziemi i powietrza | 16 → 6, 23 → 9, 31 → 12, 46 → 18 | 2000–6000 | 5000–15000 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Chochlik | Cerber | piekielna służba | 130 → 6, 195 → 9, 260 → 12, 390 → 18 | 2000–6000 | 5000–15000 |
| Cerber | Zmora | piekielne bestie | 90 → 4, 135 → 6, 180 → 8, 269 → 12 | 4000–11800 | 10000–29500 |
| Ifrit | Dżinn | duchy: ognia i powietrza | 17 → 6, 26 → 9, 34 → 12, 51 → 18 | 2700–8200 | 7000–20500 |
| Ifrit | **Żywiołak ognia** | istoty z ognia | 14 → 6, 21 → 9, 28 → 12, 41 → 18 | 2300–6600 | 5500–16500 |

#### Gospodarstwo

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Bandyta | **Chłop** | napadli na gospodarstwo i okradają chłopów | 232 → 72, 348 → 108, 464 → 144, 696 → 216 | 2000–6000 | 5000–15000 |
| Niziołek | Tytan | to Zabójcy olbrzymów: zadają większe obrażenia istotom 4 poziomu | 174 → 1, 348 → 2, 521 → 3, 695 → 4 | 2000–6000 | 5000–15000 |

#### Leśniczówka

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Kusznik | Elf | strzelcy | 62 → 6, 92 → 9, 123 → 12, 184 → 18 | 2000–6000 | 5000–15000 |
| Kusznik | Balista | kusza mała i wielka | 97 → 6, 146 → 9, 194 → 12, 291 → 18 | 2000–6000 | 5000–15000 |

#### Chałupa

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Giermek | Pikinier | żołnierze piechoty | 121 → 8, 182 → 12, 242 → 16, 363 → 24 | 2000–6000 | 5000–15000 |
| Pikinier | Krzyżowiec | piechurzy: lekki i ciężkozbrojny | 84 → 6, 126 → 9, 168 → 12, 251 → 18 | 2900–8800 | 7500–22000 |

#### Rudera

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Zombie | Duch | umarli bez spokoju | 43 → 8, 64 → 12, 85 → 16, 128 → 24 | 2000–6000 | 5000–15000 |
| Duch | Wampir | umarli, którzy straszą w starych domach | 80 → 2, 120 → 3, 160 → 4, 240 → 6 | 2600–7900 | 6500–20000 |

#### Dwór

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wampir | Kościany smok | najsilniejsi umarli | 30 → 2, 44 → 3, 59 → 4, 88 → 6 | 6200–18000 | 15500–40000 |

#### Warsztat

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Krasnolud | Smoczy golem | kowale i golem, którego wykuli | 113 → 1, 226 → 2, 339 → 3, 452 → 4 | 2000–6000 | 5000–15000 |
| Złoty golem | Smoczy golem | golemy | 58 → 2, 86 → 3, 115 → 4, 172 → 6 | 3200–9600 | 8000–24000 |
| Balista | **Katapulta** | machiny oblężnicze | 62 → 2, 93 → 3, 123 → 4, 185 → 6 | 2700–8100 | 7000–20500 |

#### Jaskinia

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Troglodyta | **Obserwator** | żyją pod ziemią | 87 → 6, 130 → 9, 173 → 12, 260 → 18 | 2000–6000 | 5000–15000 |
| Cyklop | **Gargantuan** | olbrzymy | 26 → 2, 39 → 3, 52 → 4, 77 → 6 | 5300–15600 | 13000–39000 |
| Jadowity pomiot | Hydra | jadowite gady | 17 → 2, 26 → 3, 34 → 4, 51 → 6 | 3400–10300 | 8500–25500 |
| Czarny smok | **Demosmok** | smoki | 8 → 1, 16 → 2, 23 → 3, 31 → 4 | 9900–25000 | 24500–40000 |

#### Lepianka

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Centaur | Minotaur | półludzie, półzwierzęta | 59 → 6, 88 → 9, 117 → 12, 176 → 18 | 2000–6000 | 5000–15000 |
| Ork | Ogrzy mag | orkowie i ogry | 125 → 4, 187 → 6, 249 → 8, 373 → 12 | 2000–6000 | 5000–15000 |
| Berserker | Behemot | dzicy wojownicy i ich bestia | 136 → 1, 271 → 2, 407 → 3, 542 → 4 | 2000–6000 | 5000–15000 |

#### Kościane leże

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Szkielet | Kościany smok | ożywione kości | 178 → 1, 356 → 2, 533 → 3, 711 → 4 | 2000–6000 | 5000–15000 |
| Troll | **Dziki zębacz** | żarłoczne bestie | 92 → 2, 138 → 3, 184 → 4, 276 → 6 | 5000–14900 | 12500–37500 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Meduza | Naga | kobiety-węże | 64 → 4, 95 → 6, 127 → 8, 190 → 12 | 3300–9900 | 8500–24500 |
| Gobliński rycerz | Czempion | konni rycerze: zły i dobry | 23 → 4, 34 → 6, 45 → 8, 68 → 12 | 3600–10700 | 9000–26500 |

#### Świątynia słońca

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mnich | Anioł | słudzy nieba | 43 → 2, 64 → 3, 86 → 4, 128 → 6 | 4600–13700 | 11500–34000 |
| Krzyżowiec | **Mroczny czempion** | rycerze: światła i ciemności | 66 → 2, 99 → 3, 131 → 4, 197 → 6 | 8200–24400 | 20500–40000 |
| Nomad | **Mumia** | ludzie pustyni i ich grobowce | 27 → 8, 40 → 12, 53 → 16, 79 → 24 | 2000–6000 | 5000–15000 |

#### Wieża maga

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mag | **Zła czarownica** | czarodzieje | 113 → 2, 169 → 3, 225 → 4, 337 → 6 | 4300–12800 | 10500–32000 |
| Dżinn | Ifrit | duchy: powietrza i ognia | 23 → 4, 35 → 6, 46 → 8, 69 → 12 | 2400–7200 | 6000–18000 |

#### Dom na wodzie

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Pirat | **Syrena** | złowili syreny na morzu | 183 → 8, 274 → 12, 365 → 16, 547 → 24 | 2000–6000 | 5000–15000 |
| Żywiołak wody | **Potwór morski** | mieszkańcy głębin | 83 → 2, 125 → 3, 166 → 4, 249 → 6 | 6100–18200 | 15000–40000 |

## Usługa: najem istot

Połowa chat z usługą (w jaskini 75%) sprzedaje grupę istot. Można odmówić. *„Gryf (4) za 3850 sztuk złota. Nająć?”*
Nająć można tylko **istoty podane w tabeli niżej**. Istoty będące nagrodą w tej samej chacie trzeba zdobyć w walce albo
dostać za misję. Dzięki temu najem i walka dają co innego, a nagroda z walki pozostaje rzadka.
Grupa to dokładnie tygodniowy przyrost z gry, a następna przychodzi 7 dni po zakupie (czarny smok 8 dni),
więc nie da się nająć więcej istot, niż przybywa w zwykłym siedlisku.
Cena to cena z gry i 10–30% więcej, w każdej chacie inaczej.

Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują istoty morskie.

| Istoty | W grupie | Cena | Następna grupa | Chata |
|---|---|---|---|---|
| Czarny smok | 1 | 8800–10400 sztuk złota i 4 siarki | 8 dni | Jaskinia |
| Ptak gromu | 3 | 5950–7025 sztuk złota i 6 rtęci | 7 dni | Skalna pustelnia |
| Cyklop | 3 | 2475–2925 sztuk złota | 7 dni | Jaskinia |
| Dżinn | 6 | 3625–4300 sztuk złota | 7 dni | Wieża maga |
| Gobliński rycerz | 4 | 4400–5200 sztuk złota | 7 dni | Mroczna świątynia |
| Ifrit | 4 | 3750–4425 sztuk złota | 7 dni | Obsydianowa skała |
| Jadowity pomiot | 3 | 3625–4300 sztuk złota | 7 dni | Jaskinia |
| Krzyżowiec | 5 | 3575–4225 sztuk złota | 7 dni | Świątynia słońca |
| Lodowy demon | 4 | 3750–4425 sztuk złota | 7 dni | Igloo |
| Mnich | 6 | 3625–4300 sztuk złota | 7 dni | Świątynia słońca |
| Osetnica | 6 | 3625–4300 sztuk złota | 7 dni | Wielki grzyb |
| Wampir | 3 | 3625–4300 sztuk złota | 7 dni | Dwór |
| Żywiołak wody | 6 | 2300–2725 sztuk złota | 7 dni | Dom na wodzie |
| Balista | 7 | 1475–1725 sztuk złota | 7 dni | Warsztat |
| Gargulec | 8 | 1400–1675 sztuk złota | 7 dni | Skalna pustelnia |
| Harpia | 8 | 975–1150 sztuk złota | 7 dni | Skalna pustelnia |
| Mag | 8 | 1400–1675 sztuk złota | 7 dni | Wieża maga |
| Meduza | 6 | 1450–1725 sztuk złota | 7 dni | Mroczna świątynia |
| Nomad | 6 | 1000–1175 sztuk złota | 7 dni | Świątynia słońca |
| Satyr | 8 | 1500–1775 sztuk złota | 7 dni | Wielki grzyb |
| Troll | 6 | 1525–1800 sztuk złota | 7 dni | Kościane leże |
| Złoty golem | 6 | 1575–1875 sztuk złota | 7 dni | Warsztat |
| Bandyta | 26 | 575–675 sztuk złota | 7 dni | Gospodarstwo |
| Berserker | 19 | 425–500 sztuk złota | 7 dni | Lepianka |
| Centaur | 9 | 400–475 sztuk złota | 7 dni | Lepianka |
| Chochlik | 28 | 550–650 sztuk złota | 7 dni | Obsydianowa skała |
| Giermek | 21 | 600–700 sztuk złota | 7 dni | Chałupa |
| Krasnolud | 18 | 550–650 sztuk złota | 7 dni | Warsztat |
| Kusznik | 16 | 575–675 sztuk złota | 7 dni | Leśniczówka |
| Leprekaun | 22 | 575–675 sztuk złota | 7 dni | Wielki grzyb |
| Niziołek | 23 | 550–650 sztuk złota | 7 dni | Gospodarstwo |
| Ork | 16 | 600–700 sztuk złota | 7 dni | Lepianka |
| Pirat | 24 | 575–675 sztuk złota | 7 dni | Dom na wodzie |
| Rusałka | 23 | 550–650 sztuk złota | 7 dni | Wielki grzyb |
| Szkielet | 25 | 600–725 sztuk złota | 7 dni | Kościane leże |
| Troglodyta | 19 | 575–700 sztuk złota | 7 dni | Jaskinia |
| Wilk | 15 | 600–700 sztuk złota | 7 dni | Igloo |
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

Co czwarta chata z usługą szkoli bohatera za złoto. Można odmówić i wrócić później. Szkolenie odbywa się **tylko raz**, a potem chata jest pusta, żeby bohater nie rósł bez końca.
Każda cena ma szansę 1/3:

| Złoto | Doświadczenie |
|---|---|
| 3000 | 2000 |
| 4500 | 3000 |
| 6000 | 4000 |

W jaskini najem trafia się częściej (75%), a sklep i szkolenie rzadziej.
