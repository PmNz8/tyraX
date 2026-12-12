"""Condensed numerical receipts for the NW and grass follow-up screens."""
from matrix17 import RESULTS,read_json,save
from build17 import HERE,sha
def keep(row,keys):
    return {k:row[k] for k in keys.split()}

def main():
    report={}
    def table(name):
        return read_json(RESULTS/'tables'/(name+'.json'))
    for tag in ('','Brief'):
        output=report['brief' if tag else 'slow']={}
        for d in ('','Far'):
            q=table('pressureProbe'+tag+d)
            output[d or 'Near']=keep(q,'first last shift location frames lod all')
        for label,g in table('pressureCost'+tag).items():
            output[label]={key:{k:keep(v,'n mean p99 peak late lost') for k,v in item.items()} if key!='meta'
                  else item for key,item in g.items()}
    retry=report['retry']={'image':keep(table('retryImages'),'shift count changes onsets pressure')}
    for label,g in table('retryCost').items():
        retry[label]={key:{k:keep(v,'n mean packMean p99 peak late lost') for k,v in item.items()} if key!='match'
                  else item for key,item in g.items()}
    report['trim']={k:[keep(v,'depth edgeToInterior') for v in levels] for k,levels in
                    table('trim17')['plain']['measurements'].items()}
    motion=report['curves']={}
    for name in ('nw-40-q1','nw-20-q1','pressure'):
        rec=table('frontier-'+name+'_10_1_3')
        motion[name]={k:dict(parameters=v['args'],changes=keep(v['changes'],'n peak over8'),
                        near=v['near']['over8'],middle=v['middle']['over8'],bias=keep(v['bias'],'mean over8'))
                        for k,v in rec.items()}
    probes=report['evidence']={}
    for arm in ('rBurst','bCheck','cCheck'):
        for p in (RESULTS/'shade17'/arm).glob('*.json'):
            frame=read_json(p)['frames']
            probes[arm+'/'+p.stem]=dict(frames=len(frame),triangles=sum(x['triangles'] for x in frame),
                maxError=max(v['maxColorError'] for v in frame),maxSeam=max(v['maxSeam'] for v in frame),
                uv=max(v['maxUV'] for v in frame),receipt=sha(p))
    arms='C17 winA rRamp rBurst winRamp rPlay bRamp bCheck winBrief bPlay cRamp cCheck winRetry grainFern grainHeath grainMoss grainFlat'
    report['pilots']={a:read_json(RESULTS/a/'build.json')['elf'] for a in arms.split()}
    save(RESULTS/'tables/selection17.json',report)
    print(len(report['evidence']),'colour proofs',len(report['pilots']),'pilot programs')
if __name__=='__main__':main()
