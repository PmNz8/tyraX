# TyraX H2 · duże mapy · etap 3

**Decyzja 2 z instrukcji. Zachowuję wariant częściowy F1 do dalszych prób na PC. Kontrolą pozostaje belt z etapu 2.** F1 zaliczył 20 z 32 terminów i zachował wszystkie 17 wcześniejszych zaliczeń. Dwa z trzech dodatkowych sukcesów nie utrzymały się do końca okna. F1 poprawia dobór detalu w locie i dostępność kolizji, ale pogarsza niektóre widoki i zwiększa liczbę przeliczanych wysokości. Nie włączam M2 domyślnie. Następny krok to ograniczona poprawka na PC przed pomiarem docelowej ścieżki.

[Pełny wektor](results/EVENTS.md) · [Wszystkie okna](results/WINDOWS.md) · [252 przebiegi](results/CASES.md) · [Praca i bezpieczeństwo](results/WORK.md) · [Czasy](results/TIMING.md) · [Obraz w ruchu](results/MOTION.md) · [Odtworzenie](RESUME.md)

## 1. Co zmieniło się w wyniku

Każdy z sześciu wariantów przeszedł 42 próby. To 239 574 aktualizacje sceny, każda ze sprawdzeniem kolizji i strumienia. Historyczna szóstka tras liczy 10 328 klatek na wariant. Próg pozostał na 95% przy dokładnym +30, czyli 500,5 ms. W kolumnie „utrzymane” wszystkie kolejne klatki z trafieniami muszą spełniać próg. Ostatnia kolumna to suma zaliczonych trafień podzielona przez wszystkie trafienia mastera na sześciu trasach, wraz z zimnym startem.

| Wariant | Terminy 48² | Zwykłe 48² | Utrzymane zwykłe | Utrzymane razem | Terminy 144² | Całe trasy 48² |
|---|---:|---:|---:|---:|---:|---:|
| B1 · belt co klatkę | 17/32 | 14/28 | 13/28 | 14/32 | 18/32 | 93,103% |
| B20 · belt parzyste | 17/32 | 14/28 | 13/28 | 14/32 | 18/32 | 92,912% |
| B21 · belt nieparzyste | 16/32 | 13/28 | 13/28 | 14/32 | 17/32 | 92,899% |
| F1 · finalista co klatkę | 20/32 | 17/28 | 14/28 | 15/32 | 20/32 | 93,421% |
| F20 · finalista parzyste | 20/32 | 17/28 | 14/28 | 15/32 | 20/32 | 93,271% |
| F21 · finalista nieparzyste | 19/32 | 16/28 | 14/28 | 15/32 | 19/32 | 93,271% |

Wszystkie trzy dodatkowe zaliczenia F1 są na long. W klatce 150 wynik wzrósł z 94,430% do 95,823%, w 3030 z 94,517% do 95,101%, w 3090 z 94,744% do 95,553%. Tylko postój po nawrocie utrzymał jakość od terminu. Na pozostałych dwóch odcinkach trwałe przekroczenie progu nastąpiło dopiero po 2875 i 2870 aktualizacjach od zdarzenia. W 144² sam belt osiąga w klatce 3030 aż 97,402%, a F1 około 96,86%. Ten pojedynczy zysk na 48² jest wrażliwy na rozmieszczenie promieni. Pozostałe 31 decyzji B1 i wszystkie 32 decyzje F1 są zgodne między rozdzielczościami.

## 2. Morphing co drugą klatkę

Warto oddzielić liczbę zapisanych wysokości od czasu wygenerowania całej klatki. M2 przesuwa fazę logiczną w oryginalnym tempie. Zachowuje ostatni wyświetlony kształt do najbliższej aktualizacji. Nowe siatki, zwolnienia, wynikające z nich zmiany szwów i zależności rodzica mogą wymusić pracę wcześniej. Kamera, selekcja, kolizja, odczyty, przycinanie i pakowanie działają co klatkę. Obserwator czyta opublikowane fazy, maski i wysokości.

