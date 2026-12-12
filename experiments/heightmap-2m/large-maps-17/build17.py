"""Apply the H2 terrain overlay to the measured C16b translation units."""
from bake17 import HERE, BAKE, BASE, CONFIG, sha, save
from paths16 import WORK, RESULTS, GATE, write, read_json
import os,subprocess,sys,hashlib,shutil,zipfile
import detail17
import build16
from build16 import change,span,build13

PUBLIC=HERE/'results'
SOURCE=__import__('pathlib').Path(os.environ['H17_SOURCE'])
MANIFEST=read_json(SOURCE/'SOURCES.json')
PIN="47de9c55069e953f35d32b6c97e734bf2adaf316"

def source(arm):
    b=MANIFEST['builds'][arm]
    assert MANIFEST['commit']==PIN and b['catalogue']=='anchored'
    assert sha(SOURCE/'source.zip')==MANIFEST['archive']=='3724d027cc7537dc05a4800dcdae6e19dfe67051e81a72ae562da22febb33117'
    with zipfile.ZipFile(SOURCE/'source.zip') as f:
        units={n:f.read(h+'/'+n) for n,h in b['source'].items()}
    assert all(hashlib.sha256(v).hexdigest()==b['source'][k] for k,v in units.items())
    path=SOURCE/arm/'build.json'
    assert sha(path)==b['receipt']
    return units,read_json(path)

def residency(src):
    src=span(src,'        if(Drive::le(src+8)','        I i=victim(frame,pending);','#include "page17.inc"\n')
    src=change(src,'        dst.key=pending;', '''        std::memcpy(pages17[i].index,staging17,4225);
        std::memcpy(pages17[i].kind,src+16916,classes);
        dst.key=pending;''')
    return span(src,'            constexpr U offset[]={0,1111490560','            e.submitted=tx::stamp()', '''            constexpr U first[]={0,65536,81920,86016,87040,87296,87360};
            I l=level(key);assert(l>=0&&l<=6);
            U addr=first[l]+iz(key)*(256>>l)+ix(key);
            skip=0;
            constexpr U sectors=9;
            if(!dvd.issue(dvd.lba+addr*sectors,sectors)){++e.invalid;break;}
''')

def surface(s):
    s=change(s,'struct Grid {','}\n#include "tint17.hpp"\nnamespace study {\nstruct Grid {')
    s=change(s,'    void update(I k,const float* raw){','#include "shade17.inc"\n    void update(I k,const float* raw){')
    s=change(s,'\n        if(Stats&&!fresh){','\n        update17(k,p);\n        if(Stats&&!fresh){')
    s=change(s,'if(valid15&&!dirty&&','if(valid15&&(!g||!g->dirty)&&!dirty&&')
    s=change(s,'        if constexpr(Stats)m.stored+=32+4*(w+east+north+south-4);','''        Tint17 scratch17[25];
        const Tint17* tones=counting?nullptr:patch17(scratch17,i,j,slot,collapse);
        const I tonePitch=slot<0||collapse?5:9;
        if constexpr(Stats)m.stored+=32+4*(w+east+north+south-4);''')
    s=change(s,'                m.sent+=8;', '''                row17(paint17+3*m.sent,tones+z*tonePitch,tones+(z+1)*tonePitch);
                m.sent+=8;''')
    s=change(s,'                auto* p=stream+3*m.sent;m.sent+=2;','''                auto* rgb=tones+z*tonePitch+x;
                quad17(paint17+3*m.sent,rgb,rgb+tonePitch);
                auto* p=stream+3*m.sent;m.sent+=2;''')
    s=change(s,'            const auto pt=[&](I u,I v)', '''            if(m.sent+top+bottom+left+right-2<=cam.cap){
                const auto* rgb=tones+z*tonePitch+x;
                auto* output17=paint17+3*m.sent;
                edge17(output17,rgb[0],rgb[1],rgb[tonePitch],top,left);
                edge17(output17,rgb[tonePitch+1],rgb[tonePitch],rgb[1],bottom,right);
            }
            const auto pt=[&](I u,I v)''')
    return s

