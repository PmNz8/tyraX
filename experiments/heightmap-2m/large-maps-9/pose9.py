"""Independent motion, pose projection, placement clearance and witness checks."""
from lab9 import *
from metrics7 import loadz
from collections import Counter
def actor(p):
    data=p.read_bytes()
    assert sha(p)==load(R/'assets.json')['binary']['sha256']
    points=np.frombuffer(data,'<f4',90*287*3,64+2*262144).reshape(90,287,3).astype('f8')
    assert np.isfinite(points).all()
    xyz=points[:, :, [0,2]]
    return points,float(np.sqrt((points**2).sum(2)).max()),float(np.sqrt((xyz**2).sum(2)).max())
def projection(rows,points):
    # Reconstruct the air poses in double precision independently of the EE
    # streams. Grounded poses use a measured enclosing sphere after slope fit.
    old=None;state=None;blend=0;worst=0.;peak=0.;n=0;air=0;near=math.inf
    edge=[];playPeak=0.
    for r in rows:
        k=r['clip'];start=[0,30,55,70][k];size=[30,25,15,20][k]
        if state is not None and state!=k:blend=.18;old=last
        state=k;i=r['sample'];w=r['phase']
        q=points[start+i]*(1-w)+points[start+(i+1)%size]*w
        if blend>0:
            q=q+(old-q)*(blend/.18)
            blend=max(0.,blend-r['dt'])
        last=q
        if r['h']<5:continue
        air+=1
        theta=math.radians(r['heading']);yaw=math.radians(r['yaw']);pitch=math.radians(r['pitch'])
        x=r['px']-r['x']-q[:,0]*math.sin(theta)-q[:,2]*math.cos(theta)
        z=r['pz']-r['z']+q[:,0]*math.cos(theta)-q[:,2]*math.sin(theta)
        y=r['actorY']-r['eye']+q[:,1]
        f=x*math.cos(yaw)+z*math.sin(yaw)
        depth=f*math.cos(pitch)-y*math.sin(pitch)
        assert depth.min()>.10
        near=min(near,float(depth.min()))
        right=-x*math.sin(yaw)+z*math.cos(yaw);up=f*math.sin(pitch)+y*math.cos(pitch)
        extent=float((np.maximum(abs(right),abs(up))/(depth*math.tan(math.pi/6))).max())
        worst=max(worst,abs(float(depth.min())-r['minDepth']))
        peak=max(peak,extent);n+=int(extent>1)
        if extent>1:edge.append([r['i'],r['reason'],extent])
        if r['i']>=0:playPeak=max(playPeak,extent)
    return dict(airFrames=air,near=near if air else None,peakAxisFraction=peak,partiallyOutside=n,
                edgeFrames=edge,controlledPeak=playPeak,maxDepthError=worst)
def props(a,rows,radius):
    # Circumscribed discs upper-bound overlap for any yaw of the two models.
    sizes=[]
    for group in a['objects']:
        lo,hi=np.array(group['variants'][1]['bounds'])[:,[0,2]]
        sizes.append(np.linalg.norm(np.maximum(abs(lo),abs(hi))))
    data=a['instances'];bounds=np.array([sizes[x['kind']]*x['scale'] for x in data])
    sites=np.array([[x[k]for k in ('x','z')]for x in data])
    drawn=set();zones=Counter();minimum=math.inf;nearest=math.inf;submitError=[];diff64=0
    ss=sites.astype('f4')
    for r in rows:
        dist=np.hypot(sites[:,0]-r['px'],sites[:,1]-r['pz'])
        nearest=min(nearest,float(dist.min()));minimum=min(minimum,float((dist-bounds).min()-radius))
        t=math.radians(r['yaw']);dx=math.cos(t);dz=math.sin(t)
        x=sites[:,0]-r['x'];z=sites[:,1]-r['z'];d=x*x+z*z;f=x*dx+z*dz
        candidates=(d<=170**2)&(f>=-14)&(np.abs(dx*z-dz*x)<=.76*f+23+(r['eye']-r['actualHeight'])*.8)
        diff64+=int(min(16,int(candidates.sum()))!=r['submitted'])
        x=ss[:,0]-np.float32(r['x']);z=ss[:,1]-np.float32(r['z'])
        dx=np.float32(dx);dz=np.float32(dz);d=x*x+z*z;f=x*dx+z*dz
        inside=(d<=170**2)&(f>=-14)&(np.abs(dx*z-dz*x)<=.76*f+23+np.float32(r['eye']-r['actualHeight'])*.8)
        chosen=np.flatnonzero(inside)[np.argsort(d[inside])[:16]]
        drawn.update(chosen.tolist());zones.update({data[i]['zone']for i in chosen})
        if len(chosen)!=r['submitted']:submitError.append([r['i'],len(chosen),r['submitted']])
    return dict(centerDistance=nearest,discSeparation=minimum,reconstructedSites=len(drawn),
                framesPerZone=dict(zones),differencesDouble=diff64,submittedCountDifferences=submitError)
def main():
    a=load(R/'assets.json');points,radius,radXZ=actor(Path(os.environ.get('H9_MEDIA',W/'media'))/'scene.bin')
    out=dict(completeRadius=radius,maxXZ=radXZ,placements={},poses={},witness={})
    for name in ['speed20-1_2_1_3','speed40-1_2_1_3','mix_2_1_3','pivot_2_1_3','long20-1_2_1_3','long40-1_2_1_3','blind_2_1_3']:
        p=R/'live'/name
        if not (p/'run.json').exists():continue
        m,t,rows=read(p)
        out['placements'][name]=props(a,rows[m['prepare']:],radius)
    for p in (R/'proof').glob('*/summary.json'):
        m,t,rows=read(p.parent);name=p.parent.name
        poses=projection(rows,points)
        floor=[r for r in rows if r['h']==2.]
        poses.update(peakRadius=max(r['radius']for r in rows),minDepth=min(r['minDepth']for r in rows),
            maxPoseGap=max([abs(r['clearance'])for r in floor]+[0]),grounded=len(floor),minClearance=min(r['clearance']for r in rows),
            firstPoseChanges=sum(r['pose']!=s['pose'] for r,s in zip(rows,rows[1:])),frames=len(rows),
            maxWallGap=max(r['baseError']for r in rows),peakWing=max(r['wing']for r in rows),
            vertexChecks=287*len(rows),maxCameraRaise=max(r['cameraRaise']for r in rows))
        out['poses'][name]=poses
    for f in R.glob('quality/*/*.json.gz'):
        z=loadz(f)
        closed=[r['closed']for r in z if 'closed'in r];sampled=[r for r in z if 'maxY'in r]
        out['witness'][f.relative_to(R/'quality').as_posix()]=dict(cuts=len(z),checked=sum(r['checked'] for r in z),
            peakGround=max(r['contactError']for r in z),survivors=sum(r['survivors']for r in z),unmatched=sum(r['unmatched']for r in z),
            incidence=len(closed),peakSeam=max([c['maxY']for c in closed]+[0]),maxAreaError=max([c['areaError']for c in closed]+[0]),
            vertices=sum(r['triangles']*3 for r in sampled),maxNativeY=max([r['maxY']for r in sampled]+[0]))
    save(R/'poses.json',out)
    print('radius',radius,'proofs',len(out['poses']),'contacts',len(out['placements']),'observer',len(out['witness']))
if __name__=='__main__':main()
