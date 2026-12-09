"""Build the frozen scene with only the PR5 heightfield terrain path."""
from pathlib import Path
import concurrent.futures, hashlib, json, os, shutil, subprocess, sys, tarfile
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
RT=HERE/"runtime"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
    if s.count(a)!=1: raise ValueError(a)
    return s.replace(a,b)
def between(s,a,b,value):
    i=s.index(a);return s[:i]+value+s[s.index(b,i):]
def write(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists() or p.read_text()!=s:p.write_text(s,newline="\n")
def command(cmd,cwd,log):
    with log.open("wb") as stream:
        r=subprocess.run(cmd,cwd=cwd,stdout=stream,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError(log.read_text(errors="replace")[-3500:] or str(r.returncode))
def generate(w,fixture,base):
    sys.path.insert(0,str(base))
    import overlay
    kit=w/"inputs/kit/buildkit"
    sys.path.insert(0,str(kit))
    import build_q
    meta=json.loads((kit/"inputs.json").read_text())
    if not (w/"archive").exists():build_q.load_frozen("s2",meta,w)
    original=w/"archive"
    m=meta["projects"]["s2"]
    for path,digest in m["inputs"].items():
        assert sha(original/path)==digest,path
    if not fixture.exists():
        for d in ("inc","src"):shutil.copytree(original/d,fixture/d)
    shutil.copyfile(original/"inc/stage2.hpp",fixture/"inc/stage2.hpp")
    overlay.overlay(original,fixture)
    inc=fixture/"inc"
    # First link input owns the COMDAT. Reuse its collision grid as writable BSS.
    p=inc/"terrain_heights.gen.hpp"
    s=between((original/"inc"/p.name).read_text(),"inline constexpr float HM_0_HEIGHTS","inline constexpr int HM_WS","inline float HM_0_HEIGHTS[263169]{};\n")
    s=s.replace("1.001F","1.0F").replace("(int)gx;","std::min(hw-2,(int)gx);").replace("(int)gz;","std::min(hd-2,(int)gz);")
    write(p,s)
    s=(base/"qdvd_stats.hpp").read_text().replace('#include "planner_counts.hpp"','')
    write(inc/"qdvd_stats.hpp",s+'\n#include "guest.hpp"\n')
    s=(base/"timeline.hpp").read_text().replace("tags, io, crc, sent, ready, physical;","tags, io, crc, sent, ready, physical, lod[7], drawn[7],first,maxAge,returns,maxReturn,cancel,root,full,visit,recycle;")
    s=between(s,"inline U probeBytes","inline void probeStart",'''inline U probeBytes(U){return h.captures || h.full ? 4*1024*1024:0;}
inline void probeInit(unsigned char* p,U){if(h.probe){h2trace::details=!h.captures;h2trace::init(p,h.probe);}}
''')
    write(inc/"timeline.hpp",'#include "capture.hpp"\n'+s)
    s=(base/"sample.hpp").read_text().replace("  if(!h.noTerrain)arena(&rec.active);","")
    s=between(s,"  auto& q=qdvd_game::current;","  r.sequence=","  auto& row=terrain_stage2::row;r.loop=row.loop;r.end=row.end;r.stall=row.stall;\n  if(!h.noTerrain)collect(r);\n")
    write(inc/"sample.hpp",between(s,"  r.io=q.ioTicks","  ++h.frameCount;",""))
    p=fixture/"src/terrain_game.cpp"
    s=p.read_text().replace("void TerrainGame::init() {","void TerrainGame::init() {\n  h2::boot(engine);if(qdvd_game::qdvd_mailbox.state)return;")
    s=s.replace("qdvd_game::qdvd_mailbox.state == 1","qdvd_game::qdvd_mailbox.state != 0")
    s=s.replace("    s6::pose(frame,routeFrame,qdvd_game::epoch);",'''    s6::pose(frame,routeFrame,qdvd_game::epoch);
    h2trace::frame=frame;
    if(!frame){
      auto& c=engine->renderer.core;
      s6::h.reserved[7]=unsigned(c.getSettings().getFar());
      qdvd_game::qdvd_mailbox.lba=unsigned(c.getSettings().getNear()*10000);
      qdvd_game::qdvd_mailbox.generation=unsigned(c.renderer3D.getFov()*100);
    }''')
    write(p,s)
    p=fixture/"src/gen/game_physics.gen.cpp"
    s=between(p.read_text(),'#include "qdvd_runtime.hpp"','namespace T2m {','#include "qdvd_stats.hpp"\n')
    s=between(s,"  qdvd_game::render(","  return;",'''  if(!s6::profileOff()){
    s6::markStack();
    heightflight::draw(stapip,*infoBag,cameraPosition,engine->renderer.core.renderer3D.frustumPlanes.getAll());
  }
''').replace("  qdvd_game::startup();","")
    write(p,s)
    return m

def build(w,r1=False,probe=False,prop=False):
    sdk=Path(os.environ["PS2DEV"])
    os.environ["PATH"]=os.environ["TYRAX_EE_RUNTIME"]+os.pathsep+str(sdk/"ee/bin")+os.pathsep+os.environ["PATH"]
    prefix=str(sdk/"ee/bin/mips64r5900el-ps2-elf-")
    gcc=prefix+"g++.exe"
    engine=REPO/"vendor/tyra/engine"
    base=w/"qrun/s7-overlays/e08b39902a59e9e6"
    fixture=w/("object-game" if prop else "probe-game" if probe else "game")
    m=generate(w,fixture,base)
    dest=w/("object-build" if prop else "probe-build" if probe else "H2-R1" if r1 else "H2-final")
    dest.mkdir(exist_ok=True)
    if prop:
        p=fixture/"src/gen/game_physics.gen.cpp"
        write(p,replace(p.read_text(),"    s6::markStack();", """    s6::markStack();
    static Tyra::Vec4 vertices[]={{-2,71,-50},{-2,74,-48.5f},{-2,71,-47},
                                  {-2,71,-47},{-2,74,-48.5f},{-2,71,-50}};
    static Tyra::Color colors[6]={{255,255,255},{255,255,255},{255,255,255},
                                  {255,255,255},{255,255,255},{255,255,255}};
    static Tyra::StaPipColorBag paint;
    static Tyra::StaPipBag prop;
    paint.many=colors;prop.info=infoBag.get();prop.vertices=vertices;
    prop.color=&paint;prop.count=6;prop.immutableStreams=true;
    renderWorldBag(&prop);"""))
    lib=dest/"libtyra.a"
    quiet=w/"inputs/quiet/libtyra.a"
    assert sha(quiet)=="174ad1161ec8916a67acb0c53cf701702682f55198fb6e84f1268cc6fc7a78d3"
    def sub(v):return v.replace("{engine}",(engine/"inc").as_posix()).replace("{ps2dev}",sdk.as_posix()).replace("{library}",dest.as_posix())
    flags=[sub(x) for x in m["compile"]["src/terrain_game.cpp"][:12]]+["-fno-access-control","-I"+RT.as_posix()]
    objects={}
    for unit,cmd in {**m["compile"],**m["optional_compile"]}.items():
        objects[cmd[cmd.index("-o")+1]]=fixture/unit
    extra=list(RT.glob("*.cpp"))
    # Recompile the PR5 whole-body cache gate against the matching PR5 bag layout.
    members=[]
    names=["stapip_qbuffer_renderer"]+(["stapip_bag_packages_bbox"] if r1 else [])
    if probe:
        sys.path.insert(0,str(w/"q/experiments/terrain-dvd-stage7"))
        import renderer
        names=[*renderer.old.UNITS,"stapip_bag_packages_bbox"]
        write(dest/"probe.hpp",renderer.header().replace("1536+2*n","1536+92*n"))
        timeline=fixture/"inc/timeline.hpp"
        write(timeline,timeline.read_text().split("namespace s6 {\ninline U probeBytes")[0]+renderer.probe_header().replace("1536+2*n","1536+92*n"))
    for name in names:
        src,=(engine/"src").rglob(name+".cpp")
        if probe:
            body=renderer.measured(name,src.read_text() if name=="stapip_qbuffer_renderer" else renderer.old.base(name)[1])
            if name=="vif1_queue":body="#define TYRA_DISABLE_VIF_ARENA_REPORT 1\n"+body
            src=dest/src.name;write(src,body)
        if r1:
            sys.path.insert(0,str(w/"q/experiments/terrain-dvd-stage7"))
            from render_options import change
            body=change("R1",name,src.read_text(),False)
            src=dest/src.name;write(src,body)
        members.append(src)
    headers=sorted(RT.glob("*.hpp"))+[fixture/"inc"/f for f in ["timeline.hpp","qdvd_stats.hpp","sample.hpp","terrain_heights.gen.hpp","stage2.hpp"]]
    common=hashlib.sha256(b"".join(p.read_bytes() for p in headers)+str(flags).encode()).hexdigest()
    def compile_one(src):
        out=dest/(src.stem+".o")
        stamp=out.with_suffix(".key")
        key=sha(src)+(common if src not in members else str(flags))
        if not out.exists() or not stamp.exists() or stamp.read_text()!=key:
            command([gcc,*flags,"-c",src,"-o",out],fixture,out.with_suffix(".log"))
            stamp.write_text(key)
        return out
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        objs=dict(zip([*members,*extra,*objects.values()],pool.map(compile_one,[*members,*extra,*objects.values()])))
    shutil.copyfile(quiet,lib)
    subprocess.run([prefix+"ar.exe","rD",lib,*[objs[x] for x in members]],check=True)
    link=[sub(a) for a in m["link"]]
    elf=dest/"H2.elf"
    sym=elf.with_suffix(".elf.sym")
    link[link.index("-o")+1]=str(sym)
    link=[str(objs[objects[a]] if a in objects else w/"archive"/a) if a.endswith(".o") else a for a in link]
    first=str(objs[fixture/"src/terrain_game.cpp"])
    link.remove(first)
    command([gcc,"-Wl,--wrap=_ZN4Tyra14RendererCoreGS11flipBuffersEbb",first,*[objs[x] for x in extra],*link],fixture,dest/"link.log")
    subprocess.run([prefix+"strip.exe","--strip-all",sym,"-o",elf],check=True)
    assert (HERE/"inputs/HEIGHT.BIN").read_bytes() not in elf.read_bytes()
    receipt=dict(compiler=sha(Path(gcc)),version=subprocess.check_output([gcc,"--version"],text=True).splitlines()[0],
        quiet=sha(quiet),library=sha(lib),elf=sha(elf),symbols=sha(sym),headers=common,
        sources={s.name:sha(s) for s in objs},objects={s.name:sha(o) for s,o in objs.items()})
    write(dest/"build.json",json.dumps(receipt,indent=2))
    print(elf,sha(elf))
if __name__=="__main__":build(Path(sys.argv[1]).resolve(),"--r1" in sys.argv,"--probe" in sys.argv,"--object" in sys.argv)
