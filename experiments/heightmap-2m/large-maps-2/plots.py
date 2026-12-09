"""Plots come exclusively from archived observations and counters."""
from tables import *
from frames import INK,GREY,GREEN,PAPER,Image,ImageDraw,label
COLORS={'view':'#8c657e','axis':'#857765','hull':'#2f77b5','belt':'#008777','data':'#7b869a'}
RED='#bc582e'
def sheet(title,subtitle,h):
    im=Image.new('RGB',(1260,h),PAPER);d=ImageDraw.Draw(im)
    label(d,(42,22),title,30,True);label(d,(43,68),subtitle,17,False,GREY)
    return im,d
def plot(d,x,y,w,h,series,ticks,limit,units='',lines=(),levels=()):
    left,right=ticks[0],ticks[-1]
    X=lambda a:x+round((a-left)*w/(right-left))
    Y=lambda v:y+h-round(v/limit*h)
    for v in (0,limit/2,limit):
        d.line((x,Y(v),x+w,Y(v)),fill='#cdd6d5',width=1)
        label(d,(x-10,Y(v)),f'{v:g}'+units,15,False,GREY,'rm')
    for v in ticks:label(d,(X(v),y+h+13),str(v),15,False,GREY,'ma')
    for v in lines:
        for i in range(y,y+h,9):d.line((X(v),i,X(v),i+4),RED,2)
    for v in levels:
        for i in range(x,x+w,9):d.line((i,Y(v),i+4,Y(v)),RED,2)
    for s,xx,yy in series:
        d.line([(X(a),Y(b))for a,b in zip(xx,yy)],fill=COLORS[s],width=3)
def load(out,s,rt,folder='dense'):return read(out/folder/(name(spec(s,rt))+'.json.gz'))
def legend(d,x,y,names):
    for i,k in enumerate(names):
        a=x+i*106;d.line((a,y+10,a+24,y+10),COLORS[k],4);label(d,(a+32,y),k,16,True)
def reaction(out):
    dst=out/'figures';im,d=sheet('From resident samples to visible detail','95% of reference hits     /     48 × 48 rays every update     /     dashed vertical line at +30 (500.5 ms)',838)
    legend(d,777,28,['view','hull','belt','data'])
    for j,(rt,f,caption) in enumerate([('start',0,'Stationary spawn'),('turn',120,'180° turn'),('ridge',240,'Ridge reversal'),('pressure',180,'Six slots restored to the full budget')]):
        x=94+j%2*610;y=160+j//2*330
        label(d,(x,y-49),caption,20,True)
        rows=[]
        for s in ('view','hull','belt'):
            a=load(out,s,rt)
            sample=a['samples'][f:f+60]
            rows.append((s,range(60),[100*q['ratio'] for q in sample]))
            if s=='belt':rows.insert(0,('data',range(60),[100*q['data']/q['hits'] for q in sample]))
        plot(d,x,y,500,200,rows,[0,10,20,30,40,50,59],100,'%',(30,),(95,))
        label(d,(x,y+242),'Updates from event',15,False,GREY)
    label(d,(44,791),'Data shows belt height coverage. The horizontal guide marks the target. Cold spawn is scored before admission.',17,False,GREY)
    im.save(dst/'reaction.png')
def peaks(out):
    im,d=sheet('Geometry work around the reversal','Turn route    /    4,499,327 B and 7,168 triangles    /    vertical marks at 180° and return',938)
    legend(d,857,32,['view','hull','belt'])
    series={s:counts(load(out,s,'turn','raw'))for s in ('view','hull','belt')}
    for k,(field,title,limit,fac) in enumerate([('blendVertices','Surface vertices written',12000,1),
                                               ('triangles','Submitted triangles with seams',7200,1),
                                               ('packBytes','Expanded output volume in KiB',540,1/1024)]):
        y=155+258*k
        label(d,(100,y-38),title,18,True)
        plot(d,101,y,1084,165,[(s,range(241),q[field][:241]*fac)for s,q in series.items()],
             list(range(0,241,30)),limit,lines=(120,180))
    label(d,(45,894),'Update number along the turn route. Baseline output volume uses its strip record count. Both candidates actually write the records.',16,False,GREY)
    im.save(out/'figures/peaks.png')
def recovery(out):
    im,d=sheet('Recovery after cache pressure','Temporary six-page ceiling up to update 179    /    full capacity from update 180    /    quality deadline at 210',792)
    legend(d,758,31,MODES)
    for j,(k,title,lim,unit) in enumerate([('resident','Resident pages',30,''),('ratio','Passing reference hits',100,'%')]):
        y=160+307*j;label(d,(97,y-40),title,20,True)
        rows=[]
        for s in MODES:
            n=271
            data=counts(load(out,s,'pressure','raw'))[k][:n] if not j else [q[k]*100 for q in load(out,s,'pressure')['samples'][:n]]
            assert max(data)<=lim
            rows.append((s,range(n),data))
        plot(d,96,y,1084,205,rows,list(range(0,271,30)),lim,unit,(180,210),(95,) if j else ())
    label(d,(45,741),'Updates since launch. Belt holds 95% from +27 after restoration, hull from +28. Both guarded controls stay below target.',16,False,GREY)
    im.save(out/'figures/recovery.png')
if __name__=='__main__':
    out=Path(sys.argv[1]);(out/'figures').mkdir(parents=True,exist_ok=True)
    reaction(out);peaks(out);recovery(out)
