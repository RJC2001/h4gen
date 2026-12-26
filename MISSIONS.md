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
| Igloo | śnieg | Wilk, Lodowy demon | Biały tygrys, Behemot |
| Wielki grzyb | trawa, bagno, ziemia, podziemia | Leprekaun, Rusałka, Jednorożec, Osetnica | Złoty golem, Satyr, Zmora, Modliszka |
| Skalna pustelnia | wulkany, pustynia, trudny teren, podziemia | Harpia, Ptak gromu, Żywiołak ziemi, Żywiołak powietrza | Gryf, Feniks, Żywiołak powietrza, Żywiołak ziemi |
| Obsydianowa skała | wulkany, ziemia, trudny teren, podziemia | Ifrit, Żywiołak ognia, Chochlik | Dżinn, Żywiołak wody, Rusałka |
| Gospodarstwo | trawa, ziemia | Bandyta, Niziołek | Chłop, Tytan |
| Leśniczówka | trawa, pustynia, ziemia | Kusznik, Elf | Elf, Troll |
| Chałupa | trawa, pustynia, ziemia | Giermek, Pikinier | Szkielet, Gobliński rycerz |
| Rudera | trawa, trudny teren, ziemia | Zombie, Duch | Pikinier, Mnich |
| Dwór | trawa, ziemia | Wampir, Zła czarownica | Anioł, Krzyżowiec, Czarodziejski smok |
| Warsztat | trawa, trudny teren, ziemia | Krasnolud, Balista | Smoczy golem, Katapulta |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Troglodyta, Czarny smok | Obserwator, Kościany smok, Demosmok |
| Lepianka | ziemia, trawa, pustynia | Centaur, Ork, Berserker | Minotaur, Krasnolud, Wilk |
| Kościane leże | wulkany, ziemia, podziemia | Szkielet, Cyklop | Giermek, Gargantuan |
| Mroczna świątynia | wulkany, ziemia, bagno, podziemia | Meduza, Gobliński rycerz, Gargulec | Naga, Czempion, Harpia |
| Świątynia słońca | pustynia, trudny teren | Anioł, Mnich, Krzyżowiec, Nomad | Diabeł, Wampir, Mroczny czempion, Mumia |
| Wieża maga | każdy teren | Mag, Dżinn, Żywiołak wody, Tytan | Zła czarownica, Ifrit, Żywiołak ognia, Czarny smok |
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
| Istoty | 1 na 8 | istoty z tej samej pary, tabele niżej |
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
- Każdej istoty pilnuje tylko jeden rodzaj strażników, ale strażnik może pilnować kilku: żywiołak wody trzyma
  żywiołaki ognia i potwory morskie. Każda para jest tylko w jednej chacie.
- Nikt nie pilnuje swoich. Więzień jest wrogiem, rywalem albo przeciwieństwem strażnika (ogień i woda, piekło i niebo,
  orkowie i elfy) albo jego zdobyczą. Na Domu na wodzie są mieszkańcy morza.
- Strażnicy są tego samego poziomu co więźniowie albo niższego, najwyżej o trzy, i wtedy jest ich dużo więcej.
- Strażnicy są razem co najmniej 2,2 raza silniejsi od nagrody, a przy różnicy
  jednego poziomu 2 razy, dwóch 1,8 raza, trzech 1,5 raza.
- Siła potworów zmienia liczbę strażników od 0,7 do 2 razy; nagroda w istotach się nie zmienia. Przy „Domyślnej” liczby są takie jak w tabelach.
- **Bandyci pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Najmniejsza misja daje więcej niż jedną porcję istot, żeby walka się opłacała; wyjątkiem są demosmok
i pary, w których strażnicy są o trzy poziomy słabsi.

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 istoty. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast istot
(od najmniejszej do największej misji).

#### Igloo

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wilk | Biały tygrys | pies i kot ze śniegów | 73 → 6, 109 → 9, 145 → 12, 218 → 18 | 2000–6000 | 5000–15000 |
| Lodowy demon | Behemot | mróz i włochata bestia | 19 → 2, 29 → 3, 38 → 4, 57 → 6 | 3000–8900 | 7500–22500 |

#### Wielki grzyb

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Leprekaun | Złoty golem | kochają złoto | 105 → 6, 158 → 9, 210 → 12, 315 → 18 | 2000–6000 | 5000–15000 |
| Rusałka | **Satyr** | rusałki i satyr, który za nimi gania | 110 → 8, 164 → 12, 219 → 16, 328 → 24 | 2000–6000 | 5000–15000 |
| Jednorożec | Zmora | konie: jasny i mroczny | 13 → 4, 19 → 6, 25 → 8, 37 → 12 | 2000–6000 | 5000–15000 |
| Osetnica | **Modliszka** | roślina, która łapie owady | 19 → 2, 28 → 3, 37 → 4, 55 → 6 | 2000–6000 | 5000–15000 |

