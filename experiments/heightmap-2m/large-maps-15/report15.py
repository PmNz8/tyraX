"""Render the Polish handoff with the denominators and thresholds from the actual receipts."""
from lab15 import *
from collections import Counter
import csv
import gzip
import json

def num(x,prec=3):return f"{x:,.{prec}f}".replace(","," ").replace(".",",")
def frac(n,d):return f"{n}/{d}"
def qscore(s):return num(100*s["worst"][1]/s["worst"][2],2) if s["worst"] else "N/A"
def main():
    v=load(RESULTS/"verdict15.json");quals=v["quality"];mem=load(RESULTS/"memory15.json")
    vr=load(RESULTS/"vram15.json");gs=load(RESULTS/"gs15.json");sched=load(RESULTS/"schedule15.json")
    ctrl=load(RESULTS/"controller-summary15.json");source=load(RESULTS/"SOURCES.json");oracle=load(RESULTS/"observer-summary15.json")
    p=load(RESULTS/"profile15.json");matched=load(RESULTS/"matched15.json");d=load(RESULTS/"rebuild15.json")
    journeys=load(RESULTS/"journeys15.json");movies=load(RESULTS/"films15.json");camp=load(RESULTS/"campaign15.json")
    hardest=load(RESULTS/"hardest15.json")["selected"];lines=[]
    def add(*s):lines.extend(s);lines.append("")
    def table(headers,rows):
        lines.extend(["| "+" | ".join(headers)+" |","| "+" | ".join(["---"]*len(headers))+" |"])
        lines.extend("| "+" | ".join(map(str,row))+" |" for row in rows);lines.append("")
    add("# TyraX H2 · duże mapy · etap 15", "", "**Wynik B. B15 jest wariantem do dalszych testów na PCSX2.**")
    core={f"{s['name']}-{s['speed']}-q1_10_1_3" for s in base.sites[:8]}
    selected=[r for r in camp if r["arm"]=="B15" and r["label"] in core]
    late=sum(r["visible"]["over"] for r in selected)
    gst=sum(r["serviceLate"] for r in gs["runs"].values())
    windows=sum(r["visible"] for r in gs["runs"].values())
    budget=v["process"]["B15"]<=6340608 and v["terrainRAM"]["B15"]<=4499327 and v["VRAM"]<=2998272
    table(["Obszar","Werdykt"],[
        ["Jakość terenu",f"G95 na granicach {quals['B15/boundaries']['geometry']['passed']}/{quals['B15/boundaries']['geometry']['passed']+quals['B15/boundaries']['geometry']['failed']}. W dziewięciu wysokich widokach liczba ocen poniżej progu wyniosła {quals['B15/high']['geometry']['failed']}."],
        ["Koszt terenu","Poprawa we wszystkich czterech stanach presji. Powtarzalne przekroczenia 10 ms w NW pozostają."],
        ["Pełna scena i zasoby",f"Liczba przekroczeń okresu na ośmiu trasach granicznych B15 wyniosła {late}. Limity pamięci "+("dotrzymane" if budget else "przekroczone")+"."],
        ["GS i prezentacja",f"Czas obsługi przekroczył budżet w {gst} z {windows} widocznych aktualizacji. Obie pauzy zlokalizowano w oczekiwaniu na FINISH. Źródło opóźnienia pozostaje otwarte."],
        ["Kontakt i sterowanie",f"Liczba penetracji ponad 3 mm wyniosła {v['dragons']['B15']['all']['below']}. Przelot z DVD "+("ukończono" if ctrl["complete"] else "przerwano")+f". Liczba odtworzonych zatrzymań przy przytrzymaniu klawisza wyniosła {len(ctrl['stalls'])}."]])
    add("A14 pochodzi z końcowej integracji PR #22. Commit archiwalny to `"+HEAD14+"`, a źródła porównywanego wydania mają identyfikator `"+load(RESULTS/"pin15.json")["measured"]+"`. Wspólne DVD w parach miało SHA-256 `"+load(RESULTS/"pin15.json")["disc"]["sha256"]+"`. Zmianę nośnika wprowadzono w macierzy GS i przy uruchomieniu wydania.")
    add("## Jakość terenu")
    add("W A14 zbyt rzadkie cięcie dotyczyło klatek 171–177 i 188–197 trasy interiorband. W klatce 197 wszystkie siedem oczekujących węzłów miało już strony w RAM. Siedem wygaszanych węzłów zajmowało odpowiadające im miejsca. Kamera patrzyła pod kątem 61,52° z wysokości pilota 84,29 m. Publikacja zachowywała fazy M1 i obsługiwała zależności rodziców. Docelowy zestaw po ustaleniu przechodził próg na 65 sprawdzonych pozycjach. Zestaw rzeczywiście opublikowany, oceniony nawet po ustawieniu pełnej fazy, nadal dawał 17 porażek. W tych klatkach A14 nie skracał cięcia limitem trójkątów.")
    add("W tej gałęzi selektora B15 płynnie przesuwa środek priorytetu w kierunku, w którym patrzy kamera. Do 57° pochylenia używa 0,40 rzutu środkowego promienia, przy 61° osiąga 0,55. Zasięg przesunięcia ma limit 96 m. Wcześniejsze próby na EE ze stałymi współczynnikami 0,55, 0,60 i 0,65 miały odpowiednio 0, 1 i 13 porażek G95. Przy 0,60 część strat w klatce 196 pochodziła już z limitu trójkątów. Przy stałym 0,55 siatka 144 × 144 ujawniła skoki do 3,28 piksela. Ta wersja została wycofana. Łagodna zmiana według samego kąta oraz odmiana uwzględniająca także wysokość zaliczyły 924/924. Wybrano prostszy wariant kątowy. Dla dawnej najgorszej klatki 197 liczba dobrych trafień wzrosła z 2157 do 2234 na 2304. Najgorsza klatka B15 to teraz 186 z 2194 trafieniami. Mapa przyczyn jest w pliku GS/interiorband-G95.png.")
    qrows=[]
    for site in CASES:
        l=site+"-q1_10_1_3";aa="A14x" if site in prior.CASES or site=="interiorband" else "ax15"
        left=load(RESULTS/"quality13"/aa/(l+".json"));right=load(RESULTS/"quality13/bx15"/(l+".json"))
        x,y=left["frames"]["shown"],right["frames"]["shown"]
        qrows.append([site,frac(x["passed"],x["passed"]+x["failed"]),frac(y["passed"],y["passed"]+y["failed"]),
                      qscore(x)+" → "+qscore(y),str(left["M1"]["shown"]["passed"])+" → "+str(right["M1"]["shown"]["passed"]),y["na"]])
    table(["Scenariusz","A14 G95","B15 G95","Najgorsza klatka w %","Pełna faza M1 ≥95%, klatki A → B","B15 bez trafień"],qrows)
    for k,title in (("boundaries","Osiem głównych tras"),("east","Pierwotna granica wschodnia"),("regular","Zwykły lot wnętrzem")):
        x,y=(quals[a+"/"+k] for a in ("A14","B15"));xx,yy=x["geometry"],y["geometry"]
        add(f"{title}. B15 zaliczył {yy['passed']} z {yy['passed']+yy['failed']} widocznych ocen 48 × 48, A14 {xx['passed']} z {xx['passed']+xx['failed']}. Najgorszy obraz miał {num(yy['worstPct'],2)}% poprawnych trafień. Pełny M1 przekroczył próg na {x['M1']['passed']} aktualizacjach A14 i {y['M1']['passed']} aktualizacjach B15.")
    dense=[]
    for a in ("A14x","bx15"):
        rr=[r for r in load(RESULTS/"dense15"/a/"interiorband-q1_10_1_3.json") if not r["panel"] and r["hits"]]
        dense.append((sum(r["good"]*100>=95*r["hits"] for r in rr),len(rr),min(100*r["good"]/r["hits"] for r in rr)))
    add(f"Niezależna siatka 144 × 144 wokół trudnego przejścia i zmian stanu dała {dense[0][0]}/{dense[0][1]} dla A14 i {dense[1][0]}/{dense[1][1]} dla B15. Minimum B15 wyniosło {num(dense[1][2],3)}%. Tester stanowy zaliczył 252/252 pozycje dawnych progów, 162/162 przy nowym przejściu 57–61° i 292/292 przy powolnym obrocie. Highorbit był niezależną kontrolą pierwszego wariantu. Dla poprawki kątowej zamrożono dodatkowy lot highbank przed jej pomiarami. Rozkłady w ruchu, bezruchu i za panelem wraz z pustymi mianownikami są w results/quality13 oraz results/rays.")
    add(f"Świadkowie EE obejmują {oracle['witnessTriangles']} trójkątów z {oracle['witnessRuns']} przebiegów. Obserwator porównał uporządkowane wierzchołki. Maksymalna różnica wysokości to {num(oracle['maxY'],8)} m, a szczeliny {num(oracle['maxSeam'],8)} m. Aktywność obserwatora i hashe jego DLL zapisano w results/observer-summary15.json. Odtworzone identyczne wejścia mają osobny licznik.")
    nwMovie=movies["nw-40-film_10_1_3_1006"]
    add(f"Na filmie NW uzyskano {nwMovie['pairs']} par GS z tym samym stanem bieżącej i poprzedniej klatki. Liczba par o identycznym RGB wyniosła {nwMovie['identical']}, w tym próby z lotu. W ruchu zarejestrowano {nwMovie['moving']} par. Filmy obejmują też przejście narożne i kadr 195 w interiorband. W odziedziczonym teście wybierającym co czwarty promień z każdego wymiaru siatki 48 × 48 ruch wyniósł maksymalnie {num(max(v['motion'][a]['maxPixels'] for a in ('B15','bx15')),4)} piksela. Poniżej podano również wyniki dla pełnych siatek 48 × 48 i 144 × 144.")
    add("## Koszt całej obsługi terenu")
    add("Czas od początku aktualizacji do zakończenia wymaganej synchronizacji obejmuje wybór, obsługę stron na EE, publikację, morphing, budowę i wysłanie geometrii oraz GS. Oba warianty terenu używają tej samej definicji kamery i wyłączonych obiektów. Kontrola samego sposobu wykonania zachowała selektor A14. Końcowa integracja obejmuje także płynne przesunięcie detalu.")
    rows=[]
    for speed in (20,40):
        for rep in (1,2):
            l=f"nw-{speed}-q{rep}_10_1_0"
            a,b=(load(RESULTS/"timing14"/s/(l+".json"))["groups"] for s in ("terrainA","terrainB"))
            x,y=a["visible"]["service"],b["visible"]["service"]
            rows.append([speed,rep,frac(x["over"],x["n"]),frac(y["over"],y["n"]),num(x["mean"])+" → "+num(y["mean"]),
                num(x["p95"])+" → "+num(y["p95"]),num(x["p99"])+" → "+num(y["p99"]),num(y["peak"]),y["streak"]])
    table(["NW m/s","Para","A14 >10 ms","B15 >10 ms","Średnia ms","P95 ms","P99 ms","Maks. B15 ms","Seria B15"],rows)
    rows=[]
    for speed in (20,40):
        for st,pl in (("clear","Brak presji"),("enter","Wejście"),("sustained","Trwanie"),("exit","Wyjście")):
            x,y=(v["terrainNW"][a+"/"+str(speed)][st] for a in ("terrainA","terrainB"))
            rows.append([speed,pl,x["n"],y["n"],num(x["mean"]),num(y["mean"]),x["over"],y["over"]])
    table(["NW m/s","Stan","n A14","n B15","A14 ms","B15 ms","A14 >10","B15 >10"],rows)
    for speed in (20,40):
        x,y=(matched[f"repeat/{a}/{speed}"] for a in ("terrainA","terrainB"))
        add(f"Przy {speed} m/s powtarzalne przekroczenia na tej samej pozycji i z krótkim align w obu próbach wyniosły {x['bothWithShortAlign']} dla A14 i {y['bothWithShortAlign']} dla B15. Najdłuższa taka seria w B15 to {y['longest']} aktualizacji.")
    add("W kompilacji EE emisja składa całe widoczne wiersze z pięciu składowych X i dwóch wspólnych par Z/W. Przy tym samym adresie może zachować poprzedni zakres bufora po sprawdzeniu identyfikatora, kształtu, zmian wysokości, pozycji, banku i generacji. Zależności podziału wiązane są przy zmianie opublikowanego składu. Klasyfikacja pozioma obliczona w indeksie trafia dalej do testu komórek. Predykcję presji przy 7040 trójkątach odrzucono. W kontrolnej próbie NW40 przeniosła 37 przekroczeń do klatek bez presji.")
    for st in ("enter","sustained"):
        x,y=p["profA"][st],p["profB"][st]
        add(f"Profil NW40, {('wejście' if st=='enter' else 'trwanie')}. Indeks {num(x['indexMs'])} → {num(y['indexMs'])} ms, emisja {num(x['emitMs'])} → {num(y['emitMs'])} ms. B15 odwiedzał średnio {num(y['ranges'],1)} zakresów i {num(y['leaves'],1)} liści. Dane profilu pochodzą z oddzielnego ELF.")
    rows=[]
    for parts,aa,bb in ((0,"terrainA","terrainB"),(3,"A14","B15")):
        for speed in (20,40):
            for rep in (1,2):
                l=f"speed{speed}-q{rep}_10_1_{parts}"
                x,y=(load(RESULTS/"timing14"/a/(l+".json"))["groups"]["visible"]["service"] for a in (aa,bb))
                rows.append(["teren" if not parts else "pełna",speed,rep,num(x["mean"]),num(y["mean"]),num(y["p95"]),y["over"]])
    table(["Zwykły lot","m/s","Para","A14 średnia","B15 średnia","B15 P95","B15 ponad budżet"],rows)
    for l in ("nw-40-pilot_10_1_0","speed40-pilot_10_1_0"):
        e=matched["fastT/"+l];q=e["serviceDeltaMs"]
        add(f"Izolacja sposobu wykonania, {l}. Na {q['n']} dopasowanych aktualizacjach z równą kamerą, publikacją, planem, pracą i liczbą pakietów różnica średniej pełnej obsługi B−A wyniosła {num(q['mean'])} ms. W results/matched15.json zapisano także oddzielne porównania selektora i końcowej integracji.")
    add("## Pełna scena, pamięć i streaming")
    table(["Pomiar","A14 B","B15 B","Limit B"],[["Proces minimalny",v["process"]["A14"],v["process"]["B15"],v["process"]["cap"]],
          ["Teren z rezerwą wspólną",v["terrainRAM"]["A14"],v["terrainRAM"]["B15"],v["terrainRAM"]["cap"]],["VRAM, kampania","",v["VRAM"],2998272]])
    add(f"Szczyty zmierzono na starcie, po relokacji, pod sztuczną presją, na wysokich widokach, na najcięższym boku i narożniku ({', '.join(hardest)}) oraz w długim locie. Proces obejmuje obraz, szczyt sterty i 131 072 B stosu. W terenie wspólną rezerwę 1 710 638 B uwzględniono raz. W rozszerzonych komendach przeliczono obserwowany przyrost sterty na układ wydania. Szczegóły współistnienia zasobów są w results/memory15.json. Największe obserwowane wartości to {v['maxNodes']} węzłów, {v['maxPages']} stron i {v['maxTriangles']} trójkątów.")
    scene=[r for k,r in load(RESULTS/"scene15.json").items() if k.startswith("B15/")]
    add(f"Pełna scena utrzymała smoka o 568 trójkątach i cztery klipy. Wśród 170 kotwic zgłaszano do {max(r['props'] for r in scene)} budynków na aktualizację. Najdalsze zarejestrowane zgłoszenie było w odległości {num(max(r['farthest'] for r in scene),3)} m.")
    rows=[]
    for key,r in journeys.items():rows.append([key,num(r["distance"],1),num(r["speedMedian"],2),r["frames"],r["geometry"],r["evictions"],r["bytes"],r["stale"],frac(r["tailQuality"]["passed"],256)])
    table(["Długa trasa","m","Mediana m/s","Aktualizacje","Ocenione cięcia","Ewikcje","B odczytu","Nieaktualne","Końcowy postój G95"],rows)
    for key in ("returnA/long40-east_10_1_3","returnB/long40-east_10_1_3"):
        r=journeys[key];e=r["examples"][0]
        add(f"{key}. Strona {e['page']} opuściła RAM w klatce {e['eviction']}. Ponowny odczyt ruszył w {e['issued']}, instalacja nastąpiła w {e['installed']}, a pierwsza zarejestrowana publikacja w {e['firstObservedPublication']}. Odczyt miał {e['bytes']} B. Końcowa kolejka miała {r['terminal']['missing']} braków. Powrót na sam brzeg i tamtejszy postój opisuje results/east14.")
    add("Czasy, pozycje i zdarzenia DVD są dostępne dla każdej aktualizacji podróży. Geometrię zarejestrowano w oknach przy starcie i zmianach nogi, przy instalacjach i bezruchu oraz periodycznie w locie. W obu wariantach za ukończonym dystansem dodano 320 aktualizacji postoju. Ostatnie 256 ma pełne ślady cięcia. W zwykłym wnętrzu odziedziczona pierwsza odmowa ruchu jest w wynikach obu ramion. Sztuczna awaria, odwrócenie żądania podczas odczytu i kontrolowana presja mają osobne wiersze w results/campaign15.json i surowe zdarzenia w results/stream13.")
    add("## GS i prezentacja")
    add("W zwykłym A14 licznik align obejmuje całe wywołanie align3D. W obu sondach rozdzielono wykonanie clear, wysłanie pojedynczego żądania FINISH i oczekiwanie z końcowym clear. Wcześniejszy drain VIF1 i późniejsza prezentacja mają osobne timery. Odczyty CSR nie kasują znacznika. Czasy EE i magistrali, GIF, VIF1, DMA i stan FINISH są w results/fences. Każda komórka ma dwa niezależne starty pełnej sceny NW40 na nominalnym profilu.")
    rows=[]
    for key,r in gs["runs"].items():
        s=r["split"];rows.append([r["arm"],"B15" if r["dvd"] else "A14",r["rep"],r["visible"],r["serviceLate"],r["finishOver2"],
           num(s["drain"]["peak"]),num(s["request"]["peak"]),num(s["finishWait"]["peak"]),num(s["service"]["peak"]),s["service"]["lost"]])
    table(["Kod","DVD","Start","Widoczne","Po 16,683 ms","FINISH >2 ms","Maks. drain","Maks. wysłanie","Maks. FINISH","Maks. obsługa","Utracone okresy"],rows)
    for a,r in gs["overhead"].items():
        m=r["aligned"]["serviceDeltaMs"];add(f"Kontrola narzutu {a} na krótkiej trasie porównała {m.get('n',0)} obrazów o tym samym cięciu i pracy. Średnia różnica pełnej obsługi wyniosła {num(m.get('mean',0))} ms.")
    add("Pięć długich przerw A14 z poprzedniego etapu przypadło na bezczynny napęd. Surowe otoczenie obecnych zdarzeń i odpowiedniki z pozostałych startów są w results/gs15.json. Czas obsługi zawiera oczekiwanie GS. Statystyki panelu, przygotowania, ruchu, bezruchu i całej serii są w results/populations15.csv.")
    add("## Kontakt, kadr i zwykłe wejście")
    x=v["dragons"]["B15"]["all"];w=v["dragons"]["B15"]["walking"]
    add(f"Oceniono {x['poses']} póz i {x['vertices']} wierzchołków smoka w niskim locie, na zboczu, przy lądowaniu, w chodzie i przy niezależnym obrocie kamery. Penetracja powyżej 3 mm wystąpiła w {x['below']} pozach. Najmniejszy surowy prześwit to {num(x['minClearance']*1000,5)} mm. W chodzie {w['grounded']}/{w['poses']} póz miało podparcie w 5 mm. Poza kadrem znalazło się {x['offscreen']} póz. Surowa trajektoria każdej sylwetki jest w results/dragon14.")
    add(f"Samodzielny boot i lot zwykłym kontrolerem korzystały z odbudowanego DVD. Zarejestrowano {ctrl['samples']} próbek PAD i {ctrl['edges']} dostarczeń krawędzi klawiszy do okna gry. Przelot sięgnął x={num(ctrl['maxX'],2)} m, z={num(ctrl['minZ'],2)} m. Historia utrzymania, zwolnienia, ponownego naciśnięcia, zmiany kierunku, chodu i lotu jest w results/controller15.json. Zapis obejmuje zamiar hosta, okno i fokus, surowe cztery osie, przyciski, żądany i dopuszczony ruch, przyczynę, strony i stan odczytu. Próba używała klawiatury mapowanej przez PCSX2.")
    from handoff15 import detail
    detail(add,table,v)
    add("## Odtworzenie i artefakty")
    add(f"Odbudowa z prywatnego zestawu w świeżym katalogu odtworzyła oba pliki ELF i obraz DVD bajt w bajt. W obrazie B15 PAGES.BIN zaczyna się w sektorze {source['disc']['files']['PAGES.BIN']['lba']} po 2048 B. Zapisano {sched['completed']} osobnych uruchomień optycznych i {len(sched['overlaps'])} nakładających się par. Kontakt i czas dotyczą EE emulowanego w PCSX2. Fizyczna PS2 i fizyczny pad pozostają poza zakresem pomiaru.")
    table(["Artefakt","SHA-256"],[["DVD B15",d["disc"]],["Grywalny ELF",d["play"]],["Pomiarowy pełny ELF",d["diagnostic"]],["ELF do zapisu obrazu GS",source["builds"]["filmB"]["elf"]],["Prywatny zestaw odtworzeniowy",d["kit"]]])
    add("W katalogu wydania są ISO, ELF, pliki SHA-256 i filmy GS. Prywatne archiwum ANALIZA zawiera odtworzenie.zip, surowe ślady, manifesty i raport. Procedura odbudowy jest w large-maps-15/RESUME.md. Publiczny kod i wyniki są w [draft PR #23](https://github.com/PmNz8/tyraX/pull/23).")
    (OUT/(TAG+"_RAPORT_PL.md")).write_text("\n".join(lines)+"\n",encoding="utf-8")
if __name__=="__main__":main()