| Historyczne trasy | Zapisy Y | Maks. w klatce | Klatki z pracą | Wyjątki w pominięciach | Praca także w poprzedniej klatce | Końce spóźnione o 1 |
|---|---:|---:|---:|---:|---:|---:|
| B1 | 14 479 884 | 12 798 | 8 997 | 0 | 8 975 | 0 |
| B20 | 8 164 881 | 13 527 | 5 444 | 935 | 1 864 | 3 002 |
| B21 | 8 164 557 | 12 960 | 5 453 | 943 | 1 886 | 2 926 |
| F1 | 19 545 786 | 11 826 | 8 957 | 0 | 8 933 | 0 |
| F20 | 11 138 715 | 12 717 | 5 783 | 1 296 | 2 585 | 3 401 |
| F21 | 11 154 834 | 12 150 | 5 819 | 1 326 | 2 652 | 3 185 |

Pierwsza publikacja nowej siatki nie dostała dodatkowego opóźnienia. Końcowa mogła poczekać do 16,68 ms. W B20 i B21 odpowiednio 28 i 24 dojścia logiczne do końca cofnięto przed ich pokazaniem. M2 ograniczyło zapisy Y w belt o 43,6%, ale największy skok pracy wzrósł. Ani 379 404 nowych próbek, ani 4 497 634 080 B rekordów, ani 4 470 784 B odczytów nie zniknęło. Na pełnych trasach liczone są również ukryte siatki. Osobne rozkłady dla zaplanowanych aktualizacji, pominięć, faktycznej pracy i kolejnych par zawiera [zestawienie pracy](results/WORK.md).

W klatce 270 turn po ponownym ruszeniu kontrola daje 96,907%, a B21 tylko 94,79%. W F1 jest 95,464%, w F21 około 91,75%. Przy trzech podziałach oczekujących na publikację F21 ma dziewięć aktywnych wyświetlanych przejść zamiast sześciu w F1. Aktywne przejścia są główną przyczyną 100 straconych trafień wobec 14. Nie można wybierać tylko korzystnej parzystości.

![Termin i zapis wysokości](results/figures/deadline.png)

## 3. Płynność i rzeczywisty obraz

Pomiar porównuje wysokość w tym samym punkcie świata widocznym w bieżącej klatce z poprzednią powierzchnią. Dla 144² w marszu największy skok blisko kamery wyniósł 0,252 m w B1, 0,493 m w B20 i 0,503 m w B21. Na arc, przy obrocie i zmianie kąta patrzenia, odpowiednio 0,535, 1,060 i 1,043 m. Przy nieruchomej kamerze start to 0,274, 0,546 i 0,547 m. Widać rytm zatrzymania i większego skoku. Spadek liczby zapisów nie uzasadnia tego kompromisu jako ustawienia domyślnego.

Na grzbiecie w nagranym oknie bliskie trafienia nie zmieniały wysokości. Daleki skok wzrósł z około 1 do 2 m. Po odjęciu ruchu sylwetki mastera najgorsza różnica w tym oknie miała jeden wiersz w każdym wariancie. Sam obrót przesunął sylwetkę nawet o 39 wierszy. Na zimnym starcie reszta wyniosła aż 40 wierszy we wszystkich trzech trybach. To wada wspólna. [Pełna tabela](results/MOTION.md) rozdziela bliskie, średnie, dalekie i niewidoczne próbki, błąd pionowy, głębokość i sylwetkę.

![Ruch widocznego terenu](results/figures/motion.png)

Nagrania są nieme i mają 60000/1001 kl./s. Każdy z 516 momentów pokazuje jednocześnie sześć widoków 144². Górny rząd to belt, dolny to finalista. Kolumny od lewej pokazują M1, M2 parzyste i M2 nieparzyste. Bursztynowa linia oznacza faktyczne zapisy siatek. Czasy są krótkie, warto włączyć powtarzanie odtwarzania.

[Postój 1,20 s](results/film/start.mp4) · [Chodzenie 1,07 s](results/film/walk.mp4) · [Grzbiet 1,47 s](results/film/ridge.mp4) · [Obrót i pitch 2,00 s](results/film/arc.mp4) · [Lądowanie 1,33 s](results/film/high.mp4) · [Niski lot 1,53 s](results/film/turn.mp4)

