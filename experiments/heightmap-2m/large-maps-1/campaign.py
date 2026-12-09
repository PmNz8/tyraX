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
    raise ValueError(name)
