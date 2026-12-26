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
| Igloo | śnieg | Wilk, Lodowy demon | Biały tygrys, Żywiołak ognia |
| Wielki grzyb | trawa, bagno, ziemia, podziemia | Leprekaun, Rusałka, Jednorożec, Osetnica | Złoty golem, Zła czarownica, Zmora, Modliszka |
| Skalna pustelnia | wulkany, pustynia, trudny teren, podziemia | Harpia, Ptak gromu, Żywiołak ziemi, Żywiołak powietrza | Gryf, Feniks, Żywiołak powietrza, Żywiołak ziemi |
| Obsydianowa skała | wulkany, ziemia, trudny teren, podziemia | Ifrit, Żywiołak ognia, Diabeł | Dżinn, Żywiołak wody, Anioł |
| Gospodarstwo | trawa, ziemia | Bandyta, Niziołek | Chłop, Gargantuan |
| Leśniczówka | trawa, pustynia, ziemia | Kusznik, Elf | Elf, Troll |
| Chałupa | trawa, pustynia, ziemia | Giermek, Pikinier | Szkielet, Gobliński rycerz |
| Rudera | trawa, trudny teren, ziemia | Zombie, Duch | Pikinier, Mnich |
| Dwór | trawa, ziemia | Wampir, Mroczny czempion, Zła czarownica | Krzyżowiec, Czempion, Czarodziejski smok |
| Warsztat | trawa, trudny teren, ziemia | Krasnolud, Złoty golem, Balista | Czarny smok, Żywiołak ziemi, Katapulta |
| Jaskinia | trudny teren, ziemia, wulkany, podziemia | Troglodyta, Cyklop, Czarny smok | Obserwator, Tytan, Czarodziejski smok |
| Lepianka | ziemia, trawa, pustynia | Centaur, Ork, Berserker | Minotaur, Elf, Krzyżowiec |
| Kościane leże | wulkany, ziemia, podziemia | Szkielet, Kościany smok | Giermek, Feniks |
| Mroczna świątynia | wulkany, ziemia, bagno, podziemia | Meduza, Gobliński rycerz, Gargulec | Naga, Czempion, Anioł |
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
- Istota może być w kilku parach, jeśli to pasuje: dżinn pilnuje ifritów, a ifrit dżinnów. Każda para jest tylko w jednej chacie.
- Nikt nie pilnuje swoich. Więzień jest wrogiem, rywalem albo przeciwieństwem strażnika (ogień i woda, piekło i niebo,
  orkowie i elfy) albo jego zdobyczą. Na Domu na wodzie są mieszkańcy morza.
- Strażnicy są tego samego poziomu co więźniowie albo niższego, najwyżej o trzy, i wtedy jest ich dużo więcej.
- Strażnicy są razem co najmniej cztery razy silniejsi od nagrody, a przy różnicy
  dwóch poziomów trzy razy, trzech poziomów dwa razy.
- Poziom trudności zmienia liczbę strażników od 0,7 do 2 razy; nagroda w istotach się nie zmienia. Przy „Według gry” liczby są takie jak w tabelach.
- **Bandyci pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Najmniejsza misja daje więcej niż jedną porcję istot, żeby walka się opłacała; wyjątkiem
są pary, w których strażnicy są o trzy poziomy słabsi.

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 istoty. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast istot
(od najmniejszej do największej misji).

#### Igloo

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wilk | Biały tygrys | pies i kot ze śniegów | 145 → 6, 218 → 9, 290 → 12, 435 → 18 | 2000–6000 | 5000–15000 |
| Lodowy demon | **Żywiołak ognia** | lód i ogień | 12 → 6, 18 → 9, 24 → 12, 36 → 18 | 2000–6000 | 5000–15000 |

#### Wielki grzyb

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Leprekaun | Złoty golem | nie odchodzą od swojego złota | 210 → 6, 315 → 9, 420 → 12, 629 → 18 | 2000–6000 | 5000–15000 |
| Rusałka | **Zła czarownica** | dobre rusałki i zła czarownica | 249 → 1, 498 → 2, 746 → 3, 995 → 4 | 2000–7000 | 5000–17500 |
| Jednorożec | Zmora | konie: jasny i mroczny | 22 → 4, 33 → 6, 44 → 8, 66 → 12 | 2600–7900 | 6500–20000 |
| Osetnica | **Modliszka** | roślina, która łapie owady | 37 → 2, 55 → 3, 73 → 4, 109 → 6 | 3900–11400 | 9500–28500 |

