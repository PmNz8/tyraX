"""Bake rigid GLB joint loops once. Output is a private build input, never a repository asset."""
import argparse, io, json, struct
from pathlib import Path
import numpy as np
from PIL import Image

SPECIES = ('Rabbit', 'Boar', 'Gull', 'Raven')

def matrix(t=(0,0,0), q=(0,0,0,1), s=(1,1,1)):
    x,y,z,w = q / np.linalg.norm(q)
    m=np.eye(4)
    m[:3,:3]=np.array([
        [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
        [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
        [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])*s
    m[:3,3]=t
    return m

def bake(path):
    raw=path.read_bytes()
    magic,v,n,k,kind=struct.unpack_from('<4s4I',raw)
    assert magic==b'glTF' and v==2 and n==len(raw) and kind==0x4e4f534a
    doc=json.loads(raw[20:20+k])
    blob=memoryview(raw)[28+k:]
    def view(i):
        d=doc['bufferViews'][i]
        assert 'byteStride' not in d and not d['buffer']
        a=d.get('byteOffset',0)
        return blob[a:a+d['byteLength']]
    def read(i):
        r=doc['accessors'][i]
        d={'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1,'MAT4':16}[r['type']]
        return np.frombuffer(view(r['bufferView']),{5121:'u1',5123:'<u2',5126:'<f4'}[r['componentType']],
                             r['count']*d,offset=r.get('byteOffset',0)).reshape(-1,d)
    mesh,=doc['meshes']; p,=mesh['primitives']
    a=p['attributes']
    P,T,J,W=[read(a[s]) for s in ('POSITION','TEXCOORD_0','JOINTS_0','WEIGHTS_0')]
    faces=read(p['indices']).reshape(-1,3)
    assert np.all(W[:,0]==1) and np.all(W[:,1:]==0)
    # Each source triangle samples one palette entry. Store the exact nearest
    # colour directly instead of uploading a CLUT and large duplicate UV streams.
    uv=T[faces]
    assert (uv==uv[:,0:1]).all()
    palette=np.array(Image.open(io.BytesIO(view(doc['images'][0]['bufferView']))).convert('RGB'))
    assert palette.shape==(16,16,3)
    u,v=(uv[:,0,:]*16).astype(int).T
    rgb=palette[v,u].astype(float)
    # Weld only identical position + bone pairs. Keep disconnected moving parts separate.
    _,pick,idx=np.unique(np.column_stack([P,J[:,0]]),axis=0,return_index=True,return_inverse=True)
    F=idx.reshape(-1)[faces]
    bind=np.column_stack([P[pick],np.ones(len(pick))])
    joint=J[pick,0]
    skin,=doc['skins']
    inv=read(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    nodes=doc['nodes']
    parent={c:i for i,n in enumerate(nodes) for c in n.get('children',[])}
    anim,=doc['animations']
    channels={}
    frames=max(len(read(s['input'])) for s in anim['samplers'])
    for c in anim['channels']:
        d=c['target'];m=anim['samplers'][c['sampler']]
        times=read(m['input']).ravel()
        values=read(m['output'])
        if m['interpolation']=='STEP':
            assert np.allclose(values,values[0],atol=1e-5)
            values=np.repeat(values[:1],frames,axis=0)
        else:
            assert m['interpolation']=='LINEAR' and np.allclose(times,np.arange(frames)/24)
        channels[d['node'],d['path']]=values
    poses=[]
    for frame in range(frames):
        memo={}
        def world(i):
            if i not in memo:
                def attr(k,default):
                    return channels[i,k][frame] if (i,k) in channels else nodes[i].get(k,default)
                local=matrix(attr('translation',(0,0,0)),attr('rotation',(0,0,0,1)),attr('scale',(1,1,1)))
                memo[i]=world(parent[i])@local if i in parent else local
            return memo[i]
        transforms=np.array([world(i) for i in skin['joints']])@inv
        poses.append(np.einsum('ijk,ik->ij',transforms[joint],bind)[:,:3])
    poses=np.stack(poses)
    assert np.allclose(poses[0],poses[-1],atol=.0002),path
    poses=poses[:-1]
    # Soft sky and a warm key. The face tone follows the flapping wings.
    p0,p1,p2=poses[:,F].transpose(2,0,1,3)
    normal=np.cross(p1-p0,p2-p0)
    normal/=np.maximum(1e-10,np.linalg.norm(normal,axis=2,keepdims=True))
    light=np.clip(.86+normal@np.array([.14,.24,.10]),.64,1.10)
    colors=np.empty((len(poses),len(F),4),'u1')
    colors[:,:,:3]=np.clip(np.rint(rgb[None,:,:]*light[:,:,None]),0,255)
    colors[:,:,3]=128
    assert len(pick)<=128 and len(F)<=130 and len(poses) in (12,16)
    print(path.stem,len(pick),'points',len(F),'faces',len(poses),'poses',np.round(np.ptp(poses.reshape(-1,3),0),3))
    return poses.astype('<f4'),np.column_stack([F,np.zeros(len(F))]).astype('u1'),colors

def build(source,output):
    data=bytearray(8*24)
    def append(block):
        offset=len(data)
        data.extend(block.tobytes())
        return offset
    for i,name in enumerate(SPECIES):
        for level in range(2):
            pos,idx,color=bake(source/name/f'{name}_LOD{level}.glb')
            struct.pack_into('<6I',data,(2*i+level)*24,pos.shape[1],len(idx),len(pos),
                             append(pos),append(idx),append(color))
    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_bytes(data)
    print(output,len(data),'bytes')

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('models',type=Path)
    args.add_argument('out',type=Path)
    opts=args.parse_args()
    build(opts.models,opts.out)
