"""Audit every embedded site without relying on the set visited on the DVD."""
import hashlib
import math
import struct
import numpy as np
from bake17 import MASTER, sha
from build17 import BASE, WORK, HERE, RESULTS, read_json, save

PITCHES = (2, 4, 8, 16, 32, 64, 128)


def library():
    manifest = read_json(HERE/'results/release.json')
    ref = manifest['base']
    raw = (BASE/'assets/anchored.bin').read_bytes()
    assert ref['anchored']==dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    assert ref['master']==dict(bytes=MASTER.stat().st_size,sha256=sha(MASTER))
    offsets = {}
    for folder, entries in ((BASE,ref),(WORK,manifest['programs'])):
        for arm, info in entries.items():
            if arm in ('anchored','master','pages','disc'):
                continue
            data = (folder/'builds'/arm/'H6.elf').read_bytes()
            assert hashlib.sha256(data).hexdigest()==info.get('elf',info)['sha256']
            assert data.count(raw)==1,arm
            offsets[arm] = data.index(raw)
    assert len(offsets)==26
    # Compare raw bytes extracted from PLAY to the independently pinned library.
    first = offsets['play17']
    play = (WORK/'builds/play17/H6.elf').read_bytes()[first:first+len(raw)]
    assert play==raw
    return play, offsets, ref


def decode(raw):
    magic, version, sites, groups = struct.unpack_from('<4I',raw)
    assert (magic,version,sites,groups)==(0x364c5648,1,236,30)
    # The stage 16 packed library uses 72-byte mesh descriptors and an axis
    # dictionary. Corner indices refer to local points in the selected mesh.
    p = 659184 + 139*16
    mesh = [struct.unpack_from('<4H',raw,p+i*72) for i in range(75)]
    p += 75*72
    codes = np.frombuffer(raw,'<u4',6188,p)
    p += len(codes)*4
    axis = np.frombuffer(raw,'<f4',1912,p)
    p += len(axis)*4
    refs = np.frombuffer(raw,'<u2',19120,p)
    p += len(refs)*2 + groups*32
    assert len(raw)-p==sites*64
    points = np.column_stack((axis[codes>>21],axis[(codes>>11)&1023],axis[codes&2047]))
    lower = []
    for first,count,corner,length in mesh:
        ids = refs[corner:corner+length]>>6
        assert len(ids)==length and ids.max()<count and first+count<=len(points)
        tri = points[first+ids.astype('i4')].reshape(-1,3,3)
        floor = tri[:,:,1]==0
        assert floor.any() and tri[:,:,1].min()==0
        vertices = np.unique(tri[floor][:,[0,2]],axis=0)
        edges = np.stack((tri,np.roll(tri,-1,axis=1)),axis=2)
        edges = edges[floor & np.roll(floor,-1,axis=1)][:,:,[0,2]]
        lower.append((vertices,edges))
    for site in range(sites):
        v = struct.unpack_from('<15fI',raw,p+64*site)
        yield site, v, lower


def project(p, x, z, c, s):
    # Reproduce the FP32 local transform before restoring the world origin.
    u,v = p[...,0], p[...,1]
    px = (np.float32(x-16384)+np.float32(c)*u)-np.float32(s)*v
    pz = (np.float32(z-16384)+np.float32(c)*v)+np.float32(s)*u
    return np.stack((px,pz),axis=-1).astype('f8') + 16384


def split(vertices, edges, step):
    points = list(vertices)
    for u,v in edges:
        d = v-u
        points.append(u+d*.5)
        # Within each grid triangle the ground along an edge is affine.
        # Check both ends of each piece, including the x+z anti-diagonal.
        for start,delta in ((u[0],d[0]),(u[1],d[1]),(u.sum(),d.sum())):
            if not delta:
                continue
            end = start+delta
            for k in range(math.ceil(min(start,end)/step), math.floor(max(start,end)/step)+1):
                points.append(u+d*((k*step-start)/delta))
    return np.unique(np.asarray(points),axis=0)


def heights(h, xz, step):
    assert xz.min()>0 and xz.max()<32768
    q = xz/step
    cell = np.floor(q).astype('i4')
    dx,dz = (q-cell).T
    stride = step//2
    i,j = (cell*stride).T
    a = h[j,i].astype('f8')
    b = h[j,i+stride].astype('f8')
    c = h[j+stride,i].astype('f8')
    d = h[j+stride,i+stride].astype('f8')
    return np.where(dx+dz<=1, a+(b-a)*dx+(c-a)*dz, d+(c-d)*(1-dx)+(b-d)*(1-dz))


def inspect():
    raw,offsets,ref = library()
    h = np.memmap(MASTER,dtype='<f4',mode='r',shape=(16385,16385))
    world = read_json(RESULTS/'catalogues/anchored.json')
    assert len(world['sites'])==236 and world['library']==ref['anchored']['sha256']
    count = np.zeros((3,7),dtype='i8')
    minima = np.full((3,7),np.inf)
    covered = set()
    groups = set()
    families = set()
    edge_count = 0
    worst = None
    pivot_error = 0.
    for site,record,meshes in decode(raw):
        row = world['sites'][site]
        x,z,base,foot,c,s,scale,near2,mid2,tag = record[6:]
        family = tag&255
        assert row['id']==site and row['kind']==family
        check = [row[k] for k in ('x','z','base','foot','c','s','scale')]
        check.extend((row['near']**2,row['mid']**2))
        assert np.array_equal(np.array(check,'<f4'),record[6:15])
        assert tag>>8==row['reach'] and foot<base
        pivot = heights(h,np.array([[x,z]]),2)[0]
        pivot_error = max(pivot_error,float(abs(pivot-row['pivot'])))
        covered.add(site)
        groups.add(row['cluster'])
        families.add(family)
        for lod in range(3):
            vertices,edges = meshes[3*family+lod]
            vertices = project(vertices,x,z,c,s)
            edges = project(edges,x,z,c,s)
            edge_count += len(edges)
            for index,step in enumerate(PITCHES):
                probes = split(vertices,edges,step)
                clearance = float(heights(h,probes,step).min()-foot)
                if worst is None or clearance<worst['burial']:
                    worst = dict(site=site,lod=lod,step=step,burial=clearance)
                count[lod,index] += len(probes)
                minima[lod,index] = min(clearance,minima[lod,index])
    assert len(covered)==236 and len(groups)==30 and pivot_error<.0001
    assert (minima>.2).all() and (count>0).all()
    report = dict(embeddedOffsets=offsets,master=ref['master'],library=ref['anchored'],
        sites=len(covered),groups=len(groups),families=len(families),lods=3,pitches=PITCHES,
        combinations=len(covered)*3*len(PITCHES),edges=edge_count,probes=count.tolist(),total=int(count.sum()),
        minimumByLodAndStep=minima.tolist(),worst=worst,maxPivotError=pivot_error,
        scope='Static anti-diagonal FP32 grids. The separate contact replay covers emitted cuts and morphs on visited routes.')
    save(RESULTS/'tables/anchors17.json',report)
    print('Embedded libraries',len(offsets),'sites',len(covered),'families',len(families),
          'edges',edge_count,'probes',report['total'],'minimum',worst,'pivot',pivot_error)


if __name__=='__main__':
    inspect()
