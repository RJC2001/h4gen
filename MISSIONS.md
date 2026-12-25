# Chaty misji

Wszystko, co generator może wylosować w chacie misji na mapie. Liczby policzono z kodu
dla zwykłej siły potworów (1,0) i statystyk stworzeń z gry. Nazwy stworzeń, magii i artefaktów są takie jak w Jaskini Behemota.
Wyjątki: wyglądy chat w pierwszej tabeli i „relikt” (najsilniejsze artefakty) to nazwy opisowe.

## Kiedy pojawia się chata misji

- Chaty misji są tylko wtedy, gdy włączona jest opcja **Misje i wydarzenia**.
- Stoją w neutralnych strefach: jedna na każde 50 pól boku mapy, co najmniej jedna, jeśli jest dla niej strefa.
- **65%** chat to misja (walka i jednorazowa nagroda), **35%** to usługa (najem albo sklep).
- Na większym morzu może stanąć chata misji na wodzie: pół na pół misja albo najem.
- Wygląd chaty zależy od terenu, a wygląd decyduje, kto w niej siedzi.

Gra ma 17 wyglądów: 16 na lądzie i 1 na wodzie. Generator używa wszystkich.

| Wygląd | Teren | Kto w środku |
|---|---|---|
| Igloo | śnieg, lód | Ład |
| Chata w grzybie | trawa, bagna, ziemia | Natura |
| Opuszczona chata | wulkan, piasek, trudny teren | Chaos |
| Obsydianowa chata | wulkan, ziemia, trudny teren | Śmierć (nieumarli), w połowie przypadków demony |
| Dom na farmie | trawa, ziemia | Życie |
| Zwykły dom | trawa, piasek, ziemia | Życie |
| Dom | trawa, piasek, ziemia | Życie |
| Zrujnowany dom | trawa, trudny teren, ziemia | Śmierć (nieumarli), w połowie przypadków demony |
| Dwór | trawa, ziemia | Życie |
| Sklep | trawa, trudny teren, ziemia | Życie |
| Jaskinia | trudny teren, ziemia, wulkan, podziemia | Chaos |
| Ziemianka | ziemia, trawa, piasek | Moc |
| Chata z kości | wulkan, ziemia, podziemia | Śmierć (nieumarli), w połowie przypadków demony |
| Mroczna świątynia | wulkan, ziemia, bagna | Chaos |
| Świątynia słońca | piasek, trudny teren | Ład |
| Miejsce mocy | trawa, trudny teren, bagna, wulkan, śnieg, piasek, ziemia, lód | Ład |
| Chata na wodzie | morze | Stworzenia morskie |

## Misja: pokonaj strażników

Przebieg jest zawsze taki sam:

1. *„Wnętrza strzegą: Troll (38). Walczyć?”* Możesz odmówić i wrócić później.
2. Po wygranej dostajesz nagrodę. Po przegranej lub ucieczce możesz spróbować jeszcze raz.
3. Potem chata jest pusta: *„Wnętrze jest puste. Strażnicy zostali już pokonani.”*

### Co można dostać

| Nagroda | Szansa | Ile |
|---|---|---|
| Stworzenia | 70% | lepsze stworzenia z tej samej pary, tabele niżej |
| Artefakt | 10% | losowy pomniejszy artefakt, a przy strażnikach wartych ponad 3000 doświadczenia główny artefakt |
| Surowce | 10% | 1500–12000 złota i co najmniej 3 sztuki kryształu, siarki, rtęci albo klejnotów |
| Doświadczenie | 10% | 500–15000, mniej więcej tyle, ile są warci strażnicy |

### Wielkość misji

Są cztery wielkości z szansą 40%, 30%, 20% i 10%. Siła stworzenia to pierwiastek z
*średnie obrażenia × atak × życie × obrona*, a strzelcy liczą się o 20% mocniej.
Czarującym liczy się co najmniej tyle, ile wojownikom dającym tyle samo doświadczenia. Zdolności
specjalne, takie jak podwójny cios, nie są wliczone.

