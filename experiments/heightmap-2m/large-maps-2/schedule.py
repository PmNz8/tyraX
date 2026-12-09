from common import case,CFG
def matrix(label):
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
    raise ValueError(label)
