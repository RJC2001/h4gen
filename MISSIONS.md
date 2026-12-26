# Chaty misji

Wszystko, co generator może wylosować w chacie misji na mapie. Liczby policzono z kodu
dla średniego poziomu trudności (1,0) i statystyk istot z gry. Nazwy istot, magii i artefaktów są takie jak w Jaskini Behemota.
Wyjątki: wyglądy chat w pierwszej tabeli i „relikt” (najsilniejsze artefakty) to nazwy opisowe.

## Kiedy pojawia się chata misji

- Opcja **Chaty misji** je włącza, wyłącza albo losuje. Niżej wybiera się, co może być w chatach
  (walka, przyprowadzenie istot, dostawa, polowanie, poziom bohatera, najem, sklep, handel surowcami) i jakie mogą być nagrody.
- Na każdego gracza przypada tyle samo chat na lądzie: jedna na małej i średniej mapie, do dwóch na dużej
  i do trzech na bardzo dużej. Gdy brakuje miejsca albo możliwości do wyboru, jest ich mniej.
- Chaty jednego gracza **nie powtarzają misji ani nagrody**. U różnych graczy mogą być takie same.
- Stoją w neutralnych strefach najbliżej gracza, a gdy ich nie ma, w jego własnej.
- **65%** chat to misja z jednorazową nagrodą, **35%** to usługa (najem, sklep albo handel surowcami).
- Na większym morzu może stanąć jedna wspólna chata misji na wodzie: pół na pół misja albo najem.
- Gdy mapa ma powierzchnię i podziemia, w jaskiniach stoi jeszcze jedna chata, wspólna dla wszystkich.
- Wygląd chaty zależy od terenu, a wygląd decyduje, kto w niej siedzi. Liczy się miejsce, nie frakcja:
  chata pasuje do strażników, bo oni w niej mieszkają, a więźniowie mogą być skądkolwiek.

Gra ma 17 wyglądów: 16 na lądzie i 1 na wodzie. Generator używa wszystkich.
Nazwa terenu obejmuje obie jego odmiany z gry, np. trawę suchą i bujną.

| Wygląd | Teren | Strażnicy | Kogo można wygrać |
|---|---|---|---|
| Igloo | śnieg | Wilk, Lodowy demon, Żywiołak wody | Biały tygrys, Behemot, Żywiołak ognia |
| Wielki grzyb | trawa, bagno, ziemia, podziemia | Leprekaun, Jednorożec, Osetnica | Złoty golem, Zmora, Modliszka |
| Skalna pustelnia | wulkany, pustynia, trudny teren, podziemia | Harpia, Ptak gromu, Żywiołak ziemi | Gryf, Feniks, Żywiołak powietrza |
| Obsydianowa skała | wulkany, ziemia, trudny teren, podziemia | Ifrit, Żywiołak ognia, Chochlik | Dżinn, Żywiołak wody, Rusałka |
| Gospodarstwo | trawa, ziemia | Bandyta, Niziołek | Chłop, Tytan |
| Leśniczówka | trawa, pustynia, ziemia | Elf, Wilk | Troll, Satyr |
| Chałupa | trawa, pustynia, ziemia | Giermek, Pikinier, Kusznik | Szkielet, Gobliński rycerz, Elf |
| Rudera | trawa, trudny teren, ziemia | Zombie, Duch | Pikinier, Mnich |
| Dwór | trawa, ziemia | Wampir | Anioł, Krzyżowiec |
| Warsztat | trawa, trudny teren, ziemia | Krasnolud, Balista | Smoczy golem, Katapulta |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Troglodyta, Czarny smok | Obserwator, Czarodziejski smok, Demosmok |
| Lepianka | ziemia, trawa, pustynia | Centaur, Ork, Berserker, Nomad | Minotaur, Krasnolud, Wilk, Mumia |
| Kościane leże | wulkany, ziemia, podziemia | Szkielet, Cyklop | Giermek, Gargantuan |
| Mroczna świątynia | wulkany, ziemia, bagno, podziemia | Meduza, Gobliński rycerz, Gargulec | Naga, Czempion, Harpia |
| Świątynia słońca | pustynia, trudny teren | Anioł, Mnich, Krzyżowiec, Czempion | Diabeł, Wampir, Mroczny czempion, Kościany smok |
| Wieża maga | każdy teren | Mag, Dżinn, Żywiołak powietrza, Tytan | Zła czarownica, Ifrit, Żywiołak ziemi, Czarny smok |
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
- Nikt nie jest w tej samej chacie raz strażnikiem, a raz więźniem.
- Strażnicy są razem do 1,8 raza silniejsi od nagrody, a przy różnicy jednego poziomu do 1,7 raza,
  dwóch do 1,6, trzech do 1,5. Jest ich mniej, gdy gra daje za nich więcej doświadczenia, niż wynika z siły,
  i gdy najmniejsza grupa byłaby większa niż ich przyrost z 4 tygodni. Zawsze są jednak
  co najmniej 1,2 raza silniejsi i warci co najmniej tyle doświadczenia co nagroda.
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
| Wilk | Biały tygrys | pies i kot ze śniegów | 55 → 6, 83 → 9, 110 → 12, 165 → 18 | 2000–6000 | 5000–15000 |
| Lodowy demon | Behemot | mróz i włochata bestia | 15 → 2, 23 → 3, 30 → 4, 45 → 6 | 2400–7100 | 6000–17500 |
| Żywiołak wody | **Żywiołak ognia** | woda i ogień | 12 → 6, 18 → 9, 24 → 12, 36 → 18 | 2000–6000 | 5000–15000 |