- Każda frakcja ma sześć par. Śmierć ma trzy pary nieumarłych i trzy demonów, bo te grupy się nie mieszają.
  Na morzu są tylko trzy pary, bo gra ma trzy stworzenia morskie.
- Strażnicy i nagroda zawsze mają ze sobą coś wspólnego, np. latający pilnują latających, a czarujący czarujących.
- **Słabsi pilnują silniejszych:** strażnicy są razem co najmniej cztery razy silniejsi od nagrody.
- **Silniejsi pilnują słabszych** (krzyżowcy i chłopi, potwór morski i syreny): tu też strażnicy są cztery razy silniejsi.
- Przy innej sile potworów strażników jest od 0,85 do 1,6 raza tyle; nagroda w stworzeniach się nie zmienia.
- **Krzyżowcy pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 stworzenia. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast stworzeń
(od najmniejszej do największej misji).

#### Życie

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Balista | Katapulta | machiny | 41 → 1, 82 → 2, 123 → 3, 164 → 4 | 1800–7200 | 4500–12000 |
| Kusznik | Mnich | strzelcy | 89 → 2, 177 → 4, 266 → 6, 354 → 8 | 800–3200 | 2000–8000 |
| Giermek | Krzyżowiec | giermek i rycerz | 106 → 2, 211 → 4, 316 → 6, 421 → 8 | 700–2900 | 2000–7500 |
| Krzyżowiec | Czempion | rycerze | 21 → 2, 42 → 4, 62 → 6, 83 → 8 | 2600–10300 | 6500–12000 |
| Mnich | Anioł | słudzy nieba | 22 → 1, 43 → 2, 64 → 3, 86 → 4 | 2400–9200 | 6000–12000 |
| Krzyżowiec | Chłop | obrońcy ludu | 10 → 50, 20 → 100, 30 → 150, 40 → 200 | 1200–5000 | 3000–12000 |

#### Ład

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Mag | Dżinn | czarujący | 33 → 3, 66 → 6, 98 → 9, 131 → 12 | 1300–5000 | 3000–12000 |
| Dżinn | Zła czarownica | czarujący | 28 → 1, 56 → 2, 84 → 3, 111 → 4 | 2900–11700 | 7500–12000 |
| Krasnolud | Złoty golem | odporni na magię | 72 → 3, 143 → 6, 214 → 9, 286 → 12 | 600–2300 | 1500–5500 |
| Złoty golem | Smoczy golem | golemy | 39 → 1, 77 → 2, 115 → 3, 153 → 4 | 2200–8600 | 5500–12000 |
| Złoty golem | Naga | strażnicy skarbów | 20 → 2, 40 → 4, 60 → 6, 80 → 8 | 1100–4500 | 3000–11000 |
| Naga | Tytan | najsilniejsi w zwarciu | 17 → 1, 33 → 2, 49 → 3, 66 → 4 | 2700–10400 | 6500–12000 |

#### Natura

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Wilk | Biały tygrys | drapieżniki | 73 → 3, 145 → 6, 218 → 9, 290 → 12 | 800–3200 | 2000–8000 |
| Elf | Jednorożec | mieszkańcy lasu | 57 → 3, 113 → 6, 170 → 9, 226 → 12 | 2500–9700 | 6000–12000 |
| Osetnica | Modliszka | rośliny i owady | 19 → 1, 37 → 2, 55 → 3, 73 → 4 | 2000–7700 | 5000–12000 |
| Żywiołak ognia | Feniks | ogień | 30 → 1, 59 → 2, 89 → 3, 118 → 4 | 2200–8800 | 5500–12000 |
| Żywiołak ziemi | Gargantuan | ziemia | 35 → 1, 69 → 2, 103 → 3, 137 → 4 | 2700–10500 | 6500–12000 |
| Gryf | Czarodziejski smok | latający | 17 → 1, 33 → 2, 50 → 3, 66 → 4 | 2600–10200 | 6500–12000 |