Krótka adaptacja wymuszała całą aktualizację, gdy w odległości do 32 m było aktywne przejście. W pierwszych 318 klatkach turn przy przesunięciu 1 obniżyła największy bliski skok do poziomu M1. Kosztowała 27 450 dodatkowych testów i 411 480 zapisów wobec 451 089 w M1 oraz 256 527 w zwykłym M2. Oszczędność spadła do 8,8%. To wynik próby ograniczonej do wybranych fragmentów.

## 4. Gdzie upływa czas

Na Core i5-11400T pod Windows 10 uruchomiłem po rozgrzaniu trzy kolejne pomiary w zmienianej kolejności. Każdy obejmuje turn, ridge i descent, łącznie 3993 klatki na powtórzenie. Wynik w ms obejmuje model sterowania w Pythonie, wywołania C++, obsługę stron, kolizję, generowanie powierzchni, przycinanie, rozwinięcie rekordów i decyzję bramki. Oracle, analiza obrazu i zapis wyników są poza przedziałem. W czasie pomiaru nie działały równoległe benchmarki. Zmierzyłem całość wprost.

| Tryb | Średnia | Mediana | P95 | P99 | Maks. | Zakres średnich | Średnia pary | P99 pary |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 | 0,967 | 0,935 | 1,246 | 1,500 | 13,476 | 0,955–0,976 | 1,934 | 2,883 |
| B20 | 0,996 | 0,958 | 1,315 | 1,642 | 8,974 | 0,980–1,020 | 1,992 | 3,148 |
| B21 | 0,977 | 0,944 | 1,256 | 1,568 | 5,509 | 0,974–0,983 | 1,955 | 3,007 |
| F1 | 0,945 | 0,923 | 1,199 | 1,429 | 7,683 | 0,940–0,949 | 1,890 | 2,770 |
| F20 | 0,963 | 0,936 | 1,241 | 1,511 | 2,636 | 0,953–0,984 | 1,927 | 2,875 |
| F21 | 0,959 | 0,936 | 1,209 | 1,453 | 7,735 | 0,951–0,967 | 1,919 | 2,750 |

**M2 nie dało istotnej oszczędności całej ścieżki.** Dla belt średni czas natywnego przygotowania siatek obniżył się z 0,0198 do 0,0165 lub 0,0162 ms. Samo podejmowanie decyzji i utrzymanie dwóch zestawów faz wzrosło z 0,306 do 0,323 lub 0,316 ms. W B20 klatka zaplanowana zajęła średnio 0,990 ms, nominalnie pominięta 1,001 ms. Dla B21 było to 0,972 oraz 0,983 ms. Mniejsza liczba aktualizacji nie zrekompensowała narzutu w tym modelu. Największy pojedynczy czas B1 wystąpił w drugim przebiegu ridge, klatka 215. Rozrzut maksimum nie uzasadnia wniosku o redukcji pików, szczególnie przy wyższym P99 obu M2.

![Koszt trzech tras](results/figures/work.png)

Średni czas pełnego przycinania i zapisu wyniósł 0,215 ms w B1 i 0,203 ms w F1. Osobny pomiar z rozbiciem pracy dał dla B1 około 0,223 ms pełnego pakowania i 0,196 ms powtórnego liczenia bez rozwijania rekordów. Różnica 0,027 ms jest przybliżeniem na rozgrzanych danych. Część kosztu stanowią wyszukiwanie, testy widoczności i kopie do obserwacji. Pomiar nie obejmuje przesłania do docelowego odbiorcy. W surowym pomiarze szybka ścieżka pozostawia pola worked i oldWrites wyzerowane. [Reduktor](latency.py) wyprowadza je z faktycznych zapisów i porównuje dziewięć liczników każdej klatki z pełną kwalifikacją. Szczegóły i rozrzut dla każdej trasy są w [TIMING.md](results/TIMING.md).

## 5. Przyczyny porażek i dobór detalu