#### Wielki grzyb

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Leprekaun | Złoty golem | kochają złoto | 86 → 6, 128 → 9, 171 → 12, 256 → 18 | 2000–6000 | 5000–15000 |
| Jednorożec | Zmora | konie: jasny i mroczny | 10 → 4, 15 → 6, 19 → 8, 29 → 12 | 2000–6000 | 5000–15000 |
| Osetnica | **Modliszka** | roślina, która łapie owady | 16 → 2, 23 → 3, 31 → 4, 46 → 6 | 2000–6000 | 5000–15000 |

#### Skalna pustelnia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Harpia | Gryf | skrzydlaci rywale z gniazd na skałach | 31 → 4, 46 → 6, 61 → 8, 91 → 12 | 2000–6000 | 5000–15000 |
| Ptak gromu | Feniks | wielkie ptaki: burzy i ognia | 6 → 2, 9 → 3, 11 → 4, 17 → 6 | 2400–6900 | 6000–17500 |
| Żywiołak ziemi | **Żywiołak powietrza** | kamień i wiatr | 7 → 6, 11 → 9, 14 → 12, 21 → 18 | 2000–6000 | 5000–15000 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Ifrit | Dżinn | duchy: ognia i powietrza | 8 → 6, 11 → 9, 15 → 12, 22 → 18 | 2000–6000 | 5000–15000 |
| Żywiołak ognia | **Żywiołak wody** | ogień i woda | 10 → 6, 15 → 9, 19 → 12, 29 → 18 | 2000–6000 | 5000–15000 |
| Chochlik | Rusałka | małe i skrzydlate: złe i dobre | 83 → 46, 125 → 69, 166 → 92, 249 → 138 | 2000–6000 | 5000–15000 |

#### Gospodarstwo

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Bandyta | **Chłop** | napadli na gospodarstwo i okradają chłopów | 95 → 72, 143 → 108, 190 → 144, 285 → 216 | 2000–6000 | 5000–15000 |
| Niziołek | Tytan | mali zabójcy olbrzymów i olbrzym | 105 → 1, 209 → 2, 313 → 3, 417 → 4 | 2000–6000 | 5000–15000 |

#### Leśniczówka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Elf | **Troll** | leśni wrogowie: elfy i trolle | 18 → 6, 26 → 9, 35 → 12, 52 → 18 | 2000–6000 | 5000–15000 |
| Wilk | **Satyr** | wilk i półkozioł | 55 → 8, 82 → 12, 109 → 16, 163 → 24 | 2000–6000 | 5000–15000 |

#### Chałupa

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Giermek | Szkielet | żołnierze: żywi i umarli | 76 → 50, 113 → 75, 151 → 100, 226 → 150 | 2000–6000 | 5000–15000 |
| Pikinier | **Gobliński rycerz** | ludzie przeciw goblinom | 36 → 4, 54 → 6, 72 → 8, 108 → 12 | 2000–6000 | 5000–15000 |
| Kusznik | Elf | kusza przeciw łukowi | 29 → 6, 43 → 9, 58 → 12, 86 → 18 | 2000–6000 | 5000–15000 |

#### Rudera

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Zombie | Pikinier | umarli i żywi | 34 → 8, 51 → 12, 68 → 16, 101 → 24 | 2000–6000 | 5000–15000 |
| Duch | Mnich | duch i kapłan | 48 → 6, 71 → 9, 95 → 12, 142 → 18 | 2000–6000 | 5000–15000 |

