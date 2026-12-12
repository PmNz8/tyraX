"""Generate the public numerical figure with no game pixels, art or remote assets."""
import csv
from html import escape
import xml.etree.ElementTree as ET
from paths16 import *


def rows(name):
    with (RESULTS/(name+".csv")).open(encoding="utf-8") as f:return list(csv.DictReader(f))


def figure():
    view=[r for r in rows("range16") if float(r["height"])==96]
    costs=[r for r in rows("isolated16") if r["name"]=="market" and r["parts"]=="3"]
    assert len(view)==8 and len(costs)==3
    assert all(r["commonCuts"]==r["n"] and float(r["submitted"])==18 for r in costs)
    assert all(int(r["objects"])<=int(r["submitted"])<=18 for r in view)
    title="H2 stage 16 · The market from flight"
    desc="The 96 m camera test shows " + ", ".join(
        f'{r["objects"]} buildings at {float(r["metres"]):.0f} m' for r in view)
    desc=desc.replace("1 buildings at ","1 building at ")
    desc+=". In a separate fixed view, forcing 18 houses to each tier costs "+", ".join(
        f'{float(r["deltaService"]):.3f} milliseconds' for r in costs)+"."
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="486" viewBox="0 0 1040 486" role="img" aria-labelledby="title description">',
       '<title id="title">'+escape(title)+'</title><desc id="description">'+escape(desc)+'</desc>',
       '<rect width="1040" height="486" rx="14" fill="#112021"/>',
       '<g font-family="Segoe UI,DejaVu Sans,sans-serif" font-size="15" fill="#f3f5ea">']
    muted="#b5c8c6";green="#82deca";amber="#f2c177";dim="#2e4445"
    def text(x,y,value,size=15,colour="#f3f5ea",style=400,anchor="start"):
        s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{style}" font-size="{size}" fill="{colour}">{escape(str(value))}</text>')
    def rect(x,y,w,h,colour,border=2):
        s.append(f'<rect x="{x}" y="{y}" width="{w:.3f}" height="{h}" rx="{border}" fill="{colour}"/>')
    text(32,38,"H2    /    16      •      SETTLEMENTS",14,green,600)
    text(1008,38,"C16b    /    PCSX2    /    Nominal EE",14,muted,400,"end")
    rect(32,57,976,1,dim)
    text(32,98,"Bell market from 96 m above ground",21,"#ffffff",600)
    text(32,126,"Coloured marks count buildings with visible pixels.",14,muted)
    text(32,166,"Distance",14,muted,600)
    text(115,166,"Market buildings",14,muted,600)
    text(440,166,"Seen",14,muted,600,"end")
    text(525,166,"Pixels",14,muted,600,"end")
    for j,r in enumerate(view):
        y=198+31*j;n=int(r["objects"])
        text(32,y,f'{float(r["metres"]):.0f} m',15)
        for i in range(18):rect(115+15*i,y-13,11,15,green if i<n else dim)
        text(440,y,n,16,green,600,"end")
        text(525,y,r["pixels"],15,"#f3f5ea",400,"end")
    rect(550,85,1,340,dim)
    text(580,98,"Cost of 18 buildings",21,"#ffffff",600)
    text(580,126,"Separate fixed view, one tier forced at a time.",14,muted)
    text(580,166,"Tier and triangles",14,muted,600)
    text(1008,166,"Added frame time",14,muted,600,"end")
    for j,r in enumerate(costs):
        y=204+j*78
        text(580,y,"LOD"+str(j),17,"#f3f5ea",600)
        text(650,y,f'{int(float(r["decor"])):,} triangles',15,muted)
        text(1008,y,f'+{float(r["deltaService"]):.3f} ms',17,amber,600,"end")
        rect(580,y+12,428,12,dim)
        rect(580,y+12,float(r["deltaService"])*428/.8,12,amber)
    text(580,415,"0 ms",13,muted)
    text(1008,415,"0.80 ms",13,muted,400,"end")
    rect(32,437,976,1,dim)
    text(32,466,"Distance to the market centre in 3D. Native 448 × 448 output.",13,muted)
    text(1008,466,"420 matched updates per tier versus terrain and dragon.",13,muted,400,"end")
    s.append("</g></svg>")
    xml="\n".join(s)+"\n"
    ET.fromstring(xml)
    write(RESULTS/"settlements16.svg",xml.encode("utf-8"))
    print(desc)


if __name__=="__main__":figure()
