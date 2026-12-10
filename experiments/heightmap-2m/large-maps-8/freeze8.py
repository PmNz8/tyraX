"""Freeze successive published cuts. Only map keys, transforms and cuts enter the ELF."""
from base8 import *
import struct,shutil
import build7
from metrics7 import stats
F='bake pack begin uv send drain finish tri kept xyz stq seq vertices changed cells leaves extra packets qwords wait tested'.split()
cases=[('flight-1',450),('pressure',310),('traverse-1',115)]
def tape():
    data=bytearray(4)
    samples=[]
    for name,limit in cases:
        m,_,rows=read(SEVEN/'results/final'/name)
        prev={}
        for r in rows[:m['prepare']+limit]:
            a=dict(r['active'].tolist())
            changed=sum(v!=prev[k] for k,v in a.items()if k in prev)
            samples.append(dict(route=name,i=r['i'],tri=r['tri'],changed=changed,new=r['new'],install=r['done']!=NONE))
            prev=a
            data+=struct.pack('<5d8I',*(r[k]for k in 'x z eye yaw pitch cap n count done hash tri kept'.split()),int(r['k']==0))
            data+=r['active'].tobytes()+r['plan'].tobytes()
    struct.pack_into('<I',data,0,len(samples))
    (R/'cuts.bin').write_bytes(data)
    save(R/'cuts.json',dict(sha256=build7.native.sha(R/'cuts.bin'),cuts=len(samples),cases=cases,
        sources={name:build7.native.sha(SEVEN/'results/final'/name/'H6.bin.gz') for name,_ in cases}))
    return samples
def execute(work,image,arm):
    path=D/'builds'/arm;elf=path/'H6.elf';target=R/'frozen'/arm
    assert build7.native.sha(elf)==json.loads((path/'build.json').read_bytes())['elf']
    assert base.sha(image)==json.loads(image.with_suffix('.json').read_bytes())['sha256']
    trial=work/arm
    if not (trial/'elf/H6.done').exists():runner.run(elf,trial,image,'frozen',timeout=300)
    target.mkdir(exist_ok=True,parents=True)
    for name in ['H6.done','H6.bin']:shutil.copyfile(trial/'elf'/name,target/name)
    shutil.copyfile(trial/'run.json',target/'run.json')
    print(arm,result(arm).shape,flush=True)
def result(arm):
    return np.fromfile(R/'frozen'/arm/'H6.bin','<u4').reshape(-1,len(F))
def report(arms):
    samples=tape()
    out={}
    original=result(arms[0])
    def mask(fn):return np.array([fn(x)for x in samples])
    cohorts=dict(all=mask(lambda x:True),dense=mask(lambda x:x['tri']>=4700 and x['new']==0 and x['changed']<=8),
        moving=mask(lambda x:x['new']==0 and x['changed']>=30),creating=mask(lambda x:x['new']>=4),
        arrival=mask(lambda x:x['install'] and x['new']>0),peak=mask(lambda x:x['route']=='pressure' and x['i']==264))
    for arm in arms:
        a=result(arm)
        assert len(a)==len(samples)
        for k in ['tri','kept','xyz','stq']:assert np.array_equal(a[:,F.index(k)],original[:,F.index(k)]),(arm,k)
        out[arm]={}
        for name,keep in cohorts.items():
            z=a[keep]
            values={k:float(z[:,i].mean()/(MS if i<7 or k=='wait' else 1))for i,k in enumerate(F) if k not in ('xyz','stq')}
            subtotal=z[:,:7].sum(1)/MS
            out[arm][name]=dict(means=values,subtotal=stats([subtotal.tolist()]))
            print(arm,name,len(z),*[round(values[k],4)for k in ['bake','pack','send','finish']],round(subtotal.mean(),4))
    save(R/'frozen/costs.json',out)
if __name__=='__main__':
    args=sys.argv[2:]
    if sys.argv[1]=='make':tape()
    elif sys.argv[1]=='report':report(args)
    else:
        for arm in args[2:]:execute(Path(args[0]).resolve(),Path(args[1]).resolve(),arm)
