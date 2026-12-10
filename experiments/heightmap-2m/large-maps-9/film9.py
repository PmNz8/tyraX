"""Encode real GS readbacks and compare the RGB samples before encoding."""
from lab9 import *
from fractions import Fraction
OUT=Path(os.environ.get('H9_FILMS',W/'films')).resolve()
LABELS={'mix_0_1_3_2':('01-obrot-przed',[76,98,196]),'mix_2_1_3_2':('02-obrot-po',[0,40,76,98,128,196,280,320,380,472]),
        'speed40_2_1_3_2':('03-lot-40',[0,40,200,480,600,868,1000,1172]),
        'speed40_2_1_2_4':('04-zabudowa',[0,40,200,868]),'speed40_2_1_0_4':('05-teren',[0,40,200]),
        'pressure_2_1_3_2':('06-odbudowa',[98,142,214,216,278,370]),
        'speed20_2_1_3_2':('07-lot-20',[0,80,400,960,1200,1736,2000,2344])}
def capture(label):
    src=W/'runs/live'/label/'elf/H6.gs'
    stride=int(label.split('_')[-1])
    folder=R/'live'/label
    m,_,rows=read(folder)
    g=rows[m['prepare']::stride]
    video=np.memmap(src,'u1','r').reshape(-1,448,448,4);assert len(video)==len(g)
    return src,video,g,stride
def run(args):subprocess.run(['ffmpeg','-v','error','-y',*args],check=True)
def encode(label):
    src,v,g,stride=capture(label);short,samples=LABELS[label]
    fr=Fraction(60000,1001*stride)
    args=['-f','rawvideo','-pix_fmt','rgba','-s','448x448','-framerate',str(fr)]
    movie=OUT/(short+'.mp4')
    run([*args,'-i',src,'-an','-vcodec','libx264','-threads','3','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',movie])
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_frames','-of','json',movie]))
    assert len(probe['streams'])==1
    st=probe['streams'][0]
    assert st['width']==st['height']==448 and st['codec_type']=='video' and int(st['nb_frames'])==len(g) and Fraction(st['r_frame_rate'])==fr
    frames={}
    from PIL import Image
    for i in samples:
        assert i%stride==0
        dst=OUT/(short+'-%04d.png'%i)
        run([*args,'-skip_initial_bytes',str(448*448*4*(i//stride)),'-i',src,'-frames:v','1','-pix_fmt','rgb24','-update','1',dst])
        assert np.array_equal(np.asarray(Image.open(dst)),v[i//stride,:,:,:3])
        frames[dst.name]=dict(sha256=sha(dst),step=i,**{k:g[i//stride][k]for k in 'clip sample px pz eye yaw pitch actorY tri actors decor submitted'.split()})
    return dict(raw=sha(src),file=movie.name,video=sha(movie),probe=st,stride=stride,frames=frames)
def pairs(a,b):
    _,v,g,s=capture(a);_,w,h,t=capture(b)
    stride=max(s,t);v=v[::stride//s];g=g[::stride//s];w=w[::stride//t];h=h[::stride//t]
    assert len(g)==len(h)==len(v)==len(w)
    delta={k:max(abs(x[k]-y[k])for x,y in zip(g,h))for k in 'px pz x z yaw pitch eye h'.split()}
    assert max(delta.values())<.0001
    records=[]
    for j in range(len(g)):
        x,y=v[j,:,:,:3],w[j,:,:,:3]
        diff=np.any(x!=y,axis=-1)
        sky=[np.all(img==[132,182,218],axis=-1)for img in (x,y)]
        islands=[int((np.maximum.accumulate(~mask,axis=0)&mask).sum())for mask in sky]
        top=[np.where((~mask).any(0),(~mask).argmax(0),448)for mask in sky]
        records.append(dict(step=j*stride,different=int(diff.sum()),middle=int(diff[100:390,80:368].sum()),
            meanRGB=float(np.abs(x.astype('i2')-y).mean()),skyXOR=int(np.logical_xor(*sky).sum()),
            edge=int(abs(top[1]-top[0]).max()),under=islands,objects=g[j]['submitted'],
            sameCut=bool('active'in g[j] and np.array_equal(g[j]['active'],h[j]['active']) and g[j]['tri']==h[j]['tri'])))
    equal=[r for r in records if r['sameCut']]
    visible=[r for r in equal if r['objects']]
    return dict(before=a,after=b,pose=delta,frames=len(records),equalPublished=len(equal),equalWithObjects=len(visible),
         differOnEqual=sum(bool(r['different'])for r in equal),differWhenObjects=sum(bool(r['different'])for r in visible),
         minChangedCenter=min((r['middle']for r in equal),default=None),peakEdge=max(r['edge']for r in records),
         maxSkyXOR=max(r['skyXOR']for r in records),peakInterior=np.max([r['under']for r in records],axis=0).tolist(),
         peakRGB=max(records,key=lambda r:r['meanRGB']),records=records)
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    data={}
    for label in LABELS:
        data[label]=encode(label)
        print(label,data[label]['probe'],flush=True)
    old,new,full,props,terrain,pressure,slow=LABELS
    results=dict(policy=pairs(old,new),actor=pairs(props,full),scenery=pairs(props,terrain))
    save(R/'gs.json',dict(captures=data,comparisons=results))
    for k,i in results.items():print(k,{n:v for n,v in i.items()if n!='records'})
    checks=[sha(p)+'  '+p.name for p in sorted(OUT.iterdir())if p.suffix in ('.png','.mp4')]
    (OUT/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n',newline='\n')
if __name__=='__main__':main()
