"""Exercise legal and rejected publication proposals against the independent owner grid."""
import argparse
import json
from pathlib import Path
import random
from cut_oracle import Oracle
from validate import Package


def run(folder,steps):
    p=Package((folder/'QINDEX.BIN').read_bytes(),(folder/'QGEOM.BIN').read_bytes());o=Oracle(p)
    rng=random.Random(274137+p.n);world=p.rect
    # Embed the local two-level window around the steep source cell in a uniform frontier.
    # Flatten the rest of the map at one finer level than the window root; this supports
    # every two-level configuration and forces its true outside masks to be checked.
    x,z=244,158
    roots=[i for i,(X,Z,w,d) in enumerate(world) if d==2]
    region=next(i for i in roots if world[i][0]<=x<world[i][0]+world[i][2] and world[i][1]<=z<world[i][1]+world[i][2])
    outside=set(k for i in roots if i!=region for k in range(4*i+1,4*i+5))
    o.masks(outside|{region});variants=set()
    for bits in range(16):
        local=set()
        for q,i in enumerate(range(4*region+1,4*region+5)):
            if bits&(1<<q):local.update(range(4*i+1,4*i+5))
            else:local.add(i)
        masks=o.masks(outside|local)
        variants.update(masks.values())
    cut={0};splits=merges=rejected=multichange=0
    for _ in range(steps):
        owner=o.owner(cut);old=o.masks(cut)
        if (len(cut)<35 and rng.random()<.57) or len(cut)==1:
            parents=sorted(i for i in cut if 4*i+1<len(world))
            if not parents:continue
            i=rng.choice(parents);new=o.closure(cut,i,owner)
            next_masks=o.masks(new)
            if len(new)>64:rejected+=1;continue
            splits+=1
        else:
            parents=sorted({(i-1)//4 for i in cut if i and all(k in cut for k in range(4*((i-1)//4)+1,4*((i-1)//4)+5))})
            if not parents:continue
            i=rng.choice(parents);new=(cut-set(range(4*i+1,4*i+5)))|{i}
            try:next_masks=o.masks(new)
            except ValueError:rejected+=1;continue
            merges+=1
        multichange+=sum(old[k]!=next_masks[k] for k in cut&new)>=2
        variants.update(next_masks.values());cut=new
    # A parent and its children together overlap. Removing one child leaves a hole.
    for bad in ({0,1},{1,2,3}):
        try:o.masks(bad)
        except ValueError:continue
        raise AssertionError('illegal cut passed')
    # Negative historical gap magnitudes injected separately into an otherwise exact seam.
    probes={}
    a=p.grids[1][:,-1].astype(float);b=p.grids[2][:,0].astype(float)
    assert (a==b).all()
    for dx in (.925,1.914846):
        bad=b.copy();bad[len(b)//2]+=dx
        measured=max(abs(a-bad));assert measured>1e-4;probes[str(dx)]=measured
    return dict(seed=274137+p.n,steepCell=[x,z],localRegionID=region,localCuts=17,
                proposedSteps=steps,acceptedSplits=splits,acceptedMerges=merges,
                refused=rejected,changesReplacingTwoOrMoreNeighborMasks=multichange,
                observedMasks=sorted(variants),illegalCoverageControls=2,syntheticGapControlsM=probes)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--steps',type=int,default=2000)
    a=p.parse_args();v=run(a.folder,a.steps);(a.folder/'cut-tests.json').write_text(json.dumps(v,indent=2)+'\n');print(v)

