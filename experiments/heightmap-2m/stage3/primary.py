"""Reduce the original controls and finalist under the same Stage 2 definitions."""
from observe import *
from measure import merge
import os,struct,re

ROUTES=['T1','T2','T320','T340','circuit']
WINDOWS={'T1':[('turn',1184,1196)],'T2':[('settled',1800,1920),('restart',1920,2400)],
 'T340':[('fast',121,1321)],'T320':[('moving',121,1321)],
 'circuit':[('rotate',660,840),('corner',840,1020),('inside',1020,1110),('ascent',1430,1680),
 ('high',1680,2690),('descent',2690,2940),('return',2940,3000),('late',3480,3660)]}

def load_size(path):
    elf=path.read_bytes()
    assert elf[:6]==b'\x7fELF\x01\x01'
    po,=struct.unpack_from('<I',elf,28)
    stride,n=struct.unpack_from('<HH',elf,42)
    segments=[struct.unpack_from('<8I',elf,po+i*stride) for i in range(n)]
    load,=[r for r in segments if r[0]==1]
    return load[5]

def stat(build):
    sym=build/'H2.elf.sym'
    if not sym.exists():return read(build/'static.json')
    nm=Path(os.environ['PS2DEV'])/'ee/bin/mips64r5900el-ps2-elf-nm.exe'
    out=subprocess.check_output([nm,'-S','-C',sym],text=True)
    data={name:int(size,16) for size,name in re.findall(r'^\w+ (\w+) [BbDdVRru] ((?:heightflight::|h2::|h2trace::|T2m::HM_0_HEIGHTS).*)$',out,re.M)}
    assert data['T2m::HM_0_HEIGHTS']==1052676 and data['heightflight::selection::contacts']==4356
    save(build/'static.json',data)
    return data

def process(load,data):
    h,r,m,c,_=data
    high=h['maxHeap']
    stack=max(x['stack'] for x in m)
    return dict(load=load,stack=stack,observer=h['size'],maxHeap=high,
        floor=min(x['heap'] for x in m),live=max(x['heap'] for x in m),
        reserved=max(x['heap']+x['free'] for x in m),freeEstimate=min(x['ram'] for x in m),
        measuredTotal=load+high+stack)

def evaluate(w,partial=False):
    setup(w)
    t=w/'stage3'
    src=original(w)
    ref=read(OLD/'results/summary.json')['main']['compact']
    out=dict(main={},windows={},difference={},events={},guard={},motion={})
    for arm,root,label in zip(ARMS,[src,current(w)],['control',WIN]):
        build=t/label/'build'
        sym=stat(build)
        load=load_size(build/'H2.elf')
        mem={};boots={};routes={};allRows=[];zeros={}
        out['windows'][arm]={}
        out['events'][arm]={}
        for route in ROUTES:
            zero=None
            if (root/('zero-'+route)/'guest/run.json').is_file():
                zero=decode(root/('zero-'+route))
                zeros[route]=process(load,zero)
            cases=[k for k in MAIN if k.startswith(route+'-')]
            rows=[]
            for case in cases:
                h,r,m,c,b=data=decode(root/case)
                assert all(x['cut']==sum((x[f'tri{i}']//2)<<(2*i) for i in range(7))<=262144 for x in r)
                d=boots[case]=boot(h,r,c)
                assert d['camera']==ref['boots'][case]['camera']
                if arm=='Stage3':
                    old=decode(src/case)[1]
                    out['difference'][case]=differences(old,r)
                    out['motion'][case]=dict(above1=sum(a['work']-b['work']>MS for a,b in zip(r[1:],old[1:])),
                        slowestDelta=max(((a['work']-b['work'])/MS,k) for k,(a,b) in enumerate(zip(r,old)) if k),
                        matchedWork=quant([(a['work']-b['work'])/MS for a,b in zip(r[1:],old[1:])]))
                if zero:
                    v=mem[case]=paired(sum(sym.values()),data,zero)
                    v['process']=process(load,data)
                    if arm=='Compact':
                        assert all(ref['memory'][case][k]==v[k] for k in ('live','reserved','watermark','envelope'))
                    else:
                        other=out['main']['Compact']
                        orig=other['memory'][case]
                        # Statics already enter the matched envelope. Charge all additional loadable
                        # bytes outside that category and add back any increase of the zero floor.
                        image=max(0,load-other['load']-(v['static']-orig['static']))
                        common=max(0,zeros[route]['floor']-other['zeros'][route]['floor'])
                        cap=orig['envelope']*105//100
                        adjusted=v['envelope']+image+common
                        out['guard'][case]=dict(sharedImage=image,sharedHeap=common,charged=adjusted,limit=cap,
                           percent=(adjusted/orig['envelope']-1)*100,passed=adjusted<=cap)
                first=d['startup']['firstPlan']
                events=out['events'][arm][case]=dict(initial=event(r,first))
                if route=='circuit':
                    turns=pivots(r,c)
                    events['turns']=turns
                    events['cellChanges']=int(np.any(np.diff(np.floor(c[:,[0,2]]/16),axis=0)!=0,axis=1).sum())
                    events['nearEdge']=int((np.abs(c[:,[0,2]]).max(axis=1)>=500).sum())
                if case.endswith('-1'):
                    for key,x,y in WINDOWS[route]:out['windows'][arm][key]=metrics(r[x:y])
                rows.extend(r[1:])
            routes[route]=merge(rows,[boots[k] for k in cases])
            allRows.extend(rows)
            print(arm,route,routes[route]['times']['work'],routes[route]['above10'],flush=True)
        full=merge(allRows,boots.values())
        assert full['n']==64488
        if arm=='Compact':assert full['times']==ref['pooled']['times']
        out['main'][arm]=dict(boots=boots,routes=routes,pooled=full,symbols=sym,memory=mem,load=load,zeros=zeros)
        print(arm,'total',full['times']['work'],full['above10'],full['times']['select'],flush=True)
        del allRows
    if not partial:assert len(out['guard'])==len(MAIN)
    save(t/('partial.json' if partial else 'primary.json'),out)

if __name__=='__main__':evaluate(Path(sys.argv[1]).resolve(),'--partial' in sys.argv)
