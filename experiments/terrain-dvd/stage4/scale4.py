"""Run the unchanged large-world adapter with the production Stage 4 certificate cache."""
import argparse,sys,shutil
from pathlib import Path
from compose4 import once
def main(a):
    old=Path(__file__).resolve().parents[1]/'stage3';sys.path.insert(0,str(old));import scale
    inc=a.out/'include';inc.mkdir(parents=True,exist_ok=True)
    for name in ('planner_counts.hpp','proof.inc'):shutil.copy2(a.overlay/name,inc/name)
    fixture=a.out/'adapter';fixture.mkdir(exist_ok=True)
    for name in ('host_fixture.cpp','scale_store.hpp'):shutil.copy2(old/name,fixture/name)
    s=(old/'scale_fixture.cpp').read_text()
    s=once(s,'scale::metaReads=scale::metaMiss','planner_counts::frame={};scale::metaReads=scale::metaMiss')
    s=s.replace('served,invalidated\\n','served,invalidated,proofHits,proofMisses,evictions,revisionChanges,dependencySteps\\n')
    s=once(s,"<<invalidatedCount<<'\\n';","<<invalidatedCount<<','<<planner_counts::frame.hits<<','<<planner_counts::frame.misses<<','<<planner_counts::frame.evictions<<','<<planner_counts::frame.invalidations<<','<<planner_counts::frame.steps<<'\\n';")
    (fixture/'scale_fixture.cpp').write_text(s)
    original=scale.adapters
    def adapters(args):
        d=original(args)
        h=d/'admission.inc';body=h.read_text()
        if 'inline unsigned proofOwner(' in body:
            h.write_text(once(body,'shape.owners[z*shape.width+x]','shape.ownerAt(x,z)'),encoding='utf8',newline='\n')
        return d
    scale.adapters=adapters;scale.HERE=fixture;scale.main(a)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('overlay','host','cxx','out'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
