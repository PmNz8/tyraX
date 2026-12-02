// Reproduce the sorted quadric collapse rounds from TyraX src/meshlod.cpp.
// Keep their prefix at both shipped LOD checkpoints and verify the resulting
// oriented triangles against the real baked models before writing game data.
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");

if (!process.argv[2]) throw new Error("Usage: node bake.cjs <authored terrain project>");
const project = path.resolve(process.argv[2]);
const destination = process.argv[3] ? path.resolve(process.argv[3]) : __dirname;
fs.mkdirSync(destination, {recursive: true});
const names = Array.from({length: 64}, (_, i) => "terrain_x0" + (i % 8) + "_z0" + Math.floor(i / 8));
const manifests = fs.readdirSync(project).filter(file => file.endsWith(".tyra"));
assert.equal(manifests.length, 1, "Expected one TyraX project manifest");
const manifest = JSON.parse(fs.readFileSync(path.join(project, manifests[0]), "utf8"));
const settings = manifest.settings;
const objects = new Map(fs.readdirSync(path.join(project, "objects")).filter(f => f.endsWith(".json")).map(f => {
  const o = JSON.parse(fs.readFileSync(path.join(project, "objects", f), "utf8"));
  return [o.name, o];
}));
const round = Math.fround;
const key = (xyz) => xyz.join(",");
const sha256 = (data) => crypto.createHash("sha256").update(data).digest("hex");
const dot = (a, b) => a.reduce((v, x, i) => v + x * b[i], 0);
const unit = (a) => { const len = Math.sqrt(dot(a, a)); return a.map(x => x / len); };

function readModel(file) {
  const data = fs.readFileSync(file);
  assert.equal(data.toString("ascii", 0, 4), "TMDL");
  assert.equal(data.readUInt32LE(4), 4);
  assert.equal(data.readUInt32LE(32), 1, "Expected one material");
  const kd = [0,1,2].map(i => data.readFloatLE(36 + 160 + i * 4));
  let p = 36 + 192;
  const integer = () => { const n = data.readUInt32LE(p); p += 4; return n; };
  function mesh() {
    const count = integer(), corners = [];
    for (let i = 0; i < count; ++i, p += 32) {
      corners.push(Array.from({length: 8}, (_, j) => data.readFloatLE(p + j * 4)));
    }
    const ao = integer();
    assert.equal(ao, 0, "Fixture shader assumes the source has no baked corner AO");
    return corners;
  }
  const tiers = [mesh()];
  assert.equal(integer(), 2);
  tiers.push(mesh(), mesh());
  return {tiers, kd, sha256: sha256(data)};
}

// This fixture uses the same material and unique UV for every welded XYZ.
function weld(corners) {
  const positions = [], uvs = [], index = new Map();
  const triangles = corners.map(c => {
    const xyz = c.slice(0, 3), id = key(xyz), uv = key(c.slice(6, 8));
    if (!index.has(id)) {
      index.set(id, positions.length); positions.push(xyz); uvs.push(uv);
    }
    const n = index.get(id);
    assert.equal(uv, uvs[n], "Unexpected UV seam in this terrain tile");
    return n;
  });
  return {positions, index, triangles};
}

function checkObj(file, baseCorners) {
  const raw = fs.readFileSync(file), positions = [], corners = [];
  for (const line of raw.toString("utf8").split(/\r?\n/)) {
    const fields = line.trim().split(/\s+/);
    if (fields[0] === "v") positions.push(fields.slice(1).map(Number).map(round));
    if (fields[0] !== "f") continue;
    assert.equal(fields.length,4,"This terrain must be triangulated");
    for (const field of fields.slice(1)) corners.push(positions[Number(field.split("/")[0])-1]);
  }
  assert.deepEqual(corners,baseCorners.map(c=>c.slice(0,3)),"Baked base differs from the source OBJ");
  return sha256(raw);
}

