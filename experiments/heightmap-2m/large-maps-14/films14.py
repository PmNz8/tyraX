"""Encode moving optical GS excerpts and compare aligned pixels at identical terrain inputs."""
import gzip
import hashlib
import json
import subprocess
from lab14 import *
from PIL import Image
from package14 import TAG,OUT

def encode(arm,label):
    path=WORK/"runs"/arm/label/"elf/H6.gs"
    _,_,rows=read(RESULTS/arm/label)
    rate=int(label.split("_")[-1])-1000
    frames=np.memmap(path,"u1","r").reshape(-1,448,448,4);samples=rows[::rate];assert len(frames)==len(samples)
    if label.startswith("cornerband"):starts=[90,220,407,570,730]
    else:
        phase={i:next(r["k"] for r in rows if r["legs"]==i) for i in range(1,8)}
        starts=[phase[1]-65,phase[2]+38,phase[4]+50,phase[6]+100,phase[6]+530]
    indices=[i for start in starts for i,r in enumerate(samples) if start<=r["k"]<start+100]
    assert len(indices)==len(set(indices))
    folder=OUT/(TAG+"_GS");folder.mkdir(exist_ok=True,parents=True)
    name=arm+"-"+label.split("-")[0];movie=folder/(name+".mp4")
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s","448x448","-framerate",f"60000/{1001*rate}",
        "-i","pipe:0","-an","-c:v","libx264","-threads","2","-preset","fast","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);raw=hashlib.sha256()
    out=RESULTS/"films14"/(name+".rgba.gz");out.parent.mkdir(parents=True,exist_ok=True)
    with proc.stdin,out.open("wb") as fd,gzip.GzipFile(fileobj=fd,mode="wb",mtime=0,compresslevel=3) as gz:
        for i in indices:
            chunk=frames[i].tobytes();raw.update(chunk);gz.write(chunk);proc.stdin.write(chunk)
    assert proc.wait()==0
    meta=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=width,height,nb_frames,r_frame_rate","-of","json",str(movie)]))["streams"][0]
    assert int(meta["nb_frames"])==len(indices)
    sheet=Image.new("RGB",(448*3,448))
    for j in range(3):sheet.paste(Image.fromarray(np.ascontiguousarray(frames[indices[(2*j+1)*len(indices)//6],:,:,:3])),(448*j,0))
    preview=folder/(name+".png");sheet.save(preview)
    save(RESULTS/"films14"/(name+".json"),dict(arm=arm,label=label,steps=[samples[i]["k"] for i in indices],
        source=digest(path),raw=raw.hexdigest(),compressed=digest(out),movie=digest(movie),preview=digest(preview),cadence=meta))
def compare():
    label="nw-40-film_10_1_3_1006";sets=[];buffers=[]
    for arm in ("A13","B14"):
        _,_,rows=read(RESULTS/arm/label)
        # GS readback is post-flip. Require both the preceding and the current
        # draw state, matched camera, animated pose, publication and submitted work.
        def sig(r):
            return (tuple(r[k] for k in "x z eye yaw pitch h heading actorY clip sample phase tri submitted".split()),
                    r["active"].tobytes(),r["plan"].tobytes())
        sets.append({(sig(rows[k-1]),sig(rows[k])):k//6 for k in range(6,len(rows),6) if not rows[k]["screen"]&1})
        buffers.append(np.memmap(WORK/"runs"/arm/label/"elf/H6.gs","u1","r").reshape(-1,448,448,4))
    common=sets[0].keys() & sets[1].keys();results=[]
    for key in common:
        a,b=[d[key] for d in sets]
        x=buffers[0][a,:,:,:3].astype("i2");y=buffers[1][b,:,:,:3].astype("i2")
        delta=np.abs(x-y);results.append([a*6,b*6,int(np.any(delta,axis=2).sum()),float(delta.mean())])
    save(RESULTS/"films14/paired.json",dict(matched=len(common),identical=sum(r[2]==0 for r in results),frames=sorted(results)))
if __name__=="__main__":
    for arm in ("A13","B14","finalLive"):encode(arm,"nw-40-film_10_1_3_1006")
    encode("finalX","cornerband-film_10_1_3_1006");compare()
