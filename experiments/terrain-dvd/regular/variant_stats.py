"""Measure the dense-lattice error distribution of every physically legal packed variant."""
import argparse
import csv
import gzip
import io
from pathlib import Path
import numpy as np
from pack_regular import read_source,stencil
from patterns import block_mask
from validate import Package


def main(args):
    p=Package((args.pack/'QINDEX.BIN').read_bytes(),(args.pack/'QGEOM.BIN').read_bytes())
    y=read_source(args.source);n=p.n;count=0
    with gzip.open(args.pack/'node-errors.csv.gz','rt') as f:exact=list(csv.DictReader(f))
    out=args.pack/'masked-distributions.csv.gz'
    with out.open('wb') as raw,gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as zipped,io.TextIOWrapper(zipped,newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['node','depth','mask','dense_vertex_count','lattice_rms_m','lattice_p95_m','top_decile_y_max_m','exact_surface_max_m'])
        for i,(x,z,w,depth) in enumerate(p.rect):
            s=w//n;b=2*s+1;nv=b*b
            dense=y[z:z+w+1,x:x+w+1].astype(float)
            ridge=dense>=np.percentile(dense,90)
            initial=np.zeros_like(dense)
            cache={}
            for mask in range(16):
                maximum=exact[i][f'mask_{mask}_exact_max_m']
                if not maximum:continue
                err=initial.copy()
                for j in range(0,n,2):
                    for k in range(0,n,2):
                        variant=block_mask(k,j,n,mask)
                        if mask and not variant:continue
                        key=(k,j,variant)
                        if key not in cache:
                            tri,weight=stencil(s,variant)
                            v=p.grids[i][j:j+3,k:k+3].astype(float).ravel()
                            interpolated=(v[tri[:,:nv]]*weight[:,:nv]).sum(axis=0).reshape(b,b)
                            cache[key]=abs(interpolated-dense[j*s:j*s+b,k*s:k*s+b])
                        err[j*s:j*s+b,k*s:k*s+b]=cache[key]
                if not mask:initial=err
                rms=float(np.sqrt(np.mean(err**2)));p95=float(np.percentile(err,95));ridgemax=float(err[ridge].max())
                assert err.max()<=float(maximum)+1e-8
                if not mask:
                    for got,field in [(rms,'baseline_lattice_rms_m'),(p95,'baseline_lattice_p95_m'),(ridgemax,'baseline_top_decile_y_max_m')]:
                        assert abs(got-float(exact[i][field]))<1e-8,(i,field,got)
                writer.writerow((i,depth,mask,w*w+2*w+1,rms,p95,ridgemax,maximum));count+=1
    print(n,count,flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('pack',type=Path);a.add_argument('source',type=Path);main(a.parse_args())
