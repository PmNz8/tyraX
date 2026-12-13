"""Apply a small, checked overlay to the measured parent, preserving PLAY-Q."""
from paths18 import *
import build17,routes18
from build17 import change,span,build13

def load_base(arm):
    parent=PARENT/('playq/final' if arm=='play17' else 'final')
    folder=parent/'build'/arm
    b=doc(parent/'builds'/arm/'build.json')
    units={k:(folder/'src'/k).read_bytes() for k in b['source']}
    assert all(digest(v)==b['source'][k] for k,v in units.items())
    assert b['bake17']=='full' and b['trial17']=='flight' and b['mip17']==74
    assert (arm=='play17')==bool(b.get('queued17'))
    return b,units,folder

def media(units):
    d=units['dvd.hpp'].decode()
    for a,b in [('staging[10*','staging[17*'),('n>10','n>17'),('==1610514432','==1683128320')]:d=change(d,a,b)
    units['dvd.hpp']=d.encode()
    c=units['residency.hpp'].decode()
    c=change(c,'#include "dvd.hpp"','#include "dvd.hpp"\n#include "pages18.hpp"')
    c=change(c,'        I i=victim(frame,pending);','''        if(!Cover18::valid(src,l17,16916+classes+2*runs))return false;
        I i=victim(frame,pending);''')
    c=change(c,'        dst.key=pending;', '''        covers18[i].install(src,l17);
        dst.key=pending;''')
    c=span(c,'            constexpr U first[]','            e.submitted=', '''            I l=level(key);assert(l>=0&&l<=6);
            U addr=iz(key)*(256>>l)+ix(key);
            skip=0;
            const U sectors=seed18::sectors(l);
            if(!dvd.issue(dvd.lba+seed18::sectorStart(l)+addr*sectors,sectors)){++e.invalid;break;}
''')
    units['residency.hpp']=c.encode()

def inject(units,params):
    for name in ('seed18.hpp','pages18.hpp','scenery18.hpp'):units[name]=(HERE/name).read_bytes()
    if params['MODE']>=13:units['timber18.inc']=(HERE/'timber18.inc').read_bytes()
    if params['MODE']>=9:units['roof18.inc']=(HERE/'roof18.inc').read_bytes()
    if params['MODE']>=8:units['vector18.inc']=(HERE/'vector18.inc').read_bytes()
    if params['MODE']>=7:
        for name in ('cloud18.inc','fast18.inc'):units[name]=(HERE/name).read_bytes()
    if params['MODE']>=4:
        for name in ('walk18.inc','district18.inc'):units[name]=(HERE/name).read_bytes()
    if params['MODE']>=3:units['sprites18.inc']=(HERE/'sprites18.inc').read_bytes()
    media(units)
    if params['MODE']>=20:
        from cadence18 import install20
        install20(units)
    code=''.join(f'#define H18_{key} {int(value)}\n' for key,value in sorted(params.items()))
    units['config.hpp']=code.encode()+units['config.hpp']
    g=units['game.cpp'].decode()
    def after(needle,string):
        nonlocal g
        g=change(g,needle,needle+'\n'+string)
    after('#include "fence12.hpp"','#include "scenery18.hpp"')
    after('    scene.init(input+66624,inputEnd-input-66624,parts);',
          '    if(parts==3)flora::forest.init();')
    if params['RANGES']:
        units['config.hpp']+=b'namespace study::flora { inline int band18=-1; }\n'
        # Two capture-only builds. Leave camera, meshes and clocks alone.
        g=change(g,'        if(parts)scene.send(shot);','''        flora::band18=k<150?-1:I((k-150)/4);
        if(parts)scene.send(shot);''')
        if params['RANGES']==1:
            units['scene.hpp']=change(units['scene.hpp'].decode(),
                '            village.send();','            if(flora::band18!=18)village.send();').encode()
            units['scene.hpp']=change(units['scene.hpp'].decode(),
                '        if(active&2)village.release();','        if((active&2)&&flora::band18!=18)village.release();').encode()
    after('        if(parts)scene.send(shot);','        if(parts==3)flora::forest.draw(s,media);')
    if params['MODE']>=5:g=change(g,'flora::forest.draw(s,media);','flora::forest.draw(s,media,shot);')
    after('        if(parts)scene.release();','        if(parts==3)flora::forest.release();')
    after('        scene.record16(k);','        flora::forest.record(k,parts==3,witness);')
    after('    save16();','    flora::forest.save();')
    units['game.cpp']=g.encode()

