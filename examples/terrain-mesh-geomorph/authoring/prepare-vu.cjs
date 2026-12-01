const fs = require('node:fs');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
const os = require('node:os');
const root = path.resolve(__dirname, '..');
const repo = path.resolve(__dirname, '../../..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'terrain-vu-sources-'));
const editor = process.argv[2] || path.join(repo, 'build', process.platform === 'win32' ? 'tyrax-editor.exe' : 'tyrax-editor');
execFileSync(editor, ['--vu-emit', tmp], {stdio: 'ignore'});

function replace(source, pattern, replacement) {
  if (!pattern.test(source)) throw new Error('The input VU ABI changed. Missing: ' + pattern);
  return source.replace(pattern, replacement);
}
function segment(source, first, next, replacement) {
  const a = source.indexOf(first), b = source.indexOf(next, a + first.length);
  if (a < 0 || b < 0) throw new Error('The input VU source changed at ' + first);
  return source.slice(0, a) + replacement + source.slice(b);
}
// Source XYZ/base luminance and delta XYZ/delta luminance each occupy one qword.
// The very same register contains positions and shade while computing the morph.
function decode(doneLabel) {
  const lines = [
    '    ilw.z      morphFlag, 15(vi00)  ; float flags use their low 16 bits',
    '    ibeq       morphFlag, vi00, ' + doneLabel,
    '    lq         morphConstants, 15(vi00)  ; x = weight, y = opaque alpha',
  ];
  for (let i = 1; i <= 3; ++i) {
    const p = 'vertex'+i, d = 'color'+i;
    lines.push('    mul        '+d+', '+d+', morphConstants[x]',
               '    add        '+p+', '+p+', '+d,
               '    add.xyz    '+d+', vf00, '+p+'[w]',
               '    mul.w      '+d+', vf00, morphConstants[y]',
               '    mul.w      '+p+', vf00, vf00[w]');
  }
  lines.push(doneLabel+':');
  return lines.join('\n')+'\n';
}
const outputs = [
  ['cull', 'c', 'TerrainMorphCull'], ['clip', 'c', 'TerrainMorphClip'],
  ['cull', 'tc', 'TerrainWireCull'], ['clip', 'tc', 'TerrainWireClip']
];
for (const [kind, material, name] of outputs) {
  const textured = material === 'tc';
  const emit = fs.readFileSync(path.join(tmp,'stapip_'+kind+'_'+material+'_vu1.vclpp'),'utf8').replace(/\r/g,'');
  let s = emit.slice(emit.indexOf('.syntax new'));
  s = replace(s,/^\.name +\w+/m,'.name '+name);
  s = replace(s,/^#vuprog +\w+/m,'#vuprog '+name);
  const tagLoads=s.split('\n').filter(line=>/^\s+lq\s+(gifSetTag|lodGifTag|testsTag|alphaGifTag|texBufferClutGifTag),/.test(line));
  // Keep each packet's GIF state live only until its store. Holding it around
  // the repeated batch loop can let OpenVCL reuse a tag register.
  s=s.split('\n').filter(line=>!tagLoads.includes(line)).join('\n');
  s=replace(s,/^    sq\s+gifSetTag, 0\(destAddress\)/m,tagLoads.join('\n')+'\n$&');
  if(kind==='cull') {
    s=segment(s,'    ibgez      spotEnabled, unlitVertexLoop','unlitVertexLoop:\n','');
    s=replace(s,/^    mula\s+acc, mvp\[0\], vertex1\[x\]/m,decode('cullPositionReady')+'$&');
  } else {
    const head=s.indexOf('triLoop:\n');
    const n=s.indexOf('    ilw.y      sceFlag, 8(vi00)',head);
    const end=s.indexOf('sharedAttributesReady:\n',n);
    if(n<0||end<0) throw new Error('Unrecognized clip corner stream');
    if (textured) {
      // The stock TC loop has already loaded positions, colours and UVs.
      // This sample always supplies a colour stream. Drop its single-colour path.
      const multiColor = s.indexOf('multiColor:\n', head);
      if (multiColor < head || multiColor >= n) throw new Error('Unrecognized textured clip loop');
      s=s.slice(0,head)+'triLoop:\n'+s.slice(multiColor+'multiColor:\n'.length,n)
          +decode('clipPositionReady')+s.slice(end);
    } else {
      s=s.slice(0,n)+[1,2,3].map(i=>'    lq         color'+i+', '+(i-1)+'(colorData)').join('\n')+'\n'+decode('clipPositionReady')+s.slice(end);
    }
  }
  // The terrain is prelit. Its wire variant carries the ordinary corner UVs.
  s=s.split('\n').filter(line=>!/^    (lq\s+(spotPos|spotDirV|spotColV|singleColor),|ilw\.y\s+spotEnabled,)/.test(line) || kind==='cull' && /singleColor,/.test(line)).join('\n');
  const credit='; Terrain geomorph program derived from TyraX '+kind+' colour renderer.\n; Tyra / TyraX, Apache License 2.0. Reproduce with authoring/prepare-vu.cjs.\n';
  fs.writeFileSync(path.join(root,'src','terrain_'+(textured?'wire_':'')+kind+'.vclpp'),credit+s);
}
const stockBBox = path.join(repo,'vendor/tyra/engine/src/renderer/3d/pipeline/static/core/bag/packaging/stapip_bag_packages_bbox.cpp');
let bbox = fs.readFileSync(stockBBox,'utf8').replace(/\r/g,'');
bbox = replace(bbox, /#include <tamtypes.h>/, '#include "terrain_bounds.hpp"\n#include <tamtypes.h>');
bbox = replace(bbox, /bboxParts->push_back\(RenderBBox\(t_vertices \+ i \* splitPartSize, partSize\)\);/, 'bboxParts->push_back(terrainvu::partBounds(t_vertices, i * splitPartSize, partSize));');
bbox = replace(bbox, /\(\*bboxParts\)\[i\] = CoreBBox\(t_vertices \+ i \* splitPartSize, partSize\);/, '(*bboxParts)[i] = terrainvu::partBounds(t_vertices, i * splitPartSize, partSize);');
fs.writeFileSync(path.join(root,'src/terrain_package_bounds.cpp'),bbox);
console.log('Prepared the filled and wire VU1 programs and endpoint-aware package boxes.');
