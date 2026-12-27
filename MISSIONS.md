# Chaty misji

Wszystko, co generator może wylosować w chacie misji na mapie. Liczby policzono z kodu
dla średniego poziomu trudności (1,0) i statystyk istot z gry. Nazwy istot, magii i artefaktów są takie jak w Jaskini Behemota.
Wyjątki: wyglądy chat w pierwszej tabeli i „relikt” (najsilniejsze artefakty) to nazwy opisowe.

## Kiedy pojawia się chata misji

- Opcja **Chaty misji** je włącza, wyłącza albo losuje. Niżej wybiera się, co może być w chatach
  (walka, polowanie, przyprowadzenie istot, najem, danina, dostawa, zaginiony artefakt, sklep, poziom bohatera, nauka) i jakie mogą być nagrody.
- Na każdego gracza przypada tyle samo chat na lądzie: jedna na małej i średniej mapie, do dwóch na dużej
  i do trzech na bardzo dużej. Gdy brakuje miejsca albo możliwości do wyboru, jest ich mniej.
- Chaty jednego gracza **nie powtarzają misji ani nagrody**. U różnych graczy mogą być takie same.
- Stoją w neutralnych strefach najbliżej gracza, a gdy ich nie ma, w jego własnej.
- **65%** chat to misja z jednorazową nagrodą, **35%** to usługa (najem, sklep albo nauka).
- Na większym morzu może stanąć jedna wspólna chata misji na wodzie: pół na pół misja albo najem.
- Gdy mapa ma powierzchnię i podziemia, w jaskiniach stoi jeszcze jedna chata, wspólna dla wszystkich.
- Wygląd chaty zależy od terenu, a wygląd decyduje, kto w niej siedzi. Liczy się miejsce, nie frakcja:
  chata pasuje do strażników, bo oni w niej mieszkają, a więźniowie mogą być skądkolwiek.
  Dzikie zwierzęta siedzą w jaskini i na skałach, a nie w domach.

Gra ma 17 wyglądów: 16 na lądzie i 1 na wodzie. Generator używa wszystkich.
Nazwa terenu obejmuje obie jego odmiany z gry, np. trawę suchą i bujną.

| Wygląd | Teren | Strażnicy | Kogo można wygrać |
|---|---|---|---|
| Igloo | śnieg | Berserker, Żywiołak wody, Lodowy demon | Biały tygrys, Żywiołak ognia, Behemot |
| Wielki grzyb | trawa, bagno, ziemia, podziemia | Troglodyta, Elf, Osetnica | Obserwator, Jadowity pomiot, Modliszka |
| Skalna pustelnia | wulkany, pustynia, trudny teren, podziemia | Harpia, Żywiołak ziemi, Ptak gromu | Gryf, Żywiołak powietrza, Feniks |
| Obsydianowa skała | wulkany, ziemia, trudny teren, podziemia | Chochlik, Żywiołak ognia, Ifrit | Rusałka, Żywiołak wody, Dżinn |
| Gospodarstwo | trawa, ziemia | Chłop, Niziołek | Wampir, Tytan |
| Leśniczówka | trawa, pustynia, ziemia | Berserker, Elf | Wilk, Troll |
| Chałupa | trawa, pustynia, ziemia | Bandyta, Kusznik, Nomad | Chłop, Jednorożec, Zmora |
| Rudera | trawa, trudny teren, ziemia | Zombie, Duch | Pikinier, Mnich |
| Dwór | trawa, ziemia | Gargulec, Wampir | Krzyżowiec, Anioł |
| Warsztat | trawa, trudny teren, ziemia | Leprekaun, Krasnolud, Balista | Złoty golem, Smoczy golem, Katapulta |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Biały tygrys, Cyklop, Czarny smok | Dziki zębacz, Gargantuan, Demosmok |
| Lepianka | ziemia, trawa, pustynia | Ork, Centaur, Ogrzy mag | Cyklop, Minotaur, Czarodziejski smok |
| Kościane leże | wulkany, ziemia, podziemia | Szkielet, Wilk, Kościany smok | Giermek, Cerber, Hydra |
| Mroczna świątynia | wulkany, ziemia, bagno, podziemia | Mumia, Meduza, Gobliński rycerz | Satyr, Naga, Czempion |
| Świątynia słońca | pustynia, trudny teren | Krzyżowiec, Mnich, Tytan | Mroczny czempion, Diabeł, Czarny smok |
| Wieża maga | każdy teren | Mag, Żywiołak powietrza, Dżinn | Zła czarownica, Żywiołak ziemi, Ifrit |
| Dom na wodzie | morze | Pirat, Żywiołak wody | Syrena, Potwór morski |