// Each projected face area is a quadratic in the morph fraction. Its only
// possible interior extremum is at -b/2a. Check the whole interval instead
// of choosing a set of interpolation samples that could miss a short fold.
function checkProjectedFold(src, dst) {
  function area(t) {
    const p=src.map((v,i)=>[v[0]+t*(dst[i][0]-v[0]),v[2]+t*(dst[i][2]-v[2])]);
    return ((p[1][1]-p[0][1])*(p[2][0]-p[0][0])-(p[1][0]-p[0][0])*(p[2][1]-p[0][1]))/2;
  }
  const start=area(0), middle=area(.5), end=area(1);
  if (start < 0 || end < 0) return 0;
  const a=2*(start+end-2*middle), b=end-start-a;
  const t=a===0?0:-b/(2*a);
  return t>0 && t<1 ? Math.max(0,-area(t)) : 0;
}

function checkpoints(positions, triangles, checkpoints) {
  const count = positions.length, parent = positions.map((_, i) => i);
  const result = new Map(), protectedVertices = new Set();
  let alive = count;
  const root = v => { while (v !== parent[v]) v = parent[v]; return v; };
  const snapshot = () => {
    if (checkpoints.includes(alive)) result.set(alive, parent.map(root));
  };
  snapshot();
  const goal = Math.min(...checkpoints);
  while (alive > goal) {
    const edges = new Map(), quadrics = positions.map(() => new Float64Array(10));
    for (let i = 0; i < triangles.length; i += 3) {
      const ids = [root(triangles[i]), root(triangles[i+1]), root(triangles[i+2])];
      if (new Set(ids).size < 3) continue;
      const [a,b,c] = ids.map(n => positions[n]);
      const u = b.map((x,k) => round(x-a[k])), v = c.map((x,k) => round(x-a[k]));
      const normal = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]];
      if (Math.sqrt(dot(normal,normal)) < 1e-12) continue;
      const [x,y,z] = unit(normal), d = -(x*a[0]+y*a[1]+z*a[2]);
      const q = [x*x,x*y,x*z,x*d,y*y,y*z,y*d,z*z,z*d,d*d];
      for (const n of ids) for (let k = 0; k < q.length; ++k) quadrics[n][k] += q[k];
      for (let j = 0; j < 3; ++j) {
        const a = ids[j], b = ids[(j+1)%3], code = Math.min(a,b)*count + Math.max(a,b);
        edges.set(code, (edges.get(code)||0)+1);
      }
    }
    const border = new Set();
    for (const [code,n] of edges) if (n === 1) {
      border.add(Math.floor(code/count)); border.add(code%count);
    }
    if (alive === count) for (const v of border) protectedVertices.add(v);
    function error(q, [x,y,z]) {
      return q[0]*x*x+2*q[1]*x*y+2*q[2]*x*z+2*q[3]*x+q[4]*y*y+
             2*q[5]*y*z+2*q[6]*y+q[7]*z*z+2*q[8]*z+q[9];
    }
    const candidates = [];
    for (const code of edges.keys()) {
      const a = Math.floor(code/count), b = code%count;
      const ab = error(quadrics[a],positions[b]), ba = error(quadrics[b],positions[a]);
      if (!border.has(a) && (ab <= ba || border.has(b))) candidates.push([ab,a,b]);
      else if (!border.has(b)) candidates.push([ba,b,a]);
    }
    candidates.sort((a,b) => a[0]-b[0] || a[1]-b[1] || a[2]-b[2]);
    const touched = new Set(), before = alive;
    const budget = Math.min(alive-goal, Math.floor(alive/4)+1);
    for (const [,a,b] of candidates) {
      if (before-alive >= budget) break;
      const from = root(a), to = root(b);
      if (from === to || touched.has(from) || touched.has(to)) continue;
      parent[from] = to; touched.add(from); touched.add(to); --alive;
      snapshot();
    }
    assert(alive < before, "Decimator stalled");
  }
  return {result, protectedVertices};
}

