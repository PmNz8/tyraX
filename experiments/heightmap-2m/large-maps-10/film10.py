"""Read the actual GS framebuffers, compare before encoding and check each extraction."""
from lab10 import *
from film9 import OUT,run,Fraction
from PIL import Image
from functools import lru_cache
import statistics
SETS={
    'lot':('speed40',3,2,[0,40,200,480,600,868,1000,1172]),
    'wejscie':('blind',3,1002,[-180,-172,-166,-164,-156,-122,-2,0,120,400]),
    'start':('start',3,1,[0,7,18,20,60,107,108,205]),
    'ruch':('mix',3,2,[0,40,76,98,128,196,280,320,380,472]),
    'odbudowa':('pressure',3,2,[98,142,214,216,278,370,438,446,458]),
    'wiecej':('speed40',3,2,[0,40,200,480,600,868,1000,1172]),
    'zabudowa':('speed40',2,4,[0,40,200,480,600,868,1000,1172])}
@lru_cache(maxsize=3)
def capture(arm,case):
    route,parts,rate,_=SETS[case]
    label=f"{route}_{2 if arm.endswith('base') else 10}_1_{parts}_{rate}"
    folder=R/arm/label
    src=W/'runs'/arm/label/'elf/H6.gs'
    stride=rate%1000
    m,_,rows=read(folder)
    g=rows[0 if rate>1000 else m['prepare']::stride]
    video=np.memmap(src,'u1','r').reshape(-1,448,448,4)
    assert len(video)==len(g) and all(a['i']+stride==b['i']for a,b in zip(g,g[1:]))
    return src,video,g,stride
def encode(arm,case,title):
    src,v,g,stride=capture(arm,case);fr=Fraction(60000,1001*stride)
    args=['-f','rawvideo','-pix_fmt','rgba','-s','448x448','-framerate',str(fr)]
    movie=OUT/(title+'.mp4')
    run([*args,'-i',src,'-an','-vcodec','libx264','-threads','3','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',movie])
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_frames','-of','json',movie]))
    assert len(probe['streams'])==1
    st=probe['streams'][0]
    assert st['width']==st['height']==448 and st['codec_type']=='video' and int(st['nb_frames'])==len(g) and Fraction(st['r_frame_rate'])==fr
    frames={}
    for i in SETS[case][3]:
        j=(i-g[0]['i'])//stride
        assert g[j]['i']==i
        dst=OUT/(title+'-%04d.png'%i)
        run([*args,'-skip_initial_bytes',str(448*448*4*j),'-i',src,'-frames:v','1','-pix_fmt','rgb24','-update','1',dst])
        assert np.array_equal(np.asarray(Image.open(dst)),v[j,:,:,:3])
        frames[dst.name]=dict(sha256=sha(dst),step=i,**{k:g[j][k]for k in 'clip sample px pz eye yaw pitch actorY tri actors decor submitted'.split()})
    return dict(raw=sha(src),file=movie.name,video=sha(movie),probe=st,stride=stride,frames=frames)
def compare(case,left,right):
    _,v,g,s=capture(left,case);_,w,h,t=capture(right,case)
    assert len(g)==len(h)==len(v)==len(w) and s==t
    records=[]
    for r,q,a,b in zip(g,h,v,w):
        assert r['i']==q['i']
        delta=max(abs(r[k]-q[k])for k in 'x z yaw pitch eye px pz h heading'.split())
        same=np.array_equal(r['active'],q['active'])and r['tri']==q['tri']
        # The sky colour alone is not a crack test. Track the skyline and
        # compare to the geometric edge and incidence tests on the same routes.
        def silhouette(x):
            sky=(x[:,:,0]==132)&(x[:,:,1]==182)&(x[:,:,2]==218)
            return sky,np.where((~sky).any(0),(~sky).argmax(0),448)
        sky,top=silhouette(a);other,edge=silhouette(b)
        if np.array_equal(a,b):n=alpha=0
        else:
            n=int(np.any(a[:,:,:3]!=b[:,:,:3],axis=2).sum());alpha=int((a[:,:,3]!=b[:,:,3]).sum())
        records.append(dict(step=r['i'],delta=delta,rgb=n,alpha=alpha,sameCut=same,
               matching=bool(same and delta<1e-4 and r['sample']==q['sample'] and r['submitted']==q['submitted']),
               sky=int(np.logical_xor(sky,other).sum()),edge=int(abs(top-edge).max())))
    common=[x for x in records if x['matching']]
    return dict(before=left,after=right,samples=len(g),first=g[0]['i'],last=g[-1]['i'],matched=len(common),
        equalRGB=sum(not x['rgb']for x in records),equalRGBA=sum(not x['rgb']and not x['alpha']for x in records),
        matchedDifferent=sum(bool(x['rgb'])for x in common),matchedPeakRGB=max((x['rgb']for x in common),default=None),
        matchedPeakSky=max((x['sky']for x in common),default=None),peak=max(records,key=lambda x:x['rgb']),records=records)
def main(cases):
    OUT.mkdir(exist_ok=True,parents=True)
    file=R/'gs.json';data=load(file)if file.exists()else dict(captures={},comparisons={})
    for case in cases:
        k=list(SETS).index(case)*2+1
        left,right=('fullbase','fulllive')if case=='wiecej'else ('live','fulllive')if case=='zabudowa'else ('base','live')
        for index,arm in enumerate([left,right],k):
            title=f'{index:02d}-{case}-{arm}'
            data['captures'][title]=encode(arm,case,title)
        x=compare(case,left,right);data['comparisons'][case]=x
        save(file,data)
        print(case,{k:v for k,v in x.items()if k!='records'},flush=True)
    checks=[sha(p)+'  '+p.name for p in sorted(OUT.iterdir())if p.suffix in ('.png','.mp4')]
    (OUT/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n',newline='\n')
if __name__=='__main__':main(sys.argv[1:]or SETS)