## Rodzaje misji

| Misja | Szansa | Co trzeba zrobić |
|---|---|---|
| Walka w chacie | 43% | pokonać strażników w środku |
| Polowanie | 13% | pokonać bandę istot 2 lub 3 poziomu, która stoi w okolicy chaty, np. 70 obserwatorów |
| Przyprowadź istoty | 13% | przyprowadzić z bohaterem istoty, które mają siedlisko na tej mapie: przyrost 6–9 tygodni dla 1 poziomu, 4–7 dla 2, 3–5 dla 3 |
| Zaginiony artefakt | 13% | znaleźć w okolicy chaty artefakt (skarb albo pomniejszy), którego pilnują potwory, i przynieść go z bohaterem; warte 12000–20000 złota |
| Danina | 4% | oddać 10000–25000 złota |
| Dostawa | 9% | oddać 40–80 drewna lub rudy albo 20–40 innego surowca |
| Próba doświadczenia | 4% | wrócić z bohaterem na podanym poziomie lub wyższym: do 16, ale nigdy więcej, niż da się zdobyć na tej mapie (niżej) |

Szanse dotyczą chat na lądzie; w chacie na wodzie misją jest zawsze walka. Gdy dla wylosowanego
polowania nie ma miejsca, chata losuje inną misję. Gdy na mapie nie ma pasujących siedlisk albo
gra się jednym bohaterem, nie ma tej misji. Szanse zmieniają się, gdy część misji wyłączysz.

Chata od razu mówi, czego chce i co da: *„Przyprowadź z bohaterem: Elf (35). Nagroda: 13500 sztuk złota.”*
Każdą misję można wykonać raz.

### Jaki poziom bohatera

Chaty i bramy żądają najwyżej takiego poziomu, do jakiego wystarczy doświadczenia z potworów. Generator:

- sumuje najsłabsze armie losowych potworów, do których gracz dojdzie bez przechodzenia przez bramy pytające o poziom;
- dzieli to między graczy, którzy mają do nich dostęp;
- bierze jedną trzecią, bo na najwyższej trudności gra daje trzy razy mniej doświadczenia za każdego potwora
  (na kolejnych trudnościach dzieli je przez 2/3, 1, 1,5, 2 i 3).

Doświadczenie z chat, puszek i skrzyń nie jest wliczane, więc zostaje zapas. Progi z gry: poziom 5 to 4600 doświadczenia, 8 to 10300,
10 to 16000, 12 to 24100, a 14 to 35500.

### Nagrody za zadania

Dotyczą wszystkich misji poza walką w chacie. Każda ma równą szansę (1 na 10):

- **Istoty** 3 lub 4 poziomu, których pilnują w tej chacie, trzy razy częściej te spoza zamków. Nie ma ich w chatach ze słabszymi więźniami.
- **Artefakt**: główny, a przy misji wartej co najmniej 16000 złota relikt.
- **Złoto**: 8000–40000 (nie ma go, gdy chata sama chce złota).
- **Surowce**: jeden rodzaj o tej samej wartości, 20–135 sztuk (nie ma ich, gdy chata sama chce surowca).
- **Doświadczenie**: 8000–25000.
- **Awans bohatera**, **atak**, **obrona** albo **punkty magii**: patrz niżej.
- **Wybór**: złoto jak wyżej albo trzy czwarte tej liczby w doświadczeniu (nie ma go, gdy chata sama chce złota).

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
2. Po wygranej dostajesz nagrodę, a gra mówi, jaką. Po przegranej lub ucieczce możesz spróbować jeszcze raz.
3. Potem chata jest pusta: *„Wnętrze jest puste. Strażnicy zostali już pokonani.”*

