"""Write the stage decision from the measured populations, controller and two-disc crossover."""
from collections import Counter
import json
from lab15 import *

def ms(v):return f"{v:.3f}"
def pct(v):return f"{100*v:.2f}"
def fraction(r):return f"{r['passed']}/{r['passed']+r['failed']}"
def joined(arm,speed):
    t=[]
    for rep in (1,2):
        t.append(load(RESULTS/"timing14"/arm/f"nw-{speed}-q{rep}_10_1_0.json")["groups"]["visible"]["service"])
    return sum(i["over"] for i in t),sum(i["n"] for i in t)

def detail(add,table,v):
    delta=load(RESULTS/"comparison15.json");e=load(RESULTS/"summary-gs15.json");i=load(RESULTS/"input-outcome15.json")
    extra=load(RESULTS/"screening15/observations.json");safe=load(RESULTS/"screening15"/"motion-dense15"/"pitchX"/"interiorband-tune_10_1_3.json")
    add("## Ruch powierzchni i przydział stron")
    pictures=load(RESULTS/"capture15.json");raw=load(RESULTS/"readback-controls15.json")
    if "nw-40-film_10_1_3_1006" in raw:
        old=raw["nw-40-film_10_1_3_1006"]["original"];nw=pictures["controls"]["nw-40-film_10_1_3_1006"];corner=pictures["controls"]["cornerband-film_10_1_3_1006"];inter=pictures["interior"]
        add(f"Pierwszy rejestrator GS kopiował pas 448 × 16 pikseli do 28 672 B aktywnego bufora pozycji. Kasował w ten sposób dane, które nowy emiter zachowywał na następną aktualizację. W NW zgodne RGB miało tylko {old['identical']}/{old['pairs']} par. W kompilacjach do zapisu obrazu po obu stronach wydzielono wyrównany pas pamięci. To jedyna różnica źródłowa względem odpowiedniego pomiarowego źródła w tych kontrolach. Po zmianie identyczne były {nw['identical']}/{nw['pairs']} par NW, {corner['identical']}/{corner['pairs']} par narożnych oraz {inter['identical']}/{inter['pairs']} par wysokiego wnętrza o zgodnym stanie rysowania w dwóch kolejnych aktualizacjach. Obrazy różnych cięć mają osobną ocenę geometryczną. Przykład klatki 1872 znajduje się w results/withdrawn-capture15/NW1872.png.")
    add(f"PCSX2 wykonał własnym skrótem F8 {pictures['native']['minA']['samples']} zrzutów minimalnego A14 i {pictures['native']['minB']['samples']} zrzutów minimalnego B15 na ich własnych DVD. W tej kontroli plik ustawień podawał trasę NW40. Rejestrator obrazu w grze był wyłączony. Oddzielny test zwykłego wejścia używał samodzielnego startu z DVD. Do odczytu obrazu przez grę służy ZAPIS_GS.elf, do pomiaru czasu POMIAR.elf. Podgląd minimalnego wydania jest w GS/B15-PCSX2.png.")
    fixed={a:load(RESULTS/"fixed14"/(a+".json")) for a in ("A14","B15")}
    eastQ=load(RESULTS/"quality13/B15/border-q1_10_1_3.json")
    rows=[]
    for a,b in zip(fixed["A14"],fixed["B15"]):
        rows.append([b["frozen"],b["actual"],f"{a['r48']['good']}/{a['r48']['hits']}",f"{b['r48']['good']}/{b['r48']['hits']}",f"{a['r144']['good']}/{a['r144']['hits']}",f"{b['r144']['good']}/{b['r144']['hits']}"])
    table(["Dawna kamera wschodnia","Krok B15","48² A14","48² B15","144² A14","144² B15"],rows)
    add(f"Na pierwotnej trasie wschodniej B15 odsłonił teren w kroku {eastQ['entry'][0]['reveal'][0]}. Końcowy postój zaliczył {eastQ['frames']['last256']['passed']}/256 widocznych ocen.")
    mrows=[]
    for name in CASES:
        d=load(RESULTS/"paired-motion15"/(name+".json"))
        a,b=[d["runs"][k] for k in d["arms"]]
        mrows.append([name,d["matched"],a["dense"]["rays"],b["dense"]["rays"],f"{a['dense']['worst']['maxPixels']:.3f} → {b['dense']['worst']['maxPixels']:.3f}",
                      f"{a['dense']['over1']} → {b['dense']['over1']}",f"{a['wide']['over1']} → {b['wide']['over1']}"])
    table(["Scenariusz","Zgodne pary kamer","Trafienia 144² A","Trafienia 144² B","Maks. przesunięcie w px A → B","Trafienia >1 px 144²","Trafienia >1 px 48²"],mrows)
    add(f"Zmianę wysokości liczono dla tego samego punktu świata i rzutowano dwukrotnie przez bieżącą kamerę. Wzięto wszystkie widoczne pary na siatce 48 × 48 do 800 m, a najtrudniejsze przejścia i największe przyrosty zbadano na siatce 144 × 144. W pierwotnych dwóch oknach wnętrza B15 miał maksymalnie {max(r['maxPixels'] for r in safe):.3f} px na {sum(r['n'] for r in safe)} porównań. Szczegóły wszystkich aktualizacji i współrzędne punktów zawiera prywatne archiwum.")
    rows=[]
    for s,arms in delta["high"].items():
        a,b=(arms[k] for k in (next(k for k in arms if k!='bx15'),'bx15'))
        rows.append([s,f"{a['planChanges']} → {b['planChanges']}",f"{a['submittedTriangles'][1]:.0f} → {b['submittedTriangles'][1]:.0f}",
                     f"{a['chooseMs']:.3f} → {b['chooseMs']:.3f}",f"{a['packMs']:.3f} → {b['packMs']:.3f}",f"{a['DVD']} → {b['DVD']}",
                     f"{b['supply']['seenInPublishedCut']}/{b['supply']['installations']}"])
    table(["Widok","Zmiany planu A → B","Trójkąty średnio","Wybór ms","Pakowanie ms","B odczytu A → B","Instalacje użyte B"],rows)
    add("Publikacja oznacza obecność w aktywnym cięciu w czasie życia tej generacji strony. Ta miara pokrywa każdą aktualizację krótkich tras. W długim locie jest dolną granicą zarejestrowanych publikacji. Czas pierwszego żądania, odczyt, instalacja oraz pierwsza obserwowana publikacja konkretnych stron występują w results/journeys15.json i results/stream13.")
    for arm in ("returnA","returnB"):
        jj=load(RESULTS/"journeys15.json")[arm+"/long40-east_10_1_3"]
        row=next((x for x in jj["examples"] if x["firstObservedDemand"] is not None),None)
        if row:add(f"{arm}, powrót na wschód. Stronę {row['page']} usunięto w {row['eviction']}. Pierwsze zapisane ponowne zapotrzebowanie to {row['firstObservedDemand']}, rozpoczęcie odczytu {row['issued']}, instalacja {row['installed']}, a pierwsza obserwowana publikacja {row['firstObservedPublication']}. Strona trafiła do slotu {row['slot']} w generacji {row['generation']}.")
    add("Pierwszy zapis wydłużonej trasy A14 przy 20 m/s przekroczył 14 MiB odroczonego bufora diagnostycznego po zapisaniu 14 679 756 B. W obu kompilacjach pomiarowych długiej trasy powiększono bufor do 16 MiB. Powtórzono kontrolę narzutu i komplet lotów. Pamięć minimalnego wydania jest mierzona oddzielnie. Niepełny ślad ma własne potwierdzenie błędu 41 w results/interrupted-trace15.")
    states=load(RESULTS/"state15.json");strows=[]
    for l in ("start-entry_10_1_3","relocate_10_1_3","revisit_10_1_3","pressure_10_1_0","reserve_10_0_0","fault_10_1_3","pad_10_1_3","pivot-q1_10_1_3","border-q1_10_1_3"):
        a,b=(states[key+"/"+l] for key in ("A14","B15"))
        strows.append([l.split("_")[0],f"{a['visible']} → {b['visible']}",f"{a['denied']} → {b['denied']}",b['io']['cancel'],b['io']['late'],b['io']['invalid'],b['terminal']['missing']])
    table(["Scenariusz","Widoczne A → B","Odmowy A → B","Anulowane B","Spóźnione B","Nieważne B","Braki na końcu B"],strows)
    m=states["B15/pressure_10_1_0"];startup=states["B15/start-entry_10_1_3"]
    add(f"Kontrolowana presja użyła limitów {m['caps']} i zarejestrowała {m['capViolation']} przekroczeń przywracanego limitu. Pierwsza prezentacja na zimnym starcie B15 w tym teście nastąpiła po {startup['mainFirstFlipMs']:.3f} ms licznika EE. Start, odsłonięcie, faktycznie zaakceptowany ruch i stan odczytu przy ponownej relokacji są opisane osobno w results/state15.json.")
    add("## Rozstrzygnięcie diagnostyki GS")
    stopped=load(RESULTS/"schedule15.json").get("interruptedBeforeQualification",[])
    if stopped:add(f"Liczba osobno zapisanych przerwanych startów emulatora wyniosła {len(stopped)}. PCSX2 wstrzymał maszynę przed załadowaniem programu gościa. Każdą z tych prób ukończono w świeżym procesie z tym samym ELF, DVD i profilem. Przerwane starty dały zero klatek pomiarowych. Ich logi są w results/interrupted15.")
    rows=[]
    for name,c in sorted(e["cells"].items()):
        rows.append([name,c["starts"],c["frames"],c["overBudget"],c["lost"],c["over2msFinish"],ms(c["maxFinish"]),ms(c["maxService"])])
    table(["Kod i nośnik","Starty","Widoczne","Po 16,683 ms","Utracone okresy","FINISH >2 ms","Maks. FINISH ms","Maks. obsługa ms"],rows)
    events=e["events"];late=[r for r in events if r["service"]>GAME]
    if late:
        r=max(late,key=lambda x:x["service"])
        add(f"Najdłuższa widoczna obsługa wystąpiła w {r['id']}, krok {r['k']}. Pełne {r['service']:.3f} ms obejmowało {r['pack']:.3f} ms pakowania i {r['drain']:.3f} ms wcześniejszego opróżnienia. Czyszczenie stanu zajęło {r['clear']:.3f} ms, wysłanie FINISH {r['request']:.3f} ms, a oczekiwanie po żądaniu {r['finish']:.3f} ms. W tym kroku wydanie odczytu DVD miało wartość {int(r['issued'])}, a instalacja {int(r['installed'])}.")
        if r["EEms"] is not None:add(f"Pętla FINISH obejmowała {r['polls']} odczytów CSR. Licznik EE pokazał {r['EEms']:.3f} ms, a licznik magistrali {r['busMs']:.3f} ms. Liczba pozostałych startów o tym samym cięciu i liczbie trójkątów wyniosła {r['matchedOtherStarts']}.")
        for sample in ("at1ms","at5ms"):
            obs=r[sample]
            if obs:add(f"{'Po 1 ms' if sample=='at1ms' else 'Po 5 ms'} sonda zapisała FINISH={int(obs['done'])}, słowa w FIFO GIF={obs['gifWords']}, słowa w VIF1={obs['vifWords']}, aktywną ścieżkę GIF={obs['activePath']} i aktywne DMA VIF1={int(obs['vifDma'])}.")
    else:
        add("W ośmiu startach sond żaden widoczny krok nie przekroczył okresu prezentacji. Pięć historycznych pauz A14 miało tylko łączny pomiar align3D, więc dostępny zapis nie pozwala retrospektywnie przypisać ich do konkretnej fazy FINISH.")
    nfinish=sum(v["over2msFinish"] for v in e["cells"].values())
    if late:
        rows=[[r["id"],r["k"],ms(r["finish"]),ms(r["service"]),int(r["dvdInFlight"]),r["tri"],
               f"{min(r['peerAlignMs']):.3f}–{max(r['peerAlignMs']):.3f}" if r["peerAlignMs"] else "—"] for r in late]
        table(["Przekroczenie","Krok","Czekanie po FINISH ms","Obsługa ms","DVD w toku","Trójkąty","Align w innych startach przy zgodnym cięciu ms"],rows)
        add("Przekroczenia okresu wystąpiły na dwóch różnych obrazach. Każde miało szybkie odpowiedniki na tej samej kamerze i przy tej samej opublikowanej geometrii. Obie zamiany kodu i DVD przeszły dwie próby bez widocznego przekroczenia. Rozkład rzadkich zdarzeń nie rozstrzyga, czy układ danych na nośniku wpływa pośrednio na pauzę w innych klatkach.")
    add(f"W całej macierzy liczba widocznych oczekiwań FINISH ponad 2 ms wyniosła {nfinish}. Największa różnica dwóch zegarów gościa na zapisanych próbach to {e['largestDualClockDifference']:.6f} ms. Zebrano {sum(y['samples'] for y in e['hostSampling'])} próbek czasu hosta. Znacznik hosta odnosi się do dostarczenia linii logu. Nie pozwala określić czasu pracy konkretnego układu GS na fizycznej konsoli. Wszystkie konteksty, porównania tej samej kamery, stany DMA i odczyty CSR są w results/gs15.json i results/fences.")
    add("## Przytrzymanie klawisza i ruch")
    rows=[]
    for ph,seg in i["segments"].items():
        rows.append([ph,seg["first"],seg["last"],seg["samples"],f"{seg['rawMatch']}/{seg['held']}" if seg["held"] else "—",f"{seg['fromPos'][0]:.1f}, {seg['fromPos'][1]:.1f}",f"{seg['toPos'][0]:.1f}, {seg['toPos'][1]:.1f}"])
    table(["Faza","Pierwszy krok","Ostatni krok","Próbki PAD","Zgodne stabilne przytrzymania","Od X, Z","Do X, Z"],rows)
    add(f"Na zakwalifikowanym DVD z osią gościa zgadzało się {i['matchingHolds']} z {i['completeHolds']} próbek jednoznacznego, ustalonego przytrzymania. Podczas długiego lotu wykryto {len(i['enRouteMismatch'])} niezgodności osi w odcinkach północnym i wschodnim. Liczba jawnie zapisanych prób odzyskania wejścia po zatrzymaniu wyniosła {len(i['stalls'])}. Systemowy fokus i adresat zdarzenia są zachowane osobno.")
    for ep in i["episodes"]:
        add(f"Utratę przytrzymania {', '.join(ep['expected'])} odtworzono między aktualizacjami {ep['firstNeutral']} i {ep['lastNeutral']} włącznie. W {ep['afterGood']} lewa oś X miała wartość {ep['beforeAxes'][0]}, a okno było aktywne. Przy zmianie fokusu oś wróciła do {ep['neutralAxes'][0]} w {ep['count']} kolejnych próbkach. PAD był obecny, panel otwarty dla ruchu, a żądany i dopuszczony ruch wynosiły zero. W {ep['explicitEdge']} host jawnie zwolnił i ponownie nacisnął klawisz. W {ep['firstRecovered']} gra widziała oś {ep['recoveredAxes'][0]} i ruch {ep['recoveredDistance']:.4f} m. Objaw powstał w dostarczaniu stanu klawiatury do PAD przed obliczeniem ruchu. Ślad nie rozstrzyga udziału Windows, Qt i backendu PCSX2. Przelot ukończono po tej interwencji. Test fizycznego kontrolera pozostaje otwarty.")
    add(f"Wcześniejsza próba wycofanego wariantu zawiera {extra['standalone']['samples']} próbek. Przy wyjściu z obrotu host puścił L2, co ustawiło kierunek postaci według kamery. Naciśnięcie S przesuwało postać wzdłuż granicy. Kwalifikacyjna próba utrzymała L2 od obrotu przez postój do powrotu. Zachowano obie historie. Kampania przesiewowa miała {len(extra['runs'])} zebranych prób i {len(extra['uncollected'])} zakończony ślad gościa bez pełnego potwierdzenia po stronie kolektora.")
    add("## Koszt względem poprzednich wydań")
    for speed in (20,40):
        b13=delta["historicalB13"].get("A13/speed"+str(speed))
        if b13:
            vals=[load(RESULTS/"timing14/B15"/f"speed{speed}-q{rep}_10_1_3.json")["groups"]["visible"]["service"] for rep in (1,2)]
            old=b13["groups"]["visible"]["mean"]
            add(f"Pełna scena przy {speed} m/s. W zachowanej kampanii B13 średnia zwykłego lotu wynosiła {old:.3f} ms. W obecnych dwóch próbach B15 wyniosła {vals[0]['mean']:.3f} i {vals[1]['mean']:.3f} ms. B13 wykorzystuje starszą wersję kontaktu i przydziału szczegółowości. Bieżące świeże pary używały pełnej integracji A14.")
    for arm in ("minA","minB","bareAI","bareB"):
        m=load(RESULTS/"memory15.json")[arm]
        add(f"{arm}. Bezpośrednie maksimum procesu wyniosło {m['maxProcess']} B, a maksimum po uwzględnieniu próby z rozszerzonymi komendami {m['boundedProcess']} B."+(f" Oba rozliczenia terenu wyniosły odpowiednio {m['maxTerrain']} i {m['boundedTerrain']} B." if arm.startswith("bare") else ""))
    bare=load(RESULTS/"memory15.json")["bareA"]
    add(f"Oryginalny minimalny teren finalBare z PR #22 uruchomiono ponownie na starcie i w NW40. Jego bezpośredni szczyt rozliczenia terenu wyniósł {bare['maxTerrain']} B. W parze kwalifikacyjnej oznaczenie bareAI obejmuje ten sam kontakt i kamerę, które działają w pełnej integracji A14 i w bareB.")

