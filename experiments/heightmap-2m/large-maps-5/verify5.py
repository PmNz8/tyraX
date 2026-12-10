"""Audit the measured build against a separate native validation run and the frozen C1 host witness."""
from native import D,OLD,sha,Path,sys,TAGS,SCOPES,json
from collect import META,NAMES as PREVIOUS,load,store,hashbytes,struct,np
import gzip,zlib
NAMES=PREVIOUS[:64]+'visited reuse tileReject uncertain limit bank dryTiles firstStored'.split()
assert len(NAMES)==72
def included(t,scope):
    return [t['name'] in load(D/'plan.json')['screen'],t['group']<2,t['group']==2,True][scope]
def decode(folder):
    blob=(folder/'H4.bin').read_bytes()
    assert (folder/'H4.done').read_bytes()==blob[-48:]
    a=np.frombuffer(blob,'<u4');meta=dict(zip(META,a[:44].tolist()))
    assert meta['magic']==0x35484545 and meta['columns']==72 and meta['version']==1
    assert abs(meta['cycles']/meta['bus']-2)<.01
    tail=a[-12:].tolist();assert tail[0]==0x34454e44
    rows=[]
    for r in a[300:-12].reshape(-1,72):
        t=dict(zip(NAMES,r.tolist()))
        t['under']=struct.unpack('<d',r[7:9].tobytes())[0]
        assert t['magic']==0x344c4f47 and not t['bad'] and not t['unknown']
        assert t['cpu']==sum(t[k] for k in ('choose','publish','bake','pack'))
        assert t['whole']==t['begin']+t['service']+t['end']
        assert t['service']==t['cpu']+t['copy']+t['send']+t['drain']+t['finish']
        assert t['insideWait']<=t['send'] and t['present']<=t['end'] and t['tri']<=t['limit']
        assert t['bank']==t['frame']%2
        rows.append(t)
    return meta,tail,rows,a[44:300].tolist()
def compare(folder,work,checkdir=None,restore=False):
    rec=load(folder/'build.json');short=rec['validation'];mode=rec['mode']
    meta,tail,rows,clock=decode(folder)
    assert tail[-1]==short and rec['elf']==load(folder/'run.json')['elf']
    if (folder/'H5.elf').exists():assert rec['elf']==sha(folder/'H5.elf')
    info=load(D/'ee/replay.json.gz')
    assert rec['input']==info['sha256']==sha(D/'ee/replay.bin')
    assert info['bytes']==meta['replay'] and meta['pages']==len(info['pages'])
    tapes=[t for t in info['tapes'] if included(t,rec['scope'])]
    expected=[(t,r)for t in tapes for r in t['rows'] if not r['seed']]
    assert len(rows)==len(expected)*(1 if short else 4)
    if short:
        witness=np.memmap(work/'witness.bin','u1','r')
        assert info['witness']==sha(work/'witness.bin')
        if not restore:
            dump=np.memmap(work/'boots'/folder.name/'elf/H4.check','u1','r')
            delta=bytearray()
        else:dump=np.frombuffer(gzip.decompress((folder/'check.xor.gz').read_bytes()),'u1')
        pos=0
    else:
        matches={(r['tape'],r['frame']):r for r in decode(checkdir)[2]}
    tests=[];seen={}
    for j,r in enumerate(rows):
        tape,ref=expected[j%len(expected)];i=tape['id'];f=ref['frame']
        assert (r['tape'],r['frame'],r['kind'],r['pass'])==(i,f,mode,0 if short else 1+j//len(expected))
        for x,y in [('active','published'),('ready',None),('tri','triangles'),('limit','limit')]:
            assert r[x]==(ref[y]if y else len(ref['ready'])),(i,f,x)
        if short or mode<2:
            # V and later omit materialization of invisible non-contact leaves.
            if mode<3:assert r['projected']==ref['projected']
            else:assert r['projected']<=ref['projected']
            for x,y in [('writes','blend'),('new','prepared'),('kept','kept'),('counts','counts')]:
                assert r[x]==ref[y],(i,f,x,r[x],ref[y])
        r['name']=tape['name'];r['group']=tape['group']
        key=(i,f)
        assert r['crc']==seen.setdefault(key,r['crc'])
        if not short:
            compare=matches[key]
            assert r['crc']==compare['crc'] and r['under']==compare['under'],(folder.name,key,r['crc'],compare['crc'])
            continue
        if not f or j==0 or rows[j-1]['tape']!=i:loc=tape['ref']
        n=r['active'];tri=r['tri'];sz=n*972+tri*24
        prefix=struct.pack('<6I',i,f,mode,n,tri,0)
        if not restore:
            assert prefix==dump[pos:pos+24].tobytes()
            pos+=24
        org=witness[loc:loc+sz];loc+=sz
        buf=dump[pos:pos+sz];pos+=sz
        xor=np.bitwise_xor(buf,org)
        if restore:buf=xor
        else:delta.extend(xor.tobytes())
        offset=n*972
        assert np.array_equal(buf[offset+tri*12:],org[offset+tri*12:]),(i,f,'xz')
        grids=buf[:offset].view('<f4').reshape(n,3,81)
        err=np.abs(grids-org[:offset].view('<f4').reshape(n,3,81))
        assert np.all(np.isfinite(grids))
        gy,lo,hi=map(float,err.max(axis=(0,2),initial=0))
        pad=min(float((grids[:,0]-grids[:,1]).min(initial=1)),float((grids[:,2]-grids[:,0]).min(initial=1)))
        y=buf[offset:offset+tri*12].view('<f4')
        stream=float(np.abs(y-org[offset:offset+tri*12].view('<f4')).max(initial=0))
        contact=abs(r['under']-ref['under'])
        assert min(pad,.0005-max(lo,hi))>=0,(i,f,lo,hi,pad)
        if mode!=7:assert max(gy,stream,contact)<=.0001,(i,f,gy,stream,contact)
        # Reconstruct the positions actually consumed by StaPip, including W.
        vec=np.ones((tri*3,4),'<f4')
        vec[:,1]=y;vec[:,0:3:2]=buf[offset+tri*12:].view('<i2').reshape(-1,2)
        assert zlib.crc32(vec)==r['crc'],(i,f,'positions')
        tests.append(dict(tape=i,frame=f,grid=gy,stream=stream,lo=lo,hi=hi,padding=pad,contact=contact,
                          over=int((err[:,0]>.0001).sum()),vertices=n*81,records=tri*3))
    if short:
        assert pos==len(dump)
        if not restore:(folder/'check.xor.gz').write_bytes(gzip.compress(delta,compresslevel=5,mtime=0))
    data=dict(meta=meta,tail=tail,clock=clock,rows=rows,checks=tests,build=sha(folder/'build.json'),
              reference=sha(checkdir/'build.json')if checkdir else info['witness'],words=NAMES)
    if restore:assert load(folder/'measure.json.gz')==data
    else:store(folder/'measure.json.gz',data)
    print(folder.name,len(rows),'maxY',max((q['grid']for q in tests),default=None),'over',sum(q['over']for q in tests),
          'CPU',round(np.mean([r['cpu']for r in rows])/294912,3),'heap',tail[4],flush=True)
    return data
if __name__=='__main__':
    work,out=map(Path,sys.argv[1:3])
    for spec in sys.argv[3:]:
        key,_,control=spec.partition('=')
        compare(out/key,work,out/control if control else None,(out/key/'measure.json.gz').is_file())
