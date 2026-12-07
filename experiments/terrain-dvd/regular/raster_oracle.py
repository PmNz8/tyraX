"""Shared projection/depth measurement for static and guest-published cuts."""
import numpy as np


def effective_near():
    n=np.float32(.1);f=np.float32(51200)
    return float((np.float32(2*f*n/(f-n))-(n-np.float32(n+np.float32(.15))))/np.float32((f+n)/(f-n)))


def image(cam,items):
    from compare_cameras import WIDTH,FX,FY,ptr,IP
    z=np.zeros((WIDTH,WIDTH));scale=.1/effective_near()
    for vertices,faces in items:
        camera=np.ascontiguousarray((vertices-cam.eye)@cam.matrix.T*scale)
        cam.dll.render(ptr(camera),ptr(faces,IP),len(faces),WIDTH,WIDTH,FX,FY,ptr(z))
    return z*scale


def metrics(cam,aa,qq):
    from matched_turns import dist2D
    W=aa.shape[0];a=aa>0;q=qq>0;rad=dist2D(cam,aa);radq=dist2D(cam,qq)
    bands={}
    for lo,hi in ((0,32),(32,96),(96,np.inf)):
        roi=a&(rad>=lo)&(rad<hi);joint=roi&q
        dz=np.abs(1/aa[joint]-1/qq[joint])
        row=dict(A=int(roi.sum()),joint=int(joint.sum()),missing=int((roi&~q).sum()))
        if len(dz):row.update(dict(zip(('p50','p95','p99','max'),map(float,np.percentile(dz,[50,95,99,100])))))
        bands[str(lo)]=row
    top=lambda a:np.where(a.any(axis=0),a.argmax(axis=0),W)
    skyline=np.abs(top(a)-top(q))
    edges=[0,32,96,256,384,512,np.inf]
    return dict(aOnly=int((a&~q).sum()),qOnly=int((q&~a).sum()),aHitPixels=int(a.sum()),qHitPixels=int(q.sum()),
                aMaxXZ=float(rad[a].max()) if a.any() else None,qMaxXZ=float(radq[q].max()) if q.any() else None,
                hitBandLowerBounds=edges[:-1],aHitBands=np.histogram(rad[a],edges)[0].tolist(),qHitBands=np.histogram(radq[q],edges)[0].tolist(),
                qHitXZP50P95P99=list(map(float,np.percentile(radq[q],[50,95,99]))) if q.any() else [],
                skylineP95=float(np.percentile(skyline,95)),skylineMax=int(skyline.max()),radial=bands)

