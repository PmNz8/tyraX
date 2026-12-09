"""Synchronized software views. Raw full-rate surface observations precede encoding."""
from qualify import *
from frames import Image,ImageDraw,shade,font
import subprocess
from functools import lru_cache
GOLD='#ffbb65';TEAL='#69dfca';PALE='#eef5f7';BG='#101e2b';LIGHT='#9db9ca'
SIZES=(1008,814)
SUB={'start':'Stationary camera','walk':'Walking','ridge':'Ridgeline and reversal',
     'arc':'Pitch sweep and reversal','high':'Descent and landing','turn':'Low flight and turn'}
@lru_cache(maxsize=24)
def face(size,bold):return font(size,bold)
def text(d,x,y,s,size=16,c=PALE,bold=False,anchor='lt'):
    d.text((x,y),s,font=face(size,bold),fill=c,anchor=anchor)
def compose(rt,i,seq):
    a,b=P['visual'][rt];im=Image.new('RGB',SIZES,BG);d=ImageDraw.Draw(im)
    text(d,24,17,'H2    /    '+SUB[rt],24,PALE,True)
    text(d,983,20,f'{rt}     ·     f {i:04d}     ·     {(i-a)*1001/60000:.3f} s     /     59.94 Hz',17,LIGHT,False,'rt')
    for col,name in enumerate(('M1    every frame','M2    even frames','M2    odd frames')):
        text(d,248+col*310,56,name,17,PALE,True,'mt')
    for row,name in enumerate(('Belt','Trial')):
        y=86+row*342;c=(LIGHT,TEAL)[row]
        text(d,16,y+5,name,22,c,True)
        text(d,16,y+39,('B','F')[row],16,LIGHT)
        for col in range(3):
            x=104+310*col
            frame,t=seq[3*row+col]
            im.paste(frame.resize((288,288),Image.Resampling.NEAREST),(x,y))
            color=GOLD if t['worked'] else '#425765'
            d.rectangle((x,y+292,x+287,y+295),fill=color)
            ratio='—' if t['ratio'] is None else f"{100*t['ratio']:.1f}%"
            text(d,x,y+303,ratio,17,c,True)
            text(d,x+285,y+304,f"{t['blendVertices']:,} writes   ·   {t['triangles']:,} tri",15,PALE,False,'rt')
    text(d,24,771,'144 × 144 rays     /     credit per view',16,LIGHT)
    text(d,983,771,'Amber bar = actual grid update, including exceptions',16,GOLD,False,'rt')
    d.rectangle((0,807,round(SIZES[0]*(i-a+1)/(b-a)),813),fill=TEAL)
    return im
def encode(rt,seq,out):
    dst=out/'film'/(rt+'.mp4');dst.parent.mkdir(exist_ok=True,parents=True)
    a,b=P['visual'][rt]
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%SIZES,
        '-framerate','60000/1001','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','15','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(dst)],stdin=subprocess.PIPE)
    for i,items in enumerate(zip(*seq),a):
        frame=compose(rt,i,items)
        if i==(a+b)//2:frame.save(dst.with_suffix('.png'))
        proc.stdin.write(frame.tobytes())
    proc.stdin.close();assert proc.wait()==0
    check=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries',
        'stream=codec_type,codec_name,avg_frame_rate,nb_read_frames,duration,width,height','-of','json',str(dst)]))['streams']
    assert len(check)==1 and check[0]['codec_type']=='video' and int(check[0]['nb_read_frames'])==b-a
    assert check[0]['avg_frame_rate']=='60000/1001'
    return check[0]
def crop(src,work,out,rt):
    obs=Atlas(src,work);a,b=P['visual'][rt];seq=[];all={}
    poses=obs.bind(rt,4096,32768,144,False,range(a,b))
    for arm in ARMS:
        c=variant(arm,rt);sim=Run(src,work,c);observer=Inspection(work);clip=[];rows=[]
        for i,p in enumerate(poses[:b]):
            t=sim.update(i,p)
            if i<a:continue
            q,img=observer.see(obs,sim,p,t,144)
            clip.append((shade(p,img['depth'],img['shown']),t));rows.append(t)
        sim.finish();seq.append(clip)
        all[arm]=dict(config=c,id=digest(key(c,obs.refid),sha(HERE/'film.py')),trace=cols(rows))
    probe=encode(rt,seq,out)
    dump(out/'film'/(rt+'.json.gz'),dict(start=a,end=b,cases=all,reference=obs.refid,probe=probe))
    print(rt,probe,flush=True)
def thresholds(src,work,out):
    obs=Atlas(src,work);results={}
    for rt in P['suite']:
        poses=route(rt,obs.src)
        due=[i+30 for i,p in enumerate(poses) if p[-1]]
        obs.bind(rt,4096,32768,144,True,due)
        for arm in ARMS:
            c=variant(arm,rt);sim=Run(src,work,c);rows={}
            for i,p in enumerate(poses[:max(due)+1]):
                # Endpoint delivery is stateful even between sparse high-resolution observations.
                t=sim.update(i,p)
                if i not in due:continue
                q,img=Inspection(work).see(obs,sim,p,t,144)
                rows[i]={k:t[k]for k in ('hits','credit','ratio','tooCoarse','incomplete','missingData','native','near',
                    'missing','extra','edgeMax','verticalMax','depthMax','skyMax','streammissing','streamextra','streammaxDepth')}
            sim.finish()
            results[arm+'-'+rt]=dict(id=digest(key(c,obs.refid),sha(HERE/'film.py')),samples=rows)
        dump(out/'film'/'thresholds.json.gz',results)
        print(rt,'144 deadlines',flush=True)
if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4])
    for rt in sys.argv[4:] or [*P['visual'],'deadlines']:
        if rt=='deadlines':thresholds(src,work,out)
        else:crop(src,work,out,rt)
