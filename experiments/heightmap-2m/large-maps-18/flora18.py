"""Read the owner's GLBs and indexed atlases. No DCC or network access required."""
from paths18 import *
import struct,math
import numpy as np
from PIL import Image

VEG='Roslinnosc_Fantasy_PS2'
STONE='Skaly_Fantasy_PS2'
PEAK='Szczyty_Fantasy_PS2'
# Name, horizontal scale and desired height in metres. Only the derived
# landscape copies are resized. GLB source axis order is already X,Y,Z.
MODELS18=[
    ('empty',0,0),('High_Spruce',1.84,16.9),('PineTree01',1.84,12.8),
    ('Wind_Pine',1.68,12.4),('Broad_Oak',1.20,11.6),('Fork_Birch',1.23,11.1),
    ('Snow_Fir',1.74,9.3),('Dead_Tree01',1.33,10.3),('Green_Hazel',1.18,2.1),
    ('Ruby_Bush',1.05,1.3),('Pink_Thicket',.93,1.65),('Forest_Fern',1,.98),
    ('Green_Stump',.86,1.60),('Mossy_Log',.88,1.05),('Granite',1.22,2.24),
    ('Mossy_Boulder',1.05,1.86),('Shale',1.7,.37),('Basalt',1.16,3.54),
    ('Grey_Crag',1.2,1.08),('Black_Spire',1.54,10.2),('Cliff_Wall',1.29,8.4),
    ('Sandstone_Ledge',1.27,3),('Broadleaf',1,.81),
    ('Grass',1,.60),('Flower',1,.67),('Sedge',1,.92)]
CROWNS=['Needle','Crown','Saw_Ridge','Twin_Pass']
for v in CROWNS:
    for t in ('Rock','Snow'):MODELS18.append((v+'_'+t,1,1))
def veg(i):return 0<i<=13 or i==22

def primitive(f):
    b=f.read_bytes()
    magic,version,length,n,tag=struct.unpack_from('<4s4I',b)
    assert magic==b'glTF' and version==2 and length==len(b) and tag==0x4e4f534a
    j=json.loads(b[20:20+n])
    assert len(j['meshes'])==1 and len(j['meshes'][0]['primitives'])==1
    assert len(j['nodes'])==1 and j['nodes'][0]['mesh']==0
    assert not {'translation','rotation','scale','matrix'}.intersection(j['nodes'][0])
    def values(k):
        a=j['accessors'][k];v=j['bufferViews'][a['bufferView']]
        w={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        typ=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
        offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)
        return np.ndarray((a['count'],w),typ,b,offset,(v.get('byteStride',typ.itemsize*w),typ.itemsize))
    p=j['meshes'][0]['primitives'][0];attr=p['attributes']
    assert p.get('mode',4)==4
    indices=values(p['indices']).ravel()
    positions,uv,normals=[values(attr[t])[indices].astype(np.float64) for t in ('POSITION','TEXCOORD_0','NORMAL')]
    assert len(indices)%3==0 and np.isfinite(positions).all() and uv.min()>=-.00001 and uv.max()<=1.00001
    return positions,uv,normals

