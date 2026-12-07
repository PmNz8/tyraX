"""Extract the bounded QPF4 trailer without requiring a rich trace or GS capture."""
import argparse,csv,struct,json
from pathlib import Path
REGIONS='Plan Desired Tally Inspect FundingSearch SplitFits MergeFits Now FullSplit Assess Recover Finance Physical Acquire Gaps Copy Dependency SelectWork FinalCheck Propose Prepare'.split()
def read(path,out):
    raw=path.read_bytes();ix=raw.rindex(b'QFP4') if b'QFP4' in raw else raw.rindex(struct.pack('<I',0x34504651))
    _,rows,n,stride=struct.unpack_from('<4I',raw,ix)
    assert n==len(REGIONS) and 0<rows<=32 and stride==16+n*16
    out.mkdir(exist_ok=True,parents=True);data=[]
    for r in range(rows):
        at=ix+16+r*stride;f,dup,steps,over=struct.unpack_from('<4I',raw,at)
        for i,k in enumerate(REGIONS):
            calls,total,own,peak=struct.unpack_from('<4I',raw,at+16+i*16)
            data.append((f,k,calls,total,own,peak,dup,steps,over))
    with (out/'regions.csv').open('w',newline='') as h:
        w=csv.writer(h);w.writerow('frame region calls inclusive own maximum repeatNow dependencySteps repeatTableOverflow'.split());w.writerows(data)
    for frame in sorted({r[0] for r in data}):
        sub=[r for r in data if r[0]==frame]
        print(frame,'top own',[(r[1],r[2],r[4]) for r in sorted(sub,key=lambda r:-r[4])[:4]],'repeat',sub[0][6])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);p.add_argument('out',type=Path);a=p.parse_args();read(a.path,a.out)
