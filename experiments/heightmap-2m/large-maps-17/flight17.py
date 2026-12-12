"""A small, approximate exposure grid for the rider. Terrain uses the full field."""
from bake17 import BAKE,MASTER,CONFIG,sha,save
import numpy as np
import time,os,psutil

def make():
    start=time.perf_counter()
    # A probe every 128 m. For each column inspect ALL master rows.
    a=np.fromfile(MASTER,'<f4').reshape(16385,16385)[:,::64].astype(np.float64)
    slope=np.tan(np.deg2rad(CONFIG['elevation']))
    q=a-(2*slope*np.arange(16385))[:,None]
    ceiling=(np.maximum.accumulate(q[::-1],axis=0)[::-1]-q)[::64]
    visible=np.fromfile(BAKE/'field.bin','u1').reshape(16385,16385,4)[::64,::64,0].copy()
    # Lit and partial probes use six exposure levels at the surface.
    # In full shade use the remaining levels for height to the sunlight.
    codes=np.where(visible>=26,10+np.rint(visible.astype(float)/51),
                   10-np.minimum(10,np.rint(np.sqrt(ceiling*.25)))).astype('u1')
    data=np.append(codes.reshape(-1),np.uint8(15))
    raw=(data[::2]+16*data[1::2]).tobytes()
    path=BAKE/'flight.bin'
    path.write_bytes(raw)
    assert len(raw)==33025
    save(BAKE/'flight.json',dict(elapsed=time.perf_counter()-start,bytes=len(raw),sha256=sha(path),
        step=128,count=np.bincount(codes.reshape(-1)).tolist(),maxClearance=float(ceiling.max()),
        peakResident=psutil.Process(os.getpid()).memory_info().peak_wset))
    print(path,sha(path))
if __name__=='__main__':make()
