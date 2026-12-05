"""Reproduce the demand, timing, funding and topology tables from the optical captures."""
import argparse, csv, gzip, json, sys
from pathlib import Path
from decode import main as signatures
from deadlines3 import main as deadlines
from measure import clocks, diagnostics
BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/'stage2runtime'),str(BASE/'stage2study')]
from audit_stream import analyze
from stream_trace import main as optical

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2)+'\n')

def main(a):
    w,z=a.work,a.stage2
    table=BASE/'regular/regular_patterns.hpp'
    sig=lambda run,out:signatures(run,out,a.pack/'QINDEX.BIN')
    sig(w/'runs/trace/pace40-stop-resume',w/'baseline-witness')
    q2=z/'runtime/final-cold'
    for name in ('S1','S1c','S2','S3','S2b','S3b'):
        r=w/'runs'/name
        sig(r/'stop-resume',w/'check'/name)
        diagnostics(r/'stop-resume',w/'reason'/name)
    for name in ('Q2','S1c','S2b','S3b'):
        r=w/'runs'/name; primary={}
        for speed in (20,40):
            pace=(z/'runtime/final-diagnostics'/f'rich-pace-{speed}') if name=='Q2' else (r/f'rich-pace{speed}')
            deadlines(pace,z/'stream'/f'feasible-strip-{speed}.csv.gz',w/'deadlines'/name/str(speed))
        if name=='Q2':
            primary={'legacyPrior':q2/'legacy-1','centralPrior':q2/'central-1','pace20Prior':q2/'pace-20-1','pace40Prior':q2/'pace-40-1','fresh40':w/'q2/q2-pace40'}
        else:
            primary={k:r/k for k in ('legacy-pilot','pace20','pace40')}
            for key in ('rich-legacy','rich-central','rich-pace20','rich-pace40','stop-resume'):
                run=r/key
                analyze(run,table)
                optical(argparse.Namespace(case=run,out=run/'derived'))
        save(w/'clocks/pilots'/f'{name}.json',{k:clocks(p) for k,p in primary.items() if p.is_dir()})
    cold=w/'cold/S3b'
    if cold.is_dir():
        runs={p.name:clocks(p) for p in sorted(cold.iterdir()) if (p/'guest/frames.csv.gz').is_file()}
        if len(runs)==12:save(w/'clocks/S3b-full.json',runs)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('work','stage2','pack'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