#### Chaos

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Ork | Meduza | strzelcy | 46 → 3, 92 → 6, 138 → 9, 184 → 12 | 500–1800 | 1500–4500 |
| Minotaur | Gobliński rycerz | ciężka piechota | 37 → 2, 74 → 4, 110 → 6, 147 → 8 | 2000–7800 | 5000–12000 |
| Obserwator | Zmora | czarujący | 38 → 2, 75 → 4, 112 → 6, 149 → 8 | 1900–7600 | 5000–12000 |
| Troll | Hydra | bestie trudne do zabicia | 38 → 1, 76 → 2, 113 → 3, 151 → 4 | 2100–8200 | 5000–12000 |
| Ifrit | Czarny smok | latający, ogień | 35 → 1, 70 → 2, 105 → 3, 140 → 4 | 5600–15000 | 12000–12000 |
| Czarny smok | Demosmok | smoki | 8 → 1, 16 → 2, 23 → 3, 31 → 4 | 9900–15000 | 12000–12000 |

#### Śmierć (nieumarli)

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Duch | Wampir | latający, wysysają życie | 40 → 1, 80 → 2, 120 → 3, 160 → 4 | 1300–5300 | 3500–12000 |
| Zombie | Mumia | chodzące trupy | 46 → 4, 92 → 8, 137 → 12, 183 → 16 | 500–1800 | 1500–4500 |
| Wampir | Kościany smok | latający | 15 → 1, 30 → 2, 44 → 3, 59 → 4 | 3100–12100 | 7500–12000 |

#### Śmierć (demony)

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Chochlik | Gargulec | latający | 78 → 4, 156 → 8, 233 → 12, 311 → 16 | 500–1600 | 1500–4000 |
| Cerber | Lodowy demon | piechota piekieł | 43 → 2, 86 → 4, 129 → 6, 172 → 8 | 1900–7600 | 4500–12000 |
| Lodowy demon | Diabeł | demony | 15 → 1, 29 → 2, 43 → 3, 57 → 4 | 2400–8900 | 6000–12000 |

#### Moc

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Harpia | Ptak gromu | latający | 57 → 1, 114 → 2, 170 → 3, 227 → 4 | 2200–8900 | 5500–12000 |
| Centaur | Cyklop | miotacze | 46 → 1, 91 → 2, 136 → 3, 182 → 4 | 800–3300 | 2000–8000 |
| Centaur | Nomad | jeźdźcy | 30 → 3, 60 → 6, 89 → 9, 119 → 12 | 500–2100 | 1500–5500 |
| Berserker | Ogrzy mag | szał bojowy | 74 → 2, 148 → 4, 222 → 6, 296 → 8 | 600–2400 | 1500–6000 |
| Cyklop | Dziki zębacz | strzelcy | 19 → 1, 38 → 2, 57 → 3, 76 → 4 | 3900–15000 | 9500–12000 |
| Ogrzy mag | Behemot | olbrzymy | 30 → 1, 59 → 2, 89 → 3, 118 → 4 | 3000–11900 | 7500–12000 |

#### Chata misji na wodzie

| Strażnicy | Nagroda | Co ich łączy | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|---|
| Pirat | Syrena | morze | 92 → 4, 183 → 8, 274 → 12, 365 → 16 | 600–2600 | 1500–6500 |
| Syrena | Potwór morski | morze | 78 → 1, 155 → 2, 232 → 3, 310 → 4 | 3000–12100 | 7500–12000 |
| Potwór morski | Syrena | potwór więzi syreny | 4 → 20, 8 → 40, 12 → 60, 16 → 75 | 2500–10000 | 6000–12000 |

## Usługa: najem stworzeń

Połowa chat z usługą (w jaskini 75%) sprzedaje grupę stworzeń. Można odmówić. Nowa grupa
przychodzi 7 dni po zakupie: *„Naga (4) za 4250 sztuk złota. Nająć?”*.
Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują stworzenia morskie.