const u32 = values => {
  const bytes = Buffer.alloc(values.length * 4);
  values.forEach((v,i) => bytes.writeUInt32LE(v,4*i));
  return bytes;
};
const u16 = values => {
  const bytes = Buffer.alloc(values.length * 2);
  values.forEach((v,i) => bytes.writeUInt16LE(v,2*i));
  return bytes;
};
const f32 = values => {
  const bytes = Buffer.alloc(values.length * 4);
  values.forEach((v,i) => bytes.writeFloatLE(v,4*i));
  return bytes;
};

function targetShading(indices, remap, coarseIndices, originalShades, coarseShades) {
  const faces = [];
  const adjacent = new Map();
  for (let i = 0; i < coarseIndices.length; i += 3) {
    const face = coarseIndices.slice(i, i + 3);
    faces.push(face);
    for (const v of face) {
      if (!adjacent.has(v)) adjacent.set(v, []);
      adjacent.get(v).push(i / 3);
    }
  }
  const target = [];
  let retained = 0;
  for (let i = 0; i < indices.length; i += 3) {
    const mapped = indices.slice(i, i + 3).map(v => remap[v]);
    const distinct = [...new Set(mapped)];
    if (distinct.length === 3) {
      assert.deepEqual(mapped, faces[retained], 'Face order must survive each transition');
      target.push(coarseShades[retained++]);
    } else {
      const neighbors = (adjacent.get(distinct[0]) || []).filter(f => distinct.every(v => faces[f].includes(v)));
      target.push(neighbors.length ? neighbors.reduce((a, f) => a + coarseShades[f], 0) / neighbors.length : originalShades[i / 3]);
    }
  }
  assert.equal(retained, faces.length);
  return target;
}

function bakeTile(name, tileNumber) {
  const obj = objects.get(name);
  assert(obj && manifest.scenes[0].objects.includes(obj.id), name + ' is absent from the active scene');
  assert.deepEqual(obj.rotation, [0,0,0]);
  assert.deepEqual(obj.scale, [1,1,1]);
  const file = path.join('models', 'teren', name + '.tmdl');
  const authored = path.join(project, 'res', file);
  const model = readModel(fs.existsSync(authored) ? authored : path.join(project, '.res-baked', file));
  const objSha256 = checkObj(path.join(project, obj.model), model.tiers[0]);
  const {positions,index,triangles} = weld(model.tiers[0]);
  const ids = model.tiers.map(t => t.map(c => index.get(key(c.slice(0,3)))));
  const counts = ids.map(t => new Set(t).size);
  assert.deepEqual(counts, [289,145,72]);
  assert.deepEqual(ids.map(t => t.length / 3), [512,224,78]);
  const {result,protectedVertices} = checkpoints(positions, triangles, counts);
  const remaps = counts.map(n => result.get(n));
  const world = positions.map(p => p.map((x,k) => round(x + round(obj.position[k]))));
  assert.equal(protectedVertices.size, 64);
  for (const r of remaps) for (const v of protectedVertices) assert.equal(r[v], v);
  for (let level = 0; level < 3; ++level) {
    const surviving = [], r = remaps[level];
    for (let i = 0; i < triangles.length; i += 3) {
      const a = r[triangles[i]], b = r[triangles[i+1]], c = r[triangles[i+2]];
      if (a !== b && a !== c && b !== c) surviving.push(a,b,c);
    }
    assert.deepEqual(surviving, ids[level], name + ' exact oriented TMDL LOD ' + level);
  }
  const light = unit(settings.lightDir), material = model.kd[0] * obj.color[0];
  assert(model.kd.every(v => v === model.kd[0]) && obj.color.slice(0,3).every(v => v === obj.color[0]));
  const shades = model.tiers.map(t => t.filter((_,i) => i % 3 === 0).map(c =>
    round(Math.min(1, material * (settings.ambient + settings.diffuse * Math.max(0, dot(c.slice(3,6), light)))))));

  const gridX = tileNumber % 8, gridZ = Math.floor(tileNumber / 8);
  const bounds = [Math.min,Math.max].map(f => [0,1,2].map(k => f(...world.map(p => p[k]))));
  const base = [u32([gridX,gridZ]), f32(bounds.flat()), u32([positions.length]), f32(world.flat())];
  const morph = [u32([gridX,gridZ])];
  const tiers = [];
  for (let level = 0; level < 3; ++level) {
    const corners = ids[level];
    base.push(u32([corners.length/3]), u16(corners), f32(shades[level]));
    const tier = {triangles:corners.length/3, vertices:counts[level]};
    if (level < 2) {
      const remap = remaps[level+1];
      const targets = targetShading(corners, remap, ids[level+1], shades[level], shades[level+1]);
      morph.push(u16(remap), f32(targets));
      let maxTravel = 0, folds = 0;
      for (let i = 0; i < corners.length; i += 3) {
        const face = corners.slice(i,i+3);
        const src = face.map(v => world[v]), dst = face.map(v => world[remap[v]]);
        if (checkProjectedFold(src, dst) > 1e-6) ++folds;
        for (let j = 0; j < 3; ++j) maxTravel = Math.max(maxTravel, Math.hypot(...src[j].map((v,k) => v-dst[j][k])));
      }
      tier.facesWithNewIntermediateXZFold = folds;
      tier.maxTravelMeters = maxTravel;
    }
    tiers.push(tier);
  }
  const perimeter = [...protectedVertices].map(v => world[v]);
  return {base, morph, perimeter, report:{name, object:obj.id, gridX, gridZ, bounds, objSha256, tmdlSha256:model.sha256, tiers}};
}

