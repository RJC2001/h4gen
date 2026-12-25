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

| Wygląd | Teren | Kto w środku |
|---|---|---|
| Igloo | śnieg, lód | Ład |
| Chata w grzybie | trawa, bagna, ziemia | Natura |
| Opuszczona chata | wulkan, piasek, trudny teren | Chaos |
| Obsydianowa chata | wulkan, ziemia, trudny teren | Śmierć (nieumarli), w 35% przypadków demony |
| Dom na farmie | trawa, ziemia | Życie |
| Zwykły dom | trawa, piasek, ziemia | Życie |
| Dom | trawa, piasek, ziemia | Życie |
| Zrujnowany dom | trawa, trudny teren, ziemia | Śmierć (nieumarli), w 35% przypadków demony |
| Dwór | trawa, ziemia | Życie |
| Sklep | trawa, trudny teren, ziemia | Życie |
| Jaskinia | trudny teren, ziemia, wulkan, podziemia | Jaskinia |
| Ziemianka | ziemia, trawa, piasek | Moc |
| Chata z kości | wulkan, ziemia, podziemia | Śmierć (nieumarli), w 35% przypadków demony |
| Mroczna świątynia | wulkan, ziemia, bagna | Chaos |
| Świątynia słońca | piasek, trudny teren | Ład |
| Miejsce mocy | trawa, trudny teren, bagna, wulkan, śnieg, piasek, ziemia, lód | Ład |

## Misja: pokonaj strażników

Przebieg jest zawsze taki sam:

1. *„Wnętrza strzegą: Meduza (42). Walczyć?”* Możesz odmówić i wrócić później.
2. Po wygranej dostajesz nagrodę. Po przegranej lub ucieczce możesz spróbować jeszcze raz.
3. Potem chata jest pusta: *„Wnętrze jest puste. Strażnicy zostali już pokonani.”*

### Co można dostać

| Nagroda | Szansa | Ile |
|---|---|---|
| Stworzenia | 70% | lepsze stworzenia z tej samej pary, tabele niżej |
| Artefakt | 10% | losowy pomniejszy artefakt, a przy strażnikach wartych ponad 1500 doświadczenia główny artefakt |
| Surowce | 10% | 1500–12000 złota i co najmniej 3 sztuki kryształu, siarki, rtęci albo klejnotów |
| Doświadczenie | 10% | 500–15000, mniej więcej tyle, ile są warci strażnicy |

### Wielkość misji

Są cztery wielkości z szansą 40%, 30%, 20% i 10%. Siła stworzenia to pierwiastek z
*średnie obrażenia × atak × życie × obrona*, a strzelcy liczą się o 20% mocniej.
Czarującym liczy się co najmniej tyle, ile wojownikom dającym tyle samo doświadczenia. Zdolności
specjalne, takie jak podwójny cios, nie są wliczone.

- **Słabsi pilnują silniejszych:** strażnicy są razem co najmniej dwa razy silniejsi od nagrody.
  Gdyby było ich ponad 240, misja się zmniejsza, dlatego niektóre pary mają mniej wielkości.
- **Silniejsi pilnują słabszych** (krzyżowcy i chłopi): nagroda jest warta połowę siły strażników.
- Przy innej sile potworów strażników jest od 0,85 do 1,6 raza tyle; nagroda w stworzeniach się nie zmienia.
- **Krzyżowcy pilnujący chłopów** nie pojawią się, jeśli na mapie stoi już siedlisko chłopów.
  Losowe siedlisko im nie przeszkadza, bo nie wiadomo, kto w nim będzie.

### Wszystkie pary

Zapis **42 → 2** znaczy: 42 strażników, a w nagrodę 2 stworzenia. W kolumnach „Doświadczenie”
i „Złoto” jest to, co dostaniesz, jeśli wylosuje się taka nagroda zamiast stworzeń
(od najmniejszej do największej misji).