def material(src):
    src=change(src,'    Tyra::Texture* texture=nullptr;', '''    Tyra::Texture* texture=nullptr;
    Tyra::StaPipColorBag palette17[tx::bagCount];
    ~Material(){
        if(texture){texture->core->data=nullptr;texture->clut->data=nullptr;delete texture;}
    }''')
    return span(src,'        Tyra::TextureBuilderData src;', '    }\n    void map(', '#include "material17.inc"\n')

def driver(game):
    return change(game,'        pool.raw[i]=media.slots[idx].h+', '''        native17[i]=pages17[idx].index+65*((z*8)%64)+(x*8)%64;
        kinds17[i]=pages17[idx].kind;
        pool.raw[i]=media.slots[idx].h+''')

def detail(units):
    for name in ('detail17.inc','submit17.inc'):
        units[name]=(HERE/name).read_bytes()
    def patch(file,*edits):
        src=units[file].decode()
        for a,b in edits:src=change(src,a,b)
        units[file]=src.encode()
    patch('tint17.hpp',('(.5f*(a.b+b.b)),128.f','(.5f*(a.b+b.b)),a.a'),
          ('static inline Tint17 middle17','#include "detail17.inc"\nstatic inline Tint17 middle17'))
    patch('surface.hpp',
          ('        ++pass15;', '        ++pass15;segments17=0;'),
          ('                span15.pass=pass15;m.sent+=span15.count;',
           '                span15.pass=pass15;m.sent+=span15.count;if(e<=H17_NEAR)note17(start15,m.sent);'),
          ('        Tint17 scratch17[25];','''        bool grain=!counting&&e<=H17_NEAR;
        Detail17 maps;
        if(grain)maps.set(kinds17[remap[slot]],e,i,j);
        Tint17 scratch17[25];'''),
          ('                row17(paint17+', '''                if(grain){
                    auto* d=coords17+3*m.sent;
                    if(maps.pitch==3){
                        for(I u=0;u<4;++u){
                            auto* c=maps.at(u,z);quad17(d+u*6,c,c+3);
                        }
                    }else{
                        const auto* c=maps.at(0,z);
                        row17(d,c,c+maps.pitch);
                    }
                }
                row17(paint17+'''),
          ('                quad17(paint17+', '''                if(grain){
                    const auto* c=maps.at(x,z);quad17(coords17+3*m.sent,c,c+maps.pitch);
                }
                quad17(paint17+'''),
          ('                auto* output17=paint17+3*m.sent;', '''                if(grain){
                    auto* dest=coords17+3*m.sent;
                    const auto* t=maps.at(x,z);
                    edge17(dest,t[0],t[1],t[maps.pitch],top,left);
                    edge17(dest,t[maps.pitch+1],t[maps.pitch],t[1],bottom,right);
                }
                auto* output17=paint17+3*m.sent;'''),
          ('        if(!counting&&!m.overflow)span15.count=', '''        if(grain)note17(start15,m.sent);
        if(!counting&&!m.overflow)span15.count='''))
    patch('game.cpp',('        U uvEnd=stamp();','        mat.select17(n);\n        U uvEnd=stamp();'))
    patch('material.hpp',('        if(!on)return;', '        setup17(uv);if(!on)return;'),
          ('    void map(', '#include "submit17.inc"\n    void map('))

def fast(units):
    units['morph17.inc']=(HERE/'morph17.inc').read_bytes()
    units['shade17.inc']=span(units['shade17.inc'].decode(),'    // Only an active grid','    const Tint17* patch17',
                              '#include "morph17.inc"\n').encode()
    units['tint17.hpp']=change(units['tint17.hpp'].decode(),'static B staging17[4225];','static B staging17[4225],changed17[Max];').encode()
    s=change(units['surface.hpp'].decode(),'        update17(k,p);\n','')
    s=change(s,'        if(!g.dirty){','        update17(k,p,fresh,edge);\n        if(!g.dirty){')
    s=change(s,'valid15&&(!g||!g->dirty)&&','valid15&&(!g||!(changed17[slot]&(1u<<((j&1)*2+(i&1)))))&&')
    units['surface.hpp']=s.encode()