#### Skalna pustelnia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Harpia | Gryf | skrzydlaci rywale z gniazd na skałach | 81 → 4, 121 → 6, 161 → 8, 241 → 12 | 3200–9400 | 8000–23500 |
| Ptak gromu | Feniks | wielkie ptaki: burzy i ognia | 13 → 2, 19 → 3, 25 → 4, 37 → 6 | 5300–15000 | 13000–37500 |
| Żywiołak ziemi | **Żywiołak powietrza** | kamień i wiatr | 16 → 6, 23 → 9, 31 → 12, 46 → 18 | 2000–6000 | 5000–15000 |
| Żywiołak powietrza | **Żywiołak ziemi** | wiatr i kamień | 39 → 6, 58 → 9, 77 → 12, 115 → 18 | 2900–8500 | 7000–21500 |

#### Obsydianowa skała

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Ifrit | Dżinn | duchy: ognia i powietrza | 17 → 6, 26 → 9, 34 → 12, 51 → 18 | 2700–8200 | 7000–20500 |
| Żywiołak ognia | **Żywiołak wody** | ogień i woda | 21 → 6, 32 → 9, 42 → 12, 63 → 18 | 2000–6000 | 5000–15000 |
| Diabeł | Anioł | piekło i niebo | 9 → 2, 13 → 3, 17 → 4, 26 → 6 | 5500–16000 | 14000–40000 |

#### Gospodarstwo

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Bandyta | **Chłop** | napadli na gospodarstwo i okradają chłopów | 232 → 72, 348 → 108, 464 → 144, 696 → 216 | 2000–6000 | 5000–15000 |
| Niziołek | **Gargantuan** | mali zabójcy olbrzymów i olbrzym | 187 → 1, 374 → 2, 560 → 3, 747 → 4 | 2000–6000 | 5000–15000 |

#### Leśniczówka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Kusznik | Elf | kusza przeciw łukowi | 62 → 6, 92 → 9, 123 → 12, 184 → 18 | 2000–6000 | 5000–15000 |
| Elf | **Troll** | leśni wrogowie: elfy i trolle | 50 → 6, 74 → 9, 99 → 12, 148 → 18 | 2200–6400 | 5500–16000 |

#### Chałupa

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Giermek | Szkielet | żołnierze: żywi i umarli | 168 → 50, 251 → 75, 335 → 100, 502 → 150 | 2000–6000 | 5000–15000 |
| Pikinier | **Gobliński rycerz** | ludzie przeciw goblinom | 103 → 4, 154 → 6, 205 → 8, 307 → 12 | 3600–10700 | 9000–27000 |

#### Rudera

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Zombie | Pikinier | umarli i żywi | 80 → 8, 119 → 12, 159 → 16, 238 → 24 | 2000–6000 | 5000–15000 |
| Duch | Mnich | duch i kapłan | 158 → 6, 237 → 9, 315 → 12, 473 → 18 | 5200–15600 | 13000–39000 |

#### Dwór

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wampir | Krzyżowiec | ciemność i światło | 16 → 6, 24 → 9, 32 → 12, 47 → 18 | 3300–9600 | 8000–24000 |
| Mroczny czempion | Czempion | jeźdźcy: mroczny i szlachetny | 6 → 4, 8 → 6, 11 → 8, 16 → 12 | 6000–16000 | 15000–40000 |
| Zła czarownica | Czarodziejski smok | czarna magia i baśniowa magia | 7 → 2, 10 → 3, 14 → 4, 20 → 6 | 5200–15000 | 13000–37500 |

#### Warsztat

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Krasnolud | Czarny smok | krasnoludy i smok | 242 → 1, 483 → 2, 724 → 3, 965 → 4 | 2000–7700 | 5000–19500 |
| Złoty golem | **Żywiołak ziemi** | metal i kamień | 31 → 6, 46 → 9, 62 → 12, 92 → 18 | 2000–6000 | 5000–15000 |
| Balista | **Katapulta** | machiny oblężnicze dwóch stron | 62 → 2, 93 → 3, 123 → 4, 185 → 6 | 2700–8100 | 7000–20500 |

#### Jaskinia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Troglodyta | **Obserwator** | ślepi i wszystkowidzący | 87 → 6, 130 → 9, 173 → 12, 260 → 18 | 2000–6000 | 5000–15000 |
| Cyklop | Tytan | olbrzymy: dziki i szlachetny | 24 → 2, 36 → 3, 48 → 4, 72 → 6 | 4900–14600 | 12000–36500 |
| Czarny smok | Czarodziejski smok | smoki: zły i dobry | 6 → 2, 6 → 3, 8 → 4, 11 → 6 | 7400–13600 | 18500–34000 |

