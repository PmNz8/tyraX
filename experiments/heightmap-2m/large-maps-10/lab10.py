"""Serial stage 10 launches and extended frame record with phase boundaries."""
from build10 import N,D
import os,sys
os.environ.setdefault('H9_RESULTS',str(D/'results'))
import lab9 as old
from lab9 import *
D=N.parent/'large-maps-10'
import time,threading,psutil
FIELDS='align terrainRelease modelRelease inflight issued clear request finishWait busyAfter terrainBags objectBags retained firstFlip reused rebuilt signature'
legacy=read
def read(folder):
    data=blob(folder,'bin')
    m,i=unpack(META,data)
    if m['events']==72:return legacy(folder)
    assert m['events']==136
    tail,_=unpack(TAIL,blob(folder,'done'))
    s=summary(folder);extra=EVENT+' observed installed submittedAt '+FIELDS
    assert m['magic']==0x36484545 and m['events']==4*len(extra.split()) and tail['magic']==0x36454e44
    assert abs(m['cycles']/m['bus']-2)<.01
    rows=[];turn=leg=0
    if not s['capacity']:
        assert i==len(data)
        return m,tail,rows
    for k in range(m['prepare']+m['frames']):
        r,i=unpack(ROW,data,i)
        for names,kind in [(POSE,'d'),(extra,'I'),(SHOT,'I'),(FS,'f'),(DS,'d')]:
            fields,i=unpack(names,data,i,kind);r.update(fields)
        assert r['k']==k and r['n']<=192 and r['count']<=192 and r['tri']<=r['cap'],(k,r)
        assert r['align']+r['terrainRelease']+r['modelRelease']==r['finish'] and not r['busyAfter']
        assert r['clear']+r['request']+r['finishWait']==r['align']
        r['i']=k-m['prepare'];r['ms']=((r['busHi']<<32)+r['busLo'])/147456.
        if r['i']==0 or r['legs']!=leg:turn=k;leg=r['legs']
        if m['route'] not in (17,18) or k-turn<=40 or k%300==0 or (not r['vx'] and r['i']>=0)or r['done']!=NONE:
            for name,size in [('active',r['n']),('plan',r['count'])]:
                r[name]=np.frombuffer(data,'<u4',2*size,i).reshape(size,2);i+=8*size
            r['want']=np.frombuffer(data,'<u4',r['queued'],i);i+=4*r['queued']
        rows.append(r)
    assert i==len(data) and sum(r['service'] for r in rows[m['prepare']:])==s['service'],(i,len(data))
    info=load(folder.parent/'build.json') if (folder.parent/'build.json').exists()else load(W/'builds'/folder.parent.name/'build.json')
    for r in rows:
        if not info.get('options',0)&128:r['retained']=0
    return m,tail,rows
old.read=read
def config(label,check=False):
    if label.startswith('reserve_'):return '20'+cfg(label.replace('reserve_','diagonal_'),check)[1:]
    return cfg(label,check)
old.cfg=config
def monitored(elf,work,image,config,timeout):
    # No operation on the emulator. One system-wide CPU sample per second.
    done=threading.Event();samples=[]
    def record():
        psutil.cpu_percent()
        while not done.wait(1):samples.append(psutil.cpu_percent())
    monitor=threading.Thread(target=record);monitor.start()
    start=time.time()
    try: run(elf,work,image,config,timeout=timeout)
    finally:
        done.set();monitor.join()
        meta=dict(start=start,finish=time.time(),systemCpuPct=samples,logical=psutil.cpu_count(),
                  memoryAvailable=psutil.virtual_memory().available)
        save(work/'host.json',meta)
old.run=monitored
def series(arm,labels):
    # Reuse the same executable for every label of an arm. Never trust a stale run.
    launch(arm,labels)
    for label in labels:
        boot=W/'runs'/arm/label;out=R/arm/label
        if (boot/'host.json').exists():shutil.copyfile(boot/'host.json',out/'host.json')
        info=load(out/'run.json')
        baseline=load(N/'results/live/speed40-1_2_1_3/run.json')
        for k in ['bios','profile','application','gs','cpu','speed']:assert info[k]==baseline[k],k
if __name__=='__main__':
    for job in sys.argv[1:]:
        arm,*labels=job.split(':')
        assert labels
        series(arm,labels)