def mipmap(units):
    units['mip17.hpp']=(HERE/'mip17.hpp').read_bytes()
    s=change(units['material.hpp'].decode(),'#pragma once','#pragma once\n#include "mip17.hpp"')
    s=change(s,'    ~Material(){','''    Tyra::Texture* mipLevels=nullptr;
    ~Material(){
        if(mipLevels){
            mipLevels->core->data=nullptr;mipLevels->clut->data=nullptr;delete mipLevels;
        }''')
    units['material.hpp']=s.encode()
    units['material17.inc']=(units['material17.inc'].decode()+"""
        src.width=128;src.height=256;src.name="FellMip17";
        src.data=const_cast<B*>(landscape17+sizeof(TintTable17));
        mipLevels=new Tyra::Texture(&src);
        bindMips17(texture,mipLevels);
""").encode()
    units['game.cpp']=change(units['game.cpp'].decode(),'        tx::send(n,b.buf);','''        mipReady17=mat.mipLevels&&tx::view.core.texture.isResident(mat.mipLevels);
        tx::send(n,b.buf);''').encode()
    units['game.cpp']=change(units['game.cpp'].decode(),'    printf("H6 complete legs=',r'''    printf("H17 mips=%u resident=%u\n",mipSends17,U(mipReady17));
    printf("H6 complete legs=''').encode()

def observe(units):
    units['evidence17.inc']=(HERE/'evidence17.inc').read_bytes()
    g=units['game.cpp'].decode()
    for a,b in (
        ('#include "cutlog13.hpp"','#include "cutlog13.hpp"\n#include "evidence17.inc"'),
        ('        if(detail)validation=fopen("host:H6.xyz","wb");','''        if(detail){
            validation=fopen("host:H6.xyz","wb");
            evidence17=fopen("host:H17.bin","wb");
            if(!evidence17)fail(55,0);
        }'''),
        ('        U before=H5_VALIDATE?', '''        const U beforeColors=digest(paint17,n*16);
        const U beforeUV=digest(mat.uv,n*16);
        U before=H5_VALIDATE?'''),
        ('        U crc=check(k,n,before);','''        U crc=check(k,n,before);
        if(digest(paint17,n*16)!=beforeColors||digest(mat.uv,n*16)!=beforeUV)fail(56,k);
        if(!mipReady17)fail(57,k);'''),
        ('        if(witness)write(validation,b.buf,16*n);',
         '        if(witness){write(validation,b.buf,16*n);witness17(k,n);}'),
        ('    if(validation)fclose(validation);','    if(validation){fclose(validation);fclose(evidence17);}')):
        g=change(g,a,b)
    units['game.cpp']=g.encode()