| Kto w środku | Stworzenia | W grupie | Cena |
|---|---|---|---|
| Chaos (tylko jaskinia) | Demosmok | 1 | 16000 sztuk złota i 8 siarki |
| Życie | Krzyżowiec | 5 | 4050 sztuk złota |
| Życie | Mnich | 6 | 4100 sztuk złota |
| Życie | Anioł | 2 | 10000 sztuk złota i 4 kryształów |
| Życie | Czempion | 4 | 10000 sztuk złota i 8 drewna i 8 rudy |
| Ład | Dżinn | 6 | 4100 sztuk złota |
| Ład | Naga | 4 | 4250 sztuk złota |
| Ład | Smoczy golem | 2 | 10000 sztuk złota i 8 rudy |
| Ład | Tytan | 2 | 10000 sztuk złota i 4 klejnotów |
| Natura | Żywiołak powietrza | 6 | 2600 sztuk złota |
| Natura | Żywiołak ziemi | 6 | 2800 sztuk złota |
| Natura | Żywiołak ognia | 6 | 2600 sztuk złota |
| Natura | Żywiołak wody | 6 | 2600 sztuk złota |
| Natura | Gryf | 4 | 4000 sztuk złota |
| Natura | Jednorożec | 5 | 4050 sztuk złota |
| Natura | Osetnica | 6 | 4100 sztuk złota |
| Natura | Czarodziejski smok | 2 | 10000 sztuk złota i 4 klejnotów |
| Natura | Modliszka | 2 | 10000 sztuk złota i 4 klejnotów |
| Natura | Feniks | 2 | 10000 sztuk złota i 4 rtęci |
| Chaos | Ifrit | 4 | 4250 sztuk złota |
| Chaos | Zmora | 4 | 4000 sztuk złota |
| Chaos | Czarny smok | 1 | 10000 sztuk złota i 4 siarki |
| Chaos | Hydra | 2 | 10000 sztuk złota i 4 rtęci |
| Śmierć (nieumarli) | Wampir | 3 | 4100 sztuk złota |
| Śmierć (nieumarli) | Kościany smok | 2 | 10000 sztuk złota i 4 kryształów |
| Śmierć (nieumarli) | Mroczny czempion | 2 | 10000 sztuk złota i 8 rudy |
| Śmierć (demony) | Lodowy demon | 4 | 4250 sztuk złota |
| Śmierć (demony) | Jadowity pomiot | 3 | 4100 sztuk złota |
| Śmierć (demony) | Diabeł | 2 | 10000 sztuk złota i 4 siarki |
| Moc | Cyklop | 3 | 2800 sztuk złota |
| Moc | Ogrzy mag | 6 | 2600 sztuk złota |
| Moc | Behemot | 2 | 6900 sztuk złota i 4 kryształów |
| Moc | Ptak gromu | 3 | 6750 sztuk złota i 6 rtęci |
| Chata misji na wodzie | Syrena | 8 | 1200 sztuk złota |
| Chata misji na wodzie | Potwór morski | 2 | 6500 sztuk złota |
| Chata misji na wodzie | Pirat | 10 | 900 sztuk złota |

## Usługa: sklep z artefaktami

Pozostałe chaty z usługą mają na półce trzy albo cztery losowe artefakty, sprzedawane po kolei:
następny widać dopiero po kupieniu poprzedniego. Towar się nie odnawia. Każdy zestaw ma szansę 1/3:

| Zestaw | Klasy artefaktów po kolei | Razem złota |
|---|---|---|
| Tani | przedmiot (750), skarb (1500), pomniejszy (3000) | 5250 |
| Średni | skarb (1500), pomniejszy (3000), główny (7000) | 11500 |
| Drogi | przedmiot (750), pomniejszy (3000), główny (7000), relikt (16000) | 26750 |

Do sklepów i nagród nie trafiają zwoje z zaklęciami ani Graal.