### Co można dostać

| Nagroda | Szansa | Ile |
|---|---|---|
| Istoty | 1 na 10 | istoty z tej samej pary, tabele niżej |
| Artefakt | 1 na 10 | pomniejszy, przy strażnikach wartych ponad 2000 doświadczenia główny, a ponad 8000 relikt |
| Złoto | 1 na 10 | 5000–40000 |
| Surowce | 1 na 10 | jeden rodzaj o wartości takiej jak złoto, 10–135 sztuk |
| Doświadczenie | 1 na 10 | 2000–25000, mniej więcej tyle, ile są warci strażnicy, a co najmniej 2000, 3000, 4000 albo 6000 zależnie od wielkości; armia bez bohatera dostaje 3000 złota |
| Awans bohatera | 1 na 10 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Atak | 1 na 10 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Obrona | 1 na 10 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Punkty magii | 1 na 10 | jak wyżej; armia bez bohatera dostaje 3000 złota |
| Wybór | 1 na 10 | 5000–40000 złota albo trzy czwarte tej liczby w doświadczeniu, najwyżej 20000; armia bez bohatera dostaje złoto |

### Wielkość misji

Są cztery wielkości z szansą 30%, 30%, 30% i 10%, jak w skarbcach istot w Heroes III. Największa jest zwykle trzy razy większa od najmniejszej, tak samo nagroda. Siła istoty to pierwiastek z
*średnie obrażenia × atak × życie × obrona*, a strzelcy liczą się o 20% mocniej
(dziki zębacz nie strzela, choć tabela gry daje mu strzały).
Czarującym liczy się co najmniej tyle, ile wojownikom dającym tyle samo doświadczenia. Zdolności
specjalne, takie jak podwójny cios, nie są wliczone.

- Chata ma od dwóch do czterech par: tyle, ilu strażników do niej pasuje. Nagrody **pogrubione** w tabelach to
  istoty, których nie ma w żadnym zamku. Gdy w chacie są różne, para z istotą z zamku wypada trzy razy rzadziej.
- Każdej istoty pilnuje tylko jeden rodzaj strażników, ale strażnik może pilnować kilku, każdej w innej chacie: żywiołak wody trzyma
  żywiołaki ognia i potwory morskie. Każda para jest tylko w jednej chacie.
- Nikt nie pilnuje swoich. Więzień jest wrogiem, rywalem albo przeciwieństwem strażnika (ogień i woda, piekło i niebo,
  orkowie i elfy) albo jego zdobyczą. Na Domu na wodzie są mieszkańcy morza.
- Słabszy pilnuje silniejszego, najwyżej o trzy poziomy, i wtedy strażników jest dużo więcej. Nikt nie pilnuje
  istoty niższego poziomu. Pary bandytów i chłopów nie ma, gdy na mapie stoi siedlisko chłopów. Równi pilnują się
  tylko tam, gdzie to para przeciwieństw albo rywali, jak żywiołaki, dżinny i ifryty
  albo mumia i satyr.
- Nikt nie jest w tej samej chacie raz strażnikiem, a raz więźniem.
- Strażnicy są razem 3 razy silniejsi od nagrody, tak samo w każdej chacie. W skarbcach Heroes III jest to od 1,7 do 3,5 raza.
- Siła potworów zmienia liczbę strażników od 0,7 do 2 razy; nagroda w istotach się nie zmienia. Przy „Domyślnej” liczby są takie jak w tabelach.

### Wszystkie pary

Najmniejsza misja daje więcej niż jedną porcję istot, żeby walka się opłacała; wyjątkiem są demosmok
i pary, w których strażnicy są o trzy poziomy słabsi.

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 istoty. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast istot
(od najmniejszej do największej misji).

