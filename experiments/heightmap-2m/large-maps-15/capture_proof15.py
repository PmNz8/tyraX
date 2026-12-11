"""Verify the sole readback change and retain native-PCSX2 screenshots of the actual minimal binaries."""
from PIL import Image,ImageDraw
from lab15 import *
from package13 import copyfile
import zipfile

def run():
    pairs={}
    for a,b in (("A14","filmA"),("B15","filmB"),("ax15","filmAX"),("bx15","filmBX")):
        x,y=(load(RESULTS/v/"build.json")["source"] for v in (a,b))
        assert x.keys()==y.keys() and [f for f in x if x[f]!=y[f]]==["game.cpp"]
        before=WORK/"build"/a/"src/game.cpp"
        if before.is_file():old=before.read_bytes()
        else:
            with zipfile.ZipFile(PARENT/"results/source.zip") as z:old=z.read(x["game.cpp"]+"/game.cpp")
        new=(WORK/"build"/b/"src/game.cpp").read_bytes()
        assert old.replace(b"#if (H10_FLAGS & 128) && (H7_LOG==1 || H7_LOG==2)",b"#if H7_LOG==1 || H7_LOG==2")==new
        pairs[b]=dict(control=a,onlyChangedFile="game.cpp",old=x["game.cpp"],new=y["game.cpp"],stagingBytes=448*16*4)
    native={};l="nw-40-film_10_1_3_1006";sz=(64,64)
    def small(img):return np.array(img.convert("RGB").resize(sz,Image.Resampling.BOX),"i2")
    for a,film in (("minA","filmA"),("minB","filmB")):
        root=RESULTS/"native-display15"/a
        files=load(root/"images.json");receipt=load(root/"run.json")
        assert receipt["elf"]==load(RESULTS/a/"build.json")["elf"] and receipt["config"].split()[-1]=="0"
        img=np.memmap(WORK/"runs"/film/l/"elf/H6.gs","u1","r").reshape(-1,448,448,4)
        approx=np.stack([small(Image.fromarray(np.ascontiguousarray(frame[:,:,:3]))) for frame in img])
        rows=[];sheet=Image.new("RGB",(4*224,2*174),(38,45,51));draw=ImageDraw.Draw(sheet)
        samples={int(j):i for i,j in enumerate(np.linspace(0,len(files)-1,8,dtype=int))}
        for j,r in enumerate(files):
            assert digest(root/r["relative"])==r["sha"]
            im=Image.open(root/r["relative"]).convert("RGB");dist=np.abs(approx-small(im)).mean(axis=(1,2,3));idx=int(dist.argmin())
            rows.append(dict(file=r["relative"],width=im.width,height=im.height,nearestFilmStep=6*idx,meanAbsoluteRGB64=float(dist[idx])))
            if j in samples:
                t=samples[j];im.thumbnail((224,150));x=t%4*224;y=t//4*174;sheet.paste(im,(x,y+20));draw.text((x+4,y+3),f"{a}  F8 {j:02d}",fill="white")
        sheet.save(root/"preview.png")
        if a=="minB":copyfile(root/"preview.png",OUT/(TAG+"_GS")/"B15-PCSX2.png")
        native[a]=dict(samples=len(rows),elf=receipt["elf"],disc=receipt["disc"],profile=receipt["profile"],guestPhotography=0,
           comparison="Native captures use independent times. Nearest film steps are approximate RGB matches at 64 square, with resized aspect.",frames=rows)
    tests=load(RESULTS/"films15.json");interior=load(RESULTS/"paired-interior15.json")
    assert all(r["pairs"] and r["pairs"]==r["identical"] for r in [*tests.values(),interior])
    save(RESULTS/"capture15.json",dict(builds=pairs,native=native,controls={k:{s:v[s] for s in ("pairs","moving","identical")} for k,v in tests.items()},
       interior={s:interior[s] for s in ("pairs","moving","identical")},cause="Guest readback overwrote the first 28,672 bytes of the positions bank used across updates. A private aligned readback band restores every comparable GS frame."))
if __name__=="__main__":run()
