"""Scientific render of actual first intersections, diagnostics and temporal samples."""
from common import *
from schedule import finalist
from proof import Raster
from surface import Cut,Simulation
from PIL import Image,ImageFont,ImageDraw

INK='#192d39';PAPER='#f6f5f0';GREY='#496272';GREEN='#157567'
def font(size,bold=False):
    for folder in ('C:/Windows/Fonts/','/usr/share/fonts/truetype/dejavu/'):
        f='segoeui'+('b' if bold else '')+'.ttf' if folder.startswith('C:') else 'DejaVuSans'+('-Bold' if bold else '')+'.ttf'
        if Path(folder+f).is_file():return ImageFont.truetype(folder+f,size)
    return ImageFont.load_default(size)
def label(d,xy,s,size=16,bold=False,color=INK,anchor='la'):
    d.text(xy,s,font=font(size,bold),fill=color,anchor=anchor)
def rgb(a):return Image.fromarray(np.uint8(np.clip(a,0,255)))
def shade(pose,depth,hit):
    n=len(depth);j,i=np.indices((n,n))
    a,b=map(math.radians,pose[4:6])
    look=np.array([math.cos(a)*math.cos(b),-math.sin(b),math.sin(a)*math.cos(b)])
    right=np.array([-math.sin(a),0,math.cos(a)]);up=np.cross(right,look)
    rays=look+(((2*i+1)/n-1)[...,None]*right+(1-(2*j+1)/n)[...,None]*up)/math.sqrt(3.)
    rays/=np.linalg.norm(rays,axis=2)[...,None]
    xyz=rays*depth[...,None]
    def derivative(axis):
        a=np.roll(xyz,-1,axis)-xyz;b=xyz-np.roll(xyz,1,axis)
        return np.where((np.linalg.norm(a,axis=2)<np.linalg.norm(b,axis=2))[...,None],a,b)
    norm=np.cross(derivative(0),derivative(1))
    norm/=np.maximum(np.linalg.norm(norm,axis=2),1e-10)[...,None]
    norm*=np.where(norm[:,:,1]<0,-1.,1.)[...,None]
    sun=np.clip(norm@np.array([.63,.66,-.41]),0,1)
    steep=np.clip((1-norm[:,:,1])*4,0,1)[...,None]
    high=np.clip((xyz[:,:,1]+pose[2]-350)/350,0,1)[...,None]
    land=(1-steep)*[139,150,95]+steep*[171,151,121]
    land=land*(1-high)+high*[168,156,132]
    land=land*(.46+.76*sun[...,None])
    fog=np.clip(1-np.exp(-depth/1500),0,.87)[...,None]
    sky=np.array([206,225,230])-np.maximum(0,rays[:,:,1:2])*[110,62,20]
    return rgb(np.where(hit[...,None],land*(1-fog)+fog*[185,208,216],sky))
PALETTE=np.array([[25,65,123],[32,129,174],[51,178,177],[117,189,129],[197,203,102],[244,179,73],[219,107,56],[164,59,68]])
def layers(pose,img):
    earth=shade(pose,img['depth'],img['shown'])
    index=np.clip(np.log2(np.maximum(abs(img['step']),2)).astype('i4')-1,0,7)
    color=PALETTE[index];hit=img['hit']
    color=np.where((img['step']<0)[...,None],color*.59,color)
    lod=rgb(np.where(hit[...,None],color,[222,231,231]))
    value=img['vertical']/np.maximum(.25,.008*img['reference'])
    col=np.array([[22,74,96],[51,144,134],[167,207,169],[252,181,64],[193,62,58]])[np.searchsorted([.1,.5,1,3],value)]
    err=np.where(hit[...,None],col,[222,231,231])
    err[hit&~img['shown']]=[59,30,71];err[~hit&img['shown']]=[212,59,148]
    return earth,lod,rgb(err)
NAMES=['view64 + guard','hull','belt','belt   4×']
STORY={'start':([0,8,16,24,30,45,60,90,150],30),'turn':([119,120,128,136,150,179,180,210,239],120),
       'ridge':([239,240,248,255,270,285,299,300,330],248)}
