"""Decode timed and minimal guests. Every counter in the raw rows is in ticks."""
from preflight import *
from trace6 import unpack,blob,MS,META,TAIL,ROW,POSE,EVENT,NONE,np
import gzip,struct,os
R=Path(os.environ.get('H7_RESULTS',D/'results')).resolve()
RES='live free arena entries boxes spare items packets'
SUMMARY='magic variant logger capacity work installs evicts denied over maxService joined joinedPeak livePeak heapPeak highStep reads bad refused late concurrent concurrentPeak'
PHASES=['engine','drive','material','grids','files','end','high','live']
def summary(path):
    raw=(path/'H7.sum').read_bytes()
    s,i=unpack(SUMMARY,raw)
    assert s['magic']==0x37534d52
    a,i=unpack('recordCycles service interval',raw,(i+7)&~7,'Q');s.update(a)
    a,i=unpack('asked moved',raw,i,'d');s.update(a)
    for k in PHASES:s[k],i=unpack(RES,raw,i)
    assert i==len(raw),(i,len(raw))
    return s
def read(folder):
    data=blob(folder,'bin')
    meta,i=unpack(META,data)
    tail,_=unpack(TAIL,blob(folder,'done'))
    s=summary(folder);extra=EVENT+' observed installed submitted'
    assert meta['magic']==0x36484545 and meta['events']==4*len(extra.split()) and tail['magic']==0x36454e44
    assert abs(meta['cycles']/meta['bus']-2)<.01
    rows=[];turn=leg=0
    if not s['capacity']:
        assert i==len(data)
        return meta,tail,rows
    for k in range(meta['prepare']+meta['frames']):
        r,i=unpack(ROW,data,i)
        pose,i=unpack(POSE,data,i,'d')
        evt,i=unpack(extra,data,i)
        assert r['k']==k and r['n']<=192 and r['count']<=192 and r['tri']<=r['cap'],(k,r)
        r.update(pose);r.update(evt)
        r['i']=k-meta['prepare'];r['ms']=((r['busHi']<<32)+r['busLo'])/147456.
        if r['i']==0 or r['legs']!=leg:turn=k;leg=r['legs']
        if meta['route']!=5 or k-turn<=33:
            for key,length in [('active',r['n']),('plan',r['count'])]:
                r[key]=np.frombuffer(data,'<u4',2*length,i).reshape(length,2);i+=8*length
            r['want']=np.frombuffer(data,'<u4',r['queued'],i);i+=4*r['queued']
        rows.append(r)
    assert i==len(data) and sum(r['service'] for r in rows[meta['prepare']:])==s['service']
    return meta,tail,rows
def quick(folder):
    m,t,rows=read(folder);s=summary(folder);n=m['frames']
    print(folder.name,'n',n,'mean',round(s['service']/MS/n,4),'over',s['over'],'peak',round(s['maxService']/MS,3),
          'reads',s['installs'],'hash',s['work'],'denied',s['denied'],'reversals',t['legs'],'heap',t['heap'],
          'log us',round(1000*s['recordCycles']/MS/(m['prepare']+n),2),flush=True)
    if s['logger']==3:print('at peak',s['live'])
if __name__=='__main__':
    for x in sys.argv[1:]:quick(Path(x))
