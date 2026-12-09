"""Short receipt, page, authority and same-record tests. No cached oracle needed."""
from campaign import *
from collect import process
def controls(src,work,out):
    info=read(HOME/'MANIFEST.json')
    for name,r in info['omitted'].items():
        f=src/name
        assert f.stat().st_size==r['bytes'] and sha(f)==r['sha256']
    bundle=read(HOME/'ee/replay.json.gz')
    blob=(HOME/'ee/replay.bin').read_bytes()
    assert hashlib.sha256(blob).hexdigest()==bundle['sha256']
    assert blob[16:66580]==(src/'base.f32').read_bytes()
    with (src/'pages64.bin').open('rb') as f:
        for i,k in enumerate(bundle['pages']):
            pos=66580+16900*i
            f.seek(k['source']);p=f.read(16900)
            assert p==blob[pos:pos+16900] and hashlib.sha256(p).hexdigest()==k['sha256']
    print('Verified four source hashes and all',len(bundle['pages']),'unique guest page payloads.')
    tests=[('B1','turn',{},[30,150]),('F1','high',{},[30]),('C1','high',{},[30,64]),
        ('C1','swivel',{},[180,250,295,325]),('C1','lap',{},[18,20,23,30]),
        ('C1','exchange',{},[3,15,30,39]),('C1','walk',dict(cap=3000),[21,30,84]),
        ('C1','relief',{},[51,52,84,145,146]),('C1','edge',{},[30,150,221,241])]
    obs=Atlas(src,work)
    for a,r,kw,pts in tests:
        data=raw(out,a,r,**kw);tape=data['trace'];c=inputs(a,r,**kw)
        sim=runtime(src,work,a,r,c);check=Sky(work)
        for i,p in enumerate(poses(r,obs.src)[:pts[-1]+1]):
            t=advance(sim,i,p,r)
            assert zlib.crc32(sim.output)==tape['crc'][i] and t['unsafe']==tape['unsafe'][i]
            if i in pts:
                q,img=check.see(obs,sim,p,t)
                for k in ('hits','credit','gap','triangles','blendVertices','discarded','transition','queued','reversals'):
                    assert t[k]==tape[k][i],(a,r,i,k)
                grid_check(sim)
        sim.finish();print('Matched',a,r,pts[-1]+1,'ticks')
    process(out/'ee',None,True,True)
if __name__=='__main__':controls(*map(Path,sys.argv[1:4]))
