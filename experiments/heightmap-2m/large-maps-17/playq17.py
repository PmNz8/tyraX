"""Rebuild the optional queued version of the SAME PLAY renderer, in isolation.

The ordinary C17c manifest stays immutable, including its original PLAY
console writes. Compare every generated file before accepting the second
disc. No tuning or changes to the scored renderer, DVD data or controls.
"""
from pathlib import Path
import argparse
import post17
import seal17
from build17 import HERE, BASE, BAKE, WORK, RESULTS, build, master, metadata, read_json, save, sha
from release17 import parameters

NORMAL=BASE.parent.parent/'final'
OUT=RESULTS/'tables'
ARM='play17'


def check():
    assert WORK.parent.parent==NORMAL.parent and WORK.parent.name=='playq'
    assert BAKE==NORMAL.parent/'dane'
    spec=read_json(HERE/'results/release.json')
    ref=read_json(NORMAL/'results'/ARM/'build.json')
    assert ref['elf']==sha(NORMAL/'builds'/ARM/'H6.elf')==spec['programs'][ARM]['elf']['sha256']
    raw={n:(NORMAL/'build'/ARM/'src'/n).read_bytes() for n in ref['source']}
    hashes={n:seal17.reader(NORMAL/'build'/ARM/'src'/n)['sha256'] for n in raw}
    assert ref['source']==hashes and seal17.signature(hashes)==spec['programs'][ARM]['source']
    post17.apply(raw)
    return spec,ref,raw


def prepare():
    spec,ref,raw=check()
    b=WORK/'builds'/ARM/'build.json'
    if not b.exists():
        metadata()
        build(*parameters(ARM),queued=True)
    job=read_json(b)
    assert job['queued17'] and not job['logger'] and not job['validation']
    assert all(sha(HERE/n)==h for n,h in job['postSources'].items())
    assert all(job[n]==ref[n] for n in ('library','sdk','headers','compiler','gcc','compilerTarget',
        'input','material17','budgetVariant','render','haze17','detail17','trial17','recovery17',
        'indexed17','retry17','window17','bake17','flow','settlements','mode16','objects','entry','options'))
    assert set(raw)==set(job['source'])
    for n,d in raw.items():assert (WORK/'build'/ARM/'src'/n).read_bytes()==d,n
    delta=[n for n in raw if job['source'][n]!=ref['source'][n]]
    assert delta==['game.cpp']
    info=seal17.program(ARM)
    stock=spec['programs'][ARM]
    assert all(info[n]==v for n,v in stock.items() if n not in ('elf','layout','source'))
    if not (WORK/'candidate.iso').exists():master(ARM,'candidate')
    disc=seal17.iso('candidate',ARM)
    original=spec['discs']['candidate']
    assert set(original['files'])==set(disc['files'])
    for n,v in original['files'].items():
        if n!='TYRAX.ELF':
            assert all(disc['files'][n][k]==v[k] for k in ('bytes','sha256'))
    result=dict(core=spec['source'],release=sha(HERE/'results/release.json'),same=stock['unitCount']-1,
                changed=delta,patch=job['postSources'],play=info,original=stock['elf'],
                originalDisc=original['sha256'],disc=disc,loadedDelta=info['layout']['loaded']-stock['layout']['loaded'],
                discDelta=disc['bytes']-original['bytes'])
    save(OUT/'playq17.json',result)
    path=HERE/'results/playq17.json'
    if path.exists():assert read_json(path)==result,'PLAY queue verification failed'
    print('PLAY-Q',info['elf'],disc['sha256'],'load / disc deltas',result['loadedDelta'],result['discDelta'],flush=True)
    return result


if __name__=='__main__':prepare()