#### Życie

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Balista | Katapulta | 25 → 1, 49 → 2, 73 → 3, 97 → 4 | 1100–4300 | 3000–10500 |
| Krzyżowiec | Chłop | 5 → 50, 10 → 100, 15 → 150, 20 → 200 | 600–2500 | 1500–6000 |
| Krzyżowiec | Czempion | 11 → 2, 21 → 4, 31 → 6, 42 → 8 | 1400–5200 | 3500–12000 |
| Mnich | Anioł | 11 → 1, 22 → 2, 32 → 3, 43 → 4 | 1200–4600 | 3000–11500 |
| Giermek | Krzyżowiec | 79 → 3, 158 → 6, 237 → 9 | 600–1700 | 1500–4000 |
| Pikinier | Mnich | 29 → 4, 57 → 8, 85 → 12, 113 → 16 | 1000–4000 | 2500–10000 |

#### Ład

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Niziołek | Tytan | 174 → 1 | 1200 | 3000 |
| Mag | Zła czarownica | 38 → 1, 76 → 2, 114 → 3, 151 → 4 | 1400–5700 | 3500–12000 |
| Złoty golem | Smoczy golem | 20 → 1, 39 → 2, 58 → 3, 77 → 4 | 1100–4300 | 3000–11000 |
| Złoty golem | Naga | 15 → 3, 30 → 6, 45 → 9, 60 → 12 | 800–3400 | 2000–8500 |
| Mag | Dżinn | 22 → 4, 44 → 8, 66 → 12, 88 → 16 | 800–3300 | 2000–8500 |
| Krasnolud | Naga | 89 → 3, 177 → 6 | 700–1400 | 2000–3500 |

#### Natura

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Żywiołak ognia | Feniks | 15 → 1, 30 → 2, 45 → 3, 59 → 4 | 1100–4400 | 3000–11000 |
| Rusałka | Jednorożec | 133 → 3 | 900 | 2500 |
| Jednorożec | Czarodziejski smok | 10 → 1, 19 → 2, 28 → 3, 38 → 4 | 1200–4600 | 3000–11500 |
| Osetnica | Modliszka | 10 → 1, 19 → 2, 28 → 3, 37 → 4 | 1000–3900 | 2500–9500 |
| Wilk | Gryf | 99 → 3, 197 → 6 | 1100–2200 | 2500–5500 |
| Elf | Jednorożec | 29 → 3, 57 → 6, 85 → 9, 113 → 12 | 1200–4900 | 3000–12000 |

#### Chaos

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Minotaur | Czarny smok | 56 → 1, 112 → 2, 167 → 3, 223 → 4 | 3000–11800 | 7500–12000 |
| Meduza | Hydra | 27 → 1, 53 → 2, 79 → 3, 105 → 4 | 1400–5500 | 3500–12000 |
| Obserwator | Zmora | 28 → 3, 56 → 6, 84 → 9, 112 → 12 | 1400–5700 | 3500–12000 |
| Troglodyta | Ifrit | 85 → 3, 170 → 6 | 700–1400 | 1500–3500 |
| Ifrit | Czarny smok | 18 → 1, 35 → 2, 53 → 3, 70 → 4 | 2900–11300 | 7000–12000 |
| Zmora | Hydra | 6 → 1, 12 → 2, 18 → 3, 24 → 4 | 900–3600 | 2000–9000 |

#### Śmierć (nieumarli)

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Szkielet | Wampir | 97 → 2, 194 → 4 | 600–1200 | 1500–3000 |
| Zombie | Wampir | 55 → 2, 110 → 4, 164 → 6, 219 → 8 | 600–2200 | 1500–5500 |
| Mumia | Kościany smok | 35 → 1, 69 → 2, 103 → 3, 137 → 4 | 1400–5300 | 3500–12000 |
| Wampir | Kościany smok | 8 → 1, 15 → 2, 22 → 3, 30 → 4 | 1600–6200 | 4000–12000 |
| Wampir | Mroczny czempion | 11 → 1, 22 → 2, 33 → 3, 43 → 4 | 2300–8800 | 5500–12000 |
| Duch | Wampir | 40 → 2, 80 → 4, 120 → 6, 160 → 8 | 1300–5300 | 3500–12000 |

