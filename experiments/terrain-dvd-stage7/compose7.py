"""Keep the Stage 6 clock and the Stage 5 extended S5 selector as the common source."""
from pathlib import Path
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
S6 = HERE.parent / "terrain-dvd-stage6"
sys.path.insert(0, str(S6))
import compose
from compose import once, portable, pilot


def memory(kit):
    code = (kit / "ram/repro/qcache.hpp").read_text()
    cut = code[code.index("  r.bakedEntries="):code.index("  const auto allocator")]
    cut = re.sub(r"\br\.", "data.", cut).replace("data.tableStorage", "data.table")
    for field, dst in zip("bakedEntries bakedActive bakedAux bakedRetiredEntries bakedRetiredUsable bounds stampStorage crossingSlots crossingBounds".split(),
                          "entries top aux graveN grave boxes stamps crossSlots crossBounds".split()):
        cut = cut.replace("data." + field, "data." + dst)
    cut = "\n".join(l for l in cut.splitlines() if not any(k in l for k in ("data.bboxEntries=", "data.rendererStatic=", "data.crossInline="))).replace("data.", "rec.")
    return "auto& q=c.qbufferRenderer;auto& b=q.baked;\n" + cut


def edit(d, name, *pairs):
    path = d / name
    body = path.read_text()
    for before, after in pairs:
        body = once(body, before, after)
    path.write_text(body, newline="\n")


