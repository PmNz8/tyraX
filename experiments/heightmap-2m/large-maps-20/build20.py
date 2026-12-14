"""Integrate flight with the preserved optical game. No prior build is run."""
from pathlib import Path
import argparse, json, os, shutil, struct, subprocess, sys, zipfile

HERE=Path(__file__).resolve().parent
PARENT='2f2fc8a9756b7ac0237a67e9ef6ce7466f023263'
DISC='TyraX_H2_19_Talon_PLAY-Q.iso'
NAME='TyraX_H2_20_Kestrel_PLAY-Q'

def overlay(src,trace,previous):
    replace=previous.patch
    def edit(file,*changes):
        path=src/file
        text=path.read_text(encoding='utf-8')
        for before,after in changes:
            if isinstance(before,tuple):
                first=text.index(before[0])
                last=text.index(before[1],first+1)
                before=text[first:last]
            text=replace(text,before,after)
        path.write_text(text,encoding='utf-8',newline='\n')

    edit('pilot.hpp',(('    void manual(double dt){','    bool control(U route'),'''    void manual(double dt){
        using namespace flight20;
        pad.update();Stick u;
        if(pad.isConnected()){
            auto& b=pad.getPressed();auto& click=pad.getClicked();
            auto l=pad.getLeftJoyPad(),r=pad.getRightJoyPad();
            bite19=click.Cross;
            u.roll=std::clamp(axis(l.h)+!!b.DpadRight-!!b.DpadLeft,-1.f,1.f);
            u.pull=std::clamp(axis(l.v)+!!b.DpadDown-!!b.DpadUp,-1.f,1.f);
            u.look=axis(r.h,true);u.tilt=axis(r.v,true);
            u.toggle=click.Triangle;u.brake=b.L2;
            u.power=b.R2||b.Square;u.trim=!!b.R1-!!b.L1;
        }
        ride.step(*this,u,dt,tired19);
    }
'''))
    edit('scene.hpp',('#include "flight17.inc"','#include "flight17.inc"\n#include "rider20.inc"'),
         (('        constexpr I first[]={0,30,55,70}', '        float y0=float(q.contact)'),'''        float px=float(q.px-16384.),pz=float(q.pz-16384.);
        pose20(q,a,px,pz,dt);
'''),('if(a.h<=8.)','if(a.h<=9.)'),
         ('float desired=a.h<5.?support+lift*(float(q.contact)+5.f-support):y0;',
          '''q.clearance=y0-support;
            float desired=a.h<5.?support+lift*(float(q.contact)+5.f-support):y0;'''),
         ('y0=std::max(desired,support+.001f);','y0=std::max(desired,support+.001f);q.clearance=y0-support;'))
    edit('talon19.hpp',('energy=std::max(0.f,energy-dt*rate);',
                        '''if(flight20::ride.active)rate=flight20::ride.rate;
            energy=std::max(0.f,energy-dt*rate);'''))
    edit('panel19.inc',('U Limit=330;', 'U Limit=480;'),
         ("c=='@'?'A':c=='#'?'Z':c", "c=='@'?'A':c=='#'?'Z':c=='~'?'L':c"),
         ("if(c=='#')box", "if(c=='~'){box(x-1,y+5,3,1,color);box(x+1,y+4,3,1,color);}\n                if(c=='#')box"),
         ('    void paint(float energy', '#include "instrument20.inc"\n    void paint(float energy'),
         ('if(px<170&&py<68)px=173;', 'if(px<170&&py<68)px=173;\n                if(px>278&&py<69)px=276;'),
         ('        submit();','        flightMeter();\n        submit();'))
    # The PS2 projection, the horizontal terrain wedge and the exact boundary
    # fallback must use the same angle, including in lens comparison shots.
    edit('surface.hpp',('double h=1/std::sqrt(3.),near=', 'double h=flight20::ride.tangent,near='),
         ('constexpr double t=.5773502691896258;', 'double t=flight20::ride.tangent;'))
    edit('visibility.hpp',('constexpr double t=.5773502691896258;', 'double t=flight20::ride.tangent;'))
    edit('scenery18.hpp',('(-p[5]/p[0]-1.f)*.57735027f','(-p[5]/p[0]-1.f)*float(flight20::ride.tangent)'))
    edit('h5.cpp',('#include "budget.hpp"','#include "flight20.hpp"\n#include "budget.hpp"'),
         ('media.index();a.chase=chase;a.start(route);','''media.index();a.chase=chase;a.start(route);
    auto& ride=flight20::ride;
    if(!route||route==27)ride.start(float(a.heading),float(a.h));
    float lens=60.f;'''),
         ('        const double boom=chase?9.6*std::cos(a.pitch*rad):0.;','''#if H19_TRACE
        ride.reference(a,float(dt));
#endif
        if(ride.active)a.pitch=ride.cameraPitch(a.x,a.z);
        if(ride.fov!=lens){
            lens=ride.fov;
            tx::view.core.renderer3D.setFov(lens);
        }
        const double arm=ride.active?double(ride.boom):9.6;
        const double boom=chase?arm*std::cos(a.pitch*rad):0.;'''),
         ('double delta=a.yaw-priorYaw;', '''double delta=a.yaw-priorYaw;
        if(ride.active&&std::abs(delta)>360)delta=std::remainder(delta,360.);'''),
         ('const double desired=support+9.6*std::sin(cam.pitch)+.10+.94*std::clamp((a.h-2.)/3.,0.,1.);',
          '''const double axis=support+.10+.94*std::clamp((a.h-2.)/3.,0.,1.)+ride.bob;
            const double desired=axis+arm*std::sin(cam.pitch);'''),
         ('            shot.cameraRaise=cam.eye-desired;', '''            if(ride.active&&(a.h<=12||cam.pitch<0)){
                // Keep the eye on the visible side of a crest, including
                // the segment to the dragon during a low rear-view orbit.
                for(double f:{.33,.66}){
                    double x=a.x+(cx-a.x)*f,z=a.z+(cz-a.z)*f;
                    cam.eye=std::max(cam.eye,axis+(ahead(s,x,z)+.26-axis)/f);
                }
            }
            if(ride.active){
                // Immediate clearance when needed, damped return when a
                // crest leaves the arm during a steep low-altitude orbit.
                ride.relief=std::max(float(cam.eye-desired),ride.relief/(1.f+float(dt)*7.f));
                if(ride.relief<.001f)ride.relief=0;
                cam.eye=std::max(cam.eye,desired+ride.relief);
            }
            shot.cameraRaise=cam.eye-desired;'''),
         ('cam.eye-(desired-9.6*std::sin(cam.pitch))','cam.eye-axis'),
         ('std::max(.01,horizontal)), -10.*rad,65.*rad);',
          'std::max(.01,horizontal)), -10.*rad,(ride.active?89.8:65.)*rad);'),
         ('double f=1/std::sqrt(3.),near=s.cs','double f=ride.tangent,near=s.cs'),
         ('        if(staging){\n            if(arrival.ready','''        if(ride.active&&foot.moved>0)ride.terrain=float(foot.nextGround-foot.ground);
        if(staging){
            if(arrival.ready'''))
    if trace:
        edit('h5.cpp',('        hunt19::test.trace(k,','        hunt19::test.trace(cam,control-first,k,'),
             ('flora::forest.r:study::flora::Report{});','flora::forest.r:study::flora::Report{},choose-control,aligned-drained);'))
        edit('talon19.hpp',('#include "test19.inc"','#include "probe20.inc"'))
        return
    edit('h5.cpp',('a.fast?40:20);','U(ride.speed+.5f));'),
         ('            if(staging&&!arrival.pending)post17::add',r'''            if(!arrival.pending&&k%20==0)
                post17::add("H20 k=%u mode=%d v=%d vy=%d h=%d roll=%d nose=%d dir=%d orbit=%d phase=%d fov=%d\n",
                    k,int(ride.mode),int(ride.speed*100),int(ride.rise*100),int(a.h*100),int(ride.bank*10),
                    int(ride.nose*10),int(ride.heading*10),int(ride.orbit*10),int(ride.phase*1000),int(ride.fov*10));
            if(staging&&!arrival.pending)post17::add'''))

