"""Retail disc. Extend Kestrel's training route with a powered climb and dive."""
from pathlib import Path
import argparse
import re
import sys

def run(a):
    sys.path.insert(0,str(a.kestrel/'src'))
    import dvd20
    # Keep both original catches, ground walk and takeoff. Push to the new
    # limit, look behind, let go, dive, auto-level, brake and land again.
    dvd20.LEGS=dvd20.LEGS[:8]+[(1940,'JSE'),(2060,'JH'),(2140,'J'),
                               (2690,'W'),(2790,'1'),(2810,'I'),(3030,'')]
    dvd20.verify(a.area,a.rush,a.talon,a.ini,a.image,a.tag,a.boot)
    if a.boot:return
    log=(a.area/'runs'/'disc'/a.tag/'game.log').read_text()
    steps=[{k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',line)}
           for line in log.splitlines() if line.startswith('H20 k=')]
    high=[p for p in steps if p['h']>=25590]
    assert len(high)>=3 and max(p['h'] for p in steps)<=25600
    after=[p for p in steps if p['k']>high[-1]['k']]
    assert any(p['vy']<-3300 for p in after)
    assert any(p['h']<=510 and p['v']>=3500 for p in after)
    assert after[-1]['mode']==0 and after[-1]['h']==200
    print('Ceiling samples',len(high),'from',high[0]['k'],'to',high[-1]['k'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('area','rush','talon','kestrel','ini','image'):
        p.add_argument(arg,type=lambda s:Path(s).resolve())
    p.add_argument('tag')
    p.add_argument('--boot',action='store_true')
    run(p.parse_args())