def tuning(units,trial):
    if trial=='trace':
        units['game.cpp']=change(units['game.cpp'].decode(),'        shot.bytesGS=scene.memory();',r'''        if(event.done!=none){
            const auto& g=pages17[event.slot];
            I l=level(event.done);
            U size=l<3?16<<(2*l):0;
            U color=crc32(0,g.index,4225),kind=crc32(0,g.kind,size);
            U heights=crc32(0,reinterpret_cast<const Bytef*>(media.slots[event.slot].h),16900);
            printf("H17 slot %u %u %u %u %u %u %u %u\n",k,event.done,event.slot,event.generation,event.evicted,heights,color,kind);
        }
        shot.bytesGS=scene.memory();''').encode()
        trial='flight'
    if trial in ('flight','flat'):
        units['flight17.inc']=(HERE/'flight17.inc').read_bytes()
        s=change(units['scene.hpp'].decode(),'#include "scene16.inc"','#include "scene16.inc"\n#include "flight17.inc"')
        s=change(s,'        q.actorY=y0;','        q.actorY=y0;light17(px,pz,float(a.h));')
        units['scene.hpp']=s.encode()
        units['scene16.inc']=change(units['scene16.inc'].decode(),'            actor.used=1704;', '''            actor.used=1704;
            wingBag.single=&wingTint;
            for(auto& stream:actor.bags)stream.color=&wingBag;''').encode()
        trial='bounds'
    if trial=='bounds':
        units['bounds17.hpp']=(HERE/'bounds17.hpp').read_bytes()
        units['material.hpp']=change(units['material.hpp'].decode(),'#include "mip17.hpp"','#include "mip17.hpp"\n#include "bounds17.hpp"').encode()
        units['game.cpp']=change(units['game.cpp'].decode(),'    printf("H17 mips=',r'''    printf("H17 refreshed=%u\n",updates17);
    printf("H17 mips=''').encode()
        trial='all'
    if trial=='pin':
        s=units['material17.inc'].decode()
        s=change(s,'            tx::bags[i].color=palette17+i;', '''            tx::bags[i].color=palette17+i;
            tx::bags[i].packageSize=tx::pipe.core.getMaxVertCountByParams(false,false,true);''')
        units['material17.inc']=s.encode()
        trial='all'
    if trial in ('wide','short','narrow','mid','large'):
        width={'wide':2520,'short':630,'narrow':900,'mid':1584,'large':2016}[trial]
        units['adapter.hpp']=span(units['adapter.hpp'].decode(),'constexpr int span=', 'constexpr int bagCount=',f'constexpr int span={width};\n').encode()
    elif trial in ('all','edges'):
        units['shift17.inc']=(HERE/'shift17.inc').read_bytes()
        units['tint17.hpp']=change(units['tint17.hpp'].decode(),'#include "detail17.inc"','#include "detail17.inc"\n#include "shift17.inc"').encode()
        s=units['surface.hpp'].decode()
        match='span15.offset>=start15' if trial=='all' else '(span15.offset==start15||(span15.offset>start15&&shape15!=65535))'
        s=change(s,'span15.offset==start15',match)
        s=change(s,'                span15.pass=pass15;', '''                if(span15.offset>start15){
                    int a=3*span15.offset,b=3*start15,c=3*span15.count;
                    advance17(stream,a,b,c);
                    advance17(paint17,a,b,c);
                    if(e<=H17_NEAR)advance17(coords17,a,b,c);
                    span15.offset=start15;
                }
                span15.pass=pass15;''')
        units['surface.hpp']=s.encode()
    else:raise KeyError(trial)

def link17(native,folder,b,path,mip):
    import inspect
    # Preserve the measured SDK, VU programs, library and all build flags.
    # Only the terrain sampling hook participates in this extra link step.
    name='_ZN4Tyra21StaPipQBufferRenderer14sendObjectDataEPNS_9StaPipBagEPNS_4M4x4EPNS_26RendererCoreTextureBuffersE'
    if (folder/'src/bounds17.hpp').exists():
        name+=',--wrap=_ZN4Tyra21StapipBagBBoxesCacher9getBBoxesEPKNS_4Vec4ERKjS5_S5_S5_'
    src=inspect.getsource(native.build)
    if mip:
        src=change(src,'    if check:',f"    link.insert(0,'-Wl,--wrap={name}')\n    if check:")
    # GCC's __FILE__ in assertions embeds absolute names even after strip.
    # Preserve the measured string literals without reading anything there.
    original=r'E:\TyraX-PR20-restore\Etap17\final\build'+'\\'+folder.name
    if str(folder)!=original:
        remap='-fmacro-prefix-map='+str(folder)+'='+original
        src=change(src,'    def run(*cmd):',f'    flags.append({remap!r})\n    def run(*cmd):')
    scope=dict(vars(native))
    exec(compile(src,'<link17>','exec'),scope)
    return scope['build'](folder,12,3,b['validation'],path)

