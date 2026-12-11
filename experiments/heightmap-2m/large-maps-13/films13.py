"""Encode excerpts from actual post-flip 448-square GS buffers at their guest cadence."""
import json
import gzip
import hashlib
from pathlib import Path
import subprocess
from PIL import Image
from lab13 import *
from package13 import TAG,OUT

def encode(label):
    src=WORK/"runs/B13"/label/"elf/H6.gs"
    m,_,rows=read(RESULTS/"B13"/label)
    rate=int(label.split("_")[-1])-1000
    frames=np.memmap(src,"u1","r").reshape(-1,448,448,4)
    recorded=rows[::rate];assert len(frames)==len(recorded)
    if m["route"]==26:starts=[0,147,320,540,875]
    else:
        phase={i:next(a["k"] for a in rows if a["legs"]==i) for i in range(1,8)}
        starts=[max(0,phase[1]-75),phase[1]+190,phase[2]+30,phase[4]+65,phase[6]+10,phase[7]+55]
    selections=[]
    for start in starts:
        selections.extend(i for i,r in enumerate(recorded) if start<=r["k"]<start+114)
    assert len(set(selections))==len(selections)
    folder=OUT/(TAG+"_GS");folder.mkdir(exist_ok=True,parents=True)
    name=label.split("-")[0];movie=folder/(name+".mp4")
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s","448x448","-framerate",f"60000/{1001*rate}",
        "-i","pipe:0","-an","-c:v","libx264","-threads","3","-preset","fast","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    assert proc.stdin is not None
    with proc.stdin:
        for i in selections:proc.stdin.write(frames[i].tobytes())
    assert proc.wait()==0
    info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=width,height,nb_frames,r_frame_rate","-of","json",str(movie)]))["streams"][0]
    assert int(info["nb_frames"])==len(selections) and info["width"]==info["height"]==448
    indices=[selections[len(selections)*fraction//7] for fraction in (1,3,5)]
    sheet=Image.new("RGB",(448*3,448))
    for j,i in enumerate(indices):sheet.paste(Image.fromarray(np.ascontiguousarray(frames[i,:,:,:3])),(448*j,0))
    preview=folder/(name+".png");sheet.save(preview)
    excerpt=RESULTS/"films13"/(name+".rgba.gz")
    excerpt.parent.mkdir(exist_ok=True,parents=True)
    raw=hashlib.sha256()
    with excerpt.open("wb") as file,gzip.GzipFile(fileobj=file,mode="wb",mtime=0,compresslevel=3) as stream:
        for i in selections:
            data=frames[i].tobytes();raw.update(data);stream.write(data)
    data=dict(source=digest(src),movie=digest(movie),preview=digest(preview),rawExcerpt=raw.hexdigest(),
        compressedExcerpt=digest(excerpt),cadence=info,previewSteps=[recorded[i]["k"] for i in indices],
        steps=[recorded[i]["k"] for i in selections],starts=starts,bytes=src.stat().st_size)
    save(RESULTS/"films13"/(name+".json"),data)
if __name__=="__main__":
    for p in (RESULTS/"B13").glob("*_1006/run.json"):encode(p.parent.name)
