# H2 · duże mapy · etap 4

**PC — zachować B1 jako bazę i C1 jako częściowego finalistę.** C1 utrzymuje wszystkie wcześniejsze zaliczenia B1 i F1. Przy presji na geometrię pozwala iść tam, gdzie poprzednie wersje zatrzymywały gracza. Ceną są dłuższe rozruchy, większy lokalny skok podłoża i droższe pakowanie awaryjne. Bezwarunkowa zamiana B1 byłaby przedwczesna.

**EE — najpierw obniżyć koszt testów widoczności.** Natywny ELF przeszedł porównanie obliczeń i wysłał geometrię przez TyraX do VU1 i GS w PCSX2. Nawet przy nieruchomej kamerze większość kosztu zostaje po wyłączeniu zapisu rekordów. Fizyczna konsola była niedostępna. **Cel 10 ms pozostaje niepotwierdzony.**

[Instrukcja wznowienia](RESUME.md) · [Pomiary EE](results/EE.md) · [Pełny wektor terminów](results/EVENTS.md) · [Ruch i blokady](results/GROUND.md) · [Film z limitem 3000](results/film/turn3000.mp4) · [Draft PR #12](https://github.com/PmNz8/tyraX/pull/12)

## 1. Stan i zakres porównania

Zweryfikowałem checkout, manifest i 572 pozycje paczki etapu 3, cztery duże pliki wejściowe oraz otwarte szkice [#10](https://github.com/PmNz8/tyraX/pull/10) i [#11](https://github.com/PmNz8/tyraX/pull/11). Baza to 6f9f8eefa4d1689ab044e04b931cffdcf0ec8f1e, etap 2 to e2dd961edb8332f6ad96bccfe68a52e39727b347. [Krótkie kontrole](results/input-controls.txt) przeszły. Nowa gałąź codex/h2-large-maps-ground-ee zachowuje poprzednie katalogi i PR-y. Identyfikator końcowego commitu znajduje się w PACKAGE.json w katalogu głównym ZIP-u.

Świat mierzy 32 768 × 32 768 m. Master FP32 ma 16 385² próbek co 2 m. Użyłem istniejących danych, w tym drabinki 2–256 m i stron 65². Główny profil to disc, promień 4096 m, 7168 trójkątów po doliczeniu szwów, 4 499 327 B i krok 1001/60000 s. Termin +30 oznacza 500,5 ms. Każde zaliczenie wymaga co najmniej 95% trafień według historycznych pasm poziomych i reguły końca przejścia. Niebo bez trafień nie zwiększa wyniku.

Wykonałem **150 pełnych przebiegów, 138 594 aktualizacje** i 615 okien. W każdej klatce obserwator kontrolował faktyczną powierzchnię i strumień. 84 wspólne przebiegi B1 i F1 zgadzają się z etapem 3 we wszystkich zachowanych licznikach deterministycznych. Dodatkowo każdy wariant dostał te same 32 terminy i 1156 klatek w 16 sekwencjach 144². [Zestawienie przypadków](results/CASES.md) obejmuje również inne nośniki, wycinki świata, promienie 512, 1024 i 2048 m, opóźniony odbiór oraz płaski teren.

## 2. Wybór wariantu

B1 to zamrożony belt, F1 to pełny wariant etapu 3. Wszystkie aktualizują morphing co klatkę. Nie powtarzałem M2. W [odsiewie](results/pilots.json.gz) samo szybsze przejście na lap dawało pierwszą zgodę już w klatce 9, po czym wracało 9 zablokowanych klatek i prawie podwajał się szczyt ruchu siatek. Same sondy nie usunęły powrotów na exchange. Połączenie obu nadal dawało tam 26 zablokowanych klatek po starcie.

W [zamrożonym C1](plan.json) przy szybkim starcie blisko ziemi sprawdzam gotowość siatki 16 m, zmianę podpisanego błędu podłoża i dwie sondy wzdłuż bieżącej prędkości. Drobniejsze poziomy mogą rosnąć o jeden krok szybciej podczas oczekiwania. Każda klatka nadal wymaga prawdziwej kolizji, odchylenia do 0,25 m i prześwitu co najmniej 0,1 m. Mechanizm ogranicza ryzyko w badanych trasach. Nie gwarantuje zachowania przy dowolnym przyszłym manewrze.

Na podejściu do granicy oraz podczas szybkiego wznoszenia z płytkim widokiem C1 stosuje priorytety B1. Przy silnym pochyleniu i zwykłym ruchu wewnątrz świata zachowuje mechanizm F1. Po zniesieniu presji na pamięć zmianę priorytetów może wywołać również obrót. Selekcja nie zna nazwy trasy ani przyszłych pozycji. [Szczegóły metody](METHOD.md) podają progi, koszty, wyjątki i źródła danych.

| Wariant | +30 w 48² | Od +30 do końca okna w 48² | +30 w 144² | Suma blokad na sześciu trasach | W tym po wcześniejszej zgodzie |
|---|---:|---:|---:|---:|---:|
| B1 | 17/32 | 14/32 | 18/32 | 108 | 8 |
| F1 | 20/32 | 15/32 | 20/32 | 102 | 2 |
| C1 | 20/32 | 15/32 | 20/32 | 105 | 0 |

W 48² wszystkie trzy dodatkowe zaliczenia przypadają na long w klatkach 150, 3030 i 3090. Tylko 3030 utrzymuje się do końca okna. W tym punkcie sam B1 ma 94,517% w 48² i 97,402% w 144². Zyski C1 w wyższej rozdzielczości dotyczą pozostałych dwóch terminów. W krótkich filmach próg 95% wypada różnie między rozdzielczościami w 7 klatkach B1, 18 F1 i 20 C1. Pełne utrzymanie oceniam na gęstych zapisach 48². [Wszystkie okna](results/WINDOWS.md) i [wyniki klatka po klatce](results/metrics.json.gz) zachowują oba odczyty tam, gdzie zostały wykonane.

## 3. Podłoże

Każde pole zawiera pierwszą zgodę, pierwszą zgodę utrzymaną do końca, sumę zablokowanych klatek i liczbę zablokowanych klatek po starcie. Numery klatek zaczynają się od zera. [Pełna tabela](results/GROUND.md) podaje również długości blokad, liczbę epizodów, milisekundy, przyczyny, czas scenariusza i jakość +30.

| Scenariusz | B1 | F1 | C1 |
|---|---|---|---|
| start | 21 / 21 / 21 / 0 | 21 / 21 / 21 / 0 | 21 / 21 / 21 / 0 |
| lap | 18 / 22 / 20 / 2 | 18 / 22 / 20 / 2 | 23 / 23 / 23 / 0 |
| exchange | 3 / 40 / 28 / 25 | 3 / 40 / 28 / 25 | 39 / 39 / 39 / 0 |
| high | 21 / 435 / 27 / 6 | 21 / 21 / 21 / 0 | 21 / 21 / 21 / 0 |
| descent | 20 / 2138 / 31 / 11 | 20 / 20 / 20 / 0 | 20 / 20 / 20 / 0 |
| jitter | 4 / 8 / 6 / 2 | 4 / 4 / 4 / 0 | 4 / 4 / 4 / 0 |
| pressure | 3 / 3 / 3 / 0 | 3 / 3 / 3 / 0 | 3 / 3 / 3 / 0 |
| breakwater | 3 / 3 / 3 / 0 | 3 / 3 / 3 / 0 | 12 / 12 / 12 / 0 |

Na 17 podstawowych trasach bez teleportów, z wyłączeniem edge i stress, B1/F1/C1 tracą odpowiednio 272/253/268 klatek i wracają do blokady na 46/27/0 klatek. **C1 poprawia ciągłość kosztem dodatkowych 15 klatek oczekiwania wobec F1.** Na lap stabilna zgoda jest o klatkę później. Na exchange przychodzi o klatkę wcześniej, lecz suma oczekiwania rośnie z 467,1 do 650,7 ms. Na wyłączonej ze strojenia trasie breakwater C1 ma 89,26% jakości całego przejazdu, tyle co F1, przy starcie opóźnionym o 9 klatek. Na znanej crossing obie wersje osiągnęły 90,22%.

W osobnym [teście zatrzymania](results/player.json.gz) odmowa zeruje przesunięcie modelowego gracza, a żądania, odczyty i zegar dalej działają. Przyjmowana jest wyłącznie pozycja zgodna z wyświetlaną powierzchnią i faktycznie dostępną kolizją. W 150 klatkach exchange B1/F1/C1 przebyły 88,755 / 84,751 / 78,078 m. Po otwarciu ponownie czekały przez 14 / 20 / 0 klatek. Na lap uzyskały 86,086 / 86,086 / 82,749 m i 7 / 7 / 0 takich klatek. Na walk z limitem 3000 tylko C1 ruszył i przeszedł 3,443 m. Te ścieżki mają inne pozycje od historycznego przejazdu.

Teleport przy powolnym nośniku pozostaje jawnie widocznym oczekiwaniem. Na stress skoki w klatkach 0 i 2 kończą okna przed zgodą, po skoku w 5 pierwsza zgoda przychodzi po 8 klatkach, a po skoku w 110 po 44 klatkach w C1 i F1 wobec 50 w B1. Powrót w 470 korzysta z danych już w pamięci. Na edge skok w 221 oznacza 20 zablokowanych klatek do 241. Największy błąd podłoża C1 przy zgodzie wyniósł 0,24767 m, minimalny prześwit 1,69382 m.

## 4. Geometria pod presją

Przy 7168 mechanizm awaryjny nie uruchamiał się. Maksima B1/F1/C1 to 6233/5889/5889 wysłanych trójkątów. Przy przepełnieniu C1 porządkuje aktywne podziały od kontaktu i jego zależności, potem uzupełnia widok. Wykonuje maksymalnie siedem przeliczeń liczby trójkątów bez zapisu oraz jedno ponowne pakowanie w tym samym niewysłanym banku. Zmiana sąsiada koryguje rzeczywistą wysokość na szwie i odbiera zaliczenie niepełnemu wierzchołkowi.

| Trasa i limit | Jakość B1 / F1 / C1 | C1 blisko / średnio / daleko | Klatki z ograniczeniem C1 | Blokady C1 |
|---|---|---|---:|---:|
| turn 3000 | 1,39 / 1,45 / 75,18% | 90,96 / 71,07 / 49,32% | 339 / 361 | 14 |
| walk 3000 | 3,08 / 3,08 / 58,90% | 91,75 / 59,16 / 51,82% | 402 / 421 | 21 |
| descent 3000 | 2,78 / 2,78 / 79,34% | 95,91 / 60,92 / 86,12% | 2881 / 3001 | 20 |
| turn 4500 | 20,83 / 22,32 / 88,07% | 91,41 / 84,26 / 87,30% | 263 / 361 | 14 |
| walk 4500 | 3,63 / 3,64 / 87,14% | 91,75 / 81,26 / 87,55% | 395 / 421 | 21 |
| descent 4500 | 60,39 / 72,88 / 88,02% | 95,91 / 77,11 / 92,20% | 587 / 3001 | 20 |

[Pełne wyniki ograniczania geometrii](results/LIMITS.md) obejmują też arc i edge oraz koszty pierwszej i kolejnych prób.

Na turn 3000 C1 wykonał 700 prób zapisu, porzucił 3 051 000 rekordów wierzchołków i wykonał 2373 przejścia zliczające. Na relief wszystkie warianty wróciły do identycznych CRC, liczby trójkątów i jakości przejazdu kontrolnego w pierwszej klatce po powrocie limitu, czyli w 146. W samym oknie presji 52–145 liczba odmów wyniosła 90/90/0. Osobna [próba negatywna](results/minimum.json.gz) przewiduje dokładnie 2592 trójkąty pełnej siatki bazowej bez cullingu. Przy braku miejsca na wymagane podparcie C1 odmówił ruchu we wszystkich 18 klatkach mimo zerowego chwilowego błędu wysokości. Po przywróceniu limitu wznowił ruch od razu.

[Kontrola topologii](results/proof.json.gz) sprawdziła 419 rozwiniętych siatek bez cullingu, w tym narożniki, cofanie faz i zmiany szwów. Wszystkie zachowały powierzchnię, kierunki i zgodność par krawędzi. W pełnym pomiarze brak pominiętych trafień względem niezależnej rasteryzacji. Dwa dodatkowe trafienia B1 przeszły zachowany test wszystkich trójkątów na stycznej. Maksymalny zmierzony błąd siatek oraz krawędzi wyniósł 0,00003052 m. Utrzymane zostały obie blokady banków i testy opóźnionego odbiorcy.

## 5. Jakość wyboru i cena zmian

Na high +30 C1 przywrócił **77,10%** wobec 55,33% F1. Na edge 150 odzyskał **79,59%** wobec 73,93%. Na przeciwnym narożniku w 371 jakość spadła z 94,40 do 93,96% i na początku edge doszła jedna klatka oczekiwania. W całym high jakość C1 wyniosła 92,44% wobec 92,60% B1. Na orient pozostaje 84,41% wobec 84,93% B1, na arc 92,02% wobec 90,15% B1. Zmiana priorytetów nie usunęła wszystkich ograniczeń.

Z 500 m C1 zachował wynik F1 przy nadirze i 65°. W klatkach 150 i 270 na descent jest to 73,35 i 81,47% wobec 61,59 i 70,53% B1. W nadirze 503 z 2304 trafień ma za duży krok. W paśmie 96–192 m aż 249 trafień używa 16 m zamiast wymaganych 8 m. Pod kątem 65° wszystkie 168 trafień w paśmie 32–96 m ma krok 8 m przy limicie 4 m. W klasyfikacji głównej odpowiednio 111 i 97 chybień wynika z trwałych szwów, 14 i 15 z braku źródła. W tych dwóch próbkach nie było błędów przypisanych aktywnemu morphingowi. [Histogramy pasm](results/BANDS.md) zachowują poziome odległości.

Na swivel po zniesieniu presji przy zerowej prędkości XZ F1 zmienia zestaw podczas obrotu yaw o 324 elementy, po skoku pitch o zero. C1 zmienia odpowiednio 324 i 88. W +30 od rozpoczęcia yaw wynik wzrasta z 74,38 do 81,12%. Po samym pochyleniu oba mają 100%. Ceną C1 jest wzrost łącznej liczby zmian z 516 do 692 i nawrotów faz z 162 do 244. Maksymalna kolejka obu wynosi 20. Na lap szczyt ruchu bliskiej, widocznej powierzchni wzrasta z 0,409 do 0,507 m. To miara zmiany między klatkami w stałym punkcie, odrębna od błędu kolizji przy graczu. [Praca i kolejki](results/WORK.md).

Model rezerwuje 4 493 742 / 4 493 998 / 4 494 510 B dla B1/F1/C1 w głównym porównaniu. Pozostaje w nim 1 710 638 B silnika. Najwyższa rezerwacja C1 na profilu fast wyniosła 4 498 542 B. Na PC zmierzyłem całą aktualizację Python+C++ po rozgrzewce w trzech porównywalnych powtórzeniach. Na turn, ridge i descent łącznie po 11 979 próbek dało średnią 1,080 / 1,006 / 1,021 ms, P99 2,737 / 1,923 / 2,095 ms. Rozrzut nie uzasadnia wniosku o przyspieszeniu. Na turn 3000 koszt wzrósł z 1,128 ms F1 do 1,535 ms C1. [Pełne czasy hosta](results/HOST.md).

## 6. Wynik EE i dalsza decyzja

[ELF](ee/H4.elf) wykonuje wybór, aktualizację faz w C++, rzeczywiste mieszanie i tworzenie siatek, culling, szwy, zapis obu banków, konwersję do StaPip, przekazanie i synchronizację. Gotowość stron i stan początkowy pochodzą z nagrania. Poza zakresem są obsługa nośnika, wybór i zwalnianie stron, piny, pełna polityka gracza i gra. W 12 krótkich sekwencjach na wariant sprawdziłem 33 różne kroki po rozgrzewce w trzech powtórzeniach. To celowo mieszany zbiór, obejmujący piki, start i stres 3000. Wyniki w tabeli są **milisekundami modelu PCSX2**, po 99 próbek na wiersz. [Metoda, warianty, zegar, pamięć i format](EE_METHOD.md).

| Wariant | Średni CPU do gotowego banku | W tym siatki | W tym culling i pakowanie | CPU do zakończenia GS | Cała klatka średnio / P99 / max |
|---|---:|---:|---:|---:|---:|
| B1 | 374,73 | 56,32 | 317,82 | 376,37 | 384,91 / 877,60 / 877,62 |
| F1 | 356,71 | 61,52 | 294,52 | 358,42 | 366,54 / 1005,43 / 1005,43 |
| C1 | 404,34 | 61,52 | 342,14 | 406,08 | 414,22 / 1022,81 / 1022,81 |

Dla C1 sam wybór trwał średnio 0,430 ms, obsługa faz i przypisanie źródeł 0,243 ms, kopiowanie do Vec4 0,614 ms, pakiety i wysłanie 0,988 ms, końcowe oczekiwanie VIF1 i GS około 0,137 ms. W endFrame 8,072 z 8,080 ms przypada na prezentację. Pomiary całych przedziałów są bezpośrednie. Krótkie sekwencje nie pozwalają prognozować produkcyjnego P99.

Na nieruchomym widoku C1 samo zliczenie tego samego wyniku po cullingu zajęło 187,84 ms wobec 192,30 ms pełnego pakowania. Na oknie z wymuszonym limitem pełne pakowanie C1 zajęło 1002,61 ms wobec 216,74 ms F1, który usuwał niemal cały detal. Dodatkowe przejścia po tych samych płaszczyznach są bardzo drogie. Na identycznym B1 zmiana mieszania FP64 na Q24 zmniejszyła średni koszt siatek z 56,32 do 50,93 ms i całego CPU z 374,73 do 369,34 ms. Uproszczone FP32 osiągnęło 11,37 ms dla siatek, lecz w 21 próbkach przekroczyło tolerancję 0,0001 m. [Rozkłady czasów](results/EE_DISTRIBUTIONS.md) i [audyt kodu wynikowego](ee/audit.json) pokazują m.in. programowe operacje FP64 i koszt konwersji Q24.

Program pomiarowy zajmuje szacunkowo 7 168 000 B razem z kodem, osadzonym wejściem 1 839 312 B i pełną rezerwą stosu. Wydzielone dane terenu z adapterem i 23 widocznymi stronami to 2 559 276 B. Przeliczenie na 51 slotów oraz wcześniejszą rezerwę silnika daje 4 749 438 B, o 250 111 B ponad limit. Jest to bilans planistyczny. Docelowy podział kosztów wymaga potwierdzenia po integracji.

**Następny krok** to konserwatywny test brył całych kafli przed testami komórek, pamiętanie wyników widoczności między próbami ograniczenia oraz pomiar wariantu ze sprawdzoną arytmetyką płaszczyzn. Trzeba też zredukować tymczasowe kafle i dodatkową kopię pozycji. Wynik z PCSX2 uzasadnia kolejność prac. Dopiero pomiar na fizycznym EE z obsługą danych i odbiorcy pozwoli ocenić rzeczywisty zapas gry.