#### Śmierć (demony)

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Chochlik | Lodowy demon | 174 → 3 | 900 | 2000 |
| Cerber | Diabeł | 39 → 1, 77 → 2, 115 → 3, 153 → 4 | 1700–6700 | 4500–12000 |
| Lodowy demon | Diabeł | 8 → 1, 15 → 2, 22 → 3, 29 → 4 | 1300–4600 | 3000–11500 |
| Cerber | Jadowity pomiot | 32 → 2, 64 → 4, 96 → 6, 128 → 8 | 1400–5600 | 3500–12000 |
| Gargulec | Gargantuan | 50 → 1, 99 → 2, 149 → 3, 198 → 4 | 1900–7500 | 5000–12000 |

#### Moc

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Harpia | Ptak gromu | 29 → 1, 57 → 2, 85 → 3, 114 → 4 | 1100–4400 | 3000–11000 |
| Cyklop | Behemot | 8 → 1, 15 → 2, 22 → 3, 30 → 4 | 1600–6100 | 4000–12000 |
| Nomad | Cyklop | 19 → 2, 37 → 4, 56 → 6, 74 → 8 | 1000–3800 | 2500–9500 |
| Centaur | Ogrzy mag | 46 → 4, 91 → 8, 136 → 12, 181 → 16 | 800–3300 | 2000–8000 |
| Ogrzy mag | Dziki zębacz | 19 → 1, 38 → 2, 57 → 3, 76 → 4 | 1900–7700 | 5000–12000 |
| Berserker | Cyklop | 74 → 2, 148 → 4, 222 → 6 | 600–1800 | 1500–4500 |

#### Jaskinia

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Gobliński rycerz | Demosmok | 23 → 1 | 3600 | 9000 |
| Minotaur | Czarny smok | 56 → 1, 112 → 2, 167 → 3, 223 → 4 | 3000–11800 | 7500–12000 |
| Ifrit | Czarny smok | 18 → 1, 35 → 2, 53 → 3, 70 → 4 | 2900–11300 | 7000–12000 |

#### Chata misji na wodzie

| Strażnicy | Nagroda | Wielkości | Doświadczenie | Złoto |
|---|---|---|---|---|
| Syrena | Potwór morski | 39 → 1, 78 → 2, 116 → 3, 155 → 4 | 1500–6000 | 4000–12000 |

## Usługa: najem stworzeń

Połowa chat z usługą (w jaskini 75%) sprzedaje grupę stworzeń. Można odmówić. Nowa grupa
przychodzi 7 dni po zakupie: *„Naga (4) za 4250 sztuk złota. Nająć?”*.
Chaty z usługą na lądzie mają strażnika przed wejściem, a najem na morzu pilnują stworzenia morskie.

| Kto w środku | Stworzenia | W grupie | Cena |
|---|---|---|---|
| Jaskinia | Demosmok | 1 | 16000 sztuk złota i 8 siarki |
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
| Śmierć (nieumarli) | Lodowy demon | 4 | 4250 sztuk złota |
| Śmierć (nieumarli) | Wampir | 3 | 4100 sztuk złota |
| Śmierć (nieumarli) | Jadowity pomiot | 3 | 4100 sztuk złota |
| Śmierć (nieumarli) | Diabeł | 2 | 10000 sztuk złota i 4 siarki |
| Śmierć (nieumarli) | Kościany smok | 2 | 10000 sztuk złota i 4 kryształów |
| Moc | Cyklop | 3 | 2800 sztuk złota |
| Moc | Ogrzy mag | 6 | 2600 sztuk złota |
| Moc | Behemot | 2 | 6900 sztuk złota i 4 kryształów |
| Moc | Ptak gromu | 3 | 6750 sztuk złota i 6 rtęci |
| Śmierć (demony) | Chochlik | 28 | 650 sztuk złota |
| Śmierć (demony) | Cerber | 7 | 1650 sztuk złota |
| Śmierć (demony) | Jadowity pomiot | 3 | 4100 sztuk złota |
| Śmierć (demony) | Diabeł | 2 | 10000 sztuk złota i 4 siarki |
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