def sources(parent,haze,near=-1,speed=0,mip=0):
    units,b=source(parent)
    old=b['preamble']
    pre=old+f"#define H17_HAZE {int(haze)}\n#define H17_NEAR {near}\n#define H17_MIP {mip}\n"
    units['config.hpp']=change(units['config.hpp'].decode(),old,pre).encode()
    for name in ('tint17.hpp','shade17.inc','page17.inc','material17.inc'):
        units[name]=(HERE/name).read_bytes()
    for name,edit in [('game.cpp',driver),('material.hpp',material),('surface.hpp',surface),('residency.hpp',residency)]:
        units[name]=edit(units[name].decode()).encode()
    if near>=0:
        units['game.cpp']=span(units['game.cpp'].decode(),'    if(mat.texture)for','    return crc;', '').encode()
        units['game.cpp']=change(units['game.cpp'].decode(),'        mat.map(b.buf,n);','').encode()
    if speed:fast(units)
    if near>0:
        assert near<=3
        detail(units)
    if mip:
        assert near>0
        mipmap(units)
    units['dvd.hpp']=change(units['dvd.hpp'].decode(),'==1481896960','==1610514432').encode()
    return units,b,pre

def payload(b):
    h=(GATE/'kit/large-maps-6/media/base.f32').read_bytes()
    data=h+bytes(60)+(BASE/'assets/anchored.bin').read_bytes()
    assert hashlib.sha256(data).hexdigest()==b['input']
    return data

def compiler(b):
    # The archived runtime omits only the installer's text label used by
    # native.build. Authenticate the compiler and libraries before adding
    # that label to an independent copy. Never edit the recovered kit.
    src=GATE/'tools/ps2dev'
    dst=WORK.parent/'sdk17'
    base=read_json(GATE/'kit/large-maps-4/ee/build.json')
    assert base['version']==b['version'] and base['compiler']==b['compiler']
    if not dst.exists():
        shutil.copytree(src,dst)
    assert sha(dst/'ee/bin/mips64r5900el-ps2-elf-g++.exe')==b['compiler']
    assert all(sha(dst/'ps2sdk'/n)==v for n,v in b['sdk'].items())
    marker=dst/'.ps2dev-base'
    if not marker.exists():marker.write_bytes(b['version'].encode('ascii')+b'\n')
    assert marker.read_text().strip()==b['version']
    os.environ['PS2DEV']=str(dst)
    os.environ['PS2SDK']=str(dst/'ps2sdk')