def library():
    files={}
    def track(f):
        files[f.relative_to(MODELS).as_posix()]=entry(f)
        return f
    def textures(group,name,dim):
        p=MODELS/group/'Textures'
        image=track(p/(name+'.png'))
        tex=np.array(Image.open(image).convert('RGBA'))
        assert tex.shape==(dim,dim,4)
        return tex
    atlases=[textures(VEG,'Vegetation512',512),textures(STONE,'StoneAtlas',256),textures(PEAK,'Summit_256',256)]
    shapes={}
    lut={}
    for group in [VEG,STONE,PEAK]:
        for v in doc(track(MODELS/group/'manifest.json')):
            lut[v['name']]=(group,v)
    for i,(name,scale,target) in enumerate(MODELS18):
        if not i or 23<=i<=25:continue
        family,v=lut[name]
        for lod in range(3):
            if family==VEG:
                key=v['variants'][lod]['file']
                count=v['variants'][lod]['triangles']
            elif family==STONE:
                key=v['folder']+'/'+name+'_LOD'+str(lod)+'.glb'
                count=v['tri'][lod]
            else:
                level=v['lods']['LOD'+str(lod+1)]
                key=level['file'];count=level['triangles']
            p,uv,no=primitive(track(MODELS/family/key))
            assert len(p)==3*count
            if family!=PEAK:
                if not lod:
                    bark=(8,8,8,13,9,8,10,13,13,13,0,11)
                    support=p
                    if i<=len(bark) and bark[i-1]:
                        support=p[(uv*4).astype(int)@np.array([1,4])==bark[i-1]]
                    lo=float(support[:,1].min());h=float(p[:,1].max()-lo)
                    foot=support[support[:,1]<lo+.045*h]
                    origin=(foot.min(0)+foot.max(0))/2;origin[1]=lo
                    if family==STONE or i in (11,13,22):origin[[0,2]]=0
                p-=origin
                p*=np.array([scale,target/h,scale])
                t=p[:,1]/target
                if 1<=i<=7:
                    # Keep branch joins, slim the base of the otherwise
                    # two-metre trunks when scaled into dragon space.
                    trunk=(uv*4).astype(int)@np.array([1,4])==bark[i-1]
                    f=np.clip((t-.05)/.32,0,1)
                    factor=.62+.38*f*f*(3-2*f)
                    p[trunk,0]*=factor[trunk]
                    p[trunk,2]*=factor[trunk]
                # Extend the bottom, keeping crown and shoulder elevations independent of LOD.
                if family==STONE:
                    if i==20:
                        # Eroded shoulder. The entire family keeps its base.
                        p[:,1]*=1+.070*p[:,0]-.009*p[:,0]**2
                        p[:,0]*=1-.33*t
                        p[:,2]+=t*.68
                    p[:,1]-=target*(.09+.30*np.maximum(0,1-t*3.1))
                elif i in (11,22):p[:,1]-=.11
                else:p[:,1]-=np.minimum(target*.15,.74)*np.clip(1-7*t,0,1)
            if family==VEG:
                levels=np.clip(p[:,1]/target,0,1)
                ambient=.73+.34*np.sqrt(levels)
                if i in (4,5):ambient*=.97
                if i==6:ambient*=1.08
                normal=np.zeros((len(p),2))
            else:
                # Normals retain signed horizontal components to orient the rock face
                # towards the same southern sun after instance yaw is applied.
                ambient=(.92 if i in (19,20) else .83)+.19*no[:,1]
                normal=no[:,[0,2]]*.32
            shapes[i,lod]=(p,uv,ambient,normal)
    return shapes,atlases,files

def gs_palette(a):
    indices=np.arange(256)
    order=(indices&~24)|((indices&8)<<1)|((indices&16)>>1)
    clut=a.copy()
    clut[:,3]=(clut[:,3].astype('i')+1)//2
    return clut[order].tobytes()

def indexed(sheet):
    # Keep one transparent colour. The opaque atlas is quantised without
    # dithering, so deterministic silhouettes do not gain high frequency noise.
    c=sheet[:,:,:3].copy()
    solid=sheet[:,:,3]>=104
    c[~solid]=(65,87,44)
    q=Image.fromarray(c).quantize(colors=255,dither=Image.Dither.NONE)
    table=np.array(q.getpalette(),dtype='u1').reshape(-1,3)
    palette=np.zeros((256,4),dtype='u1')
    palette[:len(table),:3]=table;palette[:len(table),3]=255
    palette[255,:3]=[69,84,46]
    tex=np.asarray(q).copy();tex[~solid]=255
    return tex,palette