#### Lepianka

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Centaur | Minotaur | pół koń i pół byk | 59 → 6, 88 → 9, 117 → 12, 176 → 18 | 2000–6000 | 5000–15000 |
| Ork | Elf | orkowie i elfy | 63 → 6, 94 → 9, 126 → 12, 188 → 18 | 2000–6000 | 5000–15000 |
| Berserker | Krzyżowiec | dziki wojownik i rycerz | 120 → 4, 180 → 6, 239 → 8, 359 → 12 | 2000–6000 | 5000–15000 |

#### Kościane leże

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Szkielet | Giermek | żołnierze: umarli i żywi | 202 → 42, 302 → 63, 403 → 84, 604 → 126 | 2000–6000 | 5000–15000 |
| Kościany smok | Feniks | śmierć i odrodzenie | 8 → 2, 12 → 3, 15 → 4, 23 → 6 | 5000–14300 | 12500–35500 |

#### Mroczna świątynia

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Meduza | Naga | rywalki: kobiety-węże | 64 → 4, 95 → 6, 127 → 8, 190 → 12 | 3300–9900 | 8500–24500 |
| Gobliński rycerz | Czempion | jeźdźcy: zły i dobry | 23 → 4, 34 → 6, 45 → 8, 68 → 12 | 3600–10700 | 9000–26500 |
| Gargulec | Anioł | skrzydła z kamienia i ze światła | 135 → 2, 202 → 3, 269 → 4, 403 → 6 | 5100–15300 | 13000–38500 |

#### Świątynia słońca

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Anioł | Diabeł | niebo i piekło | 8 → 2, 12 → 3, 16 → 4, 23 → 6 | 5000–14300 | 12500–35500 |
| Mnich | Wampir | kapłan i wampir | 13 → 2, 19 → 3, 25 → 4, 37 → 6 | 2000–6000 | 5000–15000 |
| Krzyżowiec | **Mroczny czempion** | rycerze: światła i ciemności | 66 → 2, 99 → 3, 131 → 4, 197 → 6 | 8200–24400 | 20500–40000 |
| Nomad | **Mumia** | ludzie pustyni i ich grobowce | 27 → 8, 40 → 12, 53 → 16, 79 → 24 | 2000–6000 | 5000–15000 |

#### Wieża maga

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mag | **Zła czarownica** | magia dobra i zła | 113 → 2, 169 → 3, 225 → 4, 337 → 6 | 4300–12800 | 10500–32000 |
| Dżinn | Ifrit | duchy: powietrza i ognia | 23 → 4, 35 → 6, 46 → 8, 69 → 12 | 2400–7200 | 6000–18000 |
| Żywiołak wody | **Żywiołak ognia** | woda i ogień | 28 → 6, 42 → 9, 56 → 12, 83 → 18 | 2000–6100 | 5000–15000 |
| Tytan | Czarny smok | odwieczni wrogowie | 17 → 2, 25 → 3, 33 → 4, 49 → 6 | 10500–25000 | 26000–40000 |

#### Dom na wodzie

| Strażnicy | Nagroda | Skąd ta para | Wielkości | Doświadczenie | Złoto |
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
| Anioł | 2 | 8800–10400 sztuk złota i 4 kryształów | 7 dni | Świątynia słońca |
| Czarny smok | 1 | 8800–10400 sztuk złota i 4 siarki | 8 dni | Jaskinia |
| Diabeł | 2 | 8800–10400 sztuk złota i 4 siarki | 7 dni | Obsydianowa skała |
| Kościany smok | 2 | 8800–10400 sztuk złota i 4 kryształów | 7 dni | Kościane leże |
| Mroczny czempion | 2 | 8800–10400 sztuk złota i 8 rudy | 7 dni | Dwór |
| Ptak gromu | 3 | 5950–7025 sztuk złota i 6 rtęci | 7 dni | Skalna pustelnia |
| Tytan | 2 | 8800–10400 sztuk złota i 4 klejnotów | 7 dni | Wieża maga |
| Zła czarownica | 2 | 8800–10400 sztuk złota i 4 rtęci | 7 dni | Dwór |
| Cyklop | 3 | 2475–2925 sztuk złota | 7 dni | Jaskinia |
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
| Złoty golem | 6 | 1575–1875 sztuk złota | 7 dni | Warsztat |
| Bandyta | 26 | 575–675 sztuk złota | 7 dni | Gospodarstwo |
| Berserker | 19 | 425–500 sztuk złota | 7 dni | Lepianka |
| Centaur | 9 | 400–475 sztuk złota | 7 dni | Lepianka |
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
