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
    ('marketspin',20593,13204,39,12,8,.35,1020),   # 108
    ('downspin',20584,13206,151,46,87,.43,1020),
    ('oakland',23040,14463.75,0,24,64,1,1350),
    ('warpturn',19162,13228,14,9,10,1,870),
    ('oak20',23036,14467,1,11,15,1,1240),
    ('oak40',23036,14467,1,11,15,1,1240),
    ('meadow',24164,7552,4,10,2,1,830),
    ('talus',6016,4476,90,17,18,.54,750),
    ('treeline',8045,14720,15,7,9,.70,790),
    ('frost',16256,13892,84,17,16,.47,795),
    ('hillfort',21347,13267,-11,15,11,1,980),
    ('firtwist',18560,4479,9,35,17,.4,938),
    ('secturn',23039.875,14335.875,46,12,12,1,980),
    ('thorn',19156,13226,14,16,2,1,1090),
    ('pineview',18320,4464,8,1,7,.35,900),
    ('flight',19144,4866,9,12,96,1,1183),
    ('roundwood',23168,14464,0,14,17,0,9020),        # 124
    ('glade',29331,18691,0,11,2,1,830),
    ('field',26059,3651,4,9,2,1,880),
    ('emerald',27779,21818,40,13,94,0,380),
    ('deep',6019,7502,73,11,94,0,380),
    ('beyond',28066,22445,24,8,94,0,380),
    ('gorge',24894,10805,-60,2,94,0,380),
    ('horns',10659,15392,52,-6,94,0,380),
    ('rift',15272,16782,-34,-2,94,0,380),
    ('east',11671,15701,77,-7,94,0,380),
    ('spine',16956,2932,0,1,88,0,380),
    ('icewalk',3876,9580,0,5,14,1,590),
    ('ridge',15942,15496,65,-3,94,0,380),
    ('surge',27779,21818,40,13,94,1,1420),
    ('runnel',15272,16782,-34,-2,94,1,940),
    ('thicket',7606,10788,0,9,2,1,990),              # 139
    ('tangle',23698,11460,0,8,2,1,770),
    ('moss',26061,13308,0,16,2,1,920),
    ('shale',17052,5892,0,12,2,1,640),
    ('scarp',32397,21312,0,16,2,1,680),
    ('cedar',28775,22704,0,17,2,1,780),
]
TRIPS={q[0]:(98+i,q[-1]) for i,q in enumerate(SHOTS)}

def install(units,change):
    data=units['routes16.hpp'].decode()
    slots=['        {'+', '.join(map(str,q[1:-1]))+'},' for q in SHOTS]
    data=change(data,'    };\n    I t=0,warm=0;','\n'.join(slots)+'\n    };\n    I t=0,warm=0;')
    data=change(data,'        p.legs=k/90;p.drive(dt,f,0,turn,look,toggle,false,true,rise);','''        bool fastChange=false;
        if(route==108||route==109||route==119){
            turn=k<220?1.:k<515?-1.:k<733?1.:0;
            if(route==109)look=k<139?.113:k<435?-.134:k<684?.086:0;
            f=k<123||k>=472?.49:0.;
        }else if(route==110){
            rise=k<188?-1:0;toggle=k==193||k==684;
            if(k>=699&&k<958)rise=1;
            f=k<196?.82:k<657?1.:k<785?.26:.95;
            look=k<213?-.053:k>=730&&k<990?.079:0;
            turn=k>=257&&k<384?.25:k>=451&&k<601?-.21:0;
        }else if(route==111){
            // The pad adds the stick and digital horizontal inputs.
            turn=k<84||(k>=296&&k<405)?1.86:k>=112&&k<259?-1.86:0;
        }else if(route==112)fastChange=k==0;
        else if(route==118){
            turn=k>=192&&k<375?.39:k>=474&&k<690?-.5:0;
            rise=k>=250&&k<427?1:0;
        }else if(route==120){
            f=(k/112)%2==0?1.:-1.;
            turn=(k/105)%2==0?.79:-.79;
        }else if(route==121){
            turn=k>=184&&k<318?.78:k>=478&&k<623?-.73:0.;
        }else if(route>=139&&route<=144){
            turn=k<75?0.:k<288?1.:k<519?-1.:.17;
            f=k<72?1.:k<=434?.09:.96;
        }else if(route==124){
            // Two equal sticks and 2800 m each way. Allow time to reveal
            // before leaving, to admit new pages and to settle after return.
            f=k<240?0.:k<4440?1.:k<4500?0.:k<8700?-1.:0.;
        }
        p.legs=k/90;p.drive(dt,f,0,turn,look,toggle,fastChange,true,rise);''')
    units['routes16.hpp']=data.encode()
    units['game.cpp']=change(units['game.cpp'].decode(),'if(route>97||',f'if(route>{97+len(SHOTS)}||').encode()