#### Igloo

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Berserker | Biały tygrys | łowcy z północy i ich zdobycz | 82 → 6, 123 → 9, 163 → 12, 245 → 18 | 2000–6000 | 5000–15000 |
| Żywiołak wody | **Żywiołak ognia** | woda i ogień | 21 → 6, 31 → 9, 42 → 12, 62 → 18 | 2000–6000 | 5000–15000 |
| Lodowy demon | Behemot | mróz i włochata bestia | 29 → 2, 43 → 3, 57 → 4, 86 → 6 | 4600–13500 | 11500–34000 |

#### Wielki grzyb

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Troglodyta | **Obserwator** | mieszkańcy podziemi: ślepi i wszystkowidzący | 65 → 6, 98 → 9, 130 → 12, 195 → 18 | 2000–6000 | 5000–15000 |
| Elf | Jadowity pomiot | leśni łucznicy i szkodnik, który zatruwa las | 55 → 2, 83 → 3, 110 → 4, 165 → 6 | 2400–7100 | 6000–17500 |
| Osetnica | **Modliszka** | roślina, która łapie owady | 28 → 2, 41 → 3, 55 → 4, 82 → 6 | 2900–8600 | 7500–21500 |

#### Skalna pustelnia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Harpia | Gryf | skrzydlaci rywale z gniazd na skałach | 61 → 4, 91 → 6, 121 → 8, 181 → 12 | 2400–7100 | 6000–17500 |
| Żywiołak ziemi | **Żywiołak powietrza** | kamień i wiatr | 12 → 6, 17 → 9, 23 → 12, 34 → 18 | 2000–6000 | 5000–15000 |
| Ptak gromu | Feniks | wielkie ptaki: burzy i ognia | 10 → 2, 14 → 3, 19 → 4, 28 → 6 | 4100–11400 | 10000–28500 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Chochlik | Rusałka | małe i skrzydlate: złe i dobre | 138 → 46, 207 → 69, 276 → 92, 414 → 138 | 2000–6000 | 5000–15000 |
| Żywiołak ognia | **Żywiołak wody** | ogień i woda | 16 → 6, 24 → 9, 32 → 12, 48 → 18 | 2000–6000 | 5000–15000 |
| Ifrit | Dżinn | duchy: ognia i powietrza | 13 → 6, 20 → 9, 26 → 12, 39 → 18 | 2100–6300 | 5000–15500 |

#### Gospodarstwo

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Chłop | Wampir | chłopi z widłami i wampir | 187 → 2, 280 → 3, 373 → 4, 559 → 6 | 2000–6000 | 5000–15000 |
| Niziołek | Tytan | mali zabójcy olbrzymów i olbrzym | 261 → 1, 521 → 2, 781 → 3, 1042 → 4 | 2000–7300 | 5000–18000 |

#### Leśniczówka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Berserker | Wilk | łowcy i wilk | 68 → 30, 102 → 45, 136 → 60, 203 → 90 | 2000–6000 | 5000–15000 |
| Elf | **Troll** | leśni wrogowie: elfy i trolle | 37 → 6, 56 → 9, 74 → 12, 111 → 18 | 2000–6000 | 5000–15000 |

#### Chałupa

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Bandyta | **Chłop** | kryjówka bandytów i porwani chłopi | 174 → 72, 261 → 108, 348 → 144, 522 → 216 | 2000–6000 | 5000–15000 |
| Kusznik | Jednorożec | łowcy i zwierz z baśni | 144 → 4, 216 → 6, 288 → 8, 432 → 12 | 2000–6000 | 5000–15000 |
| Nomad | Zmora | jeźdźcy z pustyni i ognisty rumak | 45 → 4, 67 → 6, 89 → 8, 134 → 12 | 2300–7000 | 6000–17500 |

#### Rudera

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Zombie | Pikinier | umarli i żywi | 60 → 8, 90 → 12, 119 → 16, 179 → 24 | 2000–6000 | 5000–15000 |
| Duch | Mnich | duch i kapłan | 119 → 6, 178 → 9, 237 → 12, 355 → 18 | 3900–11700 | 10000–29500 |

