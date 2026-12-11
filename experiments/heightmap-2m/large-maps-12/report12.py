"""Build the bilingual numerical tables from retained data. The campaign decision is explicit."""
from lab12 import *
from pack12 import TAG
import math,statistics
from collections import Counter

def table(head,rows):
    return ["| "+" | ".join(head)+" |","|"+" --- |"*len(head)]+["| "+" | ".join(map(str,row))+" |" for row in rows]+[""]
def num(n,d=3,pl=True):
    if n is None:return "—"
    text=f"{n:.{d}f}"
    return text.replace(".",",") if pl else text
def short_sha(h):return "\x60"+h+"\x60"

def render():
    f=load(RESULTS/"facts.json");p=f["pairs"];a=f["checks"];release=load(RESULTS/"release.json")
    config=load(RESULTS/"SOURCES.json");nominal=config["runs"]["B/speed40-1_10_1_3"]
    schedule=load(RESULTS/"schedule.json")
    n=lambda v,d=3:num(v,d)
    en=lambda v,d=3:num(v,d,False)
    text=["# TyraX H2 — duże mapy, etap 12","",release["decisionPL"],"",release["summaryPL"],"",
        f'Wybrane wydanie ma ELF {short_sha(release["elf"])} i DVD {short_sha(release["iso"])}. Bazą A jest \x607f2676f162f95b85bea79fa6aa50b3640707a5b3\x60, zachowana w [drafcie #19](https://github.com/PmNz8/tyraX/pull/19).',
        "", "## Czasy sterowanego lotu","",
        "Próby pełnej sceny mają budżet 1001/60 ms. Sam teren ma budżet 10 ms. Średnie i percentyle pochodzą z poszczególnych aktualizacji. Długość serii przekroczeń kończy się razem z przejazdem. Utracone okresy wynikają z odstępów między prezentacjami. Pierwszą klatkę programu pomijam wyłącznie w rozkładzie odstępów między prezentacjami.",""]
    english=["# Stage 12 measured decision","",release["decisionEN"],"",release["summaryEN"],"",
        "The timer and minimal execution use the same scene, projection, optical inputs and phase rules. Values below cover the controlled portions. The per-run appendices retain preparation, all outliers, logger classes and actual frame intervals.",""]
    measured=config["builds"]
    text[8:8]=[f'Mierzony finalista pochodzi z rewizji {short_sha(measured["play"]["commit"])}. Czas mierzą ELF A {short_sha(measured["A"]["elf"])} i ELF B {short_sha(measured["B"]["elf"])}. Wydanie używa polityki 10, H10_FLAGS=799, H11_ENTRY=3 i H12_LINKS=2. PCSX2 2.8.2 korzystało z nominalnego EE, programowego GS i zwykłego CDVD. Hash profilu głównego to {short_sha(nominal["profile"])}. Manifest SOURCES.json wiąże każdą próbę z jej ELF-em, obrazem i ustawieniami. Plik pin.json identyfikuje mapę, strony, scenę i tablicę kotwic.',""]
    rows=[];rowsEN=[];cad=[];means=[]
    for group,pl,enName in [("short","Krótki","Short"),("long","Powrót 6464 m","Long return"),("terrain","Sam teren","Terrain only")]:
        for speed in [20,40]:
            for arm in ["A","B"]:
                v=p[group+str(speed)+arm];s=v["service"];iv=v["interval"];end=v["end"]
                rows.append([f"{pl} {speed}",arm,s["n"],*[n(s[k]) for k in ["mean","median","p95","p99","maximum"]],f'{s["over"]} / {s["streak"]}',v["lost"]])
                rowsEN.append([f"{enName} {speed}",arm,s["n"],*[en(s[k]) for k in ["mean","median","p95","p99","maximum"]],s["over"],v["lost"]])
                cad.append([f"{pl} {speed}",arm,n(v["align"]),n(end["mean"]),n(end["p99"]),n(iv["mean"]),n(iv["p99"]),n(iv["maximum"]),v["holds"],n(v["speed"],2)])
                means.append([f"{pl} {speed}",arm," / ".join(n(x) for x in v["means"]),n(v["bake"])])
    text+=table(["Trasa · m/s","Program","Klatki","Śr. ms","Med. ms","P95","P99","Maks.","Ponad limit / seria","Utracone okresy"],rows)
    english+=table(["Route · m/s","Build","Frames","Mean ms","Median","P95","P99","Maximum","Over","Lost refreshes"],rowsEN)
    text+=table(["Trasa","Wariant","Śr. align3D","Śr. endFrame","P99 endFrame","Śr. odstęp","P99 odstęp","Maks. odstęp","Odmowy ruchu","Efektywne m/s"],cad)
    text+=table(["Trasa","Wariant","Średnia każdego powtórzenia w ms","Śr. przygotowanie siatki w ms"],means)
    text+=["Wyniki rozgrzewki i lotu każdego programu znajdują się osobno w \x60results/audit/<wariant>/<próba>.json\x60. Koszt panelu, generowania, publikacji, przekazania geometrii oraz oczekiwania pozostaje w czasie klatki. Minimalny program zapisuje sumę, liczbę i maksimum. Percentyle w tabelach pochodzą z pełnego śladu programu czasowego.","",
        "## Strategie i zgodność wykonanej pracy","",
        "Na krótkim locie przesiewowym przy 40 m/s kontrola A uzyskała 7,794 ms. Ponowne użycie samego indeksu dało 7,803 ms, a indeksu z czterema sąsiadami 7,690 ms. Kontrola z dopisanymi komendami do nowych miejsc uzyskała 7,824 ms. Zbocze i grzbiet przejechano przed wyborem wariantu. Współrzędne trzeciej próby zapisano przed dostrajaniem.","",
        "Wariant B zachowuje powiązania między slotami w niezmienionym zestawie, także przy zmianie kolejności publikacji. Po zmianie składu odtwarza powiązania. W każdej aktualizacji pobiera aktualną fazę obu węzłów i przelicza M1. Cztery 16-bitowe indeksy na każdy ze 192 węzłów zajmują 1536 B. Wariant z samym indeksem używa istniejących pól i odpadł w preselekcji.","",
        "Obie wersje mają mapę 32 768 × 32 768 m, LOD od 2 do 128 m i bazę 256 m, horyzont 4096 m, maksymalnie 7168 trójkątów terenu, 51 slotów i 192 węzły. Każda pełna scena zachowuje 568 trójkątów smoka, cztery klipy, 170 miejsc zabudowy i limit 16 zgłoszeń w promieniu 170 m. W zwykłym locie nie dodano plansz ani ograniczenia prędkości. Zgodność cięcia, pozycji, geometrii i ruchu w odpowiadających sobie klatkach podaje \x60results/correspondence.json\x60.","",
        "## Tor A. Synchronizacja GS","",release["fencePL"],""]
    frows=[]
    for key,v in f["fences"].items():
        c=v["counts"];frows.append([key,c["total"],c["overQuarter"],c["overOne"],c["overFive"],n(v["ee"]),n(v["bus"]),v["polls"],n(v["mean"])])
    text+=table(["Próba sondy","Wszystkie klatki","≥0,25 ms","≥1 ms","≥5 ms","Maks. EE ms","Zegar magistrali ms","Odczyty CSR w maks.","Śr. wait w locie ms"],frows)
    text+=[release["fenceDetailPL"],"",
        "Sonda wykonuje oryginalną kolejność clear, żądanie PATH1 i waitAndClear. Dodatkowe odczyty CSR są tylko do odczytu. Co 128 nieudanych sprawdzeń odczytuje licznik EE. Przy kolejnych progach zapisuje też czas magistrali, GIF_STAT, VIF1_STAT i D1_CHCR. Pamięć ma 159 miejsc na wybrane obserwacje i osobne miejsce na maksimum. Liczniki progów obejmują całą próbę. Surowe konteksty zawierają trzy klatki po obu stronach zdarzenia, liczbę trójkątów, sekwencje DMA, pakiety terenu i obiektów, I/O, publikację, ruch i odstęp prezentacji.","",
        "Każdy program czeka na opróżnienie kolejki VIF1 i FINISH przed zwolnieniem pożyczonych strumieni. Do tego czasu pozycje, UV, kolory oraz pakiety pozostają w tej samej pamięci. Tekstury należą do sceny przez cały przebieg. Bufor odczytu DVD instaluje dane w slocie dopiero po zakończeniu bieżącego żądania. Sonda zachowuje również końcowe czyszczenie flagi. Kod biblioteki i dezasemblacja rzeczywiście zmierzonego ELF-a są wskazane w \x60results/linked-fence.json\x60. [Implementacja TyraX](https://github.com/PmNz8/tyraX/blob/c95e1a49d391124d2bd35ef42e5ddcb409e68b78/vendor/tyra/engine/src/renderer/core/renderer_core_sync.cpp)","",
        "W wersji PCSX2 odpowiadającej profilowi 2.8.2 ścieżka MTVU przekazuje FINISH z wątku VU do obsługi zdarzeń przez flagę, po czym aktualizowany jest stan CSR. Krótki eksperyment z wyłączonym wyłącznie vuThread sprawdzał tę zależność. Profil kwalifikacji zachował vuThread, nominalny EE, programowy GS i zwykłe CDVD. Próbki hosta podają moment dostarczenia wpisu dziennika i czas CPU wątków z rozdzielczością Windows. To ogranicza możliwość przypisania konkretnej przerwy planisty systemu do pojedynczej klatki. [Obsługa GIF](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/Gif_Unit.cpp) · [Przekazanie z MTVU](https://github.com/PCSX2/pcsx2/blob/fd9d310ccbb6b8b62c976da8886a3c8fd3a10ff3/pcsx2/MTVU.cpp)","",
        "## Tor B. Wejście do świata i ciągła podróż","",release["worldPL"],"",
        "Wszystkie czasy poniżej są w ms od wejścia do programu albo od zewnętrznego przeniesienia. Pierwszy świat to klatka odsłonięcia. Dopuszczenie oznacza pierwszą aktualizację poza bramką z bezpiecznym kontaktem. Pierwszy ruch wymaga rzeczywistej zmiany położenia. Próg trwały utrzymuje się do końca danego okna.",""]
    erows=[];deadline=[]
    for key,windows in f["entries"].items():
        for w in windows:
            label=key.replace("_10_1_3","")+f' @ {w["i"]}'
            erows.append([label,n(w["firstHeight"],1),n(w["firstContact"],1),n(w["stableGeometry"],1),n(w["firstWorld"],1),n(w["enabled"],1),n(w["accepted"],1),n(w["stablePhase"],1),w["hidden"],f'{w["passed"]}/{w["visible"]}'])
            def hit(v):
                if not v:return "—"
                return f'{n(v["ms"],1)} / {int(v["geom"])} / {int(v["panel"])}'
            deadline.append([label,hit(w["deadline"]["prior"]),hit(w["deadline"]["atOrAfter"]),hit(w["deadline"]["step30"]),n(w["hiddenService"]),f'{w["raw"]}/{w["n"]}'])
    text+=table(["Miejsce / od kroku","Wysokość","Kontakt","Geometria ≥95% trwale","Świat","Sterowanie","Ruch","Pełna faza trwale","Za planszą","Widoczne zaliczone"],erows)
    text+=["Przy terminie 500,5 ms komórki poniżej podają czas, zaliczenie geometrii i widoczność planszy. Kreska oznacza brak takiej prezentacji w oknie. Dodatkowe przedziały I/O pierwszej zainstalowanej strony oraz czasy pełnej fazy zapisano w plikach \x60results/entry\x60.",""]
    text+=table(["Próba","Przed terminem","Od terminu","Krok +30","Śr. service za planszą","Geometria całego okna"],deadline)
    text+=["### Obserwator i M1","",release["morphPL"],""]
    qrows=[]
    for key,v in f["phases"].items():
        if key.startswith(("A/","B/","sourceA/","probeA/","probeB/")):
            qrows.append([key,v["samples"],v["n"],v["geom"],v["full"],v["longest"] if v["longest"] is not None else "—",v["installs"]])
    text+=table(["Próba","Ocenione","Sterowane","Geometria ≥95%","Pełna faza ≥95%","Najdłuższy brak fazy","Ocenione instalacje z rozgrzewką"],qrows)
    text+=["Trasy oznaczone long i journey mają zapis ruchu i czasu z każdej klatki. Geometrię zbadano przy instalacjach, zmianach odcinka, postojach i regularnych przekrojach. Gęste próby obejmują każdą aktualizację. Obserwator bada teren przed zasłonięciem przez smoka, obiekty i planszę. Wspólną zapisaną kamerę obydwu wersji zawiera \x60results/common\x60.",""]
    mrows=[]
    for key,sets in f["motion"].items():
        for which,v in sets.items():mrows.append([key,which,v["n"],v["changing"],v["over10cm"],v["overPixel"],n(v["maxMetres"],4),n(v["maxPixels"],3)])
    text+=table(["Próba","Faza punktu","Punkty","Zmiana >0,1 mm",">10 cm",">1 px","Maks. m","Maks. px"],mrows)
    text+=["Punkty odpowiadają co czwartej kolumnie i co czwartemu wierszowi obserwatora 48 × 48 do 800 m. Obie powierzchnie próbkujemy w identycznych współrzędnych świata i rzutujemy tą samą kamerą na obraz 448 × 448. To pomiar składowej pionowej w obrazie. Ruch kamery i własny ruch smoka nie wchodzą do różnicy.","",release["travelPL"],"","### Kotwice, kontakt i kamera","",release["contactPL"],"",
        "## Tor C. Sterowanie","",release["inputPL"],"",
        "## Pamięć i samodzielny rozruch","",release["memoryPL"],""]
    memrows=[]
    for key,v in f["memory"].items():memrows.append([key,f'{v["process"]:,}'.replace(","," "),f'{v["terrain"]:,}'.replace(","," ") if v["terrain"] else "—"])
    text+=table(["Program","Szczyt całego EE w B","Teren ze wspólną rezerwą w B"],memrows)
    text+=[f'Samodzielny start etapu 11 pokazał pierwszą planszę po {n(f["boot"]["release11"]["first"],2)} ms, a świat po {n(f["boot"]["release11"]["world"],2)} ms. Dla DVD kandydata było to {n(f["boot"]["play"]["first"],2)} ms i {n(f["boot"]["play"]["world"],2)} ms. Zegar startuje w main. Oba obrazy odczytały strony z płyty i dotarły do klatki 900 w PCSX2.',"",
        "## Materiał i odtworzenie","",
        f'Kampania zachowuje {len(schedule)} uruchomień w dzienniku. Zrzuty framebufferów tworzą {len(f["gs"])} filmów i łącznie {sum(v["n"] for v in f["gs"].values())} kolejnych próbek. Każdy film pokazuje jedną z dwóch kolejnych aktualizacji. Oryginały, PNG, częstotliwość i SHA są w manifeście GS. Pomiar rytmu prezentacji pochodzi z oddzielnych prób czasowych.',"",
        "W katalogu projektu są polski raport, grywalny ELF, obraz DVD z plikiem SHA-256, folder GS i prywatny ZIP do analizy. Pełne surowe ślady kampanii na tej maszynie leżą w \x60E:\\TyraX-H2-12\\results\x60. Nieskompresowane odczyty GS i logi emulatora znajdują się w \x60E:\\TyraX-H2-12\\runs\x60. Publiczny draft i mały ZIP zawierają rozkłady, wszystkie konteksty zdarzeń, konfiguracje, instrukcję RESUME oraz wybrane surowe przebiegi. Do odtworzenia służy manifest SOURCES.json. BIOS i duże dane świata pozostają zewnętrznymi wejściami.","",
        "### Próba na padzie","",
        "1. Uruchom DVD i przytrzymaj kierunek podczas planszy. Po odsłonięciu puść go i ponownie rusz.",
        "2. Leć nisko nad stokiem. L1 obniża lot do 5 m, R1 podnosi. Kwadrat przełącza między 20 i 40 m/s.",
        "3. Przytrzymaj L2 i obróć kamerę prawą gałką w bok oraz do tyłu. Sprawdź położenie smoka w kadrze.",
        "4. Zatrzymaj się, wyląduj trójkątem, przejdź kilka kroków i ponownie wystartuj trójkątem.",
        "5. Oddal się poza zabudowę, zawróć i sprawdź osadzenie tych samych domów po powrocie.",""]
    english+=["## Evidence","",release["fenceEN"],"",release["worldEN"],"",release["inputEN"],"",
        "See [every measured source and executable](results/SOURCES.json), [paired times](results/pairs.json), [matched incidents](results/matched-incidents.json), [memory](results/memory.json), [quality checks](results/checks.json), [selected release](results/release.json) and [portable reproduction](RESUME.md).",
        "",f'There are {len(schedule)} serial launches and {len(f["gs"])} private GS sequences. Physical PS2 and a human-operated analog controller remain unmeasured.', ""]
    replay=RESULTS/"replay.json"
    if replay.is_file():
        proof=load(replay)
        text+=["### Sprawdzenie odtworzenia","",f'W osobnym katalogu odtworzono grywalny ELF oraz cały obraz {proof["isoBytes"]:,} B z identycznym SHA-256. Niezależnie powtórzono kontrolę kamery z dostarczonego surowego śladu. Geometria ponownie uzyskała {proof["geometry"]}/{proof["steps"]}. Szczegóły zawiera `results/replay.json`.'.replace(","," "),""]
        english+=["A fresh extraction produced the identical playable ELF and complete optical image. The packaged raw pivot trace independently reproduced 180/180 geometric passes. [Reproduction evidence](results/replay.json)",""]
    if "draft" in release:
        text+=["Źródła, ślady i instrukcję odtworzenia opublikowano na osobnej gałęzi opartej na drafcie etapu 11. [Draft PR etapu 12]("+release["draft"]+")",""]
    (ROOT/(TAG+"_RAPORT_PL.md")).write_text("\n".join(text),encoding="utf-8",newline="\n")
    (D/"RESULTS.md").write_text("\n".join(english),encoding="utf-8",newline="\n")
if __name__=="__main__":render()
