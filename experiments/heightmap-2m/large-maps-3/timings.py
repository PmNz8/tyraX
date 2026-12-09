"""Sequential warm repeats. Do not run alongside qualification or media encoding."""
from qualify import *
import subprocess,gc
from datetime import datetime
NAMES='hostNs selectNs ioNs decisionNs bakeNs boundNs packNs scheduled worked blendVertices newWrites oldWrites edgeWrites parentWrites surfaceBytes packBytes triangles'.split()
AUX='freshNs edgeNs inheritedNs phaseNs clipNs counted'.split()
def instrument(work):
    # A separate build. No sampling or extra pack is present in the main timings.
    dest=work/'cost'/'n1';dest.mkdir(parents=True,exist_ok=True)
    s=(HERE/'surface.hpp').read_text()
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    change('bool local=false','bool dry=false;bool local=false')
    change('++m.changed;', '''auto visit=std::chrono::steady_clock::now();
        I stage=fresh?11:g.ph[0]!=q?14:edge?12:13;
        ++m.changed;''')
    change('extras[5]+=inherited?stride*stride:0;', '''extras[5]+=inherited?stride*stride:0;
        extras[stage]+=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-visit).count();''')
    change('const auto pt=[&]', '''if(dry){
                m.sent+=top+left+right+bottom-2;
                continue;
            }
            const auto pt=[&]''')
    (dest/'surface.hpp').write_text(s,newline='\n')
    (dest/'picker.hpp').write_bytes((HERE/'picker.hpp').read_bytes())
    s=(HERE/'bridge.cpp').read_text()
    change('    return sizeof(Metrics);','''    // Paired count-only pass on the same hot grids. It is not submitted.
    assert(!core.emergency);
    auto start=Clock::now();
    core.dry=true;core.m={};
    std::fill_n(core.perLevel,9,0);
    core.pack();
    core.dry=false;
    extras[15]=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
    extras[16]=core.m.sent;
    assert(core.m.sent==metrics->sent);
    return sizeof(Metrics);''')
    (dest/'part.cpp').write_text(s,newline='\n')
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-ffp-contract=off','-static','-shared',
                    'part.cpp','-o','engine.dll'],cwd=dest,check=True)
    return dest.parent
def timing(src,work,out):
    assert __debug__
    cost=instrument(work)
    poses={r:read(HERE/'results/cameras'/(r+'.json.gz')) for r in P['timing']['routes']}
    conditions=dict(versions=read(out/'assurance.json.gz')['versions'],start=datetime.now().isoformat(),
        cpu=psutil.cpu_count(),physical=psutil.cpu_count(False),clock=time.get_clock_info('perf_counter').resolution,
        method=P['timing'],code=sourceid(),driver=sha(HERE/'timings.py'))
    arms=ARMS+['FP32','Q24','Local']
    cases={}
    for arm in arms:
        cases[arm]={}
        for rt in poses:
            c=variant(arm,rt) if arm in ARMS else config(rt,math={'FP32':1,'Q24':2,'Local':0}[arm],local=arm=='Local')
            cases[arm][rt]=c
    collected=[]
    for part in (False,True):
        group=arms if not part else ARMS
        for rep in range(-1,3):
            # Rotate order twice, with a warm pass over all routes and configurations.
            order=group[rep*2:]+group[:rep*2] if rep>=0 else group
            for arm in order:
                for rt,ps in poses.items():
                    c=cases[arm][rt]
                    sim=Run(src,cost if part else work,c)
                    fields=NAMES+(AUX if part else [])
                    start=tick()
                    rows=[]
                    for i,p in enumerate(ps):
                        t=sim.update(i,p,False)
                        if part:
                            t.update(dict(zip(AUX,sim.ex[11:17].tolist())))
                            assert t['counted']==t['triangles']
                        if rep>=0:rows.append([t[k] for k in fields])
                    elapsed=(tick()-start)/1e9
                    sim.finish()
                    if rep>=0:
                        collected.append(dict(rep=rep,arm=arm,rt=rt,part=part,elapsed=elapsed,columns=fields,rows=rows,
                            id=digest(conditions['code'],conditions['driver'],c,ps,part,rep)))
                print('component' if part else 'main',rep,arm,flush=True)
    conditions['end']=datetime.now().isoformat()
    dump(out/'timings.json.gz',dict(cases=cases,conditions=conditions,runs=collected))
if __name__=='__main__':timing(*map(Path,sys.argv[1:4]))
