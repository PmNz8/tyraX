"""Same displayed frames, higher resolution and independent stream raster, thresholds unchanged."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from campaign import *
from frames import shade,Image,ImageDraw,font
import subprocess
RANGES={**P['visual'],**PLAN['extra144']}
def scene(label):
    for cap in (3000,4500):
        if label.endswith(str(cap)):return label[:-4],dict(cap=cap)
    return label,{}
def render(label,i,pair):
    a,b=RANGES[label];im=Image.new('RGB',(960,440),'#102332');d=ImageDraw.Draw(im)
    def line(x,y,s,size=16,c='#ebf3f5',bold=False,anchor='lt'):
        d.text((x,y),s,font=font(size,bold),fill=c,anchor=anchor)
    line(20,14,'H2    /    '+label,24,bold=True)
    line(938,19,f'Frame {i:04d}     ·     144 × 144 rays     ·     59.94 Hz',16,'#a9c5d3',anchor='rt')
    for j,(img,t) in enumerate(pair):
        x=j*314+22
        line(x,52,('B1    Belt','F1    Stage 3','C1    Contact')[j],18,('#efc980','#95c8e5','#70dbc2')[j],True)
        color='#82e2cb' if not t['unsafe'] else '#fd997d'
        line(x+288,54,'WAIT' if t['unsafe'] else 'OPEN',15,color,True,'rt')
        im.paste(img.resize((288,288),Image.Resampling.NEAREST),(x,79))
        q='—' if t['ratio'] is None else f"{100*t['ratio']:.1f}%"
        line(x,378,q,19,bold=True);line(x+288,379,f"{t['triangles']:,} / {t['limit']:,} tri",17,'#e0ebee',False,'rt')
        line(x,406,f"Ground gap   {t['gap']:.3f} m",15,'#afc6d1')
        if t['discarded']:line(x+288,406,'REPACK',14,'#efc980',True,'rt')
    d.rectangle((0,436,round((i+1-a)/(b-a)*960),439),fill='#6cdac2')
    return im
def encode(folder,label,pairs):
    f=folder/(label+'.mp4');a,b=RANGES[label]
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x440',
        '-framerate','60000/1001','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','15','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(f)],stdin=subprocess.PIPE)
    for i,group in enumerate(zip(*pairs),a):
        frame=render(label,i,group);proc.stdin.write(frame.tobytes())
        if i==(a+b)//2:frame.save(f.with_suffix('.png'))
    proc.stdin.close();assert proc.wait()==0
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries',
        'stream=codec_type,codec_name,avg_frame_rate,nb_read_frames,duration,width,height','-of','json',str(f)]))['streams']
    assert len(streams)==1 and streams[0]['avg_frame_rate']=='60000/1001' and int(streams[0]['nb_read_frames'])==b-a
    return streams[0]
def view(src,work,out,label):
    dest=out/'film'/(label+'.json.gz');dest.parent.mkdir(exist_ok=True,parents=True)
    due=label.startswith('due-')
    rt,kw=scene(label[4:] if due else label)
    obs=Atlas(src,work);ps=poses(rt,obs.src)
    indices=[i+30 for i,p in enumerate(ps) if p[-1]] if due else list(range(*RANGES[label]))
    obs.bind(rt,4096,32768,144,True,indices)
    uid=digest(code(),sha(HOME/'views.py'),label,indices,obs.refid)
    if dest.exists():
        assert read(dest)['id']==uid
        return label+' cached'
    byArm={};pairs=[]
    for arm in GROUP:
        data=raw(out,arm,rt,**kw);prev=data['trace'];c=inputs(arm,rt,**kw)
        sim=runtime(src,work,arm,rt,c);check=(Sky if rt=='edge' else Contact)(work);rows=[];clip=[]
        for i,p in enumerate(ps[:indices[-1]+1]):
            t=advance(sim,i,p,rt)
            if i not in indices:continue
            assert zlib.crc32(sim.output)==prev['crc'][i]
            if due:check.prev=None
            q,img=check.see(obs,sim,p,t,144);bands(img,t)
            t['limit']=sim.cfg['ceiling'];t['frame']=i;t['ratio48']=prev['ratio'][i]
            if not due:clip.append((shade(p,img['depth'],img['shown']),t))
            rows.append(t)
        sim.finish();pairs.append(clip);byArm[arm]=cols(rows)
    probe=None if due else encode(dest.parent,label,pairs)
    dump(dest,dict(id=uid,frames=indices,reference=obs.refid,cases=byArm,probe=probe))
    return label+' '+str(len(indices))
if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4])
    jobs=sys.argv[4:] or [*RANGES,*['due-'+x for x in P['suite']]]
    with ProcessPoolExecutor(4) as pool:
        futures={pool.submit(view,src,work,out,j):j for j in jobs}
        errors=[]
        for f in as_completed(futures):
            try:print(f.result(),flush=True)
            except Exception as fault:print(futures[f],fault.__cause__,flush=True);errors.append(futures[f])
    if errors:raise RuntimeError(errors)
