"""Counterfactual illumination and an all-site habitat census. No camera lookup."""
from paths18 import *
import numpy as np
from audit18 import location
import release18 as rel

WORLD=DATA/rel.WORLD
OUTPUT=RESULTS/'habitat18'
TEST=AREA/'inverted18'
NAMES='meadow glade wood highland ochre talus snow town'.split()
def sites():return np.memmap(WORLD/'sites.bin',mode='r',dtype='<u4',shape=(4096,4096))

def lookup(x,z):
    if not (0<=x<=32768 and 0<=z<=32768):raise ValueError((x,z))
    i=min(4095,int(x)//8);j=min(4095,int(z)//8)
    key=(2<<24)|((j>>6)<<12)|(i>>6)
    runtime=(2<<24)|((i>>6)<<12)|(j>>6)
    sector=81920*9+17*(64*(j>>6)+(i>>6))
    with (WORLD/'pages64.bin').open('rb') as f:
        f.seek(2048*sector+8)
        assert int.from_bytes(f.read(4),'little')==key
        local=(j&63)*64+(i&63)
        f.seek(2048*(sector+9)+local*4)
        value=int.from_bytes(f.read(4),'little')
    assert int(sites()[j,i])==value
    return dict(x=x,z=z,page=key,runtimeKey=runtime,cell=local,side=8,model=(value>>16)&31,
        habitat=NAMES[(value>>28)&7],buffer56=bool(value>>31),siteHeight=(value&65535)/64)

def invert():
    TEST.mkdir(parents=True)
    src=BAKE/'field.bin'
    q=TEST/'alternate.bin'
    with src.open('rb') as r,q.open('xb') as w:
        while t:=r.read(1<<24):
            w.write((np.frombuffer(t,dtype='<u4')^0x00ffffff).tobytes())
    assert q.stat().st_size==16385**2*4
    exe=WORLD/'world18.exe'
    assert entry(exe)==doc(WORLD/'author18.json')['tool']
    rate=measure([exe,MASTER,q,BAKE/'albedo.bin',WORLD/'clear.txt',BAKE/'full/pages64.bin',TEST,BAKE/'full/palette.bin'])
    save(TEST/'timing.json',rate)
    print(rate,flush=True)

def changes(a,b,mask):
    delta=a^b
    return dict(total=a.size,changed=int(np.count_nonzero(delta)),
                other=int(np.count_nonzero(delta&np.uint32(0xffffffff^mask))))

def test():
    got={}
    alternate=np.memmap(TEST/'sites.bin',mode='r',dtype='<u4',shape=(4096,4096))
    got['plots']=changes(sites(),alternate,15<<21)
    a,b=[np.memmap(p/'pages64.bin',mode='r',dtype='u1')for p in (WORLD,TEST)]
    assert len(a)==len(b)==1683128320
    def records(x,off,n,step=17):
        return x[off*2048:(off+n*step)*2048].reshape(n,step*2048)
    for i,sector,count in [(2,81920*9,4096),(4,87040*9+4096*8,256),
                           (5,87296*9+4352*8,64),(6,87360*9+4416*8,16)]:
        u,v=[records(q,sector,count)[:,18432:].view('<u4') for q in (a,b)]
        got[str(i)]=changes(u,v,15<<21 if i==2 else 7<<18)
    assert got['2']==got['plots']
    ua,ub=[records(q,0,65536,9)[:,17912:18424].copy()for q in (a,b)]
    def shapes(k):
        assert np.max(k)<=8
        return np.where(k>4,k-4,k)
    def layer(shift):
        m,n=[(v>>shift)&15 for v in (ua,ub)]
        return dict(total=m.size,changed=int(np.count_nonzero(m!=n)),other=int(np.count_nonzero(shapes(m)!=shapes(n))))
    layers=[layer(0),layer(4)]
    got['herbs']={k:layers[0][k]+layers[1][k]for k in layers[0]}
    assert all(v['changed'] and not v['other'] for v in got.values()),got
    assert got['herbs']['changed']==sum(doc(WORLD/'audit/verify.json')['herbs'][1:])
    print(got,flush=True)
    save(OUTPUT/'inverted.json',dict(records=got,source=entry(BAKE/'field.bin'),field=entry(TEST/'alternate.bin'),
        plots=entry(TEST/'sites.bin'),pages=entry(TEST/'pages64.bin')))

def adjacency(plane,stride):
    out={}
    for axis in (0,1):
        a=plane.swapaxes(axis,1)
        d=a[:,1:]!=a[:,:-1]
        cut=np.arange(1,a.shape[1])%stride==0
        out['zx'[axis]]={k:dict(n=v.size,different=int(v.sum()),rate=float(v.mean()))
            for k,v in [('edge',d[:,cut]),('inside',d[:,~cut])]}
    return out

def census():
    m=sites()
    code=(m>>16)&31
    biome=(m>>28)&7
    tree=(code>0)&(code<=7)
    large=(code>=19)&(code<=21)
    stone=(code>=14)&(code<=21)
    herbs=np.memmap(WORLD/'audit/herbs.bin',mode='r',dtype='u1',shape=(8192,8192))
    albedo=np.memmap(BAKE/'albedo.bin',mode='r',dtype='u1',shape=(16385,16385,4))
    p=doc(WORLD/'audit/verify.json')
    assert np.bincount(herbs.ravel(),minlength=16).tolist()==p['herbs']
    def per(mask):
        return dict(n=int(mask.sum()),tree=int(tree[mask].sum()),rocks=int(stone[mask].sum()),
            formations=int(large[mask].sum()),small=int(np.count_nonzero(code[mask]))-
                int(tree[mask].sum()+stone[mask].sum()))
    result={}
    for i,name in enumerate(NAMES):
        mask=biome==i
        extra=np.kron(mask,np.ones((2,2),bool))
        r=per(mask)
        assert r['n']==p['habitats'][i]
        result[name]=dict(**r,perHa=r['tree']*10000/(64*r['n']),herbs=int(np.count_nonzero(herbs[extra])))
    c=np.empty((4096,4096),'u1')
    red=np.empty_like(c)
    for begin in range(0,4096,64):
        v,u=np.mgrid[begin:begin+64,0:4096]
        x,z=location(u,v)
        obs=albedo[(z*.5+.5).astype('i'),(x*.5+.5).astype('i')]
        c[begin:begin+64]=obs[:,:,3]
        red[begin:begin+64]=obs[:,:,0]
    assert not (tree&(c>=2)).any()
    colour={key:per((c==0)&group) for key,group in [('dark',red<=78),('mid',(red>78)&(red<115)),('light',red>=115)]}
    material={key:per(c==i)for i,key in enumerate(('sward','soil','granite','snow'))}
    examples=[lookup(x,z)for x,z in [(0,0),(32768,32768),(512,512),(23168,14464),(16256,13892),
                   (24164,7552),(19449.5,13324.25),(15272,16782)]]
    save(OUTPUT/'lookups.json',examples)
    save(OUTPUT/'census.json',dict(habitat=result,material=material,red=colour,queries=[{k:v for k,v in e.items()if k!='runtimeKey'}for e in examples],
        edges={k:adjacency(v,d) for k,v,d in [('habitat',biome,64),('tree',tree,64),('herbs',herbs>0,32)]}))
    print(result,colour,material,flush=True)

if __name__=='__main__':
    args=sys.argv[1:]
    if args and args[0]=='where':print(lookup(*map(float,args[1:])))
    else:
        for action in args or ['census','invert','test']:
            {'census':census,'invert':invert,'test':test}[action]()
