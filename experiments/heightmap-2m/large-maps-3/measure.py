"""Independent, untimed observations of the geometric cut and expanded bank."""
from runtime3 import *
from proof import Raster
from parity import grid_check
from causes import classify
class Inspection:
    def __init__(self,work):
        self.prev=None;self.sky=None
        self.raster=Raster(work/'control')
        self.lib=C.CDLL(str(work/'n1/motion.dll'))
        self.lib.displacement.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_void_p,C.c_void_p]
    def see(self,obs,sim,p,t,n=48):
        h,v,img=obs.assess(sim.draw,p,sim.cfg['radius'],sim.domain,sim.media.cache,n)
        stream=self.raster.check(sim,p,img)
        assert not(stream['missing'] or stream['extra']),(p,stream)
        assert abs(h['underError']-t['gap'])<=.001
        t.update({k:h[k]for k in ('hits','credit','native','near','data','missing','extra','incomplete','tooCoarse',
            'built','settled','missingData','delay','badY','edgeMax','edgePoints','ratio','history')})
        t.update({'stream'+k:value for k,value in stream.items()})
        for name,a in v.items():
            t[name+'Max']=float(np.max(a,initial=0))
            t[name+'Sum']=float(np.sum(a))
            t[name+'N']=len(a)
            if len(a):t[name+'P95']=float(np.partition(a,int(.95*len(a)))[int(.95*len(a))])
        top=img['top'];hit=img['hit']
        ref=np.where(hit.any(0),hit.argmax(0),n)
        if self.prev is not None:
            move=top-self.sky[0]
            t['skyStep']=int(np.max(abs(move)))
            t['skyResidual']=int(np.max(abs(move-(ref-self.sky[1]))))
            cam=np.array(posekey(p,sim.cfg['radius'],sim.domain),'f8')
            diff=np.empty(n*n+len(sim.draw),'f8')
            self.lib.displacement(self.prev.ctypes.data,len(self.prev),sim.draw.ctypes.data,len(sim.draw),
                cam.ctypes.data,n,obs.last[0].ctypes.data,diff.ctypes.data)
            dist=obs.last[0][:,:,0].ravel()
            visible=diff[:n*n];match=visible>=0
            t['unpaired']=int(((dist>=0)&~match).sum())
            for key,group in [('close',visible[match&(dist<=32)]),('middle',visible[match&(dist>32)&(dist<=192)]),
                     ('far',visible[match&(dist>192)]),('hidden',diff[n*n:][diff[n*n:]>=0])]:
                t[key+'N']=len(group)
                t[key+'Max']=float(group.max(initial=0))
                t[key+'Sum']=float(group.sum())
                t[key+'Over']=int((group>.25).sum())
                if len(group):
                    pos=int(.95*len(group))
                    t[key+'P95']=float(np.partition(group,pos)[pos])
        self.prev=sim.draw.copy();self.sky=(top,ref)
        return h,img
