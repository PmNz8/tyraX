"""Compile the measured selection, admission and publication with a bounded host metadata provider."""
import argparse,csv,gzip,hashlib,json,math,os,shutil,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
from trace_overlay import put,once
from host import write_host_store
HERE=Path(__file__).parent

def adapters(a):
    d=a.out/'include';d.mkdir(parents=True,exist_ok=True)
    for name in ('regular_patterns.hpp','capacity.hpp','transaction.inc','admission.inc','topology.hpp','qcut.hpp'):
        shutil.copyfile(a.overlay/name,d/name)
    shutil.copyfile(HERE/'scale_store.hpp',d/'scale_store.hpp')
    p=d/'qcut.hpp';s=p.read_text()
    s=once(s,'struct View {','} // namespace qdvd\n#include "scale_store.hpp"\nnamespace qdvd {\nstruct View {')
    s=once(s,'bool reset(const Node* nodes','bool reset(scale::Catalog nodes')
    s=once(s,'const Node* nodes_=nullptr;','scale::Catalog nodes_{};')
    a0=s.index('    maxParentRecords_=0;');b=s.index('    state_[0]=Leaf;',a0)
    # S1/S2 no longer consult the largest parent size for an admission decision.
    s=s[:a0]+'''    state_.clear();splitQuality_.clear();desiredStamp_.clear();qualityEpoch_.clear();
    demandFrame_.clear();lastDemandEpoch_.clear();maxParentRecords_=0;
'''+s[b:]
    s=once(s,'State state_[MaxNodes]{};','scale::Table<State,4096> state_;')
    s=once(s,'bool splitQuality_[MaxNodes]{};','scale::Table<bool,4096> splitQuality_;')
    for fields in ('desiredStamp_[MaxNodes]{}, qualityEpoch_[MaxNodes]{}','demandFrame_[MaxNodes]{}, lastDemandEpoch_[MaxNodes]{}'):
        s=once(s,'uint32_t '+fields+';','scale::Table<uint32_t,4096> '+fields.replace('[MaxNodes]{}','')+';')
    put(p,s)
    p=d/'topology.hpp';s=p.read_text()
    a0=s.index('  static constexpr int width=32;');b=s.index('  template<class Visit>',a0)
    s=s[:a0]+'''  int width=32;
  scale::Table<bool,256> present;
  scale::Table<unsigned char,256> masks;
  unsigned ownerAt(int x,int z) const {
    ++scale::neighbor;
    unsigned id=0;
    for(int half=width/2;!present[id];half/=2){
      if(!half)throw std::runtime_error("uncovered cell");
      id=id*4+1+!!(x&half)+2*!!(z&half);
    }
    return id;
  }
'''+s[b:]
    s=s.replace('owners[z*width+x]','ownerAt(x,z)')
    begin=s.index('    for (int d=0;d<t.size;++d)');end=s.index('  unsigned prerequisite',begin)
    s=s[:begin]+"""    auto side=[&](int side){
      for(int d=0;d<t.size;){
        int x=side==1?t.x-1:side==2?t.x+t.size:t.x+d;
        int z=side==4?t.z-1:side==8?t.z+t.size:t.z+d;
        if(x<0 || z<0 || x>=width || z>=width)return;
        auto b=tile(ownerAt(x,z),width);
        visit(x,z,side);
        d+=side<=2?b.z+b.size-z:b.x+b.size-x;
      }
    };
    for(int dir:{1,2,4,8})side(dir);
  }
"""+s[end:]
    a0=s.index('    const auto t=tile(tx.cut.parent,width);');b=s.index('    for(unsigned i=0;i<tx.count;',a0)
    s=s[:a0]+'''    for(unsigned i=0;i<tx.cut.oldCount;++i){present.set(tx.cut.oldNodes[i],false);masks.set(tx.cut.oldNodes[i],0);}
    for(unsigned i=0;i<tx.cut.newCount;++i)present.set(tx.cut.newNodes[i],true);
'''+s[b:];put(p,s)
    p=d/'admission.inc';s=p.read_text();put(p,once(s,'shape.owners[t.z*shape.width+t.x]','shape.ownerAt(t.x,t.z)'))
    p=d/'transaction.inc';s=p.read_text();put(p,once(s,'inline Word cooldown[maxNodes]{};','inline scale::Table<unsigned,4096> cooldown;'))
    s=(a.host/'host_store.hpp').read_text()
    s=once(s,'maxNodes=1365','maxNodes=87381');s=once(s,'qdvd::Node* nodes=nullptr;','scale::Catalog nodes{};')
    s=once(s,'bool setup(qdvd::Node* ns,','bool setup(scale::Catalog ns,')
    s=once(s,'short byId[maxNodes],drawn[maxNodes];','scale::Table<int,512,-1> byId,drawn;')
    s=once(s,'std::fill_n(byId,maxNodes,-1); std::fill_n(drawn,maxNodes,-1);','byId.clear();drawn.clear();')
    s=once(s,'inline void event(unsigned,unsigned,unsigned,unsigned,unsigned=0){}',"""inline unsigned fundedCount=0,servedCount=0,invalidatedCount=0;
inline unsigned tracked=~0u;
inline void event(unsigned kind,unsigned id,unsigned,unsigned,unsigned detail=0){
  if(kind==52){if(tracked!=~0u && tracked!=id)++invalidatedCount;tracked=id;++fundedCount;}
  if(kind==53 && id==tracked){if(detail==0)++servedCount;else ++invalidatedCount;tracked=~0u;}
}""")
    put(d/'host_store.hpp',s)
    s=(HERE/'host_fixture.cpp').read_text().split('using namespace qdvd_game;')[0]
    s=once(s,'unsigned char failed[maxNodes]{};','scale::Table<unsigned char,512> failed;')
    put(d/'host_context.hpp',s)
    # Verify the complete decision and publication method bodies remained byte-identical.
    old=(a.overlay/'qcut.hpp').read_text();new=(d/'qcut.hpp').read_text()
    methods={}
    for start,end in [('  Change plan(', ' private:'),('  void evaluateDesired(', '  template <class Emit>\n  void drawNode(')]:
        lo=old[old.index(start):old.index(end,old.index(start))]
        hi=new[new.index(start):new.index(end,new.index(start))]
        assert lo==hi
        methods[start.strip()]=hashlib.sha256(lo.encode()).hexdigest()
    for name in ('capacity.hpp','regular_patterns.hpp'):
        assert (a.overlay/name).read_bytes()==(d/name).read_bytes()
    (a.out/'shared-methods.json').write_text(json.dumps(methods,indent=2))
    return d

