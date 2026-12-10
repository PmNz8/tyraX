"""Resolve presentation quantization at the 500.5 ms boundary without moving the historical sample."""
from detail8 import *
def bracket(sim,arm,name):
    f=R/arm/name
    m,_,rows=read(f)
    data=loadz(R/'quality'/arm/(name+'.json.gz'))
    lookup={x['i']:x for x in data}
    visits=[]
    for z in data:
        for index,tag,ms in z['events']:
            if tag!='500ms':continue
            base=origin(rows[index+m['prepare']])
            k=z['i']+m['prepare']
            if z['ms']-base>500.5:k-=1
            r=rows[k]
            assert r['ms']-base<=500.5<rows[k+1]['ms']-base
            if 'plan'not in r:continue
            sim.media.cache={quality.q.triple(v)for v in {x['slot']:x['done']for x in rows[:k+1] if x['done']!=NONE}.values()}
            quality.q.rebuild(sim,r,None)
            without=sim.full[:sim.lib.uncut(sim.full.ctypes.data)] if r['pressure']else None
            before=dict(event=index,step=r['i'],elapsed=r['ms']-base,nextStep=z['i'],nextElapsed=z['ms']-base)
            for n in [48,144]:
                a=quality.observe(sim,r,n,without)[0]
                if r['i']in lookup and n==48:
                    target=lookup[r['i']]['obs'][0]
                    assert all(a[t]==target[t]for t in ['hits','geometric','credit'])
                before[str(n)]=dict(geom=quality.pct(a,'geometric'),old=quality.pct(a),passGeom=ok(a,'geometric'),passOld=ok(a,'credit'))
            visits.append(before)
    return visits
def main():
    sim=quality.q.host(Path(sys.argv[1]),Path(sys.argv[2]))
    out={}
    for arm in ['reference','final']:
        for f in sorted((R/'quality'/arm).glob('*.json.gz')):
            name=f.name[:-8]
            if name.endswith(('-2','-3')) and not name.startswith('flight'):continue
            out[arm+'/'+name]=bracket(sim,arm,name)
    save(R/'brackets.json',out)
    print('Flight at the last displayed presentation',out['final/flight-1'][3])
if __name__=='__main__':main()