Z 15 porażek kontroli tylko jedna wystąpiła bez aktywnego przejścia, oczekiwania na powierzchnię i zapisów wierzchołków. W long 3030 było 2225 trafień odniesienia, 2103 zaliczone, 119 odrzuconych przez stały szew i 3 bez pokrycia względem mastera. Do progu brakowało 11. W pozostałych 14 występował ruch geometrii. Część łączy brak danych, oczekiwanie, trwałe szwy i błędy pierwszego trafienia. Nie można przypisać wszystkich 14 wyłącznie opóźnieniu. W ridge 30 wykryto 2225 strat z powodu ruchu i 41 z powodu danych. W long 30 dominowało 651 braków źródła i 543 oczekiwania na przygotowanie lub publikację. W long 3030 F1 zachował 86 strat przez stały szew, 18 przez dobór zbyt rzadkiej siatki, 4 przez pokrycie i jedną przez wysokość. [Dane diagnozy](results/diagnosis.json) zawierają podział rozłączny i osobno nakładające się flagi. Żaden szew nie dostał automatycznego zaliczenia.

Pierwszy odsiew obejmował 85 prób, później 33 połączenia i 11 testów bardziej zachowawczego limitu. Najgęstsza alokacja wyczerpała wyjście nawet przy 117 podziałach. W klatce descent 150 próbowała wysłać 7931 trójkątów. Przyjąłem do pełnej kwalifikacji model 9 z zależnością od pitch, priorytetem dwóch najdrobniejszych poziomów, lokalnym odświeżaniem zależności rodzica, interpolacją Q24 i wyprzedzającym żądaniem strony kolizji. Dokładne reguły i ich ograniczenia opisuje [MODEL.md](MODEL.md).

Przy niezmienionych XZ i yaw obrót kamery pionowo w dół na wysokości 500 m zmienił w F1 zestaw żądanych podziałów o 108 identyfikatorów. B1 ponownie użył poprzedniego planu. W klatce 150 odsetek trafień wzrósł z 61,589% do 73,351%, a liczba trafień w zbyt rzadką siatkę spadła z 779 do 503. Przy 65° w klatce 270 wynik wzrósł z 70,530% do 81,467%. Obie próby pozostały poniżej progu. **Żaden wariant nie dostarczył 2 m dla 24 bliskich poziomo trafień pionowo pod kamerą w klatce 150.** Historyczny wymóg działa również na wysokości 500 m. Plan reaguje, lecz nadal nie pokrywa tego pasma. Nie zmieniałem miary na odległość 3D.

Koszt tej reakcji na descent wzrósł z 34 do 41 odczytów, z 645 120 do 774 144 B, a liczba zmian kierunku fazy z 648 do 1032. Najdłuższy ciąg z oczekującą powierzchnią wydłużył się ze 115 do 225 klatek. W long było to 92 i 145. W jitter po pierwszym wyborze nie było zmian podziału ani odwróceń fazy. Na wszystkich sześciu historycznych trasach łącznie F1 wykonał mniej odczytów, 204 zamiast 224, i pobrał 4 177 920 zamiast 4 470 784 B, ale zapisał o 35% więcej wysokości.

Na niewykorzystanej do strojenia trasie crossing, seed 50923, wynik całego przejazdu wyniósł 89,77% w B1 i 90,21% w F1. Odczytano 516 096 oraz 475 136 B. W arc z łagodną zmianą pitch i lotem 15 m/s wynik wzrósł z 90,15% do 92,02%. Na high 30 wynik F1 spadł z 77,10% do 55,33%. W narożniku edge 150 spadł z 79,59% do 73,93%, na całej trasie orient z 84,93% do 84,41%. Dodatkowe zaliczenia na long nie równoważą każdej z tych strat. Porównania profili ideal, fast, disc i slow są w [indeksie tras](results/CASES.md), a zmiany promienia i rozmiaru świata w [tabeli skali](results/WORK.md). Przy promieniu 512 m na wycinkach 4096, 8192 i 32768 m F1 miał ten sam szczyt 548 testów węzłów.

## 6. Bezpieczeństwo, strumień i pamięć

