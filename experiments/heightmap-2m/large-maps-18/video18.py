"""Read the actual GS images. Capture costs and timings never enter the performance set."""
from paths18 import *
import numpy as np
from PIL import Image
import run18,measure18 as meter,campaign18 as campaign,cost17,ranges18
from score18 import csvfile,quant
import collections,math

EACH='oakland tangle warpturn secturn surge oak40 downspin marketspin field'.split()
EVIDENCE=RESULTS/'pictures18'
FRAMES=448*448*4

def native():
    jobs={}
    for i,(before,after,l) in enumerate(pairs('native')):
        for a in ((before,after) if i%2 else (after,before)):
            jobs[a+'/'+l]=run18.lab16.config(l)
    save(RESULTS/'native18.json',jobs)
    for k,c in jobs.items():
        a,l=k.split('/')
        if not campaign.complete(a,l):
            if (WORK/'hold18').exists():raise SystemExit('Paused before '+k)
            run18.job('original' if a in campaign.CONTROLS else 'candidate',a,l)
        assert campaign.complete(a,l) and doc(RESULTS/k/'run.json')['config']==c
        assert recording(a,l).stat().st_size==FRAMES*int(c.split()[3])

def recording(arm,label):return WORK/'runs'/arm/label/'elf/H6.gs'
def pairs(kind):
    if kind=='native':
        import canopy18,rim18
        rim18.configure()
        canopy18.configure()
        for before,after,names in [
            ('control18','woods18',EACH),
            ('canopyC','canopy18','gables spokes millwood woodpass perch'.split()),
            ('rimC','rim18','rimturn bough boughlow'.split())]:
            for name in names:yield before,after,name+'-q1_10_1_3_1001'
    elif kind=='canopy':
        import canopy18
        for n in canopy18.PHOTO:yield 'canopyC','canopy18',n+'-q1_10_1_3_1015'
    elif kind=='rim':
        import rim18
        for n,*r in rim18.POSITIONS:
            if n in ('rimturn','pinegate','sandbank','bough','boughlow'):yield 'rimC','rim18',n+'-q1_10_1_3_1015'
    else:
        for a,l in campaign.group(kind):
            if a=='woods18':yield 'control18',a,l

def pictures(arm,l):
    path=RESULTS/arm/l
    m,t,rows,d=meter.load(path)
    c=doc(path/'run.json')
    step=int(c['config'].split()[-1])-1000
    assert step>0 and 150%step==0
    assert m['height']==m['width']==448
    assert recording(arm,l).stat().st_size==FRAMES*math.ceil(len(rows)/step)
    assert not any(v['k']!=i for i,v in enumerate(rows))
    use=rows[150::step]
    assert not any(v['screen']&1 for v in use)
    if d is not None:assert not d['overflow'].any()
    keys=cost17.fingerprints(rows,cost17.companion(path,rows,True))[150::step]
    return c,use,keys,d[150::step]if d is not None else None

def analyze(a,b,l):
    name=l.split('-')[0]
    ca,x,ix,_=pictures(a,l)
    cb,y,iy,log=pictures(b,l)
    step=int(ca['config'].split()[-1])-1000
    assert all(ca[k]==cb[k]for k in ('config','profile','application','bios','speed','gs'))
    diff=ix!=iy
    mismatches=dict(zip(('view','rider','orderedCut','request','towns'),map(int,diff.sum(0))))
    mismatches['cutSet']=sum(sorted(map(tuple,s['active']))!=sorted(map(tuple,t['active'])) or
        any(s[k]!=t[k]for k in ('n','cap','tri','pressure','kept'))for s,t in zip(x,y,strict=True))
    print(name,len(x),mismatches,flush=True)
    records=[]
    for i,r in enumerate(y):
        records.append(dict(k=r['k'],view=int(not diff[i,0]),rider=int(not diff[i,1]),cut=int(not diff[i,2]),
            request=int(not diff[i,3]),towns=int(not diff[i,4]),**{k:r[k]for k in
                'px pz x z eye h yaw pitch actorY clip sample phase tri n pressure submitted resident'.split()},
            **{k:int(log[k][i])for k in 'tree1 rock1 ground herbs peaks near mid far held meshV gif'.split()}))
    code=name+'-'+str(step)
    dst=EVIDENCE/code
    csvfile('poses',records,dst)
    report=dict(name=name,code=code,step=step,frames=len(x),mismatches=mismatches,control=a,treatment=b,
                test=l,files=[entry(recording(arm,l))for arm in (a,b)])
    save(dst/'paired.json',report)
    return report

def image(arm,l,k,out):
    step=int(l.split('_')[-1])-1000
    assert step>0 and k%step==0
    with recording(arm,l).open('rb') as f:
        f.seek(k//step*FRAMES)
        raw=f.read(FRAMES)
    import io
    mem=io.BytesIO()
    Image.frombytes('RGBA',(448,448),raw).convert('RGB').save(mem,format='PNG')
    path=write(out,mem.getvalue())
    assert Image.open(path).convert('RGB').tobytes()==np.frombuffer(raw,'u1').reshape(-1,4)[:,:3].tobytes()
    return path

def encode(info,path,quality=15,scale=1,span=None):
    """Single-speed side by side. Decode the two raw GS planes without resampling."""
    step=info['step'];n=info['frames']
    origin=150//step
    if span is not None:
        start,stop=span
        assert 0<=start<stop<=n
        origin+=start;n=stop-start
    path.parent.mkdir(parents=True,exist_ok=True)
    cmd=['ffmpeg','-hide_banner','-v','error','-nostdin','-n']
    for i in ('control','treatment'):
        p=recording(info[i],info['test'])
        cmd+=['-f','rawvideo','-pix_fmt','rgba','-s','448x448','-framerate',f'60000/{1001*step}',
              '-skip_initial_bytes',str(origin*FRAMES),'-i',str(p)]
    chain='[0:v][1:v]hstack=inputs=2:shortest=1'
    if scale!=1:chain+=f',scale={round(896*scale)}:{round(448*scale)}:flags=lanczos'
    cmd+=['-filter_complex_threads','2','-filter_complex',chain+',format=yuv420p[out]','-map','[out]',
          '-frames:v',str(n),'-an','-c:v','libx264','-preset','fast','-threads','3','-crf',str(quality),
          '-movflags','+faststart',str(path)]
    if not path.exists():subprocess.run(cmd,check=True)
    proof=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
        '-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration','-of','json',path]))
    stream=proof['streams'][0]
    assert int(stream['nb_read_frames'])==n and stream['width']==round(896*scale) and stream['height']==round(448*scale)
    assert abs(float(stream['duration'])-n*step*1001/60000)<.002
    print(info['code'],n,path.name,path.stat().st_size,flush=True)
    return dict(**entry(path),**stream)

def process(kind):
    for a,b,l in pairs(kind):
        report=analyze(a,b,l)
        diff=report['mismatches']
        if diff['view'] or diff['rider']:continue
        if kind in ('native','films'):
            out=EVIDENCE/report['code']
            record=encode(report,out/'pair.mp4')
            save(out/'movie.json',record)

if __name__=='__main__':
    for job in sys.argv[1:]:
        if job=='capture':native()
        else:process(job)
