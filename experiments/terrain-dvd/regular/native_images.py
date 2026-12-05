"""Verify the frozen A RGB against its original capture, pool and camera records."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import numpy as np
from PIL import Image
from pack_regular import sha


def read(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:return list(csv.reader(f))


def main(opt):
    out=opt.out;out.mkdir(parents=True,exist_ok=True)
    records=[]
    for arm,frames in [('moving',[1088,1092,1096,1104]),('held',[1690,1696])]:
        name=f'L96-seam-{arm}';run=opt.stage3/'runs'/name/'guest';e=opt.stage3/'evidence/terrain/seams/L96'/arm
        frozen=opt.bundle/'offline/inputs/central/raw/runs'/name/'guest'
        checks={}
        for k in ('s2-poses.csv','s2-geometry.csv','s2-visual-pool.csv'):
            assert read(run/k)==read(frozen/(k+'.gz')),k
            checks[k]=sha(frozen/(k+'.gz'))
        config=json.loads((e/'run.json').read_text())
        for frame in frames:
            png=e/f'frame-{frame:05}.png';tga=run/f's2-frame-{frame:05}.tga'
            p=np.asarray(Image.open(png).convert('RGB'));t=np.asarray(Image.open(tga).convert('RGB'))
            assert p.shape==(448,448,3) and np.array_equal(p,t),frame
            dst=out/f'A-central-{arm}-{frame}.png';shutil.copy2(png,dst)
            records.append(dict(image=dst.name,sha256=sha(dst),source=str(png.relative_to(opt.stage3)),tgaSHA256=sha(tga),
                tgaRGBMatches=True,frame=frame,poseAndGeometryAndPoolExactCSV=checks,run=config['case'],elf=config['elf_sha256'],
                pcsx2=config['pcsx2_sha256'],material=config['config']['material'],renderer=config['renderer'],
                scope='held static pose, differs from continuous replay' if frame==1690 else 'matched central replay pose'))
    for frame in (1188,1980):
        src=opt.bundle/f'offline/images/archived-A-{frame}.png';dst=out/f'A-legacy-{frame}.png'
        assert Image.open(src).size==(448,448);shutil.copy2(src,dst)
        records.append(dict(image=dst.name,sha256=sha(dst),source=str(src.relative_to(opt.bundle)),frame=frame,
                            run=f'A-signature-{frame}',scope='matched legacy turnaround'))
    (out/'images.json').write_text(json.dumps(records,indent=2)+'\n')
    print(len(records),flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for key in ('bundle','stage3','out'):a.add_argument(key,type=Path)
    main(a.parse_args())
