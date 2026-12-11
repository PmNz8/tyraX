"""Fresh ordered triangle witnesses for changed views and GS readback around the A14 misses."""
import subprocess
from lab15 import *
from PIL import Image
import films15

def acquire():
    for i,name in enumerate(("sideband","approach","turncut","inlandarc","interiorband")):
        label=name+("-w197" if name=="interiorband" else "-w")+"_10_1_3"
        for a in (("proofAX","proofBX") if i%2==0 else ("proofBX","proofAX")):launch(a,label)
    for a in ("filmAX","filmBX"):launch(a,"interiorband-film_10_1_3_1003")

def film():
    l="interiorband-film_10_1_3_1003"
    for a,release in (("filmAX","A14x"),("filmBX","bx15")):
        path=WORK/"runs"/a/l/"elf/H6.gs"
        images=np.memmap(path,"u1","r").reshape(-1,448,448,4)
        _,_,rs=read(RESULTS/a/l);assert len(images)==len(rs[::3])
        steps=[k for k in range(0,len(rs),3) if any(start<=k<start+123 for start in (120,330,540,750))]
        folder=OUT/(TAG+"_GS");folder.mkdir(exist_ok=True)
        dst=folder/(release+"-interiorband.mp4")
        cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s","448x448","-framerate","60000/3003","-i","pipe:0","-an","-c:v","libx264","-threads","2","-crf","15","-pix_fmt","yuv420p","-movflags","faststart",str(dst)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        with proc.stdin:
            for k in steps:proc.stdin.write(images[k//3].tobytes())
        assert proc.wait()==0
        Image.fromarray(np.ascontiguousarray(images[195//3,:,:,:3])).save(folder/(release+"-frame195.png"))
        save(RESULTS/"films14"/(a+"-interiorband.json"),dict(source=digest(path),movie=digest(dst),steps=steps))
    save(RESULTS/"paired-interior15.json",films15.compare("filmAX","filmBX",l))
if __name__=="__main__":
    for job in sys.argv[1:]:{"acquire":acquire,"film":film}[job]()