function verifyEdges(tiles) {
  let edges = 0, samples = 0, maxGap = 0;
  for (let i = 0; i < tiles.length; ++i) {
    const a = tiles[i];
    for (const [axis, neighbor] of [[0, i%8 < 7 ? i+1 : -1], [2, i < 56 ? i+8 : -1]]) {
      if (neighbor < 0) continue;
      const b = tiles[neighbor];
      const edgeAxis = axis === 0 ? 2 : 0;
      const side = (tile, limit) => tile.perimeter.filter(p => p[axis] === limit).sort((u,v) => u[edgeAxis] - v[edgeAxis]);
      const limit = a.report.bounds[1][axis];
      assert.equal(limit, b.report.bounds[0][axis]);
      const left = side(a,limit), right = side(b,limit);
      assert.equal(left.length,17);
      assert.equal(right.length,17);
      for (let j = 0; j < left.length; ++j) {
        assert.equal(left[j][edgeAxis], right[j][edgeAxis]);
        maxGap = Math.max(maxGap, Math.abs(left[j][1] - right[j][1]));
        ++samples;
      }
      ++edges;
    }
  }
  return {adjacentPairs:edges, sharedSampleComparisons:samples, maxOriginalSeamHeightDifferenceMeters:maxGap, morphAddedSeamDisplacementMeters:0};
}

const tiles = names.map(bakeTile);
const edges = verifyEdges(tiles);
const terrain = Buffer.concat([Buffer.from('GMB1'), u32([tiles.length]), ...tiles.flatMap(t => t.base)]);
const morph = Buffer.concat([Buffer.from('GMM1'), u32([tiles.length]), ...tiles.flatMap(t => t.morph)]);
const summary = {
  tiles:tiles.length,
  verifiedTmdlTiers:tiles.length * 3,
  trianglesPerLevel:[0,1,2].map(l => tiles.reduce((n,t) => n + t.report.tiers[l].triangles,0)),
  foldsOnEachTransition:[0,1].map(l => tiles.reduce((n,t) => n + t.report.tiers[l].facesWithNewIntermediateXZFold,0)),
  ...edges,
  baseBytes:terrain.length, baseSha256:sha256(terrain),
  morphBytes:morph.length, morphSha256:sha256(morph)
};
fs.writeFileSync(path.join(destination, 'terrain.bin'), terrain);
fs.writeFileSync(path.join(destination, 'morph.bin'), morph);
fs.writeFileSync(path.join(destination, 'bake-report.json'), JSON.stringify({summary, tiles:tiles.map(t => t.report)},null,2) + '\n');
console.log(JSON.stringify(summary,null,2));