def build(arm,parent='light17',mode='2',world='draft2',atlas='atlas1',*opts):
    folder=WORK/'build'/arm;src=folder/'src';dest=WORK/'builds'/arm
    if (dest/'build.json').exists():raise FileExistsError(dest)
    b,units,p=load_base(parent)
    if parent in ('light17','verifyLight'):routes18.install(units,change)
    options=dict(MODE=int(mode),LEAF=8400,STONE=16800,EDGE_R=178,MED_R=584,HIGH_R=1330,FAR_R=2100,PEAK_R=3350,ALPHA=46,TREE=25,HIGH=9,MID=15,UNDER=19,
                 PROFILE=0,BLEND=1,VECTOR=1,RANGES=0,ROCK_R=1870,ORDER=1,LONGFORM=0,EXPAND=1,CACHE=1,VEIL=1)
    for flag in opts:
        k,v=flag.split('=')
        assert k in options
        options[k]=int(v)
    if options['LONGFORM']:
        # A long out-and-back retains every post-cap decision and delivery,
        # unlike the older prefix-sampled long driver. Diagnostic only.
        assert parent=='light17' and b['logger']==1
        units['game.cpp']=change(units['game.cpp'].decode(),'reportBuffer[14*1024*1024]',
                                  'reportBuffer[18*1024*1024]').encode()
    info={}
    if options['MODE']:
        inject(units,options)
        pack=doc(DATA/world/'author18.json')['outputs']['pages64.bin']
        info.update(world18=world,atlas18=atlas,pages18=pack)
        for label in ('library','peaks'):
            file=DATA/atlas/(label+'.bin')
            blob=file.read_bytes()
            if label=='library' and options['MODE']>=13:
                from compact18 import compact
                blob=compact(blob)
            info[label+'18']=entry(write(folder/file.name,blob))
    for name,blob in units.items():write(src/name,blob)
    write(src/'h5.cpp',units['game.cpp'])
    for a,v in ((src/'ee/replay.bin','input.bin'),(folder/'material.bin','material.bin')):
        write(a,(p/v).read_bytes())
    native=build13.native;native.D=src;native.SOURCES=sorted(units)
    dest.mkdir(parents=True,exist_ok=True)
    build17.compiler(b)
    rec=build17.link17(native,folder,b,dest/'H6.elf',b['mip17'])
    for key in ('library','sdk','headers','compiler','gcc','compilerTarget','input'):assert rec[key]==b[key],key
    rev=os.environ.get('H18_REVISION') or subprocess.check_output(['git','rev-parse','HEAD'],cwd=HERE,text=True).strip()
    meta=dict(b)
    meta.update(rec)
    meta.update(**info,settings18=options,parent18=parent,revision=rev,baseline18=PIN)
    save(dest/'build.json',meta)
    save(dest/'map.json',build13.layout(folder))
    build17.build16.baseline.base.lab.keep(arm)
    print(arm,rec['elf'],rec['layout'].split('LOAD')[-1].splitlines()[0],flush=True)

def master(arm,target):
    d=GATE/'kit/large-maps-6'
    script=(d/'disc6.py').read_text(encoding='utf-8')
    b=doc(RESULTS/arm/'build.json')
    folder=DATA/b['world18']
    original='71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23'
    assert script.count(original)==2 and (folder/'pages64.bin').stat().st_size==1683128320
    scope={'__file__':str(d/'disc6.py'),'__name__':'master18'}
    exec(compile(script.replace(original,b['pages18']['sha256']),'<disc18>','exec'),scope)
    scope['master'](folder,WORK/('writer-'+target),WORK/'builds'/arm/'H6.elf',WORK/(target+'.iso'))

if __name__=='__main__':
    build17.metadata()
    for spec in sys.argv[1:]:
        k,*args=spec.split(':')
        if k=='dvd':master(*args)
        else:build(k,*args)
