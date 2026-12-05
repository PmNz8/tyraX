"""Measure real GS coverage, in-flight state, ready controls and the matched cache window."""
import argparse,csv,gzip,inspect,json,sys
from pathlib import Path
from decode import read
BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'regular'),str(BASE/'stage2study')]
def film(a):
    from film import decode
    from scene_horizon import main
    path=a.work/'film/S3b';shots=path/'pictures'
    for arm in ('legacy','central'):
        decode(argparse.Namespace(case=path/('strip-GS-'+arm),out=shots))
    # Auxiliary radial experiments already exist in Stage 2. Run just the original
    # scene and actual-GS measurements on the seven captured Stage 3 cameras.
    s=inspect.getsource(main)
    stop=s.index("    doc=['# Visible ground")
    scope=dict(main.__globals__);exec(compile(s[:stop],'selected_GS_comparisons','exec'),scope)
    scope['main'](argparse.Namespace(bundle=a.stage1,helpers=a.helpers,pack=a.pack,
              actual=path/'no-radius-survey',flight=shots,output=path/'coverage'))
def controls(a):
    for v in a.arms:
        out=a.work/'extra'/v;result={}
        for kind in (('ready','cold','fault') if v in ('S2b','S3b') else ('ready','cold')):
            rr=out/kind;n,ev,masks=read(rr)
            with gzip.open(rr/'guest/frames.csv.gz','rt') as h:rows=list(csv.DictReader(h))
            def at(r):
                return {k:int(val) for k,val in r.items() if k in ('q_ready','q_queue','q_liveBytes','q_retiredBytes','q_bags','q_splits','q_merges','q_geometryDone','q_realReads','q_crcErrors','q_ioErrors','q_failed','q_readBytes','q_cacheHits','q_error')}
            first=next((i for i,r in enumerate(rows) if int(r['q_splits'])+int(r['q_merges'])),None)
            result[kind]=dict(frames=n,start=at(rows[0]),firstPublication=first,firstPublicationCounters=None if first is None else at(rows[first]),
              maxLive=max(int(r['q_liveBytes']) for r in rows),maxQueue=max(int(r['q_queue']) for r in rows),sum={k:sum(int(r[k]) for r in rows) for k in at(rows[0])},config=(rr/'QTEST.CFG').read_text().strip(),
              firstGroup=[e for e in ev.get(first,[]) if e[0] in (1,2,3,4,5,6,9,10)][:40])
            if kind=='fault':
                from collections import Counter
                result[kind]['eventCounts']=dict(Counter(e[0] for events in ev.values() for e in events))
                result[kind]['crcFailures']=[[f,e[1]] for f,es in ev.items() for e in es if e[0]==7]
                result[kind]['failedOpticalCompletions']=sum(e[0]==9 and e[4]==0 for es in ev.values() for e in es)
                assert result[kind]['crcFailures'] and result[kind]['failedOpticalCompletions']
                result[kind]['crcRecovery']=[]
                for frame,node in result[kind]['crcFailures']:
                    nextEvent=lambda tag:next((f for f in range(frame,n) for e in ev[f] if e[0]==tag and e[1]==node),None)
                    result[kind]['crcRecovery'].append(dict(node=node,failure=frame,ready=nextEvent(3),publication=nextEvent(4),firstDraw=nextEvent(5)))
            from audit_stream import analyze
            analyze(rr,BASE/'regular/regular_patterns.hpp')
        (out/'controls.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    sys.path.insert(0,str(BASE/'stage2runtime'))
    p=argparse.ArgumentParser();p.add_argument('action',choices=['film','controls'])
    for k in ('work','stage1','pack','helpers'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--arms',nargs='+',choices=['Q2','S1c','S2b','S3b'],default=['S2b','S3b'])
    a=p.parse_args();(film if a.action=='film' else controls)(a)
