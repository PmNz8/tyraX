# H2 · duże mapy · etap 2

**Do dalszych prób na PC wybieram wariant belt z pełną drabinką 2/4/8/16/32/64/128/256 m. Odradzam na razie port na PS2.** Przy dotychczasowym limicie uzyskał 17/32 terminów wobec 0/32 dla obu kontroli. W zwykłym ruchu zaliczył 14/28, a w 13/28 utrzymał wymaganą jakość od terminu do końca okna. Pozostałe cztery zdarzenia to gwałtowna zmiana wysokości z etapu 1.

## Identyczne limity

Master 32 768 m z etapu 1, rzeczywiste próbki FP32 co 2 m, zasięg 4096 m, profil disc, 4 499 327 B na cały teren i 7168 trójkątów ze szwami. Termin wymaga 95% poprawnych trafień dokładnie po 30 aktualizacjach, czyli 500,5 ms. Kolumny zwrotu i grzbietu pokazują udział poprawnych trafień w próbkach 48 × 48 z całej trasy, łącznie z zimnym startem.

|Wariant|Zwroty|Grzbiet|Zwykły ruch|Szybkie wznoszenie i zniżanie|Razem|Szczyt trójkątów na sześciu trasach|
|---|---:|---:|---:|---:|---:|---:|
|view64 + guard|34,00%|26,33%|0/28|0/4|0/32|6760|
|axis64 + guard|23,57%|17,88%|0/28|0/4|0/32|6768|
|hull|79,17%|80,02%|11/28|3/4|14/32|5655|
|**belt**|**84,80%**|**84,73%**|**14/28**|**3/4**|**17/32**|**6145**|

Największy zysk dało odrzucanie komórek poza widokiem przed wysyłką. Przy tych samych 40 podziałach szczyt na zwrotach spadł z 6712 do 2406 trójkątów przy niezmienionym wyniku 34,00%. Zapas pozwolił utrzymywać 192 podziały. Wariant belt zachowuje szczegóły również za kamerą. Przy obu obrotach na trasie turn osiągał cel od pierwszej aktualizacji. Wariant hull potrzebował 23 i 31 aktualizacji. Na nowej trasie w dolinie belt zaliczył oba terminy.

Drobniejsze siatki zaczynają przechodzić do docelowych wysokości na poruszającym się rodzicu. Na pełnej drabince w próbie ze 144 podziałami i idealnym I/O ten mechanizm poprawił zimne +30 z 20,07% do 94,26%. Na profilu disc poprawa wyniosła od 14,54% do 29,59%. W kwalifikacji belt w 12 z 15 niezaliczonych terminów wymagane dane były już dostępne dla co najmniej 95% trafień. Przyczyną pozostaje wybór geometrii i czas jej przejścia.

## Co dał skok 4×

Na trasie turn drabinka **2/4/16/64/256 m** ograniczyła liczbę odczytów z 18 do 12. Objętość po pominięciu poziomów spadłaby z 1 481 963 524 do 1 407 882 244 B, razem z bazą. Próby korzystały z rzeczywistych stron pod oryginalnymi adresami. Sprawdziłem również rozmiary i hashe zwartych zakresów.

Przy tej samej ocenie brak kroku 8 m wymagał kroku 4 m aż do 192 m. Rzadszy wariant przeliczył 534 441 wierzchołków wobec 453 762 i wysłał w szczycie 6889 trójkątów wobec 5531. Zaliczył **1/5 terminów na zwrotach i 1/4 na grzbiecie**. Pełny zaliczył 4/5 i 2/4. Pominięcie tylko 128 m także dało 1/5 i 1/4. Wszystkie drabinki przeszły testy geometrii, w tym odcinki i narożniki 1:4, odwrócenie faz oraz powrót do identycznego bufora.

## Osobne kompromisy

