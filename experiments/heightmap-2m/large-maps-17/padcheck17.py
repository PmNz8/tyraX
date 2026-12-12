"""Separate delivery of directional input to PCSX2 from movement in the game."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def observes(row, key):
    a,b=row['axes'][:2]
    return dict(A=a<104, D=a>152, W=b<104, S=b>152)[key]


def window(row):
    state=row.get('window')
    if not state:
        return None
    return dict(valid=state['targetValid'], foreground=state['target']==state['foreground'],
                focused=state['target']==state['focus'], minimized=state['minimized'])


def observe(folder, tour=False):
    # Reopen the emulator log and check the prefix used by the controller.
    # A few later samples can be printed while the last F8 write drains.
    path=folder/'results'/('valley-pad.json' if tour else 'controller16.json')
    log=folder/('pad-valley' if tour else 'pad-standalone')/'emulog.txt'
    return analyse(path,log)


def analyse(path,log,*,complete=True):
    data=read(path)
    assert data['complete'] is complete and not data['hostfs'] and not data['override']
    assert '-elf' not in data['command'] and sha(log)==data['log']
    rows=data['samples']
    lines=[line.split('H15 pad ',1)[1] for line in log.read_text(errors='replace').splitlines()
           if 'H15 pad k=' in line]
    assert len(lines)>=len(rows)>0
    for i,r in enumerate(rows):
        raw=dict(re.findall(r"(\w+)=([-\d.,]+)",lines[i]))
        for field in 'k ok bits fly fast panel reason pages busy'.split():
            assert r[field]==int(raw[field])
        for field in 'h yaw asked moved'.split():
            assert r[field]==float(raw[field])
        for field in ('axes','pos'):
            assert r[field]==[float(v) for v in raw[field].split(',')]
        assert r['k']==i*20
    # Inherit the directional thresholds and two-record lookback of decision15.
    # Also require the intervening sample to hold the same intended keys.
    holds=[]
    for i,r in enumerate(rows):
        if i<2 or r['panel'] or not r['ok']:
            continue
        keys=set(r['intended']) & set('WASD')
        if len(keys)!=1 or any(rows[i-d]['intended']!=r['intended'] for d in (1,2)):
            continue
        key,=keys
        holds.append((r['k'],observes(r,key)))
    actions=[]
    for stall in data['stalls']:
        i=stall['record']
        first=i
        def neutral(r):
            return (r['intended']==rows[i]['intended'] and not r['panel'] and r['ok'] and
                    not r['asked'] and not r['moved'] and all(abs(axis-127)<=2 for axis in r['axes']))
        assert rows[i]['k']==stall['k']
        if not complete and not neutral(rows[i]):
            # A failed run can end against a boundary with nonzero axes.
            # Do not silently classify a non-moving edge as a neutral pad.
            r=rows[i]
            assert not r['asked'] and not r['moved'] and r['ok']
            actions.append(dict(at=r['k'],pos=r['pos'],axes=r['axes'],keys=r['intended']))
            continue
        assert neutral(rows[i])
        while first and neutral(rows[first-1]):
            first-=1
        key,=set(rows[i]['intended']) & set('WASD')
        last=i
        while last+1<len(rows) and neutral(rows[last+1]):
            last+=1
        episode=rows[first:last+1]
        edges=[e[2] for e in data['allEdges'] if e[0]==stall['k'] and e[1]==key and e[4]]
        later=next((x for x in rows[last+1:] if observes(x,key) and x['moved']>0),None)
        actions.append(dict(key=key,first=episode[0]['k'],last=episode[-1]['k'],samples=len(episode),
            previous=window(rows[first-1]) if first else None,atStart=window(episode[0]),
            stablePosition=all(r['pos']==episode[0]['pos'] for r in episode),
            noOutstandingRead=all(r['busy']==4294967295 for r in episode),
            reissuedAt=stall['k'],releaseAndPress=edges==[False,True],
            resumed=dict(k=later['k'],axes=later['axes'],moved=later['moved'],
                         window=window(later)) if later else None))
    valid=[r for r in rows if not r['panel'] and r['ok']]
    requested=[r for r in valid if r['asked']>0]
    return dict(disc=data['disc'],elf=data['elf'],application=data['application'],profile=data['profile'],
        log=sha(log),samples=len(rows),ignoredTail=len(lines)-len(rows),valid=len(valid),
        panel=sum(bool(r['panel']) for r in rows),missingPadAfterPanel=sum(not r['panel'] and not r['ok'] for r in rows),
        requested=len(requested),movedAsRequested=sum(r['moved']==r['asked'] for r in requested),
        shortened=[r['k'] for r in requested if r['moved']<r['asked']],
        directionalHolds=len(holds),mismatch=[k for k,yes in holds if not yes],
        hostLimited='-unlimited' not in data['command'],stalls=actions,edges=len(data['allEdges']),
        failedPosts=sum(not e[4] for e in data['allEdges']))


def all_axes(path):
    """Second check for the specific digital PCSX2 keyboard profile.

    Run after analyse(). Include orthogonal directions, neutral positions
    and buttons even when the requested axis was delivered. This check is
    deliberately exact and is not appropriate for a physical analogue pad.
    """
    rows=read(path)['samples']
    bad=[]
    n=0
    for i,r in enumerate(rows):
        if i<2 or r['panel'] or not r['ok']:continue
        if any(rows[i-d]['intended']!=r['intended'] for d in (1,2)):continue
        keys=set(r['intended'])
        assert keys<=set('WASDEIJH1')
        assert len(keys&set('AD'))<=1 and len(keys&set('WS'))<=1
        axes=[0 if 'A' in keys else 255 if 'D' in keys else 127,
              0 if 'W' in keys else 255 if 'S' in keys else 127,
              255 if 'H' in keys else 127,127]
        buttons=sum(v for k,v in (('E',32),('1',64),('I',128),('J',256)) if k in keys)
        n+=1
        if r['axes']!=axes or r['bits']!=buttons:
            bad.append(dict(k=r['k'],keys=r['intended'],expected=axes,actual=r['axes'],
                            buttons=buttons,bits=r['bits']))
    groups=[]
    for p in bad:
        k=p.pop('k')
        if groups and groups[-1]['last']==k-20 and groups[-1]['state']==p:
            groups[-1]['last']=k
            groups[-1]['n']+=1
        else:groups.append(dict(first=k,last=k,n=1,state=p))
    return dict(checked=n,mismatched=len(bad),episodes=groups)


def summary(folder):
    expected=read(Path(__file__).parent/'results/release.json')
    valid={expected['base']['disc']['sha256']:expected['base']['minC']['sha256'],
           expected['discs']['candidate']['sha256']:expected['programs']['play17']['elf']['sha256']}
    result=dict(long=observe(folder))
    if (folder/'results/valley-pad.json').exists():
        result['valley']=observe(folder,True)
    receipt=read(folder/'results/standalone16.json')
    for r in result.values():
        assert receipt['disc']==r['disc'] and valid[r['disc']]==r['elf']==receipt['elf']
        assert receipt['profile']==r['profile'] and receipt['pcsx2']==r['application']
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    evidence=summary(args.folder)
    data=(json.dumps(evidence,sort_keys=True,indent=2)+'\n').encode()
    if args.out:
        if not args.out.exists():
            args.out.parent.mkdir(parents=True,exist_ok=True)
            with args.out.open('xb') as f:
                f.write(data)
        assert args.out.read_bytes()==data
    print(data.decode())