def build(arm,parent='CX',mode='full',style='clay',haze='0',near='-1',speed='0',mip='0',tours='0',prime='0',trial='base',recovery='off',window='0',queued=False):
    dest=WORK/'builds'/arm;folder=WORK/'build'/arm
    if (dest/'build.json').exists():raise FileExistsError(dest)
    src=folder/'src';(src/'ee').mkdir(parents=True,exist_ok=True)
    if mode=='control':
        units,b=source(parent)
        pre=b['preamble']
        assert int(tours)
    else:units,b,pre=sources(parent,int(haze),int(near),int(speed),int(mip))
    if trial=='flat':
        assert int(near)==3 and not int(prime)
        old=pre
        pre=change(pre,'#define H17_NEAR 3','#define H17_NEAR 0')
        units['config.hpp']=change(units['config.hpp'].decode(),old,pre).encode()
        near=0
    if trial!='base':tuning(units,trial)
    indexed=recovery.endswith('+indexed')
    if indexed:recovery=recovery.removesuffix('+indexed')
    retry=recovery.endswith('+retry')
    if retry:recovery=recovery.removesuffix('+retry')
    if recovery!='off' or int(window):
        from reentry17 import overlay
        overlay(units,change,recovery,int(window),b['validation'])
    if retry:
        import retry17
        retry17.overlay(units,change)
    if indexed:
        assert retry and recovery=='brief'
        import ticket17
        ticket17.overlay(units,change)
    if b['validation'] and int(mip):observe(units)
    if int(prime):
        assert int(near)>0
        units['game.cpp']=change(units['game.cpp'].decode(),'mat.select17(n);','mat.select17(n,arrival.pending&&k<4);').encode()
        units['submit17.inc']=change(units['submit17.inc'].decode(),'void select17(I count)','void select17(I count,bool preparing)').encode()
        units['submit17.inc']=change(units['submit17.inc'].decode(),'bool detail=false;','bool detail=preparing;').encode()
    if int(mip):
        # The harness can finish as soon as the done marker appears.
        g=units['game.cpp'].decode()
        end='    auto end=fopen("host:H6.done","wb");write(end,tail,sizeof(tail));fclose(end);\n'
        g=change(g,end,'')
        units['game.cpp']=change(g,'    printf("H6 complete legs=',end+'    printf("H6 complete legs=').encode()
    if int(tours):
        from paths17 import install
        install(units,change)
    if queued:
        assert arm=='play17' and parent=='minC' and not b['logger'] and not b['validation']
        from post17 import apply
        apply(units)
    for name,blob in units.items():write(src/name,blob)
    write(src/'h5.cpp',units['game.cpp'])
    write(src/'ee/replay.bin',payload(b))
    paint=detail17.sheet(BAKE/mode,style) if mode!='control' else b''
    if int(mip):paint+=detail17.mips(paint,style)
    if trial in ('flight','flat','trace'):
        assert int(mip) and (BAKE/'flight.bin').stat().st_size==33025
        paint+=(BAKE/'flight.bin').read_bytes()
    write(folder/'material.bin',paint)
    native=build13.native;native.D=src;native.SOURCES=sorted(units)
    dest.mkdir(parents=True,exist_ok=True)
    compiler(b)
    rec=link17(native,folder,b,dest/'H6.elf',int(mip))
    for key in ('library','sdk','headers','compiler','gcc','compilerTarget'):assert rec[key]==b[key],key
    for k in ('variant','opt','policy','options','objects','entry','links','fence','logger','render','edgeStrategy',
              'budgetVariant','dragonFix','routes','scene','anchors','catalogue16','mode16','cap16','flow','settlements'):
        rec[k]=b[k]
    rec.update(preamble=pre,parent17=parent,bake17=mode,detail17=style,haze17=int(haze),near17=int(near),fast17=int(speed),mip17=int(mip),tours17=int(tours),prime17=int(prime),trial17=trial,
               material17=hashlib.sha256(paint).hexdigest(),materialBytes17=len(paint),
               revision=os.environ.get('H17_REVISION') or subprocess.check_output(['git','rev-parse','HEAD'],cwd=HERE,text=True).strip())
    if recovery!='off' or int(window):rec.update(recovery17=recovery,window17=int(window))
    if retry:rec.update(retry17=True)
    if indexed:rec.update(indexed17=True)
    if queued:
        rec.update(queued17=True,postSources={p:sha(HERE/p) for p in
                    ('post17.py','postflip17.inc','post_pulse17.inc')})
    save(dest/'build.json',rec)
    save(dest/'map.json',build13.layout(folder))
    build16.baseline.base.lab.keep(arm)
    print(arm,rec['elf'],flush=True)

def master(arm,target):
    # Reuse the pinned writer, timestamp and path table layout. Substitute
    # only the digest of the page extent in the template and its evidence.
    d=GATE/'kit/large-maps-6'
    script=(d/'disc6.py').read_text(encoding='utf-8')
    mode=read_json(RESULTS/arm/'build.json')['bake17']
    pages=BAKE/mode/'pages64.bin'
    digest=read_json(BAKE/('pack-'+mode+'.json'))['outputs']['pages64.bin']['sha256']
    original='71c601cc6003f5c6039c0eeb359004c668495a75e0507ba258714783b32d6c23'
    assert script.count(original)==2 and pages.stat().st_size==1610514432
    scope={'__file__':str(d/'disc6.py'),'__name__':'master17'}
    exec(compile(script.replace(original,digest),'<disc17>','exec'),scope)
    scope['master'](pages.parent,WORK/('writer-'+target),WORK/'builds'/arm/'H6.elf',WORK/(target+'.iso'))

def metadata():
    for path in ('models.json','world.json','catalogues/anchored.json'):
        write(RESULTS/path,(BASE/'results'/path).read_bytes())

if __name__=='__main__':
    metadata()
    for job in sys.argv[1:]:
        action,*args=job.split(':')
        if action=='dvd':master(*args)
        else:build(action,*args)