def board(out,rt,frames,key,atlas,record):
    W=238;im=Image.new('RGB',(1258,996),PAPER);d=ImageDraw.Draw(im)
    label(d,(30,19),f'H2    /    {rt.upper()}    +{key}',28,True)
    label(d,(1224,29),'144 × 144 rays     /     60°     /     4 km     /     disc',17,False,GREY,'ra')
    labels=['2 m reference',*NAMES]
    for j,title in enumerate(labels):
        x=30+j*242
        label(d,(x,77),title,18,True)
        values=atlas[j,key]
        for k,img in enumerate(values):
            im.paste(img.resize((W,W),Image.Resampling.NEAREST),(x,110+243*k))
        if j:label(d,(x,842),f"{100*record[j-1][key]['ratio']:.1f}% passing",16,True,GREEN)
        else:label(d,(x,842),'Reference surface',16,True,GREEN)
    label(d,(30,886),'Step at reference hit',16,True)
    for i,swatch in enumerate(PALETTE):
        x=230+i*83;d.rectangle((x,889,x+16,905),tuple(int(a) for a in swatch))
        label(d,(x+22,886),str(2<<i)+' m',15)
    label(d,(910,886),'Dark cells are still changing.',15,False,GREY)
    label(d,(30,926),'Vertical error / limit',16,True)
    for i,(tag,col) in enumerate(zip(['≤ 0.1','≤ 0.5','≤ 1','≤ 3','> 3','Missing','Extra'],
            ['#164a60','#339086','#a7cfa9','#fcb540','#c13e3a','#3b1e47','#d43b94'])):
        x=230+i*130;d.rectangle((x,929,x+16,945),col);label(d,(x+22,926),tag,15)
    label(d,(30,966),'Rows show relief, mesh step and error. The 4× variant uses 2, 4, 16, 64 and 256 m. Relief uses the same light and haze throughout.',14,False,GREY)
    im.save(out/(rt+'.png'))
    seq=Image.new('RGB',(1512,890),PAPER);d=ImageDraw.Draw(seq)
    label(d,(24,18),'H2    /    '+rt.upper()+'    /    SURFACE EVOLUTION',27,True)
    label(d,(1482,26),'Update number above each column',16,False,GREY,'ra')
    for j,i in enumerate(frames):
        x=155+j*148
        label(d,(x+72,74),str(i),17,True,GREY,'ma')
        for k,title in enumerate(labels):
            y=107+152*k
            if j==0:label(d,(17,y+64),title,16,True)
            seq.paste(atlas[k,i][0],(x,y))
    seq.save(out/(rt+'-strip.png'))
def make(src,work,out):
    dst=out/'figures';dst.mkdir(parents=True,exist_ok=True)
    obs=Judge(src,work);raster=Raster(work)
    reports={}
    for rt,(frames,key) in STORY.items():
        poses=cameras(rt,obs.src)
        atlas={};rows=[]
        for j,c in enumerate([case('view',rt),finalist('hull',rt),finalist('belt',rt),finalist('belt',rt,ladder='sparse')]):
            dom=domain(c['world'])
            sim=Simulation(src,c,dom) if not j else Cut(src,work,c,dom)
            last=None;info={};rows.append(info)
            for i,p in enumerate(poses[:max(frames)+1]):
                t=sim.update(i,p)
                if i not in frames and not (rt=='start' and i<=100 or rt=='turn' and 120<=i<180 or rt=='ridge' and 240<=i<300):continue
                draw=sim.draw if j else mesh(sim.tiles,sim.grids,sim.media.base)
                q,vals,img=obs.assess(draw,p,c['radius'],dom,sim.media.cache,144)
                if j:q['expanded']=raster.check(sim,p,img)
                q.update(frame=i,motion=t['motion'],collision=sim.collision is not None,vertical=summary(vals['vertical']),
                         depth=summary(vals['depth']),sky=summary(vals['sky']))
                if last and p[:6]==last[0] and i==last[1]+1:
                    mask=img['shown']&last[2]['shown']
                    q['skyShift']=int(abs(img['top']-last[2]['top']).max())
                    q['surfaceShift']=summary(abs(img['depth']-last[2]['depth'])[mask])
                    q['flip']=int((img['shown']!=last[2]['shown']).sum())
                info[i]=q;last=p[:6],i,img
                if i in frames:
                    atlas[j+1,i]=layers(p,img)
                    if j==0:
                        ref=dict(img,step=np.full_like(img['step'],2),shown=img['hit'],vertical=np.zeros_like(img['vertical']),depth=img['refDepth'])
                        atlas[0,i]=layers(p,ref)
            sim.finish()
            reports[name(c)]=info
            print(name(c),len(info),flush=True)
        board(dst,rt,frames,key,atlas,rows)
        dump(out/'detail.json.gz',reports)
if __name__=='__main__':make(*map(Path,sys.argv[1:4]))
