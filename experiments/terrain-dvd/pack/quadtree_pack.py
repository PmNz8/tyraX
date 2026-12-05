"""Build and independently reopen a locked, single-variant QDV1 DVD pack."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import struct
import zlib

import numpy as np


HEADER = struct.Struct("<4s7I")
NODE = struct.Struct("<13f7I")
PAGE = 65536
SECTOR = 2048
F32 = np.dtype("<f4")
ORIGIN = -512.0
STEP = 2.0


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def heights(path):
    with path.open("r", encoding="ascii") as f:
        require(f.readline().split() == ["513", "513"], "expected frozen 513 x 513 heightfield")
        y = np.fromfile(f, dtype=F32, sep=" ")
    require(len(y) == 513 ** 2 and np.isfinite(y).all(), "bad source heights")
    return y.reshape(513, 513)


def source_y(y, x, z):
    fx, fz = (x - ORIGIN) / STEP, (z - ORIGIN) / STEP
    require((fx >= 0).all() and (fx <= 512).all() and (fz >= 0).all() and (fz <= 512).all(),
            "point outside source")
    i, j = np.minimum(fx.astype(int), 511), np.minimum(fz.astype(int), 511)
    u, v = fx-i, fz-j
    a, b, c, d = (y[j, i].astype(float), y[j, i+1].astype(float),
                  y[j+1, i].astype(float), y[j+1, i+1].astype(float))
    return np.where(u+v <= 1, a+(b-a)*u+(c-a)*v, d+(c-d)*(1-u)+(b-d)*(1-v))


def canonical_rectangles(root, depth):
    rects = [root]
    for parent in range((4**depth-1)//3):
        x0, z0, x1, z1 = rects[parent]
        xm, zm = (x0+x1)/2, (z0+z1)/2
        rects.extend(((x0,z0,xm,zm), (xm,z0,x1,zm), (x0,zm,xm,z1), (xm,zm,x1,z1)))
    return rects


def read_export(folder):
    m = json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
    require(m["tool"] == "terrain_lod" and m["up_axis"] == "y" and m["grid"]["axes"] == [0,2],
            "expected Y-up terrain_lod data")
    require(m["border_mode"].lower() == "locked", "QDV1 accepts locked exports only")
    layers = {l["level"]: l for l in m["levels"]}
    by_rect = {}
    for c in m["chunks"]:
        require(len(c["lods"]) == 1, "QDV1 requires one mesh per spatial region")
        l, r = c["lods"][0], tuple(c["bounds"])
        require(l["skirt_tris"] == 0 and "error_mono" in l, "require error metadata and plain surface")
        require(l["lod"] in layers[c["level"]]["lods"] and
                r[2]-r[0] == r[3]-r[1] == layers[c["level"]]["chunk_size"], "wrong spatial level")
        require(r not in by_rect, "duplicate spatial region")
        by_rect[r] = l
    root = max(by_rect, key=lambda r: r[2]-r[0])
    depth = len(layers)-1
    rects = canonical_rectangles(root, depth)
    require(set(rects) == by_rect.keys(), "not a complete exact dyadic tree")
    return depth, rects, [by_rect[r] for r in rects]


def obj(path, rect, y):
    vertices, triangles = [], []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.startswith("v "):
                vertices.append(tuple(map(float, line.split()[1:4])))
            elif line.startswith("f "):
                face = line.split()[1:]
                require(len(face) == 3, "nontriangle after export")
                triangles.append([int(token.split("/")[0])-1 for token in face])
    v64, indices = np.array(vertices, dtype=float), np.array(triangles, dtype=int)
    require(len(v64) and len(indices) and np.isfinite(v64).all() and
            indices.min() >= 0 and indices.max() < len(vertices), "invalid OBJ records")
    xyz = v64.astype(F32)
    # Locked samples come from the same authoritative global FP32 heightfield.
    # Decimal output to six places may round a value differently at an ULP boundary.
    x0,z0,x1,z1 = rect
    boundary = ((xyz[:,0] == x0) | (xyz[:,0] == x1) | (xyz[:,2] == z0) | (xyz[:,2] == z1))
    x, z = xyz[boundary,0].astype(float), xyz[boundary,2].astype(float)
    require(((x-ORIGIN)%STEP == 0).all() and ((z-ORIGIN)%STEP == 0).all(),
            "locked boundary is off source grid")
    original = y[((z-ORIGIN)/STEP).astype(int), ((x-ORIGIN)/STEP).astype(int)]
    require((np.abs(v64[boundary,1]-original) <= 0.00000051 + np.spacing(np.abs(original))).all(),
            "locked edge displacement exceeds OBJ rounding")
    xyz[boundary,1] = original
    xyz[xyz == 0] = 0  # one representation for signed zero
    shift = float(np.linalg.norm(xyz.astype(float)-v64, axis=1).max())
    records = np.ones((len(indices)*3,4), dtype=F32)
    records[:,:3] = xyz[indices.reshape(-1)]
    return records, shift


def bounds(xyz):
    return np.concatenate((xyz.min(axis=0), xyz.max(axis=0))).astype(F32)


def union(a,b):
    return np.r_[np.minimum(a[:3], b[:3]), np.maximum(a[3:], b[3:])].astype(F32)


def source_bounds(y, rect):
    x0,z0,x1,z1 = rect
    i,j,k,l = (int((p-ORIGIN)/STEP) for p in rect)
    h = y[j:l+1,i:k+1]
    return np.array([x0,h.min(),z0,x1,h.max(),z1], dtype=F32)


def interior_error(tris, y):
    # Vertical height difference at four interior samples and all edge midpoints.
    probes = [tris.mean(axis=1)]
    for i in range(3):
        probes.append((tris[:,i] + tris[:,(i+1)%3])*0.5)
        probes.append(0.6*tris[:,i] + 0.2*(tris[:,(i+1)%3] + tris[:,(i+2)%3]))
    p = np.concatenate(probes)
    return float(np.abs(p[:,1]-source_y(y, p[:,0], p[:,2])).max())


@dataclass
class Entry:
    draw: np.ndarray
    traversal: np.ndarray
    error: float
    id: int
    offset: int
    size: int
    records: int
    expanded: int
    crc: int
    version: int

    def encode(self):
        return NODE.pack(*self.draw, *self.traversal, self.error, self.id, self.offset,
                         self.size, self.records, self.expanded, self.crc, self.version)

    @classmethod
    def decode(cls,data,offset):
        u = NODE.unpack_from(data,offset)
        return cls(np.array(u[:6]), np.array(u[6:12]), *u[12:])


def build(args):
    folder, out, y = args.export, args.out, heights(args.heightfield)
    depth, rects, variants = read_export(folder)
    out.mkdir(parents=True, exist_ok=True)
    entries, samples = [], []
    with (out/"QGEOM.BIN").open("wb") as disk:
        for node, (rect, l) in enumerate(zip(rects, variants)):
            records, shift = obj(folder/l["file"],rect,y)
            require(len(records) == 3*l["tris"], "manifest/OBJ triangle mismatch")
            draw = bounds(records[:,:3])
            sample = interior_error(records[:,:3].astype(float).reshape(-1,3,3),y)
            error = max(l["error_mono"] + shift, sample)
            upper = float(np.nextafter(np.float32(error),np.float32(np.inf))) if error > 0 else 0
            block = memoryview(records).cast("B")
            entries.append(Entry(draw, union(draw,source_bounds(y,rect)), upper, node, disk.tell(),
                                 len(block),len(records),32*len(records),zlib.crc32(block),1))
            samples.append(dict(node=node, obj=l["file"], triangles=l["tris"], exporterError=l["error_mono"],
                                sampledInteriorHeightError=sample, conversionDisplacement=shift))
            disk.write(block)
        padding = -disk.tell() % SECTOR
        disk.write(bytes(padding))
        total = disk.tell()
    for e in reversed(entries[1:]):
        p = entries[(e.id-1)//4]
        p.traversal = union(p.traversal,e.traversal)
        p.error = max(p.error,e.error)
    with (out/"QINDEX.BIN").open("wb") as index:
        index.write(HEADER.pack(b"QDV1",1,HEADER.size,NODE.size,len(entries),depth,PAGE,total))
        for e in entries:
            index.write(e.encode())
    dump(out/"mesh-costs.json", samples)
    command = json.loads(args.export_receipt.read_text(encoding="utf-8-sig"))
    require(command["exit"] == 0 and isinstance(command["command"],list), "invalid export receipt")
    dump(out/"provenance.json", dict(heightfieldSHA256=digest(args.heightfield),sourceSHA256=digest(args.source),
         exporterSHA256=digest(args.exporter),exporterRevision=args.revision,exportCommand=command,
         manifestSHA256=digest(folder/"manifest.json"),converterSHA256=digest(Path(__file__)),
         qindexSHA256=digest(out/"QINDEX.BIN"),qgeomSHA256=digest(out/"QGEOM.BIN")))
    verify(out, y)


def catalog(data, diskbytes):
    require(len(data) >= HEADER.size, "truncated catalog header")
    magic,version,hsize,stride,n,depth,page,total = HEADER.unpack_from(data)
    require((magic,version,hsize,stride,page) == (b"QDV1",1,32,80,PAGE), "bad catalog identity")
    require(0 <= depth <= 8 and n == (4**(depth+1)-1)//3 and len(data) == hsize+n*stride,
            "bad catalog size/depth")
    require(total == diskbytes and total % SECTOR == 0 and total > 0, "bad file size/padding")
    entries = [Entry.decode(data, hsize+i*stride) for i in range(n)]
    end = 0
    for i,e in enumerate(entries):
        require(e.id == i and e.version == 1 and e.records > 0 and e.records % 3 == 0 and
                e.records*16 == e.size and e.records*32 == e.expanded and e.offset == end and
                e.offset+e.size <= total, f"invalid payload range at {i}")
        require(np.isfinite(e.draw).all() and np.isfinite(e.traversal).all() and
                (e.draw[:3] <= e.draw[3:]).all() and (e.traversal[:3] <= e.draw[:3]).all() and
                (e.traversal[3:] >= e.draw[3:]).all() and
                math.isfinite(e.error) and e.error >= 0, f"invalid bounds/error at {i}")
        end += e.size
    require(total-end < SECTOR, "noncanonical end padding")
    return depth, entries


def validate_topology(tr, rect, y, sides, corners, node):
    x0,z0,x1,z1 = rect
    # Use integer vertex IDs for equal triples, including across duplicate OBJ indices.
    points, inverses = np.unique(tr.reshape(-1,3),axis=0,return_inverse=True)
    faces = inverses.reshape(-1,3)
    x, z = tr[:,:,0].astype(float), tr[:,:,2].astype(float)
    area = ((x[:,0]-x[:,2])*(z[:,1]-z[:,2]) - (z[:,0]-z[:,2])*(x[:,1]-x[:,2])) * -0.5
    require(x.min() >= x0 and x.max() <= x1 and z.min() >= z0 and z.max() <= z1,
            "triangle outside spatial region")
    n = len(points)
    a,b = faces.flatten(),np.roll(faces,-1,axis=1).flatten()
    keys, inverse, counts = np.unique(np.minimum(a,b)*n+np.maximum(a,b),
                                        return_inverse=True,return_counts=True)
    direction = np.bincount(inverse,weights=np.where(a < b, 1, -1),minlength=len(keys))
    require(counts.max() <= 2 and np.all(direction[counts==2] == 0), "unpaired/nonmanifold interior edges")
    border = keys[counts==1]
    endpoints = points[np.column_stack((border//n,border%n))]
    matched = 0
    for axis,axis_t,plane,lo,hi,positive in ((0,2,x0,z0,z1,False),(0,2,x1,z0,z1,True),
            (2,0,z0,x0,x1,False),(2,0,z1,x0,x1,True)):
        seg = endpoints[(endpoints[:,:,axis] == plane).all(axis=1)]
        matched += len(seg)
        starts = seg[:,:,axis_t].argmin(axis=1)
        rows = np.arange(len(seg))
        p = seg[rows,starts]
        q = seg[rows,1-starts]
        order = np.argsort(p[:,axis_t])
        p,q = p[order], q[order]
        target = np.arange(lo,hi,STEP)
        require(len(target) == len(p) and np.array_equal(p[:,axis_t],target) and
                np.array_equal(q[:,axis_t],target+STEP), "missing or overlapping locked segment")
        require(np.array_equal(p[1:],q[:-1]), "gapped edge polyline")
        seq = np.concatenate((p,q[-1:]))
        sx,sz = ((seq[:,i]-ORIGIN)/STEP for i in (0,2))
        expected = y[sz.astype(int),sx.astype(int)]
        require(np.array_equal(seq[:,1].view("<u4"),expected.view("<u4")), "noncanonical locked height")
        sides[(axis,plane)][int(positive)].append((lo,hi,node,seq))
        for point in (seq[0], seq[-1]):
            key = (float(point[0]), float(point[2]))
            corners[key].add(point.tobytes())
    require(matched == len(border), "an interior hole or crack remains")
    # Pair cancellation + positive orientation + rectangular border gives multiplicity 1 a.e.
    # Returning the two directional contributions also makes foldovers measurable.
    target_area = (x1-x0)*(z1-z0)
    require(abs(float(area.sum()) - target_area) <= max(1e-8,1e-10*target_area), "projected area mismatch")
    flips, zeros = int(np.sum(area < 0)), int(np.sum(area == 0))
    return dict(flips=flips,zero= zeros,negativeArea=float(-area[area<0].sum()),
                signedArea=float(area.sum()),triangles=len(tr))


def verify(folder,y):
    index = (folder/"QINDEX.BIN").read_bytes()
    disk = np.memmap(folder/"QGEOM.BIN",mode="r",dtype=np.uint8)
    depth, entries = catalog(index,len(disk))
    rects = canonical_rectangles(tuple(entries[0].draw[[0,2,3,5]]),depth)
    sides = defaultdict(lambda: [[],[]])
    corners = defaultdict(set)
    stats, failures, computed, crossings = [], [], [], 0
    for i,(rect,e) in enumerate(zip(rects,entries)):
        block = memoryview(disk[e.offset:e.offset+e.size])
        require(zlib.crc32(block) == e.crc, f"payload CRC at node {i}")
        records = np.frombuffer(block,dtype=F32).reshape(-1,4)
        require(np.isfinite(records).all() and (records[:,3] == 1).all(),f"invalid position w at node {i}")
        actual = bounds(records[:,:3])
        require(np.array_equal(actual,e.draw),f"draw bounds at node {i}")
        computed.append(union(actual,source_bounds(y,rect)))
        crossings += int(e.offset//PAGE != (e.offset+e.size-1)//PAGE)
        try:
            s = validate_topology(records[:,:3].reshape(-1,3,3), rect, y, sides,corners,i)
            stats.append(dict(node=i,**s))
            if s["flips"] or s["zero"]:
                failures.append(dict(node=i,reason="nonpositive projected triangles",**s))
        except ValueError as exc:
            failures.append(dict(node=i,reason=str(exc)))
    end = entries[-1].offset + entries[-1].size
    require(not disk[end:].any(),"nonzero final sector padding")
    for i in range(len(entries)-1,-1,-1):
        require(np.array_equal(computed[i],entries[i].traversal),f"traversal bounds at node {i}")
        if i:
            p = (i-1)//4
            computed[p] = union(computed[p],computed[i])
            require(entries[p].error >= entries[i].error,f"nonmonotone error at {p}")
    pairs, mixed = 0,0
    for minus,plus in sides.values():
        for l,h,i,a in minus:
            for u,v,j,b in plus:
                start, stop = max(l,u), min(h,v)
                if start >= stop:
                    continue
                ai,bi = int((start-l)/STEP),int((start-u)/STEP)
                count = int((stop-start)/STEP)+1
                require(np.array_equal(a[ai:ai+count].view("<u4"),b[bi:bi+count].view("<u4")),
                        f"packed side difference {i}/{j}")
                pairs += 1
                mixed += h-l != v-u
    require(all(len(s)==1 for s in corners.values()),"packed shared corner mismatch")
    transit = [(i, sum(e.expanded for e in entries[4*i+1:4*i+5]), entries[i].expanded) for i in
               range((len(entries)-1)//4)]
    maximum = max(entries,key=lambda e:e.size)
    rep = dict(schema="QDV1",valid=not failures,failures=failures, nodes=len(entries),treeDepth=depth,
        payloadBytes=end,paddingBytes=len(disk)-end,dvdFileBytes=len(disk),catalogBytes=len(index),
        pageBytes=PAGE,pageCount=(len(disk)+PAGE-1)//PAGE,sectorBytes=SECTOR,ioDoubleBufferBytes=2*PAGE,
        root=dict(records=entries[0].records,expanded=entries[0].expanded,dvdBytes=entries[0].size),
        rootChildren=[dict(node=e.id,records=e.records,expanded=e.expanded,dvdBytes=e.size) for e in entries[1:5]],
        maxPayload=dict(node=maximum.id,bytes=maximum.size,expanded=maximum.expanded),
        maxOldParentPlusFourNewStreamsBytes=max((new+old for i,new,old in transit),default=0),
        maxFourChildNewStreamsBytes=max((new for i,new,old in transit),default=0),pageCrossingNodes=crossings,
        largerThanOnePage=sum(e.size>PAGE for e in entries),allPairs=int(pairs),mixedSizePairs=int(mixed),
        distinctCornerCoordinates=len(corners),flippedTriangles=sum(s["flips"] for s in stats),
        zeroProjectedTriangles=sum(s["zero"] for s in stats),negativeProjectedAreaM2=sum(s["negativeArea"] for s in stats),
        checkedBounds=len(computed),activePositionsBytesPerRecord=16,activeColoursBytesPerRecord=16)
    dump(folder/"validation.json",rep)
    require(not failures,f"{len(failures)} invalid nodes, see {folder/'validation.json'}")
    return rep


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd",required=True)
    b = cmds.add_parser("build")
    b.add_argument("export",type=Path)
    b.add_argument("out",type=Path)
    b.add_argument("--source",type=Path,required=True)
    b.add_argument("--exporter",type=Path,required=True)
    b.add_argument("--revision",required=True)
    b.add_argument("--export-receipt",type=Path,required=True,help="JSON with command (argv), cwd and exit")
    v = cmds.add_parser("verify")
    v.add_argument("out",type=Path)
    for p in (v,b):
        p.add_argument("--heightfield",type=Path,required=True)
    args = parser.parse_args()
    if args.cmd == "build":
        build(args)
    else:
        verify(args.out,heights(args.heightfield))
    print(f"Validated {args.out/'QINDEX.BIN'} and {args.out/'QGEOM.BIN'}")


if __name__ == "__main__":
    main()
