"""Write a compact measured horizon comparison from the finalized guest reconstruction."""
import argparse
import json
from pathlib import Path
import numpy as np


def main(folder):
    text=['# Radius and altitude at submitted cuts','',
          'The table uses the same thirteen legacy cameras for all four exposure settings. The median P95 column is the median across those cameras of their individual 95th-percentile horizontal distances to visible terrain. The farthest hit is the largest individual pixel distance across those cameras. Ground far beyond a nominal radius can appear when a tile touches the circle and its complete mesh is submitted. The aggregate pixel count therefore counts camera-pixel observations. The immediate host predictor uses the same radius and 15,000-triangle cap with ideal availability.','',
          'These are terrain-only hit distances. The following table separately reports the result when the foreground sky dome also participates in the depth test. Its lower rim leaves some distant terrain visible.','',
          '| Radius | Terrain-only median hit P95, m | Terrain-only farthest hit, m | Host median hit P95, m | Host farthest, m | Pixels beyond radius | Maximum submitted area outside circle, m² | Pixels lost after frustum |',
          '|---|---:|---:|---:|---:|---:|---:|---:|']
    for label in ('256','384','512','whole'):
        src=folder/f'final-radius-{label}/guest-depth.json'
        rr=json.loads(src.read_text())['samples'];assert len(rr)==13
        def stat(source,field):return [r['quality'][field] if source=='guest' else r['hostPlan']['quality'][field] for r in rr]
        def p95(source):return np.median([v[1] for v in stat(source,'qHitXZP50P95P99') if v])
        def far(source):return max(v for v in stat(source,'qMaxXZ') if v is not None)
        out=sum(r['exposure']['visibleGroundPixelsBeyondRadius'] for r in rr)
        loss=sum(r['exposure']['pixelsLostAfterCull'] for r in rr)
        outside=max(r['exposure']['submittedOutsideRadius'] for r in rr)
        text.append(f'| {label} | {p95("guest"):.2f} | {far("guest"):.2f} | {p95("host"):.2f} | {far("host"):.2f} | {out:,} | {outside:,.1f} | {loss:,} |')
    scene=folder.parent/'gs-coverage/scene-horizon.md'
    if scene.exists():
        section=scene.read_text(encoding='utf8').split('## Dynamic GS readbacks')[0]
        text+=['','## Complete-scene distance at the same thirteen cameras','',section[section.index('| Radius |'):].strip(),'',
               'Actual flight RGB readbacks and the masked ground distances for each readback are in ../gs-coverage/scene-horizon.md.']
    text+=['','## Terrain-only survey at a 512 m radius','',
           'Each speed has nineteen sampled poses. The table shows the initial 32 m AGL, high 132 m AGL, settled 24 m AGL and restart phases. The reference is the original dense 2 m surface at the same camera. Nearest-hit distances use XZ. Shared-near depth uses the original terrain hit to assign each pixel to the 0–32 m band. A dash indicates an empty band.','',
           '| Horizontal speed | Frame | AGL, m | Submitted triangles | P95 hit, m | Farthest hit, m | Host P95 hit, m | Near depth P95, m | Original-only pixels |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for v in (20,40):
        rr=json.loads((folder/f'final-survey-{v}/guest-depth.json').read_text())['samples'];assert len(rr)==19
        for f,agl in ((0,32),(800,132),(1320,24),(1740,24)):
            r=next(s for s in rr if s['frame']==f);q=r['quality'];h=r['hostPlan']['quality'];near=q['radial']['0'].get('p95')
            near='—' if near is None else f'{near:.5f}'
            text.append(f'| {v} m/s | {f} | {agl} | {r["triangles"]:,} | {q["qHitXZP50P95P99"][1]:.2f} | {q["qMaxXZ"]:.2f} | {h["qHitXZP50P95P99"][1]:.2f} | {near} | {q["aOnly"]:,} |')
    text+=['','The raw JSON includes camera and actual cut, submitted area, exact area of the circle clipped to the map, pre-frustum coarse-tile excess, whole-tile overshoot after submission, sky and depth changes, and six nearest-hit distance bands. The per-frame sample CSV includes guest and bounded host distances. Per-run timings and all-frame coverage appear in the main report.','']
    (folder/'horizon.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('folder',type=Path);main(a.parse_args().folder)
