"""Convert only the selected supplied assets to the native EE interleaved layout."""
from pathlib import Path
import math,struct,hashlib,random,json,sys
import numpy as np
from PIL import Image
D=Path(__file__).resolve().parent
SEED=0x9a71
NAMES=['Cottage_Stone','Barn','Watchtower','Windmill','Hill_Shrine']
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,doc):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((json.dumps(doc,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode())
def rgba(im):
    x=np.array(im.convert('RGBA'))
    x[:,:,3]=np.rint(x[:,:,3]*(128./255.)).astype('u1')
    return x.tobytes()
def placements(master):
    rng=random.Random(SEED);instances=[]
    def place(x,z,zone,i,force=None):
        for trial in range(13):
            a=round(x+rng.uniform(-6,6),2);b=round(z+rng.uniform(-4,4),2)
            if any((a-j['x'])**2+(b-j['z'])**2<13**2 for j in instances):continue
            u,v=round(a/2),round(b/2);patch=master[v-3:v+4,u-3:u+4]
            relief=float(np.ptp(patch))
            # The bottom wall course extends below the sampled cut on the hillside.
            if relief>(6.15 if zone in ('begin','square') else 4.0):continue
            name=force if force!=None else rng.randrange(len(NAMES))
            angle=rng.choice([0,90,180,270])+rng.randrange(-14,15)
            size=rng.choice([1.,1.15,1.3])
            instances.append(dict(x=a,z=b,angle=angle,scale=size,kind=name,zone=zone,relief=round(relief,5)))
            return
    # Leave an open strip along both centre lines and the half-turn.
    for i in range(9):
        for row,dz in enumerate([-18,22,57,79,115]):
            if i<3 and row in (2,4):continue
            place(19449.5+16+i*35,13324.25+dz,'begin' if i<3 else 'square',i,(i+2*row)%5)
    for k in range(7):
        for i in range(6):
            for dz in [-21,18,44]:
                place(19449.5+450+405*k+34*i,13324.25+dz,'ridge'+str(k),i)
    for i in range(9):
        for dx in [-22,22,68,118]:
            place(21371.5+dx,17252.25+22+i*33,'north',i)
    for i in range(10):
        for side in (-1,1):
            place(18939+22*i-10*side,23228+10.25*i+22*side,'diagonal',i)
    assert len(instances)<=256 and {i['kind']for i in instances}==set(range(len(NAMES)))
    return instances
def make(base,raw,src,out):
    info=json.loads((raw/'sample.json').read_bytes());info['format']=1
    def source(p):return dict(path=p.relative_to(base).as_posix(),sha256=sha(p),bytes=p.stat().st_size)
    atlas=Image.new('RGBA',(256,256),(0,0,0,0))
    rects=[(0,0,128,128),(128,0,128,128),(0,128,64,64),(64,128,64,64),(0,192,64,64),(128,128,128,64)]
    for img,rect in zip(info['player']['images'],rects,strict=True):
        x,y,w,h=rect
        p=raw/img['name'];assert sha(p)==img['sha256']
        im=Image.open(p).convert('RGBA')
        img.update(rect=rect,alpha=im.getchannel('A').getextrema())
        atlas.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,y))
    folder=base/'Budynki_Fantasy_PS2/OBJ'
    decor=folder/'fantasy_atlas_256.png'
    tex=Image.open(decor).convert('RGBA')
    assert tex.size==(256,256) and tex.getchannel('A').getextrema()==(255,255)
    info.update(objects=[],decorTexture=source(decor),atlasBytes=[262144]*2,scale=2.45,seed=SEED,
                formatNotes='EE RGBA32 alpha 0..128. One 256-square atlas per actor/decor group. Non-indexed UV corners, indexed source poses, loop-aware vertex interpolation at 20 Hz. Y up and -Z forward.')
    frames=[]
    for c in info['clips']:
        a=np.load(raw/(str(c['id'])+'.npy'))
        assert np.allclose(c['times'],np.arange(len(a))*.05) and abs(c['duration']-.05*len(a))<.00001
        assert np.isfinite(a).all() and c['seam']<=c['peakMotion'] and np.allclose(c['travel'],0)
        c['first']=len(frames);frames.extend(a)
    assert len(frames)==90
    points=np.array(frames,'<f4')*np.float32(2.45)
    corners=bytearray()
    for index,k,u,v in json.loads((raw/'corners.json').read_bytes()):
        x,y,w,h=rects[k]
        assert 0<=u<=1 and 0<=v<=1 and index<287
        corners+=struct.pack('<Iff',index,(x+.5+u*(w-1))/256,(y+.5+(1-v)*(h-1))/256)
    assert len(corners)==1704*12
    models=bytearray();offsets=[]
    for name in NAMES:
        variants=[]
        for level in (0,1):
            p=folder/f'{name}_LOD{level}.obj';mat=p.with_suffix('.mtl')
            v=[];uv=[];draw=[];normals=0
            assert 'map_Kd '+decor.name in mat.read_text()
            for line in p.read_text().splitlines():
                parts=line.split()
                if not parts:continue
                kind,*args=parts
                if kind=='v':v.append([float(t) for t in args])
                if kind=='vn':normals+=1
                if kind=='vt':uv.append(list(map(float,args)))
                if kind=='f':
                    assert len(args)==3
                    for a in args:
                        vid,tid=map(int,a.split('/')[:2])
                        u,t=uv[tid-1];assert 0<=u<=1 and 0<=t<=1
                        draw.append((*v[vid-1],u,1-t))
            coords=np.array(v);assert coords.min(0)[1]==0
            variants.append(dict(obj=source(p),mtl=source(mat),points=len(v),triangles=len(draw)//3,
                                 uv=len(uv),normals=normals,materials=1,bounds=[coords.min(0).tolist(),coords.max(0).tolist()]))
        assert 0<len(draw)<=180
        offsets.append(len(models)//20)
        models+=np.array(draw,'<f4').tobytes()
        info['objects'].append(dict(name=name,variants=variants,selected=1,vertices=len(draw),bytes=20*len(draw)))
    offsets.append(len(models)//20)
    p=src/'gen/H2-32768.f32';assert sha(p)=='f97cef5719a653f206956fadfe1631c2507497cd18fd4f5c7c96a8cd8ff74a30'
    rows=placements(np.memmap(p,mode='r',dtype='<f4',shape=(16385,16385)))
    assert rows==placements(np.memmap(p,mode='r',dtype='<f4',shape=(16385,16385)))
    info['instances']=rows
    obj=bytearray()
    for a in rows:
        phi=math.radians(a['angle']);k=a['scale']
        obj+=struct.pack('<5fI',a['x'],a['z'],k*math.cos(phi),k*math.sin(phi),k,a['kind'])
    blocks=dict(header=struct.pack('<16I',0x39483254,1,len(rows),*offsets,*([0]*7)),
                playerAtlas=rgba(atlas),villageAtlas=rgba(tex),poses=points.tobytes(),
                playerIndicesUV=corners,buildings=models,sites=obj)
    out.mkdir(exist_ok=True,parents=True)
    scene=out/'scene.bin';scene.write_bytes(b''.join(blocks.values()))
    info['binary']=dict(bytes=scene.stat().st_size,sha256=sha(scene),sizes={k:len(x)for k,x in blocks.items()})
    save(out/'assets.json',info)
    print(info['binary'],len(rows),'instances',sorted({r['zone']for r in rows}))
if __name__=='__main__':make(*(Path(x).resolve() for x in sys.argv[1:]))
