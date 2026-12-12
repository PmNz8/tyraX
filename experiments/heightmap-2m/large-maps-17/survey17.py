"""Evaluate the sun on a 16 m reconnaissance grid and check every physical height page.
The last axis of the height field is X. World distances are in metres.
"""
from pathlib import Path
import numpy as np, json, os, math
d=Path(os.environ['H2SRC'])
h=np.memmap(d/'gen/H2-32768.f32','<f4','r',shape=(16385,16385))
sample=16
grid=h[::sample//2,::sample//2].copy()
world=json.loads((Path(os.environ['H17_BASE'])/'results/catalogues/anchored.json').read_text())
dz,dx=np.gradient(grid,sample)
norm=1/np.sqrt(1+dx**2+dz**2)
towns=np.array([[g['box'][2]/sample,g['box'][0]/sample] for g in world['groups']]).round().astype(int).T
sights=(slice(12100//sample,14400//sample),slice(19000//sample,22200//sample))
def shade(sx,sz,alt):
    horizontal=not sz
    m=grid.copy() if sz else grid.T.copy()
    if not sz:sx,sz=sz,sx
    if sz>0:m=m[::-1]
    a=slice(None,-sx if sx>0 else None) if sx>=0 else slice(-sx,None)
    b=slice(sx if sx>0 else None,None) if sx>=0 else slice(None,sx)
    vertical=sample*math.tan(math.radians(alt))*math.hypot(sx,sz)
    for i in range(1,len(m)):np.maximum(m[i,a],m[i-1,b]-vertical,out=m[i,a])
    if sz>0:m=m[::-1]
    return (m.T if horizontal else m)-grid
rows=[]
for origX,origZ in [(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)]:
 for alt in (18,23,28):
    shadow=shade(origX,origZ,alt)>0.05
    angle=math.radians(alt)
    direct=norm*(np.sin(angle)-np.cos(angle)*(dx*origX+dz*origZ)/math.hypot(origX,origZ))
    cast=shadow&(direct>0.15)
    out=[100*x.mean() for x in (shadow,cast,shadow[sights],cast[sights],shadow[tuple(towns)],(direct[sights]>.6)&~shadow[sights])]
    print(origX,origZ,alt,' '.join('%.1f'%n for n in out))
    rows.append(dict(sun=[origX,origZ],elevation=alt,shadowPct=out[0],castOnFacingPct=out[1],villageRegionPct=out[2],villageCastPct=out[3],coveredCentresPct=out[4],brightPct=out[5]))
Path(os.environ['H17_BAKE'],'sunSurvey.json').write_text(json.dumps(rows,indent=2))
from pathlib import Path

d=Path(os.environ['H2SRC'])
f=np.memmap(d/'pages64.bin','<f4','r').reshape(-1,4240)
h=np.memmap(d/'gen/H2-32768.f32','<f4','r',shape=(16385,16385))
p=0;summary=[]
for lv in range(7):
 n=256>>lv; step=1<<lv; stats=[]
 for r in range(n):
  pages=f[p:p+n,4:4+4225].reshape((n,65,65))
  whole=h[r*64*step:r*64*step+65*step:step,::step]
  assert np.array_equal(whole[:,:-1],pages[:,:,:64].transpose(1,0,2).reshape(65,-1)) and np.array_equal(whole[:,64::64],pages[:,:,64].T)
  top=(pages.view('u4')>>24).astype('u1').reshape((n,4225))
  for i,q in enumerate(top):
   cnt=np.bincount(q)
   distinct=(cnt>0).sum()
   different=(q[1:]!=q[:-1]).sum()
   stats.append([int(distinct),int(different),int(len(q)-np.sort(cnt)[-4:].sum()),int(len(q)-np.sort(cnt)[-2:].sum())])
  p+=n
 a=np.array(stats);rec={'level':lv,'q':np.percentile(a,[50,90,99,100],axis=0).tolist(),
 'over700':int((a[:,1]>700).sum()),'over1000':int((a[:,1]>1000).sum()),'over4':int((a[:,0]>4).sum()),'fourCodesOver220':int((a[:,2]>220).sum())}
 print(rec,flush=True);summary.append(rec)
assert p==len(f)
Path(os.environ['H17_BAKE'],'entropy.json').write_text(json.dumps(summary,indent=2))
