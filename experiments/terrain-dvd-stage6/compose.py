"""Keep each original planner and transaction path intact up to the optional B2 hold."""
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "terrain-dvd-stage5"))
import pilot
from pilot import once, portable


def patch(overlay):
    (overlay / "overlay.py").rename(overlay / "original_overlay.py")
    shutil.copyfile(HERE / "overlay6.py", overlay / "overlay.py")
    for name in ("guest.hpp", "timeline.hpp"):
        shutil.copyfile(HERE / name, overlay / name)

    stats = overlay / "qdvd_stats.hpp"
    code = once(stats.read_text(), "namespace qdvd_game {", '''#include "timeline.hpp"
#define qdvd_mailbox qfilm_mailbox
namespace qdvd_game {''')
    code = once(code, "  if (!trace) return;", """  if (!trace){s6::startupEvent(kind,id,gen,birth,detail);return;}""")
    code = once(code, "  events[trace->events++]=", "  s6::data.eventTicks[trace->events]=ticks();\n  events[trace->events++]=")
    code = once(code, "std::calloc(1,rowsBytes+traceBytes+lightBytes)",
                "std::calloc(1,rowsBytes+traceBytes+lightBytes+sizeof(s6::data)+448*448*4+16)")
    code = once(code, "  qdvd_mailbox.state=1;", """  Word bytes=qdvd_mailbox.bytes;
  s6::append(reinterpret_cast<unsigned char*>(output),bytes);
  qdvd_mailbox.bytes=bytes;
  asm volatile("" ::: "memory");
  qdvd_mailbox.state=1;""")
    stats.write_text(code, newline="\n")
    pages = overlay / "qdvd_pages.hpp"
    pages.write_text(once(pages.read_text(), " private:", " public: // Stage 6 startup snapshot"), newline="\n")
    startup = overlay / "bootstrap.inc"
    startup.write_text(once(startup.read_text(), "  const Word before=ticks();int tris=",
                            "  s6::clock.now();s6::h.clockOrigin=s6::clock.last;\n  const Word before=ticks();int tris="), newline="\n")
    tx = overlay / "transaction.inc"
    tx.write_text(once(tx.read_text(), "    // Pin exact cache hits", """    event(60,c.parent,Word(c.kind),c.revision,job.tx.count);
    // Pin exact cache hits"""), newline="\n")
    runtime = overlay / "qdvd_runtime.hpp"
    code = once(runtime.read_text(), "  const Word begin=ticks();", """  auto& obs=*s6::current;
  float camera[]={eye.x,eye.y,eye.z,look.x,look.y,look.z};
  std::memcpy(obs.camera,camera,sizeof(camera));
  const Word begin=ticks();""")
    code = once(code, "if(!fixedCut)prepare(change,view);",
                "if(!fixedCut && !(s6::hold && observation>s6::h.turn))prepare(change,view);")
    code = once(code, "  current.queue=job.active?", """  obs.choice=Word(change.kind);obs.parent=change.parent;obs.donor=donor;obs.beneficiary=beneficiary;
  obs.revision=store.cut.revision();obs.activePage=store.disc.active;obs.pageSequence=store.disc.sequence;
  obs.job=job.active?job.tx.cut.parent:~0u;
  current.queue=job.active?""")
    code = once(code, "    mark(3,id);", """    mark(3,id);
    if(observation+4>=s6::h.turn && observation<s6::h.turn+8){
      if(s6::h.keyCount>=64*s6::window)++s6::h.overflow;
      else s6::data.draws[s6::h.keyCount++]={observation,id,s.mask,s.generation,Word(i),s.stamp,
        s.bag.bboxVersion,Word(s.bag.vertices),Word(s.color.many),Word(s.bag.count),
        Word(s.bag.packageSize),Word(s.bag.info)};
    }""")
    runtime.write_text(code, newline="\n")


def add_probes(overlay):
    shutil.copyfile(HERE / "probe.hpp", overlay / "probe.hpp")
    def edit(file, before, after):
        path = overlay / file
        path.write_text(once(path.read_text(), before, after), newline="\n")
    edit("timeline.hpp", "#pragma once", '#pragma once\n#include "probe.hpp"')
    edit("timeline.hpp", "  Row& r=data.rows[frame];", "  probe6::open(frame,h.turn);\n  Row& r=data.rows[frame];")
    edit("qdvd_stats.hpp", "+448*448*4+16", "+448*448*4+16+sizeof(probe6::log)")
    edit("guest.hpp", "h.extraBytes=sizeof(data);", "h.extraBytes=sizeof(data)+sizeof(probe6::log);probe6::close();")
    edit("guest.hpp", "add(&data,sizeof(data));", "add(&data,sizeof(data));add(&probe6::log,sizeof(probe6::log));")
    edit("overlay.py", "    s6::recording(engine);", "    s6::recording(engine);probe6::start();")
    edit("overlay.py", "if(measuring) s6::current->ended=s6::clock.now();",
         "if(measuring){s6::current->ended=s6::clock.now();probe6::finish();}")


def add_light(overlay):
    # Keep the same cadence, row layout, flip and publication counters without
    # the 1,365-node mask sweep, transaction log or renderer detail.
    path = overlay / "guest.hpp"
    code = once(path.read_text(), "  startLog(count);",
                "  const int saved=diagnostics;diagnostics=0;startLog(count);diagnostics=saved;")
    path.write_text(code, newline="\n")
    path = overlay / "qdvd_stats.hpp"
    path.write_text(once(path.read_text(), "if (!trace){s6::startupEvent(",
                         "if (!trace){if(!output)s6::startupEvent("), newline="\n")


def materialize(run, arm, probes=False, light=False):
    original, source = pilot.guest(run, arm, "history")
    folder = run.w / "stage6-overlays"
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        overlay = Path(temp) / "instrumented"
        shutil.copytree(run.w / "stage5-overlays" / f"{arm}-extended-{source[:16]}", overlay)
        patch(overlay)
        if probes:
            add_probes(overlay)
        if light:
            add_light(overlay)
        digest = pilot.directory_hash(overlay)
        target = folder / f"{arm}-{digest[:16]}"
        if not target.exists():
            overlay.rename(target)
        if pilot.directory_hash(target) != digest:
            raise ValueError(f"Stale Stage 6 overlay at {target}")
    return target, dict(baseOverlay=source, controlELF=portable.sha(original), overlay=digest)