#### Dwór

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wampir | Anioł | ciemność i światło | 12 → 2, 17 → 3, 23 → 4, 34 → 6 | 2500–7000 | 6000–17500 |
| Wampir | Krzyżowiec | wampir i pogromca umarłych | 7 → 6, 11 → 9, 14 → 12, 21 → 18 | 2000–6000 | 5000–15000 |

#### Warsztat

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Krasnolud | Smoczy golem | kowale i golem, którego wykuli | 79 → 1, 158 → 2, 237 → 3, 315 → 4 | 2000–6000 | 5000–15000 |
| Balista | **Katapulta** | machiny oblężnicze dwóch stron | 37 → 2, 55 → 3, 73 → 4, 110 → 6 | 2000–6000 | 5000–15000 |

#### Jaskinia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Troglodyta | **Obserwator** | ślepi i wszystkowidzący | 39 → 6, 58 → 9, 77 → 12, 115 → 18 | 2000–6000 | 5000–15000 |
| Czarny smok | Czarodziejski smok | smoki: mroczny i baśniowy | 3 → 2, 3 → 3, 4 → 4, 5 → 6 | 3700–6200 | 9000–15500 |
| Czarny smok | **Demosmok** | rywale wśród smoków | 3 → 1, 6 → 2, 9 → 3, 11 → 4 | 3700–13600 | 9000–34000 |

#### Lepianka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Centaur | Minotaur | pół koń i pół byk | 25 → 6, 38 → 9, 50 → 12, 75 → 18 | 2000–6000 | 5000–15000 |
| Ork | Krasnolud | orkowie i krasnoludy | 59 → 36, 89 → 54, 118 → 72, 177 → 108 | 2000–6000 | 5000–15000 |
| Berserker | Wilk | łowcy i wilk | 42 → 30, 62 → 45, 83 → 60, 124 → 90 | 2000–6000 | 5000–15000 |
| Nomad | **Mumia** | ludzie pustyni i ich grobowce | 12 → 8, 17 → 12, 23 → 16, 34 → 24 | 2000–6000 | 5000–15000 |

#### Kościane leże

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Szkielet | Giermek | żołnierze: umarli i żywi | 90 → 42, 134 → 63, 179 → 84, 268 → 126 | 2000–6000 | 5000–15000 |
| Cyklop | **Gargantuan** | dwaj olbrzymi | 11 → 2, 17 → 3, 22 → 4, 33 → 6 | 2200–6700 | 5500–16500 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Meduza | Naga | rywalki: kobiety-węże | 24 → 4, 36 → 6, 47 → 8, 71 → 12 | 2000–6000 | 5000–15000 |
| Gobliński rycerz | Czempion | jeźdźcy: zły i dobry | 10 → 4, 15 → 6, 20 → 8, 29 → 12 | 2000–6000 | 5000–15000 |
| Gargulec | Harpia | skrzydła: kamienne i żywe | 15 → 8, 23 → 12, 30 → 16, 45 → 24 | 2000–6000 | 5000–15000 |

#### Świątynia słońca

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Anioł | Diabeł | niebo i piekło | 4 → 2, 6 → 3, 7 → 4, 11 → 6 | 2500–6800 | 6000–17000 |
| Mnich | Wampir | kapłan i wampir | 6 → 2, 9 → 3, 11 → 4, 17 → 6 | 2000–6000 | 5000–15000 |
| Krzyżowiec | **Mroczny czempion** | rycerze: światła i ciemności | 20 → 2, 30 → 3, 40 → 4, 60 → 6 | 2500–7400 | 6000–18500 |
| Czempion | Kościany smok | rycerz i smok | 8 → 2, 12 → 3, 15 → 4, 23 → 6 | 2600–7400 | 6500–18500 |

#### Wieża maga

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mag | **Zła czarownica** | magia dobra i zła | 45 → 2, 68 → 3, 90 → 4, 135 → 6 | 2000–6000 | 5000–15000 |
| Dżinn | Ifrit | duchy: powietrza i ognia | 11 → 4, 16 → 6, 21 → 8, 31 → 12 | 2000–6000 | 5000–15000 |
| Żywiołak powietrza | **Żywiołak ziemi** | wiatr i kamień | 14 → 6, 21 → 9, 28 → 12, 42 → 18 | 2000–6000 | 5000–15000 |
| Tytan | Czarny smok | odwieczni wrogowie | 8 → 2, 11 → 3, 15 → 4, 22 → 6 | 4900–13600 | 12500–34000 |

#### Dom na wodzie

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Pirat | **Syrena** | złowili syreny na morzu | 77 → 8, 115 → 12, 154 → 16, 230 → 24 | 2000–6000 | 5000–15000 |
| Żywiołak wody | **Potwór morski** | mieszkańcy głębin | 25 → 2, 38 → 3, 50 → 4, 75 → 6 | 2000–6000 | 5000–15000 |