def patch(d, kit, probes):
    (d / "overlay.py").rename(d / "original_overlay.py")
    shutil.copyfile(HERE / "hook.py", d / "overlay.py")
    clock = (S6 / "timeline.hpp").read_text().split("struct Row {")[0]
    clock = clock.replace("using U=std::uint32_t;", "using U=unsigned;")
    clock += (HERE / "series.hpp").read_text()
    clock += "\nnamespace s6 {extern U rangeLow,rangeHigh;bool profileOff();}\n"
    if probes:
        from renderer import probe_header
        clock += probe_header()
        from diagnostics import journal
        journal(d)
    else:
        clock += """namespace s6 {
inline U probeBytes(U){return 0;}inline void probeInit(unsigned char*,U){}
inline void probeStart(U){} inline void probeEnd(){} inline void probeClose(){}
}\n"""
    (d / "timeline.hpp").write_text(clock, newline="\n")
    arena = (portable.EXPERIMENT / "stage2ram/arena.inc").read_text()
    arena = arena.replace('extern "C" void qcache_sample_arena', 'namespace s6 { void arena')
    arena = arena.replace("observerEvictions", "evictions").replace("observerRefusals", "refusals")
    (d / "arena.inc").write_text(arena + "\n}\n", newline="\n")
    sample = once((HERE / "sample.hpp").read_text(), "// CACHE_BODY", memory(kit))
    (d / "sample.hpp").write_text(sample, newline="\n")
    stats = d / "qdvd_stats.hpp"
    code = stats.read_text().split("// In diagnostic runs")[0]
    code = once(code, "namespace qdvd_game {", '#include "timeline.hpp"\n#define qdvd_mailbox qfilm_mailbox\nnamespace qdvd_game {')
    code = once(code, "// A fixed simulation clock", (HERE / "routes.hpp").read_text() + "\n// A fixed simulation clock")
    code = once(code, "  if (!pacedSpeed) return;", "  if(pacedSpeed==77)return circuit(pose,frame,height);\n  if (!pacedSpeed) return;")
    code += """
inline Word observation=0;
inline constexpr bool trace=false;
inline void event(Word kind,Word id,Word gen,Word birth,Word detail=0){
  s6::log(observation,kind,id,gen,birth,detail);
}
inline Word bumped(Word hash,Word value){return (hash^value)*16777619u;}
inline void submitted(){++epoch;qdvd_mailbox.frame=epoch;}
}
"""
    stats.write_text(code, newline="\n")
    edit(d, "bootstrap.inc",
         ("  const Word before=ticks();int tris=", "  s6::clock.now();s6::h.origin=s6::clock.last;\n  const Word before=ticks();int tris="),
         ("  if(profile==9)", "  s6::fault=diagnostics/1000==2;s6::resident=diagnostics/1000==1;\n  if(profile==9)"),
         ("  started=true;", "  if(s6::resident && !store.disc.preload()){fail(99);return;}\n  started=true;"))
    edit(d, "regular_store.hpp",
         ('#include "capacity.hpp"', '#include "timeline.hpp"\n#include "capacity.hpp"'),
         ("if(oldest<0)return -1;", "if(oldest<0){++s6::refusals;return -1;}++s6::evictions;"),
         ("    return empty;", "    event(62,id,s.generation,empty,(s.start<<4)|s.mask);return empty;"),
         ("    if(s.done==pat.records){", "    if(s.done==pat.records){"),
         ("    auto& s=slots[i]; const Word begin=", """    auto& s=slots[i];
    if(s.held || drawn[s.id]==i || (s.drew && epoch-s.lastDraw<2)){fail(89);return;}
    event(63,s.id,s.generation,i,s.drew?epoch-s.lastDraw:~0u);
    const Word begin="""))
    edit(d, "qdvd_pages.hpp",
         ("  enum Result{Wait,Hit,Error};", r"""  unsigned char* memory=nullptr;
  bool preload(){
    memory=(unsigned char*)std::malloc(length);
    FILE* f=std::fopen("cdrom0:\\QGEOM.BIN;1","rb");
    if(!f || !memory)return false;
    bool ok=std::fread(memory,1,length,f)==length;std::fclose(f);
    s6::h.ioBytes=length;return ok;
  }
  enum Result{Wait,Hit,Error};"""),
         ("    if(active>=0)return Wait;", """    if(memory){
      bytes=memory+offset;available=std::min(pageBytes,length-base)-(offset-base);
      event(64,requestNode,requestGen,offset,available);++current.cacheHits;return Hit;
    }
    if(active>=0)return Wait;"""),
         ("    if(active>=0 || offset>=length)return;", "    if(memory || active>=0 || offset>=length)return;"),
         ("    const bool bad=sceCdGetError()", """    bool injected=s6::fault && !boot && s6::cancelled && !s6::errorSent;
    if(injected){s6::errorSent=true;event(65,sequence,reading,epoch,span);}
    const bool bad=injected || sceCdGetError()"""))
    edit(d, "transaction.inc",
         ("    // Pin exact cache hits", "    event(60,c.parent,Word(c.kind),c.revision,job.tx.count);\n    // Pin exact cache hits"),
         ("      event(1,v.id", "      if(s6::h.full)event(61,v.id,s.generation,s.loaded,Word(s.state));\n      event(1,v.id"),
         ("  if(!boot && stabilize", """  if(!boot && s6::fault && !s6::cancelled && job.active && store.disc.active>=0){
    s6::cancelled=true;event(66,job.tx.cut.parent,store.disc.sequence,epoch,store.disc.birth);
    clearWork(true);return false;
  }
  if(!boot && stabilize"""))
    runtime = d / "qdvd_runtime.hpp"
    code = runtime.read_text()
    code = once(code, "    startLog(terrain_stage2::limit);", "    s6::markStack();")
    code = code[:code.index("  store.disc.poll(false);")] + """  auto& obs=*s6::current;
  const Word start=ticks();
  store.disc.poll(false);obs.poll=ticks()-start;
  float camera[]={eye.x,eye.y,eye.z,look.x,look.y,look.z};
  if(std::memcmp(camera,obs.camera,sizeof(camera)))++s6::h.topError;
""" + code[code.index("  const Word begin=ticks();"):]
    code = once(code, "if(!fixedCut)prepare(change,view);", "if(!fixedCut && !(s6::hold && observation>s6::h.turn))prepare(change,view);")
    code = once(code, "  current.queue=job.active?", """  obs.job=job.active?job.tx.cut.parent+1+(Word(job.tx.cut.kind)<<16):0;
  obs.funding=((donor+1)<<16)|(beneficiary+1);
  obs.page=store.disc.sequence|(Word(store.disc.active>=0)<<31);
  obs.tags=(store.disc.tag[0]>>16)|((store.disc.tag[1]>>16)<<16);
  obs.generation=store.sequence;
  obs.journal=journal.active?(journal.key.target+1)|(journal.key.source<<12)|(Word(journal.key.kind)<<24):0;
  obs.ready=store.cut.stats.wholeCut.bags;
  current.queue=job.active?""")
    code = once(code, "    current.ready+=s.state==State::Ready;", """    current.ready+=s.state==State::Ready;
    if(s.state!=State::Empty && store.find(s.id)==int(&s-store.slots) && store.cut.isPublished(s.id))
      obs.cut|=s6::T(1)<<(&s-store.slots);""")
    code = code[:code.index("  if (trace) {")] + code[code.index("  const Word drawStart="):]
    code = once(code, "    mark(3,id);", "    obs.draw|=s6::T(1)<<i;")
    code = once(code, "  current.submit=ticks()-drawStart;", "  current.submit=ticks()-drawStart;\n  obs.terrain=ticks()-start;")
    runtime.write_text(code, newline="\n")
    edit(d, "qcut.hpp", ("    for(unsigned i=0;i<o.splitCount;++i){", """    if(o.splitCount && s6::current)s6::current->top=o.splits[0].id+1;
    for(unsigned i=0;i<o.splitCount;++i){"""))
    edit(d, "proof.inc",
         ("    deferred=false;\n    return false;", """    if(s6::current)s6::current->reasons|=4;
    deferred=false;
    return false;"""),
         ("  if(!proof.overflow)return affordable(proof,view);", """  if(!proof.overflow){
    const bool ok=affordable(proof,view);
    if(!ok && !deferred && s6::current)s6::current->reasons|=proof.reason?proof.reason:2;
    return ok;
  }"""),
         ("  auto& j=journal;const auto& shape=j.shape;", "  s6::markStack();auto& j=journal;const auto& shape=j.shape;"),
         ("  if(owns && journal.active)journal.lastSeen=epoch;", """  if(owns && journal.active){
    journal.lastSeen=epoch;if(s6::current)s6::current->reasons|=256;
  }"""),
         ("  out.reason=step.physical.reason;", """  out.reason=step.physical.reason;
  if(s6::current && step.physical.uniquePeak>s6::current->physical)s6::current->physical=step.physical.uniquePeak;"""))


def materialize(run, group, probes):
    original, source = pilot.guest(run, "S5", "history")
    folder = run.w / "s7-overlays"
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        overlay = Path(temp) / "instrumented"
        shutil.copytree(run.w / "stage5-overlays" / f"S5-extended-{source[:16]}", overlay)
        patch(overlay, run.kit, probes)
        if group != "B":
            from variants import variant
            variant(overlay, group)
        digest = pilot.directory_hash(overlay)
        target = folder / digest[:16]
        if not target.exists():
            overlay.rename(target)
        assert pilot.directory_hash(target) == digest
    return target, dict(baseOverlay=source, controlELF=portable.sha(original), overlay=digest)
