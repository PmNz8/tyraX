"""Decoder for the EE-only trace. Timings use raw cycle counts, intervals include logging."""
from pathlib import Path
import numpy as np
import gzip, json, struct, hashlib, sys, itertools
D=Path(__file__).resolve().parent
NONE=0xffffffff
MS=294912.
META='magic route limit texture frames prepare detail check cycles bus lba mount pool planner surface bank tiles cache slots drive staging material bags uv player pad adapter view pipe reserve rootSP initialHeap rendererHeap materialHeap readyHeap logHeap brk textureSize textureData width height refresh near far events'
TAIL='magic heap brk stack packets maxQ descriptor packetSize pending legs'
ROW='k cap busLo busHi step interval control choose io publish bake pack contact begin uv send drain finish cpu service end whole model boost jump legs reason resident count n new tri pressure floor kept tiles extra vertices heap brk seq packets qwords wait unknown crc witness cells attempts grids changed edges'
ROW+=' live free arena'
POSE='x z eye h yaw pitch vx vz dt ground visible nx nz nextGround nextVisible asked moved'
EVENT='queued missing busy start done slot evicted generation hash invalid cancel late blocked bytes pins'
def unpack(names,raw,offset=0,kind='I'):
    keys=names.split()
    data=struct.Struct('<'+str(len(keys))+kind)
    return dict(zip(keys,data.unpack_from(raw,offset))),offset+data.size
def blob(folder,name):
    f=folder/('H6.'+name)
    return f.read_bytes() if f.exists()else gzip.decompress(f.with_suffix(f.suffix+'.gz').read_bytes())
def read(folder):
    data=blob(folder,'bin')
    meta,i=unpack(META,data)
    tail,_=unpack(TAIL,blob(folder,'done'))
    assert meta['magic']==0x36484545 and meta['events']==4*len(EVENT.split()) and tail['magic']==0x36454e44
    assert abs(meta['cycles']/meta['bus']-2)<.01
    rows=[]
    for k in range(meta['prepare']+meta['frames']):
        r,i=unpack(ROW,data,i)
        pose,i=unpack(POSE,data,i,'d')
        evt,i=unpack(EVENT,data,i)
        assert r['k']==k and r['n']<=192 and r['count']<=192 and r['tri']<=r['cap'],(k,r)
        r.update(pose);r.update(evt)
        r['i']=k-meta['prepare'];r['ms']=((r['busHi']<<32)+r['busLo'])/147456.
        for key,length in [('active',r['n']),('plan',r['count'])]:
            r[key]=np.frombuffer(data,'<u4',2*length,i).reshape(length,2);i+=8*length
        rows.append(r)
    assert i==len(data)
    return meta,tail,rows
def quick(folder):
    m,t,rows=read(folder)
    game=rows[m['prepare']:]
    print(folder.name,len(rows),len({r['done']for r in rows if r['done']!=NONE}),t)
    for group in (rows[:m['prepare']],game):
        if not group:continue
        print('distance',*[round(sum(r[k] for r in group),3) for k in ('asked','moved')],'blocked',sum(r['reason']!=0 for r in group),
              'events',*[sum(r[k]for r in group) for k in ('cancel','late','invalid')],'read/evict',*[sum(r[k]!=NONE for r in group)for k in ('done','evicted')])
        print('ms',' '.join(k+'=%.3f'%(np.mean([r[k]for r in group])/MS) for k in ('choose','io','publish','bake','pack','contact','uv','send','drain','finish','service','end','interval')))
if __name__=='__main__':
    for x in sys.argv[1:]:quick(Path(x))