Bramka sprawdza każdą aktualizację. Wymaga strony natywnej, różnicy między kolizją a podłożem do 0,25 m i prześwitu co najmniej 0,1 m. Zamknięcie reprezentuje wstrzymanie zgody na ruch. Kamera testowa nadal przechodzi pełną trasę. Nie usuwam niebezpiecznych klatek. Zegar nie zatrzymuje się i nie dostarcza dodatkowego czasu na odczyt. Liczby poniżej dotyczą ponownych blokad po pierwszym dopuszczeniu. Zimne oczekiwanie pozostaje osobno w [zestawieniu bezpieczeństwa](results/WORK.md).

| Trasa | B1 | F1 | Co pozostało |
|---|---:|---:|---|
| descent | 11 | 0 | Więcej odczytów i zmian fazy w F1 |
| high | 6 | 0 | Spadek jakości w klatce 30 |
| jitter | 2 | 0 | Pierwsze bezpieczne dopuszczenie w klatce 4 |
| pressure | 0 | 0 | Po powrocie pojemności obie wersje mają 97,416% w klatce 210 |
| lap | 2 | 2 | Dopuszczenie w 18, blokada w 20–21 |
| exchange | 25 | 25 | Dopuszczenie w 3, blokada w 15–39. F21 do 40 |
| edge | 20 | 20 | Skok w 221, powrót w 241 |
| stress · slow | 50 | 44 | Po skoku w 110 powrót w 154 dla F1, po ok. 734 ms |

Sam wariant track usunął braki przy opadaniu, pozostawił dwie klatki jitter. Pełne pobieranie sąsiadów na postoju sprowadziło pressure 210 do około 31,3%. Wariant z osłoną pojemności odzyskał 97,4%, ale wydłużył blokadę po wolnym skoku do 58 klatek. F1 ogranicza pobieranie sąsiadów na granicach, uwzględnia presję i korzysta z bieżącej prędkości. Wszystkie podane wyniki F1 pochodzą z jednego ustawienia.

Największa modelowana rezerwacja przy 4096 m i disc to 4 495 534 B w F20 i F21, z zapasem 3793 B. B1 zajmuje 4 493 742 B, B20 i B21 po 4 495 278 B, F1 4 493 998 B. W każdym pozostaje 1 710 638 B kosztu silnika i 51 miejsc na strony. Dodatkowo rozliczono 1536 B faz M2 i 256 B stanu F. Oba banki wyjścia i komendy mają łącznie 1 404 928 B. Szczyt ich aktywnego wykorzystania to 1 218 944 B. Przy odbiorze opóźnionym do pięciu aktualizacji co 37. wysłanie ponowne użycie banku wymagało do trzech aktualizacji oczekiwania. Łącznie 30 na turn i 45 na arc. Suma kontrolna chronionych rekordów nie zmieniła się. To model opóźnienia odbiorcy, bez trzeciego bufora. Żadna z tych liczb nie jest pomiarem pamięci PS2.

Najmniejszy margines całej macierzy wystąpił w profilu fast. B20 i B21 rezerwują 4 499 310 B, zaledwie 17 B poniżej limitu. Dodatkowy stan F20 i F21 zmniejsza tam pulę z 50 do 49 stron, a użyto najwyżej 23. W głównym porównaniu disc pojemność jest identyczna. W 42 klatkach każdej próby edge nie było trafień odniesienia. Są w logach czasu, ruchu i kolizji z pustym polem jakości.

Przy limicie 7168 szczyt wysłanej geometrii wyniósł 6233 trójkąty z uwzględnieniem szwów w kontroli i 5889 w rodzinie F. Przed przycięciem wystąpiło nawet 21 872. Gdy próba pakowania przekracza limit, cały niewysłany bank jest zapisywany ponownie z rezydentnej siatki 256 m. Przy promieniu do 4096 m wystarczy najwyżej 9 × 9 pól po 32 trójkąty, czyli 2592 przed przycięciem. To gwarantuje zmieszczenie przy obu badanych limitach. Nie gwarantuje jakości ani niskiego czasu drugiego przejścia.

Przy limicie głównym mechanizm nie uruchomił się. W osobnym teście z limitem 3000 nastąpiły 23 934 zastąpienia. W F1 na turn było ich 339 z 361, a jakość całej trasy spadła do 1,45%. Na walk bramka nie otworzyła się przez wszystkie 421 klatek. Zapis porzuconych rekordów, koszt pracy i utrata detalu pozostają w logach. Takie pokrycie jest zabezpieczeniem przed dziurą. Nie nadaje się do normalnego ruchu gracza.