def vertices(shapes):
    meta=bytearray();data=bytearray()
    for i in range(len(MODELS18)):
        desc=[];radius=0;low=high=0.
        for lod in range(3):
            if (i,lod) not in shapes:desc+=[0,0];continue
            p,uv,ambient,normal=shapes[i,lod]
            uv=uv.copy()
            if not veg(i):
                uv[:,0]*=.25;uv[:,1]=uv[:,1]*.5+.5*(i>=26)
            desc+=[len(data)//24,len(p)]
            radius=max(radius,np.linalg.norm(p[:,[0,2]],axis=1).max())
            low=min(low,p[:,1].min());high=max(high,p[:,1].max())
            for (x,y,z),(u,v),a,(nx,nz) in zip(p,uv,ambient,normal,strict=True):
                data+=struct.pack('<4fHHbbH',x,y,z,a,round(u*32768),round(v*32768),round(nx*127),round(nz*127),0)
        meta+=struct.pack('<6H3f',*desc,radius,low,high)
    assert len(data)%72==0 and len(data)//24<65536
    return bytes(meta),bytes(data)

def coverage(sheet,wood=False):
    # All four opacity levels share one CLUT. Reserve 45 entries for
    # filtered crown silhouettes. Keep foreground mesh sheets untouched.
    rgb=sheet[:,:,:3].copy()
    a=sheet[:,:,3]
    partial=(a>=56)&(a<225)
    partial[:128]=False
    if wood:partial[96:128,448:]=(a[96:128,448:]>=56)&(a[96:128,448:]<225)
    partial[:,:128]=False
    opaque=(a>=104)&~partial
    dst=np.full(a.shape,255,'u1')
    table=np.zeros((256,4),dtype='u1')
    for mask,base,n,alpha in ((opaque,0,210,255),(partial,210,15,96)):
        active=rgb[mask]
        q=Image.fromarray(active[None,:,:]).quantize(colors=n,dither=Image.Dither.NONE)
        p=np.array(q.getpalette(),dtype='u1').reshape(-1,3)
        table[base:base+len(p),:3]=p
        table[base:base+n,3]=alpha
        dst[mask]=np.asarray(q).ravel()+base
    for k in (1,2):
        table[210+15*k:225+15*k]=table[210:225]
        table[210+15*k:225+15*k,3]=96+54*k
        dst[partial & (a>=69+54*k)]+=15
    table[255,:3]=[69,84,46]
    return dst,table

def build(out,dim,layers=False,mip=False,soft=False,wood=False,grass=False):
    from capture18 import sheet
    out.mkdir(exist_ok=True,parents=True)
    shapes,raw,files=library()
    spread,coords=sheet(shapes,raw,out,layers,mip,wood,grass)
    tex,clut=coverage(spread,wood) if soft else indexed(spread)
    src=MODELS/VEG/'Textures'
    flower=src/f'Vegetation{dim}.idx8';rgb=src/'Vegetation.rgba8'
    for f in (flower,rgb):files[f.relative_to(MODELS).as_posix()]=entry(f)
    near=flower.read_bytes();table=np.fromfile(rgb,'u1').reshape(256,4)
    assert len(near)==dim*dim
    meta,stream=vertices(shapes)
    tiles=b''.join(struct.pack('<8f',*c) for c in coords)
    header=struct.pack('<16I',0x1838424c,dim,len(meta)//24,len(stream)//24,len(coords),*([0]*11))
    def aligned(blob):return blob+bytes((-len(blob))%64)
    library_path=write(out/'library.bin',b''.join(map(aligned,[header,near,gs_palette(table),tex.tobytes(),gs_palette(clut),meta,tiles,stream])))
    Image.fromarray(clut[tex]).save(out/'canopy.png')
    summary=dict(input=files,content=entry(library_path),names=[n for n,_,_ in MODELS18],
                 vertexCount=len(stream)//24,shapes=len(shapes),sheet=dim,tiles=len(coords),layers=layers)
    if grass:summary.update(grass=True)
    if wood:summary.update(wood=True)
    if mip or soft:summary.update(mip=mip,soft=soft)
    save(out/'library.json',summary)
    print('Shapes',len(shapes),'vertices',len(stream)//24,'tiles',len(coords),'bytes',summary['content'])
if __name__=='__main__':build(DATA/sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 512,'layered' in sys.argv[3:],
                             'mip' in sys.argv[3:],'soft' in sys.argv[3:],'wood' in sys.argv[3:],'grass' in sys.argv[3:])
