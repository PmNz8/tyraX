"""Diagnostic plots from archived numerical results. No game rendering."""
from bench import *
from PIL import Image,ImageFont,ImageDraw
from layout import leaves
from functools import lru_cache

INK='#192d38';MUTED='#4d6574';PAPER='#f6f7f3';RULE='#d7e1e2'
COL={'square':'#7a73b5','view':'#00796c','axis':'#bd4a23','ahead':'#053b5f'}
LOD=['#ffe27c','#ebb454','#df8351','#aa6865','#856388','#536289','#35496a','#24374c']
@lru_cache(None)
def font(size,bold=False):
    for name in (['segoeuib.ttf','DejaVuSans-Bold.ttf']if bold else ['segoeui.ttf','DejaVuSans.ttf']):
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default(size)
def label(d,xy,s,size=18,b=False,colour=INK,anchor='lt'):
    d.text(xy,str(s),font=font(size,b),fill=colour,anchor=anchor)
def panel(image,xy,raw,cap,title,events,kind='detail'):
    d=ImageDraw.Draw(image);x,y=xy
    w=1290;h=187
    label(d,(x,y),title,22,True)
    y+=48
    last=len(raw[0]['updates'])-1
    def X(i):return round(x+w*i/last)
    def Y(v):return round(y+h*(1-v/cap))
    for v in [0,cap/2,cap]:
        d.line((x,Y(v),x+w,Y(v)),fill=RULE,width=2)
        label(d,(x-15,Y(v)),f'{v:g}'+('%' if kind=='detail' else ''),16,False,MUTED,'rm')
    for f,name in events:
        d.line((X(f),y-6,X(f),y+h),fill='#bccbcc',width=1)
        if f>last*.92:label(d,(X(f)-6,y+h+9),name,15,False,MUTED,'rt')
        else:label(d,(X(f)+4,y+h+9),name,15,False,MUTED)
    if kind=='detail':
        for k in range(x,x+w,14):d.line((k,Y(95),k+6,Y(95)),fill='#689289',width=2)
    for a in raw:
        c=a['config'];color=COL[c['strategy']]
        if kind=='detail':pts=[(X(q['frame']),Y(q['ratio']*100)) for q in a['samples'] if q['ratio']!=None]
        else:
            s=a['columns'].index(kind);pts=[(X(i),Y(v[s])) for i,v in enumerate(a['updates'])]
        d.line(pts,fill=color,width=3)
        if len(pts)<100:
            for i,j in pts:d.ellipse((i-3,j-3,i+3,j+3),fill=color)
    label(d,(x+w,y+h+10),str(last),14,False,MUTED,'rt')
def plots(out):
    def get(s,i,route='turn'):
        return read(out/'raw'/(ident(case(s,64,t=i,b=i,route=route))+'.json.gz'))
    im=Image.new('RGB',(1490,1440),PAPER);d=ImageDraw.Draw(im)
    label(d,(64,44),'What survives the return?',38,True)
    label(d,(64,104),'4,096 m radius   /   64-cell pages   /   disc sensitivity model   /   horizontal axis in updates',19,False,MUTED)
    for i,k in enumerate(('view','axis','square')):
        x=878+i*188
        d.line((x,71,x+44,71),fill=COL[k],width=5);label(d,(x+54,71),k,20,True,COL[k],'lm')
    events=[(0,'cold'),(120,'reverse'),(180,'return'),(240,'restart'),(300,'stop')]
    for j,i in enumerate((0,2)):
        panel(im,(114,166+310*j),[get(s,i) for s in ('square','axis','view')],100,
            ['Visible detail   /   7,168 triangles, 4,499,327 B','Visible detail   /   20,480 triangles, 8 MiB'][j],events)
    panel(im,(114,786),[get(s,2,'pressure') for s in ('axis','view')],100,
        'Visible detail   /   20,480 triangles, short cache restriction',[(0,'six slots'),(180,'capacity restored')])
    panel(im,(114,1096),[get(s,0,'long')for s in ('view','axis')],60,
        'Occupied page slots   /   7,168 triangles, 1,921.92 m out and back',[(0,'warm → depart'),(3000,'reverse'),(5940,'home')],'resident')
    label(d,(64,1397),'Dots mark observations. The dashed line marks 95% of first reference hits passing the resolution, transition and error checks.',17,False,MUTED)
    im.save(out/'recovery.png')

