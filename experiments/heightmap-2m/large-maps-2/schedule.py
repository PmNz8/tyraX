from common import case,CFG
def finalist(s,route='turn',**kw):
    return dict(case(s,route,steps=16,units=kw.pop('units',192),group=True,**kw),yawGuard=True)

def matrix(label):
    if label in ('collision','track'):
        for rt in ('high','descent','jitter','turn','ridge','pressure','stress','valley'):
            for s in ('hull','belt'):
                yield dict(finalist(s,rt,io='slow' if rt=='stress' else 'disc'),foot=True if label=='collision' else 'track')
        return
    if label=='descent':
        for s in ('view','axis'):yield case(s,'descent')
        for s in ('hull','belt'):yield finalist(s,'descent')
        return
    if label=='qualification':
        for rt in ('turn','ridge','lap','walk','high','pressure','stress','flat','exposure','edge','jitter',
                   'orient','start','valley','long','exchange'):
            for s in ('hull','belt'):
                yield finalist(s,rt,io='slow' if rt=='stress' else 'disc')
        for s in ('hull','belt'):
            for side in CFG['worldMetres']:yield finalist(s,'scale',r=512,size=side)
            for r in CFG['radiiMetres']:yield finalist(s,r=r)
            for io in CFG['io']:yield finalist(s,io=io)
        return
    if label=='trade':
        for s in ('hull','belt'):
            for rt in ('turn','ridge'):
                for b,g,u in ((1,0,192),(2,0,192),(1,1,192),(1,1,288),(2,1,288),(2,2,192),(2,2,384)):
                    yield finalist(s,rt,b=b,geom=g,units=u)
            for q in (324,1944):yield finalist(s,work=q)
            for l in ('sparse','mixed'):
                for rt in ('turn','ridge','start'):yield finalist(s,rt,ladder=l)
        return
    if label=='controls':
        for s in ('view','axis'):
            for b in (0,2):
                for rt in ('turn','ridge','lap','long','walk','high'):yield case(s,rt,b)
            for rt in ('pressure','stress','flat','exposure','edge','jitter','orient','valley'):
                yield case(s,rt,io='slow' if rt=='stress' else 'disc')
        for side in CFG['worldMetres']:yield case('view','scale',r=512,size=side)
        for r in CFG['radiiMetres']:yield case('view',r=r)
        for io in CFG['io']:yield case('view',io=io)
        yield case('view',b=1)
        yield case('view','exchange')
        return
    if label=='screen':
        for L in ('full','sparse','mixed'):
            for u in (40,100,144):
                yield case('cone',units=u,ladder=L)
            for serial in (True,False):
                for io in ('disc','ideal'):
                    yield case('cone',units=144,ladder=L,serial=serial,io=io)
            yield case('cone',units=144,ladder=L,steps=16)
            yield case('cone',units=144,ladder=L,route='exposure')
        for s in ('cone','whole'):
            for serial in (True,False):yield case(s,units=40,work=324,serial=serial,bias=6)
        for work in (324,972,1944):
            for s in ('full','sparse'):yield case('cone',units=144,work=work,ladder=s)
        for rt in ('turn','start'):
            for q in (1,8,16):yield case('cone',rt,units=144,steps=q,io='ideal')
        return
    if label=='focus':
        for s in ('hull','belt'):
            for u in (144,192,208):
                for rt in ('turn','ridge','orient','edge'):
                    yield case(s,rt,units=u,steps=16)
            for L in ('full','sparse','mixed'):
                for rt in ('turn','ridge'):
                    yield case(s,rt,units=192,steps=8,ladder=L)
                    yield case(s,rt,units=192,steps=16,ladder=L)
            for io in ('disc','slow'):
                for pre,pair in ((0,False),(1,False),(0,True),(1,True)):
                    yield case(s,units=192,steps=16,io=io,pre=pre,group=pair)
        return
    if label=='guard':
        for s in ('hull','belt'):
            for rt in ('turn','ridge','orient','start','exposure'):
                for steps in (16,32):
                    yield dict(case(s,rt,units=192,steps=steps,group=True),yawGuard=True)
            yield case(s,'orient',units=192,steps=16,group=True)
        return
    raise ValueError(label)