## 7. Precyzja i granice wniosków

W próbach niezależnej rekonstrukcji zbyt prosty wariant FP32 ponownie dał rozbieżność 0,00010681 m na turn 16. Na edge maksimum wyniosło 0,00018501 m. Nie zmieniałem tolerancji 0,0001 m. F wykorzystuje dyadyczne środki w FP32 i licznik Q24 z operacjami int64 przy mieszaniu. W kontroli i u finalisty maksymalna różnica względem rekonstrukcji FP64 z zapisem FP32 po każdym poziomie wyniosła 0,00003052 m. Sprawdzono 97 854 399 wierzchołków, w tym 84 032 472 końcowe. Zakończone próbki zgadzały się dokładnie. Sprawdzano również odwrócenia faz, współrzędne przy obu krańcach świata, wszystkie tworzone przedziały wysokości i przynależność do nich przy każdym zapisie.

W 984 pełnych przekrojach topologii sprawdzono 14 167 716 trójkątów. Nie znaleziono szczelin, nieparzystych krawędzi wewnętrznych ani odwróconych ścian. W 551 978 496 promieniach kwalifikacji 48² nie zabrakło trafienia w wysłane trójkąty względem obserwatora siatki. W pięciu próbach strumień miał jedno dodatkowe trafienie. Dotyczy to exchange 4406 w B1, B20 i B21 oraz ridge 109 na slow w B1 i B21. Powtórzenie bez ograniczeń projekcji potwierdziło kontakt, różnice pionowe wyniosły odpowiednio 0,00002276 i 0,00001394 m. Punktacja pozostała taka sama. [Najgorszy wspólny promień](results/tangent.json) na long 718 miał różnicę głębokości 5,05 mm przy pionowej różnicy 0,00255 mm. To odrębne pomiary od błędu względem terenu źródłowego.

Na tych samych trzech trasach przy M1 sam wariant Q24 dał średnio 0,966 ms, pełne FP32 0,959 ms i kontrola 0,967 ms. Brak podstaw, by z tego przewidywać przyspieszenie na konsoli. W F1 na historycznej szóstce wykonano 5 079 400 mieszań z pięcioma konwersjami do int64 na mieszanie. Wciąż występuje FP64 w obliczeniach kamery, płaszczyzn widoku i kolizji. [Konfiguracja GCC](https://github.com/gcc-mirror/gcc/blob/master/gcc/config.gcc#L4182-L4199) wskazuje dla R5900 pojedynczą precyzję FPU oraz domyślną programową obsługę float dla tych celów. Trzeba będzie sprawdzić faktyczne flagi, zaokrąglenia i koszt konwersji. Bilans logicznych bajtów nie mierzy ruchu w fizycznej pamięci.

## 8. Następny krok

Najpierw na PC sprawdzić dwie konkretne zmiany. Pierwsza to dopuszczenie dopiero po uzyskaniu stabilnego podłoża w krótkim otoczeniu ruchu, z kontrolą kosztu nowego opóźnienia startu na lap i exchange. Druga to ograniczenie detalu dalekiego przed awaryjną zamianą całego banku przy zachowaniu podłoża pod graczem. Powtórzyć zwłaszcza cold high, edge, pionowy widok z 500 m, pressure i obie parzystości turn 270. Dopiero po tych próbach mały pomiar docelowej ścieżki będzie miał dobrze określony bezpieczny zakres. Cel 10 ms pozostaje niezweryfikowany.

Etap 2 jest zachowany w [roboczym PR #10](https://github.com/PmNz8/tyraX/pull/10). Etap 3 jest w [roboczym PR #11](https://github.com/PmNz8/tyraX/pull/11). Oba pozostają bez scalania. [Manifest](MANIFEST.json) i [instrukcja](RESUME.md) prowadzą do oryginalnego mastera i obrazów stron. Nie zmieniono silnika, nie budowano wersji PS2 i nie uruchamiano emulatora.
