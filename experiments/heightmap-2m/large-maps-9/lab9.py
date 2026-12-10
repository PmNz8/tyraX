"""Run one private PCSX2 at a time and decode the stage 9 streaming and frame trace."""
from build9 import D,E,OLD,SEVEN,save,sha,os,sys,subprocess,Path,shutil,json
from base8 import quality
from trace7 import summary,unpack,blob,MS,META,TAIL,ROW,POSE,EVENT,NONE,np
from guest6 import run
import gzip,re,math,itertools
R=Path(os.environ.get('H9_RESULTS',D/'results')).resolve()
W=Path(os.environ.get('H2WORK','work')).resolve()
SRC=Path(os.environ.get('H2SRC','map')).resolve()
HOST=Path(os.environ.get('H2HOST',W/'host')).resolve()
MEDIA=Path(os.environ.get('H2ISO',W/'stage9.iso')).resolve()
SHOT='actorTicks objectTicks modelSend actors decor nearby candidates submitted clip sample pose materials kindMask bytesGS animTicks parts'
FS='phase minDepth clearance baseError radius cameraRaise heading actorY nearest farthest wing drift'
DS='px pz actualHeight trip'
GAME=1001/60
def load(p):return json.loads(p.read_bytes())
def read(folder):
    data=blob(folder,'bin')
    m,i=unpack(META,data);tail,_=unpack(TAIL,blob(folder,'done'))
    s=summary(folder);extra=EVENT+' observed installed submittedAt'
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
        r['i']=k-m['prepare'];r['ms']=((r['busHi']<<32)+r['busLo'])/147456.
        if r['i']==0 or r['legs']!=leg:turn=k;leg=r['legs']
        if m['route'] not in (17,18) or k-turn<=40 or k%300==0 or (not r['vx'] and r['i']>=0):
            for name,size in [('active',r['n']),('plan',r['count'])]:
                r[name]=np.frombuffer(data,'<u4',2*size,i).reshape(size,2);i+=8*size
            r['want']=np.frombuffer(data,'<u4',r['queued'],i);i+=4*r['queued']
        rows.append(r)
    assert i==len(data) and sum(r['service'] for r in rows[m['prepare']:])==s['service'],(i,len(data))
    return m,tail,rows
def distribution(data,limit):
    x=np.array(data,dtype='f8')
    n=len(x);assert n
    bad=x>limit
    return dict(n=n,mean=float(x.mean()),p95=float(np.percentile(x,95)),p99=float(np.percentile(x,99)),
                maximum=float(x.max()),over=int(bad.sum()),pct=float(100*bad.mean()),
                streak=max([len(list(g))for k,g in itertools.groupby(bad) if k]+[0]))
def cfg(label,check=False):
    # case, policy, camera, parts, optional capture stride
    if label=='watch':return '19 7168 1 540 180 0 1 3 0 10'
    case,policy,chase,parts,*photo=label.split('_')
    name=case.split('-')[0]
    route,n,prep={'walk':(1,2450,180),'flight':(2,800,180),'start':(1,220,0),'fault':(3,430,0),
        'pressure':(4,460,180),'diagonal':(6,800,180),'speed20':(11,2593,180),'speed40':(12,1407,180),
        'pivot':(15,180,180),'blind':(16,845,180),'long20':(17,20000,180),'long40':(18,10300,180),
        'mix':(19,540,180),'peek':(19,240,180),'sweep':(12,420,180)}[name]
    return ' '.join(map(str,[route,7168,1,n,prep,23 if check else 0,chase,parts,policy,photo[0]if photo else 0]))
def collect(boot,out):
    info=load(boot/'run.json')
    lines=(boot/'emulog.txt').read_text(errors='replace').splitlines()
    keep=[x for x in lines if re.search('PCSX2 v[0-9]|Set GS CRTC configuration|H6 |H9 |Framebuffers|RendererCore3D initialized|PS2 Disc =|ELF Loading:',x)]
    out.mkdir(exist_ok=True,parents=True)
    (out/'guest.txt').write_text('\n'.join(keep)+'\n',newline='\n')
    if info['config']=='disc':
        assert not info['hostfs'] and any('H6 play frame=900' in x for x in keep) and any('actor=568' in x for x in keep)
    else:
        for name in ['H6.done','H7.sum']:shutil.copyfile(boot/'elf'/name,out/name)
        (out/'H6.cfg').write_text(info['config']+'\n',newline='\n')
        for name in ['H6.bin','H6.xyz']:
            f=boot/'elf'/name
            if f.is_file():(out/(name+'.gz')).write_bytes(gzip.compress(f.read_bytes(),compresslevel=4,mtime=0))
        m,t,rows=read(out);s=summary(out)
        n=int(next(re.search(r'H9 played=(\d+)',x)[1]for x in keep if 'H9 played='in x))
        assert n>0
        if rows:assert n==m['frames']
        save(out/'summary.json',dict(meta=m,tail=t,record=s,n=n))
        a=rows[m['prepare']:]
        print(out.name,n,'mean %.4f max %.4f'%(s['service']/MS/n,s['maxService']/MS),
              'late',sum(r['service']/MS>GAME for r in a),'over10',s['over'],'evict',s['evicts'],
              'holds',s['denied'],'distance %.2f'%s['moved'],'peak',t['heap'],
              'props',max((r['submitted']for r in a),default=0),'concurrent',s['concurrent'],flush=True)
        if m['route'] in (11,12,16,17,18) and n==int(info['config'].split()[3]):
            print('WATCHDOG',out.name,flush=True)
    save(out/'run.json',info)
def launch(arm,labels):
    build=W/'builds'/arm;elf=build/'H6.elf';info=load(build/'build.json')
    assert sha(elf)==info['elf'] and sha(MEDIA)==load(MEDIA.with_suffix('.json'))['sha256']
    for label in labels:
        boot=W/'runs'/arm/label;out=R/arm/label
        config=cfg(label,info['validation'])if label!='disc'else 'disc'
        if config=='disc':assert load(MEDIA.with_suffix('.json'))['files']['TYRAX.ELF']['sha256']==info['elf']
        if (out/'run.json').exists():
            old=load(out/'run.json');assert old['elf']==info['elf'] and old['config']==config and old['disc']==load(MEDIA.with_suffix('.json'))['sha256']
            continue
        if not (boot/'elf/H6.done').exists():run(elf,boot,MEDIA,config,timeout=500 if label.startswith('long')else 180)
        assert load(boot/'run.json')['elf']==info['elf'] and load(boot/'run.json')['config']==config
        collect(boot,out)
if __name__=='__main__':launch(sys.argv[1],sys.argv[2:])