def spatial(sim,pose,images):
    # Four overhead panels at the same camera-centred extent. +Z points down.
    x,z,_,_,angle,*_=pose
    def map_image(areas,grid=False,queue=False):
        a=Image.new('RGB',(256,256),LOD[-1]);d=ImageDraw.Draw(a)
        for X,Z,S,l in areas:
            u=round(X-x+128);v=round(Z-z+128)
            if u>=256 or v>=256 or u+S<=0 or v+S<=0:continue
            if queue:
                d.rectangle((u,v,u+S-1,v+S-1),fill='#ff9750' if l else '#963947',outline=INK)
            else:d.rectangle((u,v,u+S-1,v+S-1),fill=LOD[l],outline=INK if grid else None)
        yaw=np.radians(angle)
        d.ellipse((124,124,132,132),fill='white',outline=INK)
        d.line((128,128,128+np.cos(yaw)*19,128+np.sin(yaw)*19),fill='white',width=3)
        return a
    def tiles(rows):return [(i*(8<<(l+1)),j*(8<<(l+1)),8<<(l+1),l+1) for l,i,j in rows]
    def pages(keys):return [(i*(2*sim.p<<l),j*(2*sim.p<<l),2*sim.p<<l,l) for l,i,j in sorted(keys,reverse=True)]
    want=leaves(set(sim.wanted),sim.roots,sim.domain)
    m=sim.media
    wait=[(a,b,c,0) for a,b,c,_ in pages(m.queue)]+[(a,b,c,1) for a,b,c,_ in pages(m.jobs)]
    errs=np.zeros((48,48,3),'u1')
    levels=np.searchsorted([.01,.25,1,5,20],images['vertical'])
    errs[:]=np.array([[22,57,65],[34,110,111],[81,156,132],[230,185,85],[216,101,63],[178,48,76]])[levels]
    errs[~images['hit']]=[227,233,230];errs[images['hit']&~images['shown']]=[255,50,148]
    ok=np.full((48,48,3),[227,233,230],'u1')
    ok[images['hit']]=[180,73,43];ok[images['credit']]=[15,123,110]
    return [map_image(tiles(want),True),map_image(pages(m.cache)),map_image(wait,queue=True),
            map_image(tiles(sim.tiles),True),Image.fromarray(errs),Image.fromarray(ok)]
def sheet(root,out):
    obs=Observer(root)
    c=case('view',64,t=2,b=2)
    sim=Simulation(root,c,domain(32768))
    shots={0:'Cold',30:'Warming',119:'Outbound',120:'Reverse',150:'Reverse +30',180:'Return',210:'Return +30',360:'Stopped'}
    poses=read(out/'cameras/turn.json.gz')
    raw=read(out/'raw'/(ident(c)+'.json.gz'))
    im=Image.new('RGB',(1550,2140),PAPER);d=ImageDraw.Draw(im)
    label(d,(46,38),'From a requested cut to visible detail',37,True)
    label(d,(46,99),'View   /   4,096 m radius   /   20,480 triangles   /   8 MiB limit   /   64 cells per page   /   disc model',20,False,MUTED)
    for k,title in enumerate(['Requested mesh','Available data','Pending reads','Drawn mesh','Vertical error','Visible detail']):
        label(d,(287+226*k,162),title,19,True,INK,'mm')
    for i,pose in enumerate(poses):
        t=sim.update(i,pose)
        if i not in shots:continue
        q,_,img=obs.compare(mesh(sim.tiles,sim.grids,sim.media.base),pose,4096,sim.domain)
        credit=q['credit']/q['hits']
        assert credit==next(a['ratio']for a in raw['samples'] if a['frame']==i)
        y=189+list(shots).index(i)*223
        label(d,(38,y+24),f'{i:03d}',28,True)
        label(d,(38,y+69),shots[i],18,True)
        label(d,(38,y+105),f'{100*credit:.1f}% pass',16,False,MUTED)
        label(d,(38,y+138),f"{t['transition']} fading",16,False,MUTED)
        for k,a in enumerate(spatial(sim,pose,img)):
            im.paste(a.resize((213,213),Image.Resampling.NEAREST),(181+226*k,y))
    sim.finish()
    label(d,(38,1990),'Overhead, 256 m square',18,True)
    for k,col in enumerate(LOD):
        x=280+k*108;d.rectangle((x,1992,x+18,2010),fill=col);label(d,(x+24,1990),str(2<<k)+' m',17)
    label(d,(1160,1990),'Red queue   /   orange in flight',17,True)
    label(d,(38,2036),'Screen, 48 × 48 rays',18,True)
    for k,(col,title) in enumerate(zip(['#163941','#226e6f','#519c84','#e6b955','#d8653f','#b2304c','#ff3294'],['≤1 cm','≤25 cm','≤1 m','≤5 m','≤20 m','>20 m','miss'])):
        x=280+k*120;d.rectangle((x,2038,x+18,2056),fill=col);label(d,(x+24,2036),title,17)
    label(d,(1160,2036),'Green passes   /   rust fails',17,True)
    label(d,(38,2083),'White tick points forward. The camera looks along ±X. Grey is reference sky. The pending map shows any level waiting at that position.',17,False,MUTED)
    im.save(out/'layers.png')
if __name__=='__main__':
    out=Path(sys.argv[2]);plots(out);sheet(Path(sys.argv[1]),out)
    print('working set peak',psutil.Process().memory_info().peak_wset)