#### Dwór

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Gargulec | Krzyżowiec | kamienne potwory i święty rycerz | 75 → 6, 113 → 9, 150 → 12, 225 → 18 | 2800–8600 | 7000–21500 |
| Wampir | Anioł | ciemność i światło | 21 → 2, 32 → 3, 42 → 4, 63 → 6 | 4300–12900 | 11000–32500 |

#### Warsztat

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Leprekaun | Złoty golem | rzemieślnicy, którzy kochają złoto | 158 → 6, 236 → 9, 315 → 12, 472 → 18 | 2000–6000 | 5000–15000 |
| Krasnolud | Smoczy golem | kowale i golem, którego wykuli | 170 → 1, 339 → 2, 509 → 3, 678 → 4 | 2000–6000 | 5000–15000 |
| Balista | **Katapulta** | machiny oblężnicze dwóch stron | 62 → 2, 93 → 3, 123 → 4, 185 → 6 | 2700–8100 | 7000–20500 |

#### Jaskinia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Biały tygrys | **Dziki zębacz** | drapieżniki, które walczą o legowisko | 97 → 2, 145 → 3, 193 → 4, 290 → 6 | 5100–15400 | 13000–38500 |
| Cyklop | **Gargantuan** | dwaj olbrzymi | 20 → 2, 29 → 3, 39 → 4, 58 → 6 | 4100–11800 | 10000–29500 |
| Czarny smok | **Demosmok** | rywale wśród smoków | 6 → 1, 12 → 2, 17 → 3, 23 → 4 | 7400–25000 | 18500–40000 |

#### Lepianka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Ork | Cyklop | plemię i złapany olbrzym | 125 → 2, 188 → 3, 250 → 4, 375 → 6 | 2000–6000 | 5000–15000 |
| Centaur | Minotaur | pół konie i pół byki | 44 → 6, 66 → 9, 88 → 12, 132 → 18 | 2000–6000 | 5000–15000 |
| Ogrzy mag | Czarodziejski smok | szaman i smok pełen magii | 33 → 2, 50 → 3, 66 → 4, 99 → 6 | 3300–10000 | 8500–25000 |

#### Kościane leże

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Szkielet | Giermek | kości dawnych wojowników i młody wojownik | 151 → 42, 227 → 63, 302 → 84, 453 → 126 | 2000–6000 | 5000–15000 |
| Wilk | Cerber | wataha i trójgłowy pies, które ciągną do kości | 64 → 6, 96 → 9, 128 → 12, 192 → 18 | 2000–6000 | 5000–15000 |
| Kościany smok | Hydra | wielkie gady: martwy i żywy | 5 → 2, 8 → 3, 10 → 4, 15 → 6 | 3100–9300 | 8000–23500 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mumia | **Satyr** | umarli z grobowców i ten, kto kocha życie | 25 → 8, 37 → 12, 50 → 16, 74 → 24 | 2000–6000 | 5000–15000 |
| Meduza | Naga | rywalki: kobiety-węże | 48 → 4, 72 → 6, 95 → 8, 143 → 12 | 2500–7400 | 6000–18500 |
| Gobliński rycerz | Czempion | rycerze: czarny i lśniący | 17 → 4, 26 → 6, 34 → 8, 51 → 12 | 2700–8000 | 6500–20000 |

#### Świątynia słońca

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Krzyżowiec | **Mroczny czempion** | rycerze: światła i ciemności | 50 → 2, 74 → 3, 99 → 4, 148 → 6 | 6200–18400 | 15500–40000 |
| Mnich | Diabeł | niebo i piekło | 31 → 2, 46 → 3, 61 → 4, 91 → 6 | 3300–9700 | 8500–24500 |
| Tytan | Czarny smok | odwieczni wrogowie | 13 → 2, 19 → 3, 25 → 4, 37 → 6 | 8000–22800 | 20000–40000 |

#### Wieża maga

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mag | **Zła czarownica** | magia dobra i zła | 113 → 2, 169 → 3, 225 → 4, 337 → 6 | 4300–12800 | 10500–32000 |
| Żywiołak powietrza | **Żywiołak ziemi** | wiatr i kamień | 29 → 6, 43 → 9, 58 → 12, 86 → 18 | 2100–6400 | 5500–16000 |
| Dżinn | Ifrit | duchy: powietrza i ognia | 18 → 4, 26 → 6, 35 → 8, 52 → 12 | 2000–6000 | 5000–15000 |

