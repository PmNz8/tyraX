"""Select three cold-entry sites using only the pinned elevation grid, before tuning."""
from lab12 import *
import numpy as np

def choose():
    grid = np.memmap(Path(os.environ["H2SRC"])/"gen/H2-32768.f32","<f4","r",shape=(16385,16385))
    specs = [("slope", range(19328,20097,64), range(13248,14017,64)),
             ("ridge", range(8704,10241,64), range(23040,24577,64)),
             ("border", [32608], range(6976,10369,64))]
    results = {}
    for kind, xs, zs in specs:
        candidates = []
        for x in xs:
            for z in zs:
                i,j=x//2,z//2
                h=float(grid[j,i])
                heights=[float(grid[j-v,i-u]) for u,v in [(32,0),(-32,0),(0,32),(0,-32)]]
                grade=max(abs(heights[0]-heights[1]),abs(heights[2]-heights[3]))/128
                ridge=max(min(h-heights[0],h-heights[1]),min(h-heights[2],h-heights[3]))
                score=ridge if kind=="ridge" else grade
                candidates.append((score,x,z,h,grade,ridge))
        score,x,z,h,grade,ridge=max(candidates)
        results[kind]=dict(x=x,z=z,height=h,grade64=grade,ridge64m=ridge,
            initialYaw={"slope":24,"ridge":-52,"border":175}[kind],
            use="withheld until qualification" if kind=="border" else "exploration")
    return results

if __name__=="__main__":
    data=choose()
    save(D/"sites.json",data)
    print(json.dumps(data))
