"""Audit all supplied GLB / OBJ pairs and build one shared, lossless indexed texture."""
import hashlib
import struct
import json
import numpy as np
from PIL import Image
from paths16 import MODELS, MEDIA, RESULTS, WORK, GATE, read_json, save_json, sha, write


def glb(path, texture):
    data = path.read_bytes()
    magic, version, size, n, name = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, size, name) == (b"glTF", 2, len(data), b"JSON")
    spec = json.loads(data[20:20+n])
    length, name = struct.unpack_from("<I4s", data, 20+n)
    binary = data[28+n:]
    assert name == b"BIN\0" and length == len(binary)

    def view(index):
        v = spec["bufferViews"][index]
        assert v["buffer"] == 0 and "byteStride" not in v
        start = v.get("byteOffset", 0)
        return binary[start:start+v["byteLength"]]

    def array(index):
        a = spec["accessors"][index]
        dtype = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]]
        components = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[a["type"]]
        return np.frombuffer(view(a["bufferView"]), dtype, a["count"] * components,
                             offset=a.get("byteOffset", 0)).reshape(-1, components)

    node, = spec["nodes"]
    assert node["mesh"] == 0 and not set(node).intersection(("translation", "scale", "rotation", "matrix"))
    material, = spec["materials"]
    assert material.get("alphaMode", "OPAQUE") == "OPAQUE"
    assert material["pbrMetallicRoughness"]["baseColorTexture"]["index"] == 0
    assert spec["textures"][0]["source"] == 0 and view(spec["images"][0]["bufferView"]) == texture
    mesh, = spec["meshes"]
    prim, = mesh["primitives"]
    assert prim.get("mode", 4) == 4 and prim["material"] == 0
    attrs = prim["attributes"]
    pos, uv = array(attrs["POSITION"]), array(attrs["TEXCOORD_0"])
    indices = array(prim["indices"]).ravel()
    assert len(pos) == len(uv) and len(indices) % 3 == 0
    assert np.isfinite(pos).all() and np.isfinite(uv).all() and uv.min() >= 0 and uv.max() <= 1
    assert pos[:,1].min() == 0 and pos[:,1].max() > 0
    tri = pos[indices].reshape(-1,3,3)
    areas = np.linalg.norm(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]), axis=1)
    assert areas.min() > 0
    return np.column_stack((pos, uv))[indices], len(pos)


def obj(path, texture):
    material = path.with_suffix(".mtl")
    mtl = [line.split() for line in material.read_text().splitlines() if line.strip()]
    tex, = [parts[1] for parts in mtl if parts[0] == "map_Kd"]
    name, = [parts[1] for parts in mtl if parts[0] == "newmtl"]
    assert (path.parent / tex).read_bytes() == texture
    xyz, uv, corners, used = [], [], [], set()
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        op, *rest = line.split()
        if op == "v":
            xyz.append(tuple(map(float, rest)))
        elif op == "vt":
            u, v = map(float, rest[:2])
            uv.append((u, 1 - v))
        elif op == "f":
            assert len(rest) == 3
            for key in rest:
                i, j = map(int, key.split("/")[:2])
                corners.append((*xyz[i-1], *uv[j-1]))
        elif op == "usemtl":
            used.add(rest[0])
        elif op == "mtllib":
            assert rest[0] == material.name
    assert used == {name}
    return np.asarray(corners, dtype=np.float64)


def clut(path):
    # Mirror Tyra's PngLoader::handle8bppPalletized. Preserve the actual PNG
    # indices and swap palette slots 8..15 with 16..23 within every 32 colours.
    with Image.open(path) as im:
        assert im.mode == "P" and im.size == (256, 256)
        rgba = np.array(im.convert("RGBA"))
        assert rgba[:,:,3].min() == 255
        indices = np.array(im)
        palette = np.zeros((256,4), "u1")
        palette[indices] = rgba
    palette[:,3] = 128
    perm = np.arange(256)
    perm = (perm & ~24) | ((perm & 8) << 1) | ((perm & 16) >> 1)
    packed = palette[perm]
    recovered = packed[perm[indices]]
    rgba[:,:,3] = 128
    assert np.array_equal(recovered, rgba)
    # The old 32-bit image and this one use identical colours.
    old = (MEDIA / "scene.bin").read_bytes()
    assert rgba.tobytes() == old[64+262144:64+2*262144]
    return indices.tobytes() + packed.tobytes(), int(len(np.unique(indices)))


def load_meshes():
    source = MODELS / "Fantasy_Atlas_256.png"
    atlas = source.read_bytes()
    records = read_json(MODELS / "manifest.json")
    meshes = {}
    files = {}

    def record(p):
        files[p.relative_to(MODELS).as_posix()] = dict(sha256=sha(p), bytes=p.stat().st_size)

    for p in (source, MODELS / "OBJ/fantasy_atlas_256.png", MODELS / "manifest.json", MODELS / "models.csv"):
        record(p)
    audit = []
    for group in records:
        name = group["name"]
        chain, stats = [], []
        for tier in range(3):
            meta = group["variants"][f"LOD{tier}"]
            gltf = MODELS / meta["file"]
            wave = MODELS / "OBJ" / (gltf.stem + ".obj")
            for p in (gltf, wave, wave.with_suffix(".mtl")):
                record(p)
            a, vertices = glb(gltf, atlas)
            b = obj(wave, atlas)
            assert a.shape == b.shape == (3*meta["triangles"], 5), (name, tier)
            assert vertices == meta["vertices"]
            # Test every ordered triangle corner, including winding and UV seams.
            err = np.abs(a-b).max(axis=0)
            assert err[:3].max() < .0001 and err[3:].max() < .00001, (name, tier, err)
            assert not chain or len(a) < len(chain[-1])
            points = a[:,:3]
            bounds = [points.min(axis=0).tolist(), points.max(axis=0).tolist()]
            stats.append(dict(lod=tier, triangles=len(a)//3, vertices=vertices,
                              points=len(np.unique(points, axis=0)), uv=len(np.unique(a[:,3:], axis=0)),
                              bounds=bounds, maxXYZError=float(err[:3].max()), maxUVError=float(err[3:].max())))
            chain.append(a)
        meshes[name] = chain
        audit.append(dict(name=name, lod=stats))
    tex, colours = clut(source)
    totals = [sum(len(chain[l])//3 for chain in meshes.values()) for l in range(3)]
    report = dict(assets=audit, sources=files, triangles=totals, atlasColours=colours,
                  opaque=True, singleMaterial=True, identityTransforms=True, indexedBytes=len(tex),
                  textureSHA=hashlib.sha256(tex).hexdigest(), paletteMatchesB15=True)
    return meshes, tex, report


def audit():
    receipt = read_json(GATE / "gate.json")
    assert receipt["rebuild"]["assets"]["scene"]["sha256"] == sha(MEDIA / "scene.bin")
    meshes, tex, report = load_meshes()
    print(len(meshes), report["triangles"], report["atlasColours"], len(tex))
    save_json(RESULTS / "models.json", report)
    write(WORK / "assets/village.tex", tex)


if __name__ == "__main__":
    audit()
