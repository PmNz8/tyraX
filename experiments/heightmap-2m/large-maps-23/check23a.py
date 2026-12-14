"""Short optical comparison. Use the original release's diagnostic ELF as Old."""
from pathlib import Path
import sys
import argparse
p=argparse.ArgumentParser(description=__doc__)
for k in ('project','area','ini','image'):
    p.add_argument(k,type=lambda x:Path(x).resolve())
p.add_argument('arm')
p.add_argument('routes',nargs='+')
args=p.parse_args()
root=args.project
rush=root/'Etap18/Wydanie'
sys.path[:0]=[str(root/'Etap19/Wydanie/src'),str(root/'Etap20/Wydanie_Kamera/src')]
import fly19, campaign20 as controls
fly19.NAME=next((args.area/'build'/args.arm).glob('TyraX*.elf')).stem
runtime=fly19.runtime
def unattended(*args):
    exe,data=runtime(*args)
    path=data/'PCSX2/inis/PCSX2.ini'
    cfg=fly19.cfg()
    cfg.read(path,encoding='utf-8-sig')
    cfg['Hotkeys'].update(TogglePause='',OpenPauseMenu='')
    cfg['SPU2/Output']['Backend']='Null'
    with path.open('w',encoding='utf-8') as file:
        cfg.write(file)
    return exe,data
fly19.runtime=unattended
def fly(key,legs,**opts):
    if (args.area/'runs'/args.arm/key/'H6.done').exists():return
    cfg=f'29 7168 1 {controls.duration(legs)+110} 0 0 1 3 10 0'
    fly19.run(args.area,rush,args.ini,args.arm,key,cfg,controls.script(legs,**opts),args.image)
for name in args.routes:
    if name=='session':
        fly(name,[(145,)],x=17665.399,z=11263.784,yaw=-220.02,height=242.518,speed=30.25)
    elif name=='approach':
        # Start 25 m behind the captured point, outside the 0.4 s horizon.
        from math import cos,sin,radians
        angle=radians(-220.02)
        fly(name,[(160,)],x=17665.399-25*cos(angle),z=11263.784-25*sin(angle),
            yaw=-220.02,height=242.518,speed=32)
    elif name=='corners':
        for h in (256,128,5):
            for sx,sz,yaw in ((-1,1,135),(1,-1,-45),(-1,-1,-135),(1,1,45)):
                fly(f'cross{h}_{yaw}',[(84,1)],x=17664-sx*10.4,z=11264-sz*9.2,yaw=yaw,height=h,speed=40)
    elif name=='look':
        fly(name,[(16,),(275,0,0,0,1),(390,),(190,0,0,0,-.5),
                  (55,),(84,0,0,0,1),(320,),(255,0,0,0,-1),(345,)])
    elif name=='turn':
        fly(name,[(250,1),(150,1,1),(177,1,-1),(136,1,1),(172,1,-1),(224,1)],
            x=17632,z=11212,yaw=54,height=244,speed=40)
    else:
        folder=root/'Etap23/runs/Trace'/name
        if (args.area/'runs'/args.arm/name/'H6.done').exists():continue
        fly19.run(args.area,rush,args.ini,args.arm,name,(folder/'H6.cfg').read_text().strip(),
            (folder/'T19.cfg').read_text().strip() if (folder/'T19.cfg').exists() else '',args.image)