## Usługa: najem istot

Połowa chat z usługą (w jaskini 75%) sprzedaje grupę istot. Można odmówić. *„Gryf (4) za 3850 sztuk złota. Nająć?”*
Nająć można tylko **istoty podane w tabeli niżej**. Więźniów trzeba zdobyć w walce albo
dostać za misję. Dzięki temu najem i walka dają co innego, a nagroda z walki pozostaje rzadka.
Grupa to dokładnie tygodniowy przyrost z gry, a następna przychodzi 7 dni po zakupie (czarny smok 8 dni),
więc nie da się nająć więcej istot, niż przybywa w zwykłym siedlisku.
Cena to cena z gry i 10–30% więcej, w każdej chacie inaczej.

Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują istoty morskie.

| Istoty | W grupie | Cena | Następna grupa | Chata |
|---|---|---|---|---|
| Anioł | 2 | 8800–10400 sztuk złota i 4 kryształów | 7 dni | Świątynia słońca |
| Czarny smok | 1 | 8800–10400 sztuk złota i 4 siarki | 8 dni | Jaskinia |
| Czempion | 4 | 8800–10400 sztuk złota i 8 drewna i 8 rudy | 7 dni | Świątynia słońca |
| Ptak gromu | 3 | 5950–7025 sztuk złota i 6 rtęci | 7 dni | Skalna pustelnia |
| Tytan | 2 | 8800–10400 sztuk złota i 4 klejnotów | 7 dni | Wieża maga |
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
| Żywiołak powietrza | 6 | 2300–2725 sztuk złota | 7 dni | Wieża maga |
| Żywiołak wody | 6 | 2300–2725 sztuk złota | 7 dni | Igloo, Dom na wodzie |
| Żywiołak ziemi | 6 | 2475–2925 sztuk złota | 7 dni | Skalna pustelnia |
| Balista | 7 | 1475–1725 sztuk złota | 7 dni | Warsztat |
| Duch | 9 | 1375–1650 sztuk złota | 7 dni | Rudera |
| Elf | 7 | 1475–1725 sztuk złota | 7 dni | Leśniczówka |
| Gargulec | 8 | 1400–1675 sztuk złota | 7 dni | Mroczna świątynia |
| Harpia | 8 | 975–1150 sztuk złota | 7 dni | Skalna pustelnia |
| Mag | 8 | 1400–1675 sztuk złota | 7 dni | Wieża maga |
| Meduza | 6 | 1450–1725 sztuk złota | 7 dni | Mroczna świątynia |
| Nomad | 6 | 1000–1175 sztuk złota | 7 dni | Lepianka |
| Pikinier | 9 | 1475–1750 sztuk złota | 7 dni | Chałupa |
| Bandyta | 26 | 575–675 sztuk złota | 7 dni | Gospodarstwo |
| Berserker | 19 | 425–500 sztuk złota | 7 dni | Lepianka |
| Centaur | 9 | 400–475 sztuk złota | 7 dni | Lepianka |
| Chochlik | 28 | 550–650 sztuk złota | 7 dni | Obsydianowa skała |
| Giermek | 21 | 600–700 sztuk złota | 7 dni | Chałupa |
| Krasnolud | 18 | 550–650 sztuk złota | 7 dni | Warsztat |
| Kusznik | 16 | 575–675 sztuk złota | 7 dni | Chałupa |
| Leprekaun | 22 | 575–675 sztuk złota | 7 dni | Wielki grzyb |
| Niziołek | 23 | 550–650 sztuk złota | 7 dni | Gospodarstwo |
| Ork | 16 | 600–700 sztuk złota | 7 dni | Lepianka |
| Pirat | 24 | 575–675 sztuk złota | 7 dni | Dom na wodzie |
| Szkielet | 25 | 600–725 sztuk złota | 7 dni | Kościane leże |
| Troglodyta | 19 | 575–700 sztuk złota | 7 dni | Jaskinia |
| Wilk | 15 | 600–700 sztuk złota | 7 dni | Igloo, Leśniczówka |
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

## Usługa: handel surowcami

Co czwarta chata z usługą sprzedaje 10 sztuk jednego, zawsze tego samego surowca. Można odmówić i wrócić później.
Nowy towar przychodzi 7 dni po zakupie.

| Surowiec | Cena za 10 sztuk |
|---|---|
| Drewno, ruda | 3300–3900 złota |
| Kryształy, siarka, rtęć, klejnoty | 4950–5850 złota |

W jaskini najem trafia się częściej (75%), a sklep i handel rzadziej.