def main(a):
    if a.host is None:
        a.host = a.out / 'host'
        write_host_store(a.overlay, a.host)
    a.out.mkdir(exist_ok=True,parents=True);d=adapters(a);exe=a.out/'scale.exe'
    env=dict(os.environ);env['PATH']=str(a.cxx.parent)+os.pathsep+env['PATH']
    subprocess.run([str(a.cxx),'-std=c++20','-O2','-DSTAGE3_HOST',*(['-DSTAGE3_SERVICE'] if 'selectWork(' in (a.overlay/'transaction.inc').read_text() else []),'-I'+str(d),str(HERE/'scale_fixture.cpp'),'-o',str(exe)],check=True,env=env)
    results=[]
    for world,radius in [(1024,512),(8192,4000),(8192,4096)]:
        for alt in (30,500):
            for delay in (0,6):
                tag=f'{world}-{radius}-{alt}-{delay}';file=a.out/(tag+'.csv')
                cmd=list(map(str,[exe,world,radius,alt,delay,file]))
                p=subprocess.run(cmd,capture_output=True,env=env,text=True)
                if p.returncode:
                    results.append(dict(case=tag,error=p.stderr,code=p.returncode));continue
                store,meta,layout,state,job,high,negative=map(int,p.stdout.split())
                rows=list(csv.DictReader(file.open()));assert len(rows)==1280
                hold=rows[1000:1120];restart=rows[1120:]
                mx=lambda k:max(int(r[k]) for r in rows)
                result=dict(case=tag,world=world,radius=radius,AGL=alt,latencyFrames=delay,frames=len(rows),
                    logicalNodes=((world//32)**2*4-1)//3,finalHoldSignatures=len({r['signature'] for r in hold}),
                    restartPublications=sum(int(r['publication']) for r in restart),publications=sum(int(r['publication']) for r in rows),
                    max={k:mx(k) for k in ('leaves','drawn','live','slots','queue','visits','metaReads','metaMiss','hashProbes','neighborTests','surface','lod0')},
                    refusalSamples={k:sum(int(r[k]) for r in rows) for k in ('slotRefusals','byteRefusals','budgetRefusals','exitRefusals')},
                    bytes=dict(store=store,metadataCache=meta,layout=layout,outstandingState=state,group=job,arena=3145728),
                    negative64RootsRefusal=negative,holdFeasible=int(rows[1119]["actionable"]),funded=int(rows[-1]["funded"]),fundedReached=int(rows[-1]["served"]),fundedCancelled=int(rows[-1]["invalidated"]),holdMinTileMetres=32*min(int(l.split()[4]) for l in Path(str(file)+".cut").read_text().splitlines()),maxOccupiedKeysAnyTable=high,controlVerifierGridBytes=(world//32)**2*4)
                results.append(result)
                with gzip.open(file.with_suffix('.csv.gz'),'wb') as h:h.write(file.read_bytes())
                if delay==0:
                    picture=Image.new('RGB',(480,480),'white');im=ImageDraw.Draw(picture);factor=480/(world//32)
                    for line in Path(str(file)+'.cut').read_text().splitlines():
                        i,m,x,z,size,dist,err=map(float,line.split())
                        depth=math.log2((world//32)/size)
                        im.rectangle((x*factor,z*factor,(x+size)*factor-1,(z+size)*factor-1),fill=(int(222-17*depth),int(238-8*depth),int(248-14*depth)),outline=(38,64,78))
                    cx=480*(-100/world+.5);cz=480*(100/world+.5);im.ellipse((cx-3,cz-3,cx+3,cz+3),fill='red')
                    picture.save(a.out/(tag+'.png'))
    (a.out/'scaling.json').write_text(json.dumps(results,indent=2));print(json.dumps([(r['case'],r.get('finalHoldSignatures'),r.get('restartPublications'),r.get('error')) for r in results]))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('overlay','cxx','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--host',type=Path,help='Reuse the store adapter from a host checkpoint run.')
    main(p.parse_args())
