"""Parse a console or PCSX2 run, verify the native stream, keep a lossless delta against the host witnesses."""
from pathlib import Path
import sys,hashlib,gzip,json,struct,shutil,re,zlib
import numpy as np
D=Path(__file__).resolve().parent
KIT=D/'ee'
NAMES='magic tape frame kind pass bad crc underLo underHi whole begin choose publish bake pack cpu copy send drain finish service end present tri writes new retained cells seams tests support dependencies desired active moving dirty origin residual discarded excess counts countCells planes kept sequences allocation heap brk stack ready tiles reads bounds attempts projected lookups packets qwords insideWait waits unknown stored rejected firstCells'.split()
NAMES+=['dry','dryFaces','dryCells','dryTiles']
META='magic version columns tapes pages replay pools planner surface grid bank tiles vertices bags renderer pipeline frame info paint node record mark tile pointers sp before initialized prepared usable brk high width height rate fov near far audit model color cycles bus initialSequence vec'.split()
ARMS=['B1','F1','C1','B1Q','B1S']
COST='whole begin choose publish bake pack cpu copy send drain finish service end present insideWait'.split()
def hashbytes(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def store(p,d):
    data=json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode()+b'\n'
    p.write_bytes(gzip.compress(data,mtime=0) if p.suffix=='.gz' else data)
def dist(items):
    a=np.asarray(items,'f8')
    return dict(n=len(a),mean=float(a.mean()),sd=float(a.std()),lo=float(a.min()),max=float(a.max()),
                **dict(zip(['median','p95','p99'],map(float,np.percentile(a,[50,95,99])))))
def decode(blob):
    a=np.frombuffer(blob,'<u4');meta=dict(zip(META,a[:44].tolist()))
    assert len(META)==44 and len(NAMES)==68 and meta['magic']==0x34484545 and meta['version']==3
    tail=a[-12:].tolist();assert tail[0]==0x34454e44
    assert abs(meta['cycles']/meta['bus']-2)<.01
    rows=[]
    for r in a[300:-12].reshape(-1,68):
        t=dict(zip(NAMES,r.tolist()));assert t['magic']==0x344c4f47
        t['under']=struct.unpack('<d',r[7:9].tobytes())[0]
        assert t['bad']==0 and t['unknown']==0 and t['packets']>0 and t['qwords']>0
        assert t['cpu']==sum(t[k] for k in ('choose','publish','bake','pack'))
        assert t['whole']==t['begin']+t['service']+t['end']
        assert t['service']==t['cpu']+t['copy']+t['send']+t['drain']+t['finish']
        assert t['insideWait']<=t['send'] and t['present']<=t['end']
        assert t['dryFaces']==t['tri'] and t['dryTiles']==t['tiles'] and t['dryCells']==t['cells']
        rows.append(t)
    return meta,tail,rows,a[44:300].tolist()
def oracle(ref,r):
    tag=f"{r['tape']}_{r['frame']}"
    return b''.join([struct.pack('<6I',*[r[k]for k in ('tape','frame','kind','active','tri','bad')]),
                     *(ref[tag+'_'+name].tobytes()for name in ['grid','y','xz'])])
def audit(guest,rows,tapes,delta=False):
    pos=0;patch=[];tests=[];recovered=[]
    with np.load(KIT/'witness.npz') as ref:
        for r in rows:
            if r['pass']:continue
            i,f,k,n,s,bad=[r[h] for h in ('tape','frame','kind','active','tri','bad')]
            original=oracle(ref,r)
            buf=guest[pos:pos+len(original)];pos+=len(buf)
            x=np.bitwise_xor(np.frombuffer(buf,'u1'),np.frombuffer(original,'u1')).tobytes()
            if delta:buf=x
            else:patch.append(x)
            recovered.append(buf)
            at=24+972*n
            assert buf[:24]==original[:24] and buf[at+12*s:]==original[at+12*s:]
            grids=np.frombuffer(buf,'<f4',n*243,24).reshape(n,3,81)
            diff=np.abs(grids-np.frombuffer(original,'<f4',n*243,24).reshape(n,3,81))
            err,blo,bhi=map(float,diff.max(axis=(0,2),initial=0))
            heights=np.frombuffer(buf,'<f4',s*3,at)
            out=float(np.abs(heights-np.frombuffer(original,'<f4',s*3,at)).max(initial=0))
            below=float((grids[:,0]-grids[:,1]).min(initial=1))
            above=float((grids[:,2]-grids[:,0]).min(initial=1))
            assert min(below,above)>=0 and max(blo,bhi)<=.0005
            source=next(t for t in tapes[i]['rows'] if t['frame']==f)
            gap=abs(r['under']-source['under'])
            if k!=4:assert max(err,out,gap)<=.0001,(i,k,f,err,out,gap)
            tests.append(dict(tape=i,frame=f,arm=ARMS[k],grid=err,lo=blo,hi=bhi,minimumPadding=min(above,below),
                              gridOver=int((diff[:,0]>.0001).sum()),under=gap,y=out,vertices=n*81,records=s*3))
    assert pos==len(guest)
    return tests,b''.join(patch),hashbytes(b''.join(recovered))
def process(source,dst,emulated,verify=False):
    blob=(source/'H4.bin').read_bytes()
    assert not (source/'H4.fail').exists() and (source/'H4.done').read_bytes()==blob[-48:], 'Missing or mismatched completion record'
    meta,tail,rows,over=decode(blob)
    tapes=load(KIT/'replay.json.gz')['tapes']
    assert meta['replay']==(KIT/'replay.bin').stat().st_size
    seen={};work={}
    for t in rows:
        k=t['kind'];f=t['frame'];i=t['tape'];mark=i,k,f
        t['name']=tapes[i]['name'];t['arm']=ARMS[k]
        ref=next(r for r in tapes[i]['rows'] if r['frame']==f and not r['seed'])
        assert t['tri']==ref['triangles'] and t['active']==ref['published'] and t['ready']==len(ref['ready'])
        assert t['writes']==ref['blend'] and t['new']==ref['prepared']
        assert t['crc']==seen.setdefault(mark,t['crc'])
        same=[t[v]for v in ('cells','tri','writes','new','active','moving','origin','residual','tests','seams','planes','discarded')]
        assert same==work.setdefault((i,f),same)
    expected={(q['id'],k,f) for q in tapes for f in range(q['first'],q['first']+q['n'])
              for k in ([0,3,4] if q['arm']=='B1' else [ARMS.index(q['arm'])])}
    assert set(seen)==expected
    for p in ([0] if tail[-1] else range(5)):
        assert sorted((t['tape'],t['kind'],t['frame']) for t in rows if t['pass']==p)==sorted(expected)
    guest=gzip.decompress((source/'check.xor.gz').read_bytes()) if verify else (source/'H4.check').read_bytes()
    checks,patch,digest=audit(guest,rows,tapes,verify)
    print('validated',len(rows),'rows',len(checks),'witnesses',digest)
    if verify:
        saved=load(source/'measure.json.gz')
        assert saved['checkHash']==digest and saved['checks']==checks and saved['rows']==rows
        assert saved['meta']==meta and saved['tail']==tail and saved['clock']==over
        return
    dst.mkdir(exist_ok=True,parents=True)
    (dst/'check.xor.gz').write_bytes(gzip.compress(patch,mtime=0))
    shutil.copyfile(source/'H4.bin',dst/'H4.bin');shutil.copyfile(source/'H4.done',dst/'H4.done')
    if emulated:
        run=load(source.parent/'run.json')
        assert run['elf']==hashbytes((KIT/'H4.elf').read_bytes())
        log=(source.parent/'emulog.txt').read_text(errors='replace').splitlines()
        assert any('H4 completed' in s for s in log)
        lines=[s for s in log if re.search(r'PCSX2 v\d|Set GS CRTC configuration|StaPip|H4 (completed|mismatch)|Framebuffers|RendererCore3D initialized',s)]
        (dst/'guest.txt').write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
        store(dst/'run.json',run)
    report=dict(meta=meta,tail=tail,rows=rows,clock=over,checks=checks,checkHash=digest,emulated=emulated,cases={},
                units='COP0 Count ticks',binaryOrder=NAMES,metaOrder=META)
    if not tail[-1]:
        for arm in ARMS:
            for case in ['all','nonboot']+list(dict.fromkeys(t['name']for t in rows)):
                group=[t for t in rows if t['arm']==arm and t['pass']>=2 and
                       (case=='all' or (case=='nonboot' and t['name']!='boot') or case==t['name'])]
                report['cases'][arm+'-'+case]={k:dist([r[k] for r in group])for k in COST+NAMES[23:]}
    store(dst/'measure.json.gz',report)
if __name__=='__main__':
    args=sys.argv[1:]
    if args[0]=='verify':process(Path(args[1]),None,True,True)
    else:
        assert args[0] in ('console','emulator')
        process(Path(args[1]),Path(args[2]),args[0]=='emulator')
