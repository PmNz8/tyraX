"""Encode contiguous GS readback samples and compare RGBA before video compression."""
from lab12 import *
os.environ.setdefault("H9_FILMS",str(ROOT/"TyraX_H2_duze_mapy_etap12_GS"))
import film11
import film10
from functools import lru_cache

SETS={"wejscie":("blind",3,1002,[-180,-130,-96,-70,0,124,620]),
      "zbocze":("slope",3,1002,[0,40,70,100,184,396,592,920]),
      "sterowanie":("pad",3,2,[0,124,340,396,458,518,664,818]),
      "granica":("border",3,1002,[0,42,90,142,276,420,710,980])}
def main():
    film11.SETS=film10.SETS=SETS
    out=Path(os.environ["H9_FILMS"]);out.mkdir(parents=True,exist_ok=True)
    records={};pairs={}
    for case,arms in [("wejscie",["A","B"]),("zbocze",["sourceA","B"]),("sterowanie",["B"]),("granica",["B"])]:
        for arm in arms:
            key=case+"-"+arm
            proof=film11.verify(arm,case)
            records[key]=film10.encode(arm,case,key)|proof
            print("Encoded",key,records[key]["probe"]["nb_frames"],flush=True)
        if len(arms)==2:
            x=film10.compare(case,*arms);film11.correspondence(x,case,*arms)
            pairs[case]=x
    save(RESULTS/"gs.json",dict(captures=records,comparisons=pairs))
    (out/"SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.name}\n" for p in sorted(out.iterdir()) if p.suffix in (".mp4",".png")),encoding="ascii")
if __name__=="__main__":main()
