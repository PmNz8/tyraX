"""Build from selected Rush inputs. No historical build, world bake or emulator required."""
from pathlib import Path
import argparse, json, os, shutil, struct, subprocess, zipfile

HERE=Path(__file__).resolve().parent
PARENT='99e3b37d16a9c5193bb5d0c06d5d02f83fabdb5b'
DISC='TyraX_H2_18_Rush_PLAY-Q.iso'
NAME='TyraX_H2_19_Talon_PLAY-Q'
def patch(text,old,new):
    if text.count(old)!=1: raise ValueError(f'Unexpected Rush source location: {old}')
    return text.replace(old,new)

def overlay(src,trace):
    p=src/'pilot.hpp'
    text=patch(p.read_text(),'static Tyra::Pad pad;', '''static Tyra::Pad pad;
static bool bite19=false, tired19=false;''')
    text=patch(text,'(fly?(fast?40.:20.):4.)','(fly?(tired19?11.:(fast?40.:20.)):4.)')
    text=patch(text,'h+dt*16*rise','h+dt*((tired19&&rise>0)?6:16)*rise')
    text=patch(text,'auto& click=pad.getClicked();','auto& click=pad.getClicked();bite19=click.Cross;')
    p.write_text(text,newline='\n')
    p=src/'h5.cpp'
    text=p.read_text()
    text=patch(text,'int main(){','#include "talon19.hpp"\nint main(){')
    text=patch(text,'bool jump=false;','bool jump=false;\n        bite19=false;')
    # Draw opaque bodies under the existing translucent canopy. A cutaway
    # already in Z can occlude the animal even where it is nearly invisible.
    text=patch(text,'        if(parts==3)flora::forest.draw(s,media,shot);','''        if(parts==3&&!arrival.pending)hunt19::game.prepare(a,shot,s,media,float(dt),bite19);
        if(parts==3)flora::forest.draw(s,media,shot);''')
    text=patch(text,'        if(parts==3)flora::forest.release();','''        if(parts==3&&!arrival.pending)hunt19::game.bodies();
        if(parts==3)flora::forest.release();
        if(parts==3&&!arrival.pending)hunt19::game.instrument();''')
    if not trace:
        text=patch(text,'        if(!route){\n            if(staging', r'''        if(!route){
            if(!arrival.pending&&(k%60==0||bite19||hunt19::game.hit||hunt19::game.signal)){
                const auto& g=hunt19::game;
                post17::add("H19 k=%u e=%d tired=%d seen=%u id=%u animal=%d d=%d ready=%d tap=%d hit=%u total=%u dx=%d dz=%d dy=%d\n",
                  k,int(g.energy*100),int(tired19),g.drawn,g.focus.id,g.focus.kind,int(g.focus.range*10),
                  int(g.focus.ready),int(bite19),g.hit,g.caught,int(g.focus.dx*10),int(g.focus.dz*10),int(g.focus.dy*10));
            }
            if(staging''')
    else:
        text=patch(text,'||route==29||','||')
        # The long cooldown witness needs motion and optical rows, not a
        # multi-megabyte copy of every unmodified terrain cut.
        text=patch(text,'if(!a.loop||k-lastTurn<=40','if(route!=29&&(!a.loop||k-lastTurn<=40')
        text=patch(text,'(a.loop&&event.done!=none)){','(a.loop&&event.done!=none))){')
        text=patch(text,'    measure(1);mat.init','    if(route==29)hunt19::test.start(a);\n    measure(1);mat.init')
        text=patch(text,'        else if(route>=24)a.qualification','''        else if(route==29)hunt19::test.control(a,arrival.pending,dt,jump);
        else if(route>=24)a.qualification''')
        text=patch(text,'        U recording=stamp();','''        U recording=stamp();
        hunt19::test.trace(k,arrival.pending,first,finished,interval,control,packed,sent-ready,uvEnd-begin,
                           event,foot,shot,a,s,media,parts==3?flora::forest.r:study::flora::Report{});''')
        text=patch(text,'    measure(5);','    hunt19::test.save();\n    measure(5);')
    p.write_text(text,newline='\n')

def bundle(rush,work):
    # The PS2 SDK and frozen experimental Tyra build live in one existing archive.
    out=work/'tools19'
    if not (out/'ready').is_file():
        with zipfile.ZipFile(rush/'odtworzenie/zrodla17/odtworzenie.zip') as ar:
            for n in ar.namelist():
                if n.startswith(('tools/ps2dev/ee/','tools/ps2dev/ps2sdk/','tools/ee-runtime/',
                                 'kit/large-maps-4/kit/')): ar.extract(n,out)
        (out/'ready').write_text('Rush')
    return out

def compile_game(args):
    rush=args.rush.resolve()
    folder=args.work.resolve()
    folder.mkdir(exist_ok=True,parents=True)
    kit=(args.kit.resolve() if args.kit else bundle(rush,folder))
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
    arm=args.arm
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
    overlay(src,trace)
    (folder/'wild.bin').write_bytes(args.wild.read_bytes())
    for name in ('talon19.hpp','wildlife19.inc','panel19.inc','birds19.inc')+(('test19.inc',) if trace else ()):
        shutil.copyfile(HERE/name,src/name)
    paths=[tyra/'inc',*(sdk/'ps2sdk'/d for d in ('ee/include','common/include','ports/include')),folder,src]
    flags=b['flags'][:8]+['-I'+d.as_posix() for d in paths]+b['flags'][14:17]
    for root,label in ((folder,'Talon'),(kit,'Kit')):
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
    (folder/'build19.json').write_text(json.dumps(result,indent=2))
    return elf

def master(rush,elf,out):
    # Keep the entire optical stream and its archived digest. Only the executable
    # grows. The two directory entries after it move by the same number of sectors.
    block=2048
    image=elf.read_bytes()
    lead=262
    pages=lead+(len(image)+block-1)//block
    delta=pages-2422
    with (rush/DISC).open('rb') as src:
        head=bytearray(src.read(lead*block))
        assert head[16*block+1:16*block+6]==b'CD001' and src.seek(0,2)==1688090624
        def put(k,before,after):
            assert struct.unpack_from('<I',head,k)[0]==struct.unpack_from('>I',head,k+4)[0]==before
            struct.pack_into('<I',head,k,after)
            struct.pack_into('>I',head,k+4,after)
        put(16*block+80,824263,824263+delta)
        for sector,off,name,old in [(259,106,'PAGES.BIN;1',2422),(260,68,'PAGES.SHA;1',824262),
                                    (259,196,'TYRAX.ELF;1',262)]:
            k=sector*block+off
            assert head[k+33:k+33+head[k+32]]==name.encode()
            if old==lead:put(k+10,4421704,len(image))
            else:put(k+2,old,old+delta)
        src.seek(2422*block)
        with out.open('xb') as disc:
            disc.write(head)
            disc.write(image)
            disc.write(bytes((-len(image))%block))
            assert disc.tell()==pages*block
            shutil.copyfileobj(src,disc,4<<20)
            assert disc.tell()==(824263+delta)*block
    print(out,'world LBA',pages,'growth',delta*block)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('rush',type=Path)
    parser.add_argument('wild',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('--kit',type=Path)
    parser.add_argument('--arm',default='play18',choices=['play18','canopy18'])
    parser.add_argument('--dvd',action='store_true')
    a=parser.parse_args()
    if a.dvd and a.arm!='play18':
        parser.error('Disc builds require the release settings')
    binary=compile_game(a)
    if a.dvd:master(a.rush,binary,binary.with_suffix('.iso'))