#### Skalna pustelnia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Harpia | Gryf | skrzydlaci rywale z gniazd na skałach | 41 → 4, 61 → 6, 81 → 8, 121 → 12 | 2000–6000 | 5000–15000 |
| Ptak gromu | Feniks | wielkie ptaki: burzy i ognia | 7 → 2, 10 → 3, 14 → 4, 20 → 6 | 2800–8100 | 7000–20500 |
| Żywiołak ziemi | **Żywiołak powietrza** | kamień i wiatr | 9 → 6, 13 → 9, 17 → 12, 25 → 18 | 2000–6000 | 5000–15000 |
| Żywiołak powietrza | **Żywiołak ziemi** | wiatr i kamień | 21 → 6, 32 → 9, 42 → 12, 63 → 18 | 2000–6000 | 5000–15000 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Ifrit | Dżinn | duchy: ognia i powietrza | 10 → 6, 14 → 9, 19 → 12, 28 → 18 | 2000–6000 | 5000–15000 |
| Żywiołak ognia | **Żywiołak wody** | ogień i woda | 12 → 6, 18 → 9, 24 → 12, 35 → 18 | 2000–6000 | 5000–15000 |
| Chochlik | Rusałka | małe i skrzydlate: złe i dobre | 102 → 46, 152 → 69, 203 → 92, 304 → 138 | 2000–6000 | 5000–15000 |

#### Gospodarstwo

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Bandyta | **Chłop** | napadli na gospodarstwo i okradają chłopów | 128 → 72, 192 → 108, 256 → 144, 383 → 216 | 2000–6000 | 5000–15000 |
| Niziołek | Tytan | mali zabójcy olbrzymów i olbrzym | 131 → 1, 261 → 2, 391 → 3, 521 → 4 | 2000–6000 | 5000–15000 |

#### Leśniczówka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Kusznik | Elf | kusza przeciw łukowi | 31 → 6, 46 → 9, 62 → 12, 92 → 18 | 2000–6000 | 5000–15000 |
| Elf | **Troll** | leśni wrogowie: elfy i trolle | 28 → 6, 41 → 9, 55 → 12, 82 → 18 | 2000–6000 | 5000–15000 |

#### Chałupa

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Giermek | Szkielet | żołnierze: żywi i umarli | 92 → 50, 138 → 75, 184 → 100, 276 → 150 | 2000–6000 | 5000–15000 |
| Pikinier | **Gobliński rycerz** | ludzie przeciw goblinom | 52 → 4, 77 → 6, 103 → 8, 154 → 12 | 2000–6000 | 5000–15000 |

#### Rudera

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Zombie | Pikinier | umarli i żywi | 40 → 8, 60 → 12, 80 → 16, 119 → 24 | 2000–6000 | 5000–15000 |
| Duch | Mnich | duch i kapłan | 79 → 6, 119 → 9, 158 → 12, 237 → 18 | 2600–7800 | 6500–19500 |

#### Dwór

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wampir | Anioł | ciemność i światło | 14 → 2, 21 → 3, 28 → 4, 42 → 6 | 2900–8600 | 7000–21500 |
| Wampir | Krzyżowiec | wampir i pogromca umarłych | 9 → 6, 13 → 9, 18 → 12, 26 → 18 | 2000–6000 | 5000–15000 |
| Zła czarownica | Czarodziejski smok | czarna magia i baśniowa magia | 4 → 2, 6 → 3, 8 → 4, 11 → 6 | 3000–8200 | 7500–20500 |

#### Warsztat

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Krasnolud | Smoczy golem | kowale i golem, którego wykuli | 85 → 1, 170 → 2, 255 → 3, 339 → 4 | 2000–6000 | 5000–15000 |
| Balista | **Katapulta** | machiny oblężnicze dwóch stron | 37 → 2, 56 → 3, 74 → 4, 111 → 6 | 2000–6000 | 5000–15000 |

#### Jaskinia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Troglodyta | **Obserwator** | ślepi i wszystkowidzący | 44 → 6, 65 → 9, 87 → 12, 130 → 18 | 2000–6000 | 5000–15000 |
| Czarny smok | Kościany smok | smoki: żywy i martwy | 3 → 2, 4 → 3, 5 → 4, 7 → 6 | 3700–8600 | 9000–21500 |
| Czarny smok | **Demosmok** | rywale wśród smoków | 5 → 1, 9 → 2, 13 → 3, 17 → 4 | 6200–21000 | 15500–40000 |

#### Lepianka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Centaur | Minotaur | pół koń i pół byk | 30 → 6, 44 → 9, 59 → 12, 88 → 18 | 2000–6000 | 5000–15000 |
| Ork | Krasnolud | orkowie i krasnoludy | 82 → 36, 123 → 54, 164 → 72, 245 → 108 | 2000–6000 | 5000–15000 |
| Berserker | Wilk | łowcy i wilk | 50 → 30, 75 → 45, 100 → 60, 149 → 90 | 2000–6000 | 5000–15000 |