#### Dom na wodzie

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Pirat | **Syrena** | złowili syreny na morzu | 137 → 8, 206 → 12, 274 → 16, 411 → 24 | 2000–6000 | 5000–15000 |
| Żywiołak wody | **Potwór morski** | mieszkańcy głębin | 63 → 2, 94 → 3, 125 → 4, 187 → 6 | 4600–13700 | 11500–34000 |

## Usługa: najem istot

Połowa chat z usługą (w jaskini trzy czwarte) sprzedaje grupę istot, tylko raz. Można odmówić i wrócić później. *„Cyklop (6) za 4500 sztuk złota. Tylko raz. Nająć?”*
Nająć można tylko **istoty podane w tabeli niżej**. To strażnicy chat: mają na mapach własne siedliska, więc chata daje tylko jedną grupę.
Więźniów trzeba zdobyć w walce albo dostać za misję.

Wyjątkiem są **demosmok, potwór morski i syrena**. Gra nie ma dla nich siedlisk, więc w chacie można je kupować stale.
Następna grupa przychodzi po tylu dniach od zakupu, ile podaje tabela, nie szybciej niż w siedliskach poza miastem:
tam przybywa w tydzień połowa przyrostu z miasta (4 harpie zamiast 8, 1 behemot zamiast 2).

Wielkość jednorazowej grupy jest losowa: to przyrost z gry z 3–5 tygodni dla 1 poziomu, 2–4 dla 2 i 1,5–3 dla 3 i 4,
po zwykłej cenie z gry za sztukę. Im większa grupa, tym więcej się płaci.
Demosmok kosztuje dwa razy tyle co czarny smok, bo jest prawie dwa razy silniejszy. Potwór morski (4000) i syrena (175 za sztukę) są droższe
niż w plikach gry (2750 i 110), bo tam płaci się za nie o wiele mniej niż za istoty o podobnej sile.
Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują istoty morskie.

