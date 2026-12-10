"""Replay the frozen host policy with the stage 5 geometry and independent visibility audit."""
import sys,os,subprocess
from pathlib import Path
HERE5=Path(__file__).resolve().parent
S4=HERE5.parent/'large-maps-4'
sys.path.insert(0,str(S4))
from campaign import *
import campaign as c4, safety, minimum, views
from functools import lru_cache
import shutil
FROZEN=code()
BASE=advance
FIELDS='checked rejectedByMask clipped survived testedVertices visibilityMismatch visits cacheHits excludedLeaves exactFallbacks writePasses baseRound baseNano'.split()
# The remaining deterministic columns must match at every tick.
WORK={'cellTests','firstCells','planeTests','hashProbes','countCells','countTiles','firstStored','attempts','overflowExtra'}
@lru_cache(maxsize=1)
def source():
    files='pc5.py negative5.py topology.cpp bridge.cpp config.hpp surface.hpp budget.hpp picker.hpp visibility.hpp numbers.hpp prefix.hpp coverage.hpp plan.json'
    return digest(FROZEN,'D2',[(p,sha(HERE5/p))for p in files.split()],
                  [sha(S4/name)for name in ['views.py','minimum.py','safety.py']])
def build(work):
    folder=work/'c1';folder.mkdir(exist_ok=True,parents=True)
    subprocess.run(['g++','-std=c++17','-O3','-DH5_MODE=8','-Wall','-Wextra','-ffp-contract=off','-static','-shared',
                    'topology.cpp','-o',str(folder/'engine.dll')],cwd=HERE5,check=True)
    (folder/'d2.txt').write_text(source())
def runtime5(src,work,arm,rt,c):
    assert arm=='C1' and (work/'c1/d2.txt').read_text()==source()
    x=Candidate(src,work,c)
    x.lib.verifyCut.argtypes=[C.c_void_p]
    x.stats5=np.empty(len(FIELDS),'<i8')
    return x
def update5(sim,i,p,rt,audit=True):
    t=BASE(sim,i,p,rt,audit)
    if audit:
        sim.lib.verifyCut(sim.stats5.ctypes.data)
        t.update(dict(zip(FIELDS,sim.stats5.tolist())))
        t['abandonedRecords']=0 if sim.cfg['ceiling']<7168 else 3*t['discarded']
    return t
def configure():
    # Bind the original runners in this process only. C1 is the compatibility
    # input label. The source hash, directory and output arm identify D2.
    for module in (c4,views,safety,minimum):
        module.runtime=runtime5;module.code=source;module.GROUP=['C1'];module.advance=update5
def equal(arm,ref,trial):
    diff=[]
    for k,a in ref.items():
        if k not in WORK and trial.get(k)!=a:
            b=trial.get(k,[])
            z=next(((i,x,y)for i,(x,y) in enumerate(zip(a,b))if x!=y),None)
            diff.append((k,z))
    assert not diff,(arm,diff[:12])
def one(src,work,out,rt,kw):
    configure()
    name=title('C1',rt,**kw)
    result=c4.run(src,work,out,'C1',rt,kw)
    path=out/'raw'/(name+'.json.gz')
    data=read(path);ref=read(S4/'results/raw'/path.name)
    assert ref['code']==FROZEN
    for k in ('events','config','reference','contract','finalIO','causes'):assert ref[k]==data[k],(name,k)
    equal(name,ref['trace'],data['trace'])
    t=data['trace'];assert not sum(t['survived']) and not sum(t['visibilityMismatch'])
    assert not sum(t['abandonedRecords']) and max(t['writePasses'])==1
    data.update(arm='D2',control=ref['id'])
    dump(path,data)
    return name,len(t['crc']),sum(t['checked']),sum(t['clipped'])
