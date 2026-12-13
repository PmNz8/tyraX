"""Repeatable controller inputs shared between treatment and camera-only control."""
# name, x, z, yaw, pitch, height above ground, forward input, steps
SHOTS=[
    ('oak',23168,14464,0,9,2,1,650),
    ('crowns',18460,4496,14,34,93,1,690),
    ('spruce',19202,1284,-6,9,6,.83,620),
    ('oaksky',23168,14464,0,32,89,1,680),
    ('shadow',11904,12672,18,16,12,.84,750),
    ('pineair',19144,1344,0,14,86,1,730),
    ('summit',16956,2932,0,1,88,1,1020),
    ('open',19449.5,13324.25,0,18,10,1,720),
    ('birch',28442,22662,3,14,15,1,690),
    ('valley',28512,22500,6,14,93,1,810),
]
TRIPS={q[0]:(98+i,q[-1]) for i,q in enumerate(SHOTS)}

def install(units,change):
    data=units['routes16.hpp'].decode()
    slots=['        {'+', '.join(map(str,q[1:-1]))+'},' for q in SHOTS]
    data=change(data,'    };\n    I t=0,warm=0;','\n'.join(slots)+'\n    };\n    I t=0,warm=0;')
    units['routes16.hpp']=data.encode()
    units['game.cpp']=change(units['game.cpp'].decode(),'if(route>97||',f'if(route>{97+len(SHOTS)}||').encode()