| Istoty | W grupie | Cena | Kiedy | Chata |
|---|---|---|---|---|
| Czarny smok | 2–3 | 16000–24000 sztuk złota i 8–12 siarki | raz | Jaskinia |
| Demosmok | 1 | 16000 sztuk złota i 8 siarki | co 28 dni | Jaskinia |
| Kościany smok | 3–6 | 12000–24000 sztuk złota i 6–12 kryształów | raz | Kościane leże |
| Potwór morski | 1 | 4000 sztuk złota | co 7 dni | Dom na wodzie |
| Ptak gromu | 5–9 | 9000–16200 sztuk złota i 10–18 rtęci | raz | Skalna pustelnia |
| Tytan | 3–6 | 12000–24000 sztuk złota i 6–12 klejnotów | raz | Świątynia słońca |
| Cyklop | 5–9 | 3750–6750 sztuk złota | raz | Jaskinia |
| Dżinn | 9–18 | 4950–9900 sztuk złota | raz | Wieża maga |
| Gobliński rycerz | 6–12 | 6000–12000 sztuk złota | raz | Mroczna świątynia |
| Ifrit | 6–12 | 5100–10200 sztuk złota | raz | Obsydianowa skała |
| Krzyżowiec | 8–15 | 5200–9750 sztuk złota | raz | Świątynia słońca |
| Lodowy demon | 6–12 | 5100–10200 sztuk złota | raz | Igloo |
| Mnich | 9–18 | 4950–9900 sztuk złota | raz | Świątynia słońca |
| Ogrzy mag | 9–18 | 3150–6300 sztuk złota | raz | Lepianka |
| Osetnica | 9–18 | 4950–9900 sztuk złota | raz | Wielki grzyb |
| Wampir | 5–9 | 5500–9900 sztuk złota | raz | Dwór |
| Żywiołak ognia | 9–18 | 3150–6300 sztuk złota | raz | Obsydianowa skała |
| Żywiołak powietrza | 9–18 | 3150–6300 sztuk złota | raz | Wieża maga |
| Żywiołak wody | 9–18 | 3150–6300 sztuk złota | raz | Igloo, Dom na wodzie |
| Żywiołak ziemi | 9–18 | 3400–6750 sztuk złota | raz | Skalna pustelnia |
| Balista | 14–28 | 2650–5300 sztuk złota | raz | Warsztat |
| Biały tygrys | 12–24 | 2650–5300 sztuk złota | raz | Jaskinia |
| Duch | 18–36 | 2500–5050 sztuk złota | raz | Rudera |
| Elf | 14–28 | 2650–5300 sztuk złota | raz | Wielki grzyb, Leśniczówka |
| Gargulec | 16–32 | 2550–5100 sztuk złota | raz | Dwór |
| Harpia | 16–32 | 1750–3500 sztuk złota | raz | Skalna pustelnia |
| Mag | 16–32 | 2550–5100 sztuk złota | raz | Wieża maga |
| Meduza | 12–24 | 2650–5300 sztuk złota | raz | Mroczna świątynia |
| Mumia | 16–32 | 2700–5450 sztuk złota | raz | Mroczna świątynia |
| Nomad | 12–24 | 1800–3600 sztuk złota | raz | Chałupa |
| Syrena | 4 | 700 sztuk złota | co 7 dni | Dom na wodzie |
| Bandyta | 78–130 | 1550–2600 sztuk złota | raz | Chałupa |
| Berserker | 57–95 | 1150–1900 sztuk złota | raz | Igloo, Leśniczówka |
| Centaur | 27–45 | 1100–1800 sztuk złota | raz | Lepianka |
| Chochlik | 84–140 | 1500–2500 sztuk złota | raz | Obsydianowa skała |
| Chłop | 108–180 | 1600–2700 sztuk złota | raz | Gospodarstwo |
| Krasnolud | 54–90 | 1500–2500 sztuk złota | raz | Warsztat |
| Kusznik | 48–80 | 1550–2550 sztuk złota | raz | Chałupa |
| Leprekaun | 66–110 | 1600–2650 sztuk złota | raz | Warsztat |
| Niziołek | 69–115 | 1500–2550 sztuk złota | raz | Gospodarstwo |
| Ork | 48–80 | 1650–2700 sztuk złota | raz | Lepianka |
| Pirat | 72–120 | 1600–2650 sztuk złota | raz | Dom na wodzie |
| Szkielet | 75–125 | 1650–2750 sztuk złota | raz | Kościane leże |
| Troglodyta | 57–95 | 1600–2650 sztuk złota | raz | Wielki grzyb |
| Wilk | 45–75 | 1600–2700 sztuk złota | raz | Kościane leże |
| Zombie | 45–75 | 1600–2600 sztuk złota | raz | Rudera |

## Usługa: sklep z artefaktami

Sklepem jest co czwarta chata z usługą (w jaskini co ósma). Sklep ma na półce trzy albo cztery losowe artefakty, sprzedawane po kolei:
następny widać dopiero po kupieniu poprzedniego. Towar się nie odnawia. Każdy zestaw ma szansę 1/3:

| Zestaw | Klasy artefaktów po kolei | Razem złota |
|---|---|---|
| Tani | przedmiot (750), skarb (1500), pomniejszy (3000) | 5250 |
| Średni | skarb (1500), pomniejszy (3000), główny (7000) | 11500 |
| Drogi | przedmiot (750), pomniejszy (3000), główny (7000), relikt (16000) | 26750 |

Do sklepów i nagród nie trafiają zwoje z zaklęciami ani Graal.

## Usługa: nauka

Tak samo często jak sklep. Bohater płaci za **jedną lekcję**, potem nauczyciel odchodzi i chata jest już pusta.
Nie odnawia się, żeby jeden bohater nie urósł na niej ponad wszystkie armie.

| Doświadczenie | Cena |
|---|---|
| 1000 | 1500 sztuk złota |
| 2000 | 3000 sztuk złota |
| 3000 | 4500 sztuk złota |