def high(src,work,out,label):
    configure()
    # Keep every requested 144-square observation, encode one D2 column.
    views.encode=film
    views.view(src,work,out,label)
    path=out/'film'/(label+'.json.gz')
    ref=read(S4/'results/film'/path.name);q=read(path)
    assert ref['frames']==q['frames'] and ref['reference']==q['reference']
    equal(label,ref['cases']['C1'],q['cases']['C1'])
    return label,len(q['frames'])
def film(folder,label,pairs):
    from PIL import Image,ImageDraw
    assert len(pairs)==1
    start,end=views.RANGES[label];f=folder/(label+'.mp4')
    handle=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','488x548',
        '-framerate','60000/1001','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','15','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(f)],stdin=subprocess.PIPE)
    for i,(img,t) in enumerate(pairs[0],start):
        im=Image.new('RGB',(488,548),'#102332');draw=ImageDraw.Draw(im)
        def textat(x,y,s,color='#e9f4f4',size=18,align='lt'):
            draw.text((x,y),s,font=views.font(size,True),fill=color,anchor=align)
        textat(28,19,'D2    /    '+label,'#77dfc7',22);textat(460,22,f'Frame {i:04d}',align='rt')
        im.paste(img.resize((432,432),Image.Resampling.NEAREST),(28,62))
        textat(28,510,'WAIT'if t['unsafe']else 'OPEN','#ffb18e'if t['unsafe']else '#77dfc7')
        textat(130,510,'sky'if t['ratio'] is None else f"{100*t['ratio']:.1f}%")
        textat(460,510,f"{t['triangles']:,} / {t['limit']:,} tri",align='rt')
        handle.stdin.write(im.tobytes())
        if i==(start+end)//2:im.save(f.with_suffix('.png'))
    handle.stdin.close();assert handle.wait()==0
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries',
        'stream=codec_type,codec_name,avg_frame_rate,nb_read_frames,duration,width,height','-of','json',str(f)]))['streams']
    assert len(streams)==1 and streams[0]['avg_frame_rate']=='60000/1001' and int(streams[0]['nb_read_frames'])==end-start
    return streams[0]
def special(src,work,out):
    configure()
    safety.player(src,work,out)
    safety.proof(src,work,out)
    from negative5 import negative
    negative(src,work,out,source(),runtime5)
    def pair(file):
        return read(S4/'results'/file),read(out/file)
    old,new=pair('player.json.gz')
    for k,row in new['cases'].items():
        assert old['cases'][k]['end']==row['end']
        equal(k,old['cases'][k]['trace'],row['trace'])
    old,new=pair('proof.json.gz')
    for k,row in new['cases'].items():assert row==old['cases'][k],k
    old,new=pair('minimum.json.gz')
    equal('minimum',old['trace'],new['trace'])
    print('All stopped movement, topology and minimum cases match.')
def campaign5(src,work,out,args):
    if args[0]=='build':build(work);return
    if args[0]=='safety':special(src,work,out);return
    if args[0]=='one':print(one(src,work,out,args[1],dict(cap=int(args[2]))if len(args)>2 else {}));return
    if args[0]=='full':
        obs=Atlas(src,work)
        for rt,r,w in [*tracks(),*((rt,4096,32768)for rt in ('swivel','breakwater','relief'))]:obs.bind(rt,r,w,create=True)
        jobs=sorted(matrix(),key=lambda t:-{'exchange':4,'long':3,'descent':2,'lap':1}.get(t[0],0))
        runner=one
    else:
        assert args[0]=='film'
        jobs=[(i,)for i in [*views.RANGES,*['due-'+x for x in P['suite']]]]
        runner=high
    with ProcessPoolExecutor(5 if runner==one else 4)as pool:
        running={pool.submit(runner,src,work,out,*j):j for j in jobs}
        for fut in as_completed(running):
            try:print(fut.result(),flush=True)
            except Exception:
                print('Failed',running[fut],flush=True);raise
if __name__=='__main__':campaign5(*map(Path,sys.argv[1:4]),sys.argv[4:])
