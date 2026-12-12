"""Short PLAY timing probes. Keep all diagnostics outside the qualification.

Use a separate WORK under the independent rebuild, reusing its optical
images, host inputs and controller boot records. Do not write to the
ordinary acquisitions. No timing output until after step 2019.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import shutil
import build17
from build17 import HERE, BASE, WORK, RESULTS, read_json, save, sha, source
from seal17 import signature
import cadence17
import post17

PARENT=BASE.parent.parent
NORMAL=PARENT/'final'
OUT=RESULTS/'tables'
PROGRAMS={p+v+'17':n for p in 'dls' for v,n in (('Old','minC'),('New','play17'))}
MS=294912.
PERIOD=1001./60.
NONE=2**32-1
COLUMNS=('k step interval service flip control choose io issue poll install publish '
         'bake pack contact prep draw align release start done busy pages tri lba sectors').split()
INTRO="""    inline static unsigned issuedTicks,polledTicks,firstLba,readSectors;
    static inline unsigned now17(){
        unsigned t;
        asm volatile("mfc0 %0,$9":"=r"(t)::"memory");
        return t;
    }
"""
RECORD="""        U flip=stamp(),interval=flip-lastFlip;lastFlip=flip;
"""
RESET="""        Drive::issuedTicks=Drive::polledTicks=Drive::firstLba=Drive::readSectors=0;
"""


def changes():
    block=(HERE/'drive_probe17.inc').read_text('utf-8')
    return {'dvd.hpp':[
        ('struct Drive {\n','struct Drive {\n'+INTRO),
        ('return sceCdRead(start,n,staging,&mode)!=0;',
         'firstLba=start;readSectors=n;unsigned before17=now17();\n'
         '        bool accepted=sceCdRead(start,n,staging,&mode)!=0;\n'
         '        issuedTicks=now17()-before17;return accepted;'),
        ('if(sceCdSync(1))return 0;',
         'unsigned before17=now17();int waiting=sceCdSync(1);\n'
         '        polledTicks=now17()-before17;if(waiting)return 0;')],
        'game.cpp':[
        ('        Events event;\n',RESET+'        Events event;\n'),
        (RECORD,RECORD+block)]}


def units(original):
    if original=='minC':
        return source(original)
    assert original=='play17'
    base=NORMAL/'build'/original/'src'
    b=read_json(NORMAL/'results'/original/'build.json')
    assert all(sha(base/n)==v for n,v in b['source'].items())
    return {n:(base/n).read_bytes() for n in b['source']},b


def adapted(data,arm,undo=False):
    data=data.copy()
    rules=changes()
    if arm.startswith('s'):rules['game.cpp']+=post17.queued()
    if not arm.startswith('d'):rules['game.cpp']+=post17.bracket()
    for name,pairs in rules.items():
        if undo:pairs=pairs[::-1]
        text=data[name].decode()
        for before,after in pairs:
            if undo:before,after=after,before
            assert text.count(before)==1,(name,before[:50])
            text=text.replace(before,after)
        data[name]=text.encode()
    return data


def prepare():
    assert WORK.parent.parent==PARENT and WORK.parent.name=='drive17'
    build17.metadata()
    release=read_json(HERE/'results/release.json')
    identities={}
    for arm,original in PROGRAMS.items():
        raw,b=units(original)
        originalRoot=BASE if original=='minC' else NORMAL
        isnew=original=='play17'
        assert (release['programs'][original]['elf'] if isnew else release['base'][original])['sha256']==b['elf']
        assert sha(originalRoot/'builds'/original/'H6.elf')==b['elf']
        disc=read_json(originalRoot/'candidate.json')
        proof=release['discs']['candidate'] if isnew else release['base']['disc']
        assert all(disc[k]==v for k,v in proof.items())
        if not isnew:
            assert disc['files']['PAGES.BIN']['sha256']==release['base']['pages']['sha256']
        if isnew:assert signature(b['source'])==release['programs'][original]['source']
        assert not b['logger'] and not b['validation']
        patch=adapted(raw,arm)
        assert adapted(patch,arm,True)==raw
        target=WORK/'build'/arm
        dest=WORK/'builds'/arm
        if not (dest/'build.json').is_file():
            assert not (dest/'H6.elf').exists(),arm
            src=target/'src'
            (src/'ee').mkdir(parents=True,exist_ok=True)
            dest.mkdir(parents=True,exist_ok=True)
            for name,data in patch.items():build17.write(src/name,data)
            build17.write(src/'h5.cpp',patch['game.cpp'])
            build17.write(src/'ee/replay.bin',build17.payload(b))
            material=(NORMAL/'build/play17/material.bin').read_bytes() if isnew else b''
            if isnew:assert hashlib.sha256(material).hexdigest()==b['material17']
            build17.write(target/'material.bin',material)
            native=build17.build13.native
            native.D=src
            native.SOURCES=sorted(patch)
            build17.compiler(b)
            r=build17.link17(native,target,b,dest/'H6.elf',isnew)
            for key in ('library','sdk','headers','compiler','gcc','compilerTarget','input'):
                assert r[key]==b[key],key
            r.update(original17=original,probe17=sha(HERE/'drive_probe17.inc'))
            save(dest/'map.json',build17.build13.layout(target))
            save(dest/'build.json',r)
            save(RESULTS/arm/'build.json',r)
        r=read_json(dest/'build.json')
        assert r['probe17']==sha(HERE/'drive_probe17.inc')
        assert r['elf']==sha(dest/'H6.elf')
        assert set(patch)==set(r['source'])
        for name,data in patch.items():
            f=target/'src'/name
            assert f.read_bytes()==data and sha(f)==r['source'][name]
        assert (target/'src/h5.cpp').read_bytes()==patch['game.cpp']
        data=target/'material.bin'
        if isnew:assert sha(data)==b['material17']
        identities[arm]=dict(elf=r['elf'],original=original,play=b['elf'],restoredSource=signature(b['source']),
            probe=signature(r['source']),disc=disc['sha256'],pages=disc['files']['PAGES.BIN'])
        print(arm,'built',r['elf'],flush=True)
    save(OUT/'drive17-source.json',identities)
    return identities


def driver(name):
    code=cadence17.source()
    assert code.count('"-fastboot",str(image)')==1
    code=code.replace('"-fastboot",str(image)','"-fastboot","-elf",str(DIAGNOSTIC),str(image)')
    code=code.replace('if elapsed > 6200:', 'if k>=2060:new,keys,complete="finish",set(),True\n                if elapsed > 6200:')
    code=code.replace('override=False','override=True')
    code=code.replace('elf=rec["elf"]','elf=digest(DIAGNOSTIC),original=rec["elf"]')
    assert all(v in code for v in ['if k>=2060:', 'override=True', 'elf=digest(DIAGNOSTIC)', '"-elf"'])
    return code.replace('minB',name)


def acquire(arm,identities=None):
    if identities is None:identities=prepare()
    info=identities[arm]
    name=PROGRAMS[arm]
    primary=BASE if name=='minC' else NORMAL
    f=RESULTS/arm/'disc'
    data=f/'driver.json'
    boot=read_json(primary/'results'/name/'disc/run.json')
    assert not boot['hostfs'] and not boot['pine'] and '-elf' not in boot['flags']
    ref=read_json(NORMAL/'results/play17/disc/run.json')
    assert all(boot[k]==ref[k] for k in ('profile','application','bios','speed','gs'))
    assert boot['disc']==info['disc'] and boot['elf']==info['play']
    guest=WORK/'runs'/arm/'disc'
    exe=WORK/'builds'/arm/'TYRAX.ELF'
    if not data.exists():
        assert not guest.exists()
        assert not (WORK/'hold17').exists()
        f.mkdir(parents=True,exist_ok=True)
        if not exe.exists():shutil.copyfile(exe.with_name('H6.elf'),exe)
        assert sha(exe)==info['elf']
        image=primary/'candidate.iso'
        build17.os.environ['H2ISO']=str(image)
        scope=dict(vars(cadence17.pad.input15),WORK=primary,RESULTS=primary/'results',
                   SCRATCH=guest,EVIDENCE=data,DIAGNOSTIC=exe)
        exec(compile(driver(name),'<optical timing probe>','exec'),scope)
        print('Diagnostic override, original optical media',arm,flush=True)
        scope['run']()
    rec=read_json(data)
    assert rec['complete'] and rec['override'] and not rec['hostfs']
    assert '-unlimited' not in rec['command'] and '-elf' in rec['command'] and rec['original']==info['play']
    assert rec['elf']==info['elf'] and rec['disc']==info['disc']
    assert rec['log']==sha(guest/'emulog.txt')
    assert rec['application']==ref['application'] and rec['profile']==ref['profile']
    log=(guest/'emulog.txt').read_text(errors='replace')
    assert 'D17 done 1600' in log and 'H15 pad k=2040' in log
    return rec


def checked(arm,source):
    """Match PAD, guest counters, physical range and the actual optical base."""
    f=RESULTS/arm/'disc/driver.json'
    r=read_json(f)
    directory=WORK/'runs'/arm/'disc'
    path=directory/'emulog.txt'
    assert r['log']==sha(path) and r['complete'] and not r['stalls']
    assert r['elf']==source['elf']==sha(WORK/'builds'/arm/'TYRAX.ELF')==sha(WORK/'builds'/arm/'H6.elf')
    assert r['disc']==source['disc'] and r['original']==source['play']
    primary=BASE if PROGRAMS[arm]=='minC' else NORMAL
    boot=read_json(primary/'results'/PROGRAMS[arm]/'disc/run.json')
    assert r['disc']==boot['disc'] and r['profile']==boot['profile'] and r['application']==boot['application']
    cmd=r['command']
    assert r['override'] and not r['hostfs'] and '-unlimited' not in cmd and '-elf' in cmd
    assert Path(cmd[-1])==primary/'candidate.iso' and Path(cmd[cmd.index('-elf')+1])==WORK/'builds'/arm/'TYRAX.ELF'
    ini=directory/'data/PCSX2/inis/PCSX2.ini'
    config=ini.read_text(errors='replace').splitlines()
    for setting in ('EnablePINE = false','HostFs = false','EECycleRate = 0','EECycleSkip = 0','NominalScalar = 1'):
        assert setting in config
    log=path.read_text(errors='replace')
    extent=source['pages']
    assert 'H6 mounted DVD type=20 pages='+str(extent['lba']) in log
    assert not re.search(r'H6 FAIL|H17 lost-post|VM Paused|VM paused|Pausing VM',log)
    assert '(VMManager) Pausing...' not in log and 'fastCDVD = false' in config
    assert log.count('D17 done 1600')==1
    rows=[dict(zip(COLUMNS,map(int,s.split()))) for s in re.findall(r'D17 ((?:[0-9]+ ){25}[0-9]+)',log)]
    assert [a['k'] for a in rows]==list(range(400,2000))
    mark=not arm.startswith('d')
    extra=re.findall(r'P17 ((?:[0-9]+ ){4}[0-9]+)',log)
    assert len(extra)==int(mark)*1600 and log.count('P17 done 1600')==int(mark)
    for u,s in zip(rows,extra):
        k,post,through,z,h=map(int,s.split())
        assert k==u['k'] and post<=through
        u.update(block=post,through=through,z1024=z,left=h)
    sample=[s for s in r['samples'] if 400<=s['k']<2000]
    assert [s['k'] for s in sample]==list(range(400,2000,20))
    move=next(s['k'] for s in sample if s['asked'])
    assert move<=500
    for s in sample:
        k=s['k']
        u=rows[k-400]
        assert s['ok'] and s['fast'] and s['fly'] and not s['panel'] and not s['reason']
        assert s['busy']==u['busy'] and s['pages']==u['pages']
        assert s['pos'][0]==19449.5 and s['asked']==s['moved']
        if k>=move:
            assert s['intended']==['D'] and s['axes']==[255,127,127,127] and s['asked']>0
        if mark:
            assert abs(u['z1024']/1024.-s['pos'][1])<.00151 and u['left']==s['axes'][0]
    for x,y in zip(rows,rows[1:]):
        after=y['step']-x['service']-x['flip']
        assert after==y['interval']-y['service']-y['flip'] and after>=x.get('through',0)
        x['after']=after
    for u in rows:
        if u['start']!=NONE:
            assert u['sectors'] and u['issue'] and u['busy']==u['start']
            assert u['lba']>=extent['lba'] and (u['lba']+u['sectors']-extent['lba'])*2048<=extent['bytes']
        else:assert not u['sectors']
    if mark:
        assert all(u['left']==255 and u['z1024']>v['z1024'] for u,v in zip(rows[move-400:],rows[move-401:]))
    return rows,r,sha(ini)


def ms(n):return round(n/MS,6)


def describe(arm,src,rows,r,ini):
    marked=not arm.startswith('d')
    def stamp(x,y):
        data=dict(k=x['k'],pending=x['busy'],service=ms(x['service']),io=ms(x['io']),
                  align=ms(x['align']),after=ms(x['after']),nextInterval=ms(y['interval']),
                  nextStep=ms(y['step']),nextService=ms(y['service']))
        if marked:data.update(block=ms(x['block']),remaining=ms(x['after']-x['block']))
        return data
    padrows=[stamp(x,y) for x,y in zip(rows,rows[1:]) if x['k']%20==0 and x['busy']!=NONE]
    delayed=[stamp(x,y) for x,y in zip(rows,rows[1:]) if y['interval']>PERIOD*1.5*MS]
    maxima={n:ms(max(x[n] for x in rows if n in x)) for n in COLUMNS[1:19]+['after']+(['block','through'] if marked else [])}
    position=[s['pos'][1] for s in r['samples'] if s['k'] in (440,500,980,1000,1980)]
    reads=[u['start'] for u in rows if u['start']!=NONE]
    return dict(identity=src,log=r['log'],configuration=ini,application=r['application'],profile=r['profile'],
                frames=len(rows),samples=80,moving=sum(400<=s['k']<2000 and s['asked']>0 for s in r['samples']),
                firstMovingSample=next(s['k'] for s in r['samples'] if s['asked']),z=position,reads=len(reads),unique=len(set(reads)),
                installs=sum(u['done']!=NONE for u in rows),sectors=sum(u['sectors'] for u in rows),
                sumIntervals=ms(sum(x['interval'] for x in rows)),maxMs=maxima,
                lost=sum(max(0,int(u['interval']/(MS*PERIOD)+.5)-1) for u in rows),
                overPeriod=sum(x['service']>MS*PERIOD for x in rows),
                pending=sum(u['busy']!=NONE for u in rows),pendingSample=padrows,delayed=delayed,
                sequence=reads)


def measure():
    # Offline only. Never invoke the harness while inspecting a run.
    source=read_json(OUT/'drive17-source.json')
    data={}
    with (OUT/'drive17.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,['arm']+COLUMNS+['block','through','z1024','left','after'],lineterminator='\n')
        writer.writeheader()
        for arm in PROGRAMS:
            rows,rec,ini=checked(arm,source[arm])
            for u in rows:writer.writerow(dict(arm=arm,**u))
            a=data[arm]=describe(arm,source[arm],rows,rec,ini)
            print(arm,'lost',a['lost'],'service max',a['maxMs']['service'],'post max',a['maxMs']['after'],
                  'reads',a['reads'],'installs',a['installs'],'z',a['z'])
    report=dict(data=data,clockPerMs=int(MS),periodMs=PERIOD,none=NONE,span=[400,1999],
                scope='Optical PLAY probes with an ELF override at 100%, isolated from qualification. '
                'd: original prints. l: also time post-flip logging. s: defer output while a page is pending. '
                'The controller samples every 20 steps. z at 440,500,980,1000,1980. '
                'Durations in the summary are milliseconds. CSV uses EE ticks and z in 1/1024 m. '
                'Step is start-to-start ending at k, interval is flip-to-flip ending at k. '
                'After runs from flip k to the start of k+1. Block includes diagnostics, checks and stack accounting. '
                'Lost counts nearest nominal periods beyond the first. Delayed identifies the previous step.',
                csv=sha(OUT/'drive17.csv'))
    save(OUT/'drive17.json',report)
    return report


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('tasks',nargs='+',choices=['prepare','acquire','measure'])
    ids=None
    for task in args.parse_args().tasks:
        if task=='prepare':ids=prepare()
        if task=='acquire':
            if ids is None:ids=prepare()
            for a in PROGRAMS:acquire(a,ids)
        if task=='measure':measure()
