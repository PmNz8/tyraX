"""Encode actual post-flip GS frames. No interpolation, camera reconstruction or overlays."""
import subprocess
from fractions import Fraction
from PIL import Image
from cost16 import POSE
from pixels16 import frames,captures
from stats16 import *

LIB=OUT/"media"
STILLS=LIB/"kadry"
MOVIES={"soar":"01-lot-96m","shuttle":"02-rynek-i-powrot","land":"03-ladowanie",
    "fort":"04-przelot-nad-fortem","speed40":"05-trasa-40","walkway":"06-spacer",
    "reveal":"07-za-grzbietem","pan":"08-panorama","dense":"09-gesta-zabudowa"}
PAIRS=("soar","shuttle","land","fort","speed40")


def photo(arm,label,i,dest):
    pictures=frames(arm,label)
    i=i if i>=0 else len(pictures)+i
    pixel=pictures[i,:,:,:3].copy()
    img=Image.fromarray(pixel)
    loc=STILLS/dest
    loc.parent.mkdir(parents=True,exist_ok=True)
    img.save(loc)
    with Image.open(loc) as q:assert np.array_equal(np.asarray(q),pixel)
    return dict(name=loc.relative_to(LIB).as_posix(),input=arm+"/"+label,frame=i,sha256=sha(loc))


def probe(f,n,width,step):
    v=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-select_streams","v:0",
               "-show_entries","stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration,pix_fmt",
               "-of","json",str(f)]))["streams"][0]
    assert v["width"]==width and v["height"]==448 and v["codec_name"]=="h264" and v["pix_fmt"]=="yuv420p"
    assert Fraction(v["avg_frame_rate"])==Fraction(60000,1001*step) and int(v["nb_read_frames"])==n
    subprocess.run(["ffmpeg","-v","error","-xerror","-threads","2","-i",f,"-f","null","-"],check=True)
    return dict(v,sha256=sha(f),bytes=f.stat().st_size)


def encode(pictures,first,last,step,output):
    assert last>first and 1<=len(pictures)<=2
    width=448*len(pictures)
    output.parent.mkdir(exist_ok=True,parents=True)
    tmp=WORK/("encode-"+output.name)
    cmd=["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pixel_format","rgba","-video_size",
         f"{width}x448","-framerate",f"60000/{1001*step}","-i","pipe:0","-an","-c:v","libx264",
         "-threads","2","-preset","fast","-crf","15","-pix_fmt","yuv420p",
         "-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709",
         "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
         "-movflags","+faststart",str(tmp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for i in range(first,last):
            data=np.concatenate([q[i] for q in pictures],axis=1) if len(pictures)>1 else pictures[0][i]
            p.stdin.write(data.tobytes())
        p.stdin.close()
        if p.wait()!=0:raise ValueError(output)
    result=probe(tmp,last-first,width,step)
    if output.exists():assert sha(output)==result["sha256"]
    else:tmp.replace(output)
    return result


def same(x,y):
    # Also compare the preceding update since the capture reads the last real buffer.
    return (all(x[k]==y[k] for k in POSE) and x["tri"]==y["tri"] and
            np.array_equal(x["active"],y["active"]) and np.array_equal(x["plan"],y["plan"]))


def movie(name):
    step=3 if name in PAIRS and name!="speed40" else 4
    label=name+f"-film_10_1_3_{1000+step}"
    arms=["C16" if name=="speed40" else "CX"]
    if name in PAIRS:arms.insert(0,"filmB" if name=="speed40" else "compareB")
    series={}
    for arm in arms:
        p=RESULTS/arm/label
        m,t,rs=read(p)
        if arm==arms[-1]:companion(p,rs)
        images=frames(arm,label)
        ticks=captures(p,rs)
        assert len(images)==len(ticks) and all(k==i*step for i,k in enumerate(ticks))
        series[arm]=(rs,images)
    left,right=arms[0],arms[-1]
    a,b=series[left][0],series[right][0]
    start=(max(150,m["prepare"])+step-1)//step
    stop=min(len(x[1]) for x in series.values())
    assert all(not (q[k]["screen"]&1) for q in (a,b) for k in range(start*step,stop*step,step))
    mismatches=[i for i in range(start,stop) if not all(same(a[j],b[j]) for j in (i*step-1,i*step))]
    result=dict(arms=arms,route=name,label=label,step=step,first=start,lastExclusive=stop,
                mismatchedFrames=mismatches,images=[],files={},input={arm:hashlib.sha256(v[1]).hexdigest()
                    for arm,v in series.items()})
    nameOut=MOVIES[name]
    if len(arms)==2 and not mismatches:
        file=nameOut+"-B15-C16.mp4"
        result["files"][file]=encode([series[a][1] for a in arms],start,stop,step,LIB/file)
    if len(arms)==1 or name in ("soar","shuttle","fort","land") or mismatches:
        file=nameOut+"-C16.mp4"
        result["files"][file]=encode([series[right][1]],start,stop,step,LIB/file)
    probes={start+(stop-start)*p//10 for p in (1,3,5,7,9)}
    probes.add(max(range(start,stop),key=lambda i:b[i*step]["decor"]))
    for i in sorted(probes):
        k=i*step
        row=b[k]
        data=dict(k=k,same=i not in mismatches,px=row["px"],pz=row["pz"],height=row["h"],
                  submitted=[row["n0"],row["n1"],row["n2"]],tri=row["decor"],frames={})
        for arm in arms:
            variant="C16" if arm==right else "B15"
            data["frames"][variant]=photo(arm,label,i,f"{nameOut}/{k:04d}-{variant}.png")
        result["images"].append(data)
    save_json(RESULTS/"films16"/(name+".json"),result)
    print("Video",name,arms,stop-start,"unmatched",len(mismatches),flush=True)
    return result


def run(names):
    for name in names:movie(name)


if __name__=="__main__":run(sys.argv[1:] or list(MOVIES))
