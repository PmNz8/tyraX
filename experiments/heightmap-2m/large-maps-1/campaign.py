from bench import case,CFG
def matrix(name):
    if name=='probe':
        for p in (32,64):
            for io in ('ideal','disc','slow'):yield case('axis',p,io)
            for i in (1,2):yield case('axis',p,t=i,b=i)
        for s in ('square','view','axis'):
            for r in (512,4096):
                for i in (0,2):yield case(s,64,r=r,t=i,b=i,route='exposure')
            for size in CFG['worldMetres']:
                yield case(s,64,r=512,route='scale',w=size)
        return
    if name=='full':
        for s in ('view','axis'):
            for i in range(3):
                for r in CFG['radiiMetres']:yield case(s,64,r=r,t=i,b=i)
                for route in ('lap','ridge','high'):
                    yield case(s,64,t=i,b=i,route=route)
            for io in ('fast','ideal','slow'):
                for i in (0,2):yield case(s,64,io,t=i,b=i)
            for t,b in ((1,0),(2,1),(2,2),(2,3)):yield case(s,32,t=t,b=b)
            yield case(s,64,t=2,b=3)
            for route in ('jitter','walk','pressure','edge','flat'):
                for i in (0,2):yield case(s,64,t=i,b=i,route=route)
            yield case(s,64,'slow',route='stress')
            yield case(s,32,'slow',t=2,b=2,route='lap')
            yield case(s,64,'slow',t=2,b=2,route='lap')
            yield case(s,32,t=2,b=1,route='stress')
            yield case(s,64,t=2,b=2,route='pressure',r=512)
        return
    if name=='distance':
        for s in ('view','axis'):
            for i in (0,2):yield case(s,64,t=i,b=i,route='long')
        return
    if name=='guard':
        for s in ('view','axis'):
            for i in (0,2):
                for route in ('jitter','turn','ridge','lap'):
                    yield dict(case(s,64,t=i,b=i,route=route),guard=True)
        return
    raise ValueError(name)