|Limit RAM i trójkątów|Podziały belt|Zwroty|Terminy na zwrotach|Grzbiet|Terminy na grzbiecie|
|---|---:|---:|---:|---:|---:|
|6 lub 8 MiB, 7168|192|84,80%|4/5|84,73%|2/4|
|6 MiB, 12 288|192|84,80%|4/5|84,73%|2/4|
|6 MiB, 12 288|288|86,14%|3/5|85,99%|2/4|
|8 MiB, 20 480|192|84,80%|4/5|84,73%|2/4|
|8 MiB, 20 480|384|86,09%|4/5|86,60%|3/4|

Większy cache przy tej samej geometrii nie pomógł na tych trasach. Rezerwacja podstawowa wynosi 4 493 742 B, w tym przeniesiony szacunek 1 710 638 B. Na zwrotach belt zapisał 161,0 MB rekordów wobec szacowanych 146,7 MB dla view. Przygotowanie i wysyłka wymagają osobnego sprawdzenia na konsoli.

## Co nadal blokuje integrację

- **Start i bezpieczeństwo.** Początkowa powierzchnia sięgała 2,10 m ponad kamerę. Wariant belt spełniał warunek bezpiecznego wpuszczenia od +21. Przy +30 osiągnął 94,91%, a od +31 utrzymał 95%. Z odczytem bazy to 544,7 ms, 12 dalszych odczytów i 360 448 B. Na pętli po pierwszym dopuszczeniu były jeszcze dwie aktualizacje z rozbieżnością wysokości pod kamerą. Trzeba utrzymać bramkę bezpieczeństwa także w ruchu.
- **Wysokość i powroty.** Patrząc pionowo w dół z 500 m, belt uzyskał 61,59% po +30 mimo dostępnych danych. Przy nawrocie po 1921,92 m było 94,52%, a po 2802,8 m 94,36%. Dłuższy przejazd wymusił 123 eksmisje i 63 ponowne wczytania. Po oddaniu pełnego cache jakość wróciła po 27 aktualizacjach. Skoki po mapie na wolnym nośniku pozostają próbą skrajną.
- **Kolizje i ruch powierzchni.** Dodatkowa próba z wyprzedzeniem samej strony kolizji o 0,4 s usunęła 11 przerw na łagodnym zniżaniu i sześć w próbie agresywnej. Zachowała termin po presji, lecz przy drganiach ±2,5 cm nadal wystąpiły dwie przerwy po pierwszym poprawnym odczycie. Szczyt ruchu zachowanej siatki na zwrotach to 7,16 m na aktualizację, z uwzględnieniem odległych i niewidocznych punktów. Wolniejsze przejście ograniczyło go do 3,58 m za cenę jednego terminu.
- **Dokładność.** W 52 844 aktualizacjach C++ odtworzył decyzje modelu. Maksymalna różnica wysokości w kontroli powierzchni wyniosła 0,031 mm. W 53 549 568 promieniach testu 48 × 48 spakowane trójkąty i model siatki zgadzały się co do trafień. Dla 3031 trafień różnica głębokości przekroczyła 0,1 mm. Największa wyniosła 5,05 mm na niemal stycznym promieniu. To osobna kontrola względem błędu obrazu wobec mastera.

**Następny krok na PC** to wybór geometrii zależny od nachylenia kamery, kontrola limitu przy dowolnym obrocie i utrzymanie bezpiecznej powierzchni pod kamerą. Bez tego oraz pomiaru ścieżki odbiorcy nie ma podstaw do potwierdzenia celu 10 ms. Ten etap nie zmieniał TyraX ani buildów PS2.

[Pełne tabele](results/TABLES.md) · [Zdarzenia](results/EVENTS.md) · [Pary kontrolne i opóźnienia](results/DIAGNOSTICS.md) · [Metoda](MODEL.md) · [Budżet](COST.md) · [Odtworzenie](RESUME.md)

![Dane i jakość w kolejnych aktualizacjach](results/figures/reaction.png)

![Ten sam widok grzbietu, krok i błąd](results/figures/ridge.png)