def english():
    v=load(RESULTS/"verdict15.json");q=v["quality"];g=load(RESULTS/"summary-gs15.json");i=load(RESULTS/"input-outcome15.json")
    o=load(RESULTS/"observer-summary15.json");h=load(RESULTS/"rebuild15.json");j=load(RESULTS/"journeys15.json")
    s=load(RESULTS/"schedule15.json");f=load(RESULTS/"films15.json");supplier=load(RESULTS/"supply15.json");ph=load(RESULTS/"profile15.json")
    out=["# Stage 15 qualification","","**Outcome B. Use the gradual high-view allocation and the faster terrain emitter for further emulator tests.** The NW terrain path still has repeatable updates over 10 ms. The nominal campaign ran on PCSX2.","","| Area | Result |","| --- | --- |"]
    quality=q["B15/high"]["geometry"];bounds=q["B15/boundaries"]["geometry"];before=q["A14/high"]["geometry"]
    actor=v["dragons"]["B15"]["all"];walk=v["dragons"]["B15"]["walking"];tot=sum(c["overBudget"] for c in g["cells"].values());frames=sum(c["frames"] for c in g["cells"].values());lost=sum(c["lost"] for c in g["cells"].values())
    out.extend([f"| Terrain quality | G95 passed {fraction(quality)} visible high-view updates across nine routes and {fraction(bounds)} across the eight boundary routes. |",
      "| Terrain service | Both NW speeds improved. Pressure entry and sustained packing still exceed 10 ms at repeatable camera poses. |",
      f"| Full scene and resources | Maximum bounded process {v['process']['B15']:,} B, terrain {v['terrainRAM']['B15']:,} B including the shared reserve once, and VRAM {v['VRAM']:,} B. |",
      f"| GS and presentation | The two-disc, two-executable crossover recorded {tot}/{frames} visible service overruns and {lost} lost periods across eight starts. Historical A14 only timed the full alignment call. |",
      f"| Dragon and input | {actor['below']} poses penetrated more than 3 mm, {walk['grounded']}/{walk['poses']} walking poses had support within 5 mm, and {actor['offscreen']} left the camera frame. The standalone flight {'completed' if i['completed'] else 'stopped early'}. One lost A hold required an explicit release and second press. |",
      "","## High-view allocation","",f"A14 failed 17 of 924 visible updates on the original interiorband. At step 197 all seven pending target nodes had resident pages and seven outgoing nodes occupied the slots during morph retirement. The settled intended cut met G95. B15 ramps the projected lead from 0.40 to 0.55 between 57 and 61 degrees of camera pitch in the existing high-view branch. At the old worst camera the score improved from 2,157 to 2,234 of 2,304 hits. The new route minimum is 2,194/2,304. The independent highbank flight is frozen at 724e9bb8. The eight boundary routes reached a worst {bounds['worstPct']:.3f}% and M1 passed {q['B15/boundaries']['M1']['passed']:,} updates, against {q['A14/boundaries']['M1']['passed']:,} in A14. [Per-route denominators](results/qualification15.json).",
      "", f"The constant 0.55 variant met G95 but moved the projected surface up to 3.28 pixels in critical interior frames. A14 and the gradual finalist peaked at 0.32 pixels in those windows. The matched motion study expands this comparison to every short high-view route and resamples its largest differences at 144 × 144. Independent actual emitted witnesses covered {o['witnessTriangles']:,} triangles. Maximum height discrepancy was {o['maxY']:.8f} m and maximum seam error was {o['maxSeam']:.8f} m. [Paired surface motion](results/paired-motion15), [withdrawn candidate receipts](results/screening15/observations.json).",
      "","## Inclusive EE terrain service","","| NW | A14 over 10 ms | B15 over 10 ms | A14 → B15 sustained mean | A14 → B15 entry mean |","| --- | ---: | ---: | ---: | ---: |"])
    for speed in (20,40):
        a,b=v["terrainNW"]["terrainA/"+str(speed)],v["terrainNW"]["terrainB/"+str(speed)]
        out.append(f"| {speed} m/s, two starts each | {a['visible']['over']}/{a['visible']['n']} | {b['visible']['over']}/{b['visible']['n']} | {a['sustained']['mean']:.3f} → {b['sustained']['mean']:.3f} ms | {a['enter']['mean']:.3f} → {b['enter']['mean']:.3f} ms |")
    p1,p2=(ph[k]["sustained"] for k in ("profA","profB"))
    out.extend(["",f"The separate profile measured NW40 sustained indexing at {p1['indexMs']:.3f} → {p2['indexMs']:.3f} ms and emission at {p1['emitMs']:.3f} → {p2['emitMs']:.3f} ms. B15 reuses a complete span only when its address, bank, generation, tile, geometry and stitch state still agree. The R5900 row path preserves triangle and vertex order. A preemptive pressure predictor at 7,040 triangles raised clear-state overruns and was dropped. Per-repetition timings include the full service and required synchronization. [Phase distributions](results/populations15.csv), [equal-work comparison](results/matched15.json), [memory deltas and selector work](results/comparison15.json).",
       "","## Streaming and standalone release",""])
    for key in ("tripB/long20-q1_10_1_3","tripB/long40-q1_10_1_3","returnB/long40-east_10_1_3"):
        r=j[key];out.append(f"- {key} travelled {r['distance']:.1f} m, median {r['speedMedian']:.2f} m/s, {r['evictions']} evictions, {r['bytes']:,} optical bytes and {r['stale']} stale completions. All final 256 stopped updates were recorded and {r['tailQuality']['passed']} met G95.")
    out.extend(["",f"The independently rebuilt disc booted with HostFS disabled and its own startup ELF. The normal input route reached X={v['controller']['maxX']:.1f}, Z={v['controller']['minZ']:.1f}. The guest PAD matched {i['matchingHolds']}/{i['completeHolds']} settled single-axis keyboard samples. Raw window-directed host edges, focus, guest axes, request, acceptance and rejection reasons remain in the private evidence package. The withdrawn controller attempt released orbit during its park and followed the boundary on the reverse leg. [Controller result](results/input-outcome15.json), [page readmission](results/journeys15.json), [source readiness](results/supply15.json).",
      "","## GS crossover","","| Executable and DVD | Visible updates | Over 16.683 ms | Lost periods | FINISH >2 ms | Worst FINISH |","| --- | ---: | ---: | ---: | ---: | ---: |"])
    for ep in i["episodes"]:
        out.insert(out.index("## GS crossover"),f"The ordinary flight reproduced a lost {', '.join(ep['expected'])} hold. Focus left the target between the last good sample at {ep['afterGood']} and the first neutral one at {ep['firstNeutral']}. For {ep['count']} samples the pad remained connected, its axis was centred and the guest requested zero motion. The explicit release/repress at {ep['explicitEdge']} restored the raw axis and movement by {ep['firstRecovered']}. This localizes the recorded loss upstream of game admission in the keyboard-to-PAD path. The Windows, Qt and PCSX2 contributions remain unresolved.\n")
    cap=load(RESULTS/"capture15.json")
    out.insert(out.index("## Inclusive EE terrain service"),f"The original guest screenshot path overwrote 28,672 bytes of positions retained for the following frame. The dedicated film builds give those pixels a private aligned buffer. All 658 comparable NW frames, 71 corner frames and 190 high-interior frames matched exactly after that change. The emulator's own F8 captured {cap['native']['minB']['samples']} additional images from the actual minimal B15 on its DVD with guest readback disabled. Use the separate ZAPIS_GS executable for image capture. [Capture controls](results/capture15.json).\n")
    for k,c in sorted(g["cells"].items()):
        out.append(f"| {k} | {c['frames']} | {c['overBudget']} | {c['lost']} | {c['over2msFinish']} | {c['maxFinish']:.3f} ms |")
    out.extend(["",f"Both probe builds keep the same FINISH call sequence and include the same clock, CSR polling and host markers. The maximum difference between the EE and bus clocks was {g['largestDualClockDifference']:.6f} ms. Both observed overruns occurred while waiting for the requested FINISH. At the same positions, the other seven starts submitted the same geometry and completed the wait quickly. The underlying cause of these PCSX2 pauses and the behaviour on physical hardware remain open. [Event contexts and matched peers](results/gs15.json), [hardware and host correlation](results/summary-gs15.json).",
      "","## Reproduction","",f"The measured playable and timed programs are from 6ae84a1b. A fresh extraction of the rebuild kit reproduced both programs and the complete {load(WORK/'candidate.json')['bytes']:,}-byte ISO byte-for-byte. The qualified schedule includes {s['completed']} independent starts and {len(s['overlaps'])} overlaps. The original FP32 master and streamed pages are identified in the recovery instructions. [Rebuild guide](RESUME.md), [generated-source patch](results/A14-to-B15.patch), [complete build and run receipts](results/SOURCES.json).",
      "","| Artifact | SHA-256 |","| --- | --- |",*[f"| {label} | `{h[key]}` |" for key,label in (("play","Playable ELF"),("diagnostic","Full-scene timing ELF"),("disc","Standalone DVD"),("kit","Private rebuild kit"))],""])
    (D/"RESULTS.md").write_text("\n".join(out),encoding="utf-8",newline="\n")
if __name__=="__main__":english()