def compile_game(args):
    talon=args.talon.resolve()
    sys.path.insert(0,str(talon/'src'))
    import build19 as previous
    rush=args.rush.resolve()
    folder=args.work.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    kit=(args.kit.resolve() if args.kit else previous.bundle(rush,folder))
    sdk=kit/'tools/ps2dev'
    tools=sdk/'ee/bin'
    tyra=kit/'kit/large-maps-4/kit'
    def tool(name):return tools/('mips64r5900el-ps2-elf-'+name+'.exe')
    env=dict(os.environ,PS2DEV=str(sdk),PS2SDK=str(sdk/'ps2sdk'),
             PATH=os.pathsep.join([str(kit/'tools/ee-runtime'),str(tools),os.environ['PATH']]))
    def run(*cmd):
        r=subprocess.run(cmd,cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        output=r.stdout.decode(errors='replace')
        if r.returncode:raise RuntimeError(output)
        return output
    src=folder/'src'
    src.mkdir(exist_ok=True)
    arm='canopy18' if args.trace else 'play18'
    trace=arm!='play18'
    with zipfile.ZipFile(rush/'surowe/programy18.zip') as ar:
        base='build/'+arm+'/'
        b=json.loads(ar.read('builds/'+arm+'/build.json'))
        assert b['settings18']['MODE']==20 and b['logger']==int(trace) and b['validation']==0
        assert trace or b['queued17']
        for n in ar.namelist():
            if n.startswith(base+'src/') and n.endswith(('.cpp','.inc','.hpp')) and not n.endswith('game.cpp'):
                (src/Path(n).name).write_bytes(ar.read(n))
        for n in ('input.bin','material.bin','library.bin','peaks.bin'):
            (folder/n).write_bytes(ar.read(base+n))
    previous.overlay(src,trace)
    (folder/'wild.bin').write_bytes((talon/'wejscie/wild.bin').read_bytes())
    for name in ('talon19.hpp','wildlife19.inc','panel19.inc','birds19.inc') :
        shutil.copyfile(talon/'src'/name,src/name)
    for name in ('flight20.hpp','rider20.inc','instrument20.inc')+(('probe20.inc',) if trace else ()):
        shutil.copyfile(HERE/name,src/name)
    overlay(src,trace,previous)
    paths=[tyra/'inc',*(sdk/'ps2sdk'/d for d in ('ee/include','common/include','ports/include')),folder,src]
    flags=b['flags'][:8]+['-I'+d.as_posix() for d in paths]+b['flags'][14:17]
    for root,label in ((folder,'Kestrel'),(kit,'Kit')):
        for style in (str(root),root.as_posix()):
            flags.append('-fmacro-prefix-map='+style+'='+label)
    flags+=['-DH19_TRACE='+str(int(trace))]
    link=[b['link'][0],'-T'+(sdk/'ps2sdk/ee/startup/linkfile').as_posix(),
          '-L'+(sdk/'ps2sdk/ee/lib').as_posix(),'-L'+(sdk/'ps2sdk/ports/lib').as_posix(),
          '-O3','-Wl,-zmax-page-size=128','-L'+tyra.as_posix(),*b['link'][8:]]
    buildlog=run(tool('g++'),*flags,'-c',str(src/'h5.cpp'),'-o','game.o')
    (folder/'compile.log').write_text(buildlog)
    run(tool('g++'),'game.o',*link,'-o','game.sym')
    elf=folder/(NAME+'.elf')
    run(tool('strip'),'--strip-all','game.sym','-o',elf)
    with elf.open('rb') as f:
        header=f.read(52)
        f.seek(struct.unpack_from('<I',header,28)[0])
        ph=[struct.unpack('<8I',f.read(32)) for _ in range(struct.unpack_from('<H',header,44)[0])]
        segment,=[h for h in ph if h[0]==1]
    result=dict(arm=arm,bytes=elf.stat().st_size,load=segment[5],file=segment[4],bss=segment[5]-segment[4],
                wildlife=(folder/'wild.bin').stat().st_size,parent=PARENT)
    print(result,flush=True)
    (folder/'build20.json').write_text(json.dumps(result,indent=2))
    return elf

def master(talon,elf,out):
    # Keep the entire optical stream and its archived digest. Only the executable
    # grows. The two directory entries after it move by the same number of sectors.
    block=2048
    image=elf.read_bytes()
    lead=262
    pages=lead+(len(image)+block-1)//block
    delta=pages-2481
    with (talon/DISC).open('rb') as src:
        head=bytearray(src.read(lead*block))
        assert head[16*block+1:16*block+6]==b'CD001' and src.seek(0,2)==1688211456
        def put(k,before,after):
            assert struct.unpack_from('<I',head,k)[0]==struct.unpack_from('>I',head,k+4)[0]==before
            struct.pack_into('<I',head,k,after)
            struct.pack_into('>I',head,k+4,after)
        put(16*block+80,824322,824322+delta)
        for sector,off,name,old in [(259,106,'PAGES.BIN;1',2481),(260,68,'PAGES.SHA;1',824321),
                                    (259,196,'TYRAX.ELF;1',262)]:
            k=sector*block+off
            assert head[k+33:k+33+head[k+32]]==name.encode()
            if old==lead:put(k+10,4544328,len(image))
            else:put(k+2,old,old+delta)
        src.seek(2481*block)
        with out.open('xb') as disc:
            disc.write(head)
            disc.write(image)
            disc.write(bytes((-len(image))%block))
            assert disc.tell()==pages*block
            shutil.copyfileobj(src,disc,4<<20)
            assert disc.tell()==(824322+delta)*block
    print(out,'world LBA',pages,'growth',delta*block)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('rush',type=Path)
    parser.add_argument('talon',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('--kit',type=Path)
    parser.add_argument('--trace',action='store_true')
    parser.add_argument('--dvd',action='store_true')
    a=parser.parse_args()
    if a.dvd and a.trace:
        parser.error('Disc builds require the release settings')
    binary=compile_game(a)
    if a.dvd:master(a.talon,binary,binary.with_suffix('.iso'))
