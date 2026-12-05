"""Compile the same selected overlay on the host. Restore the EE view, cut and 64 leases."""
import argparse,csv,gzip,json,os,shutil,subprocess
from pathlib import Path
from trace_overlay import once,put
HERE=Path(__file__).parent

def write_host_store(overlay, out):
    out.mkdir(exist_ok=True,parents=True)
    s=(overlay/'regular_store.hpp').read_text();s=s.replace('#include <tyra>','').replace('#include <zlib.h>','').replace('#include "qdvd_pages.hpp"','')
    s=once(s,'using namespace Tyra;',"""using Word=unsigned;
struct Vec4 { float v[4]; }; using Color=Vec4;
struct StaPipBag{};struct StaPipColorBag{};
struct Pages {enum Result{Hit,Miss,Error};};
inline Word epoch=0,fakeDelay=0,fakeMisses=0,fakeFailures=0; inline bool injectOnce=false;
inline unsigned ticks(){return 1;}
inline void event(unsigned,unsigned,unsigned,unsigned,unsigned=0){}
inline struct {unsigned publications=0,retries=0;} qdvd_mailbox;
inline struct {unsigned cancels=0,denied=0,blockedRam=0,node=0,generation=0,requestFrame=0,splits=0,merges=0,cutHash=0;} current;""")
    start=s.index('    auto& s=slots[i];const auto& n=nodes[id];');end=s.index('private:',start)
    s=s[:start]+"""    auto& s=slots[i];
    if(s.id!=id || generation!=s.generation)return Pages::Error;
    if(fakeDelay && epoch-s.birth<fakeDelay){++fakeMisses;return Pages::Miss;}
    if(injectOnce){injectOnce=false;++fakeFailures;s.state=State::Failed;return Pages::Error;}
    s.state=State::Ready;return Pages::Hit;
  }
public:"""+s[end+len('private:'):]
    put(out/'host_store.hpp',s)

def run(a):
    write_host_store(a.overlay, a.out)
    snaps=json.loads(a.witness.read_text());row=next(r for r in snaps if r['frame']==a.frame)
    view=row['viewWords'];lines=[f"{row['frameState'][0][0]} {len(view)} {len(row['slots'])}",' '.join(map(str,view))]
    handles={x[0]:x[1:] for x in row['handles']}
    for i,node,mm,extent in row['slots']:lines.append(' '.join(map(str,[i,node,mm>>16,mm&65535,extent&65535,extent>>16,*handles[i]])))
    snap=a.out/'checkpoint.txt';put(snap,'\n'.join(lines)+'\n')
    env=dict(os.environ);env['PATH']=str(a.cxx.parent)+os.pathsep+env['PATH']
    exe=a.out/'host.exe'
    args=[str(a.cxx),'-std=c++20','-O2','-Wall','-I'+str(a.out),'-I'+str(a.overlay)]
    if (a.overlay/'capacity.hpp').exists():args+=['-DSTAGE3_HOST']
    if 'selectWork(' in (a.overlay/'transaction.inc').read_text():args+=['-DSTAGE3_SERVICE']
    subprocess.run(args+[str(HERE/'host_fixture.cpp'),'-o',str(exe)],check=True,env=env)
    summary={}
    for name in range(6):
        path=a.out/f'case-{name}.csv';subprocess.run([str(exe),str(a.index),str(snap),str(name),str(path)],check=True,env=env)
        rows=list(csv.DictReader(path.open()));assert len(rows)==780
        sig=[r['signature'] for r in rows];final=sig[480:600]
        summary[name]=dict(last120Distinct=len(set(final)),last120Changes=sum(x!=y for x,y in zip(final,final[1:])),
            stationaryPublications=sum(int(r['splits'])+int(r['merges']) for r in rows[:600]),
            resumePublications=sum(int(r['splits'])+int(r['merges']) for r in rows[600:]),
            maxLeaves=max(int(r['published']) for r in rows),misses=int(rows[-1]['delay']),injected=int(rows[-1]['fault']))
        with gzip.open(path.with_suffix('.csv.gz'),'wb') as f:f.write(path.read_bytes())
    (a.out/'host.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('overlay','index','witness','out','cxx'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--frame',type=int,default=1320)
    run(p.parse_args())