#### Kościane leże

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Szkielet | Giermek | żołnierze: umarli i żywi | 111 → 42, 166 → 63, 222 → 84, 332 → 126 | 2000–6000 | 5000–15000 |
| Cyklop | **Gargantuan** | dwaj olbrzymi | 13 → 2, 20 → 3, 26 → 4, 39 → 6 | 2600–7900 | 6500–20000 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Meduza | Naga | rywalki: kobiety-węże | 32 → 4, 48 → 6, 64 → 8, 95 → 12 | 2000–6000 | 5000–15000 |
| Gobliński rycerz | Czempion | jeźdźcy: zły i dobry | 12 → 4, 17 → 6, 23 → 8, 34 → 12 | 2000–6000 | 5000–15000 |
| Gargulec | Harpia | skrzydła: kamienne i żywe | 19 → 8, 28 → 12, 37 → 16, 55 → 24 | 2000–6000 | 5000–15000 |

#### Świątynia słońca

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Anioł | Diabeł | niebo i piekło | 5 → 2, 7 → 3, 9 → 4, 13 → 6 | 3100–8100 | 8000–20000 |
| Mnich | Wampir | kapłan i wampir | 7 → 2, 11 → 3, 14 → 4, 21 → 6 | 2000–6000 | 5000–15000 |
| Krzyżowiec | **Mroczny czempion** | rycerze: światła i ciemności | 33 → 2, 50 → 3, 66 → 4, 99 → 6 | 4100–12300 | 10000–30500 |
| Nomad | **Mumia** | ludzie pustyni i ich grobowce | 15 → 8, 22 → 12, 29 → 16, 44 → 24 | 2000–6000 | 5000–15000 |

#### Wieża maga

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mag | **Zła czarownica** | magia dobra i zła | 68 → 2, 101 → 3, 135 → 4, 202 → 6 | 2600–7700 | 6500–19000 |
| Dżinn | Ifrit | duchy: powietrza i ognia | 13 → 4, 19 → 6, 26 → 8, 38 → 12 | 2000–6000 | 5000–15000 |
| Żywiołak wody | **Żywiołak ognia** | woda i ogień | 16 → 6, 23 → 9, 31 → 12, 46 → 18 | 2000–6000 | 5000–15000 |
| Tytan | Czarny smok | odwieczni wrogowie | 9 → 2, 14 → 3, 18 → 4, 27 → 6 | 5500–16600 | 14000–40000 |

#### Dom na wodzie

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Pirat | **Syrena** | złowili syreny na morzu | 92 → 8, 137 → 12, 183 → 16, 274 → 24 | 2000–6000 | 5000–15000 |
| Żywiołak wody | **Potwór morski** | mieszkańcy głębin | 42 → 2, 63 → 3, 83 → 4, 125 → 6 | 3100–9100 | 7500–23000 |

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
| Anioł | 2 | 8800–10400 sztuk złota i 4 kryształów | 7 dni | Świątynia słońca |
| Czarny smok | 1 | 8800–10400 sztuk złota i 4 siarki | 8 dni | Jaskinia |
| Ptak gromu | 3 | 5950–7025 sztuk złota i 6 rtęci | 7 dni | Skalna pustelnia |
| Tytan | 2 | 8800–10400 sztuk złota i 4 klejnotów | 7 dni | Wieża maga |
| Zła czarownica | 2 | 8800–10400 sztuk złota i 4 rtęci | 7 dni | Dwór |
| Cyklop | 3 | 2475–2925 sztuk złota | 7 dni | Kościane leże |
| Dżinn | 6 | 3625–4300 sztuk złota | 7 dni | Wieża maga |
| Gobliński rycerz | 4 | 4400–5200 sztuk złota | 7 dni | Mroczna świątynia |
| Ifrit | 4 | 3750–4425 sztuk złota | 7 dni | Obsydianowa skała |
| Jednorożec | 5 | 3575–4225 sztuk złota | 7 dni | Wielki grzyb |
| Krzyżowiec | 5 | 3575–4225 sztuk złota | 7 dni | Świątynia słońca |
| Lodowy demon | 4 | 3750–4425 sztuk złota | 7 dni | Igloo |
| Mnich | 6 | 3625–4300 sztuk złota | 7 dni | Świątynia słońca |
| Osetnica | 6 | 3625–4300 sztuk złota | 7 dni | Wielki grzyb |
| Wampir | 3 | 3625–4300 sztuk złota | 7 dni | Dwór |
| Żywiołak ognia | 6 | 2300–2725 sztuk złota | 7 dni | Obsydianowa skała |
| Żywiołak wody | 6 | 2300–2725 sztuk złota | 7 dni | Wieża maga, Dom na wodzie |
| Balista | 7 | 1475–1725 sztuk złota | 7 dni | Warsztat |
| Duch | 9 | 1375–1650 sztuk złota | 7 dni | Rudera |
| Gargulec | 8 | 1400–1675 sztuk złota | 7 dni | Mroczna świątynia |
| Harpia | 8 | 975–1150 sztuk złota | 7 dni | Skalna pustelnia |
| Mag | 8 | 1400–1675 sztuk złota | 7 dni | Wieża maga |
| Meduza | 6 | 1450–1725 sztuk złota | 7 dni | Mroczna świątynia |
| Nomad | 6 | 1000–1175 sztuk złota | 7 dni | Świątynia słońca |
| Pikinier | 9 | 1475–1750 sztuk złota | 7 dni | Chałupa |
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
