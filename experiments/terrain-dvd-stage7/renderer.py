"""Replay the Stage 6 object check and add measured scopes to separate archives."""
from pathlib import Path
import inspect
import hashlib
import shutil
import sys
from compose7 import HERE, S6, once, portable
import instrument6 as old
from instrument6 import scope, bracket, after

EXTRA = "BoxAlloc BoxScan BoxMerge BoxCoarse BoxSweep Allocate Copy Register RetainAlloc RetainBuild RetainReuse RetainSweep BakeSweep Retire Scratch SubmitBytes".split()
EXTRA_FIELDS = "scratchBytes copiedBytes allocatedBytes registered registrations rejected retainedBytes retiredBytes boxBytes clipBytes".split()


def header():
    s = (S6/"probe.hpp").read_text()
    s = once(s, "Flip, Count", "Flip, "+", ".join(EXTRA)+", Count")
    s = once(s, "begin,end,preReplay,preSends;", "begin,end,preReplay,preSends,"+",".join(EXTRA_FIELDS)+",attempts,eval[8],startEval,resumeEval,endEval,abandonEval,age,observedPeak,incoming,protectedB,freeBlock;")
    s = once(s, "normals,variant;", "normals,variant,cycles,bytes,blocks;")
    s = s[:s.index("constexpr U limit")] + """inline U limit=0;
struct Ledger {
  U magic,bytes,rowBytes,eventBytes,count,lost,level,overflow;
  Detail* details;
  Change* changes;
};
inline Change* owner[4]{};
""" + s[s.index("inline Ledger log"):]
    s = once(s, "selected=index+4>=turn && index<turn+8?&log.details[index+4-turn]:nullptr;", """selected=log.details+index;
  owner[1]=owner[2]=owner[3]=nullptr;""")
    s = once(s, "  explicit Scope(Kind kind):slot", "  Kind type;\n  explicit Scope(Kind kind):type(kind),slot")
    s = once(s, "    top=parent;", """    U cache=type==BoxNew || type==BoxReplace || type==BoxRecalc ? 1 :
      type==BakedAllocate || type==BakeBlock || type==BakeCommit ? 2 :
      type==RetainBuild || type==RetainAlloc ? 3 : 0;
    if(cache && owner[cache])owner[cache]->cycles+=elapsed;
    top=parent;""")
    s = once(s, "  if(frame==~0u || (!hot && action==5))return nullptr;", """  if(!hot)return nullptr;
  if(action==5){owner[cache]=nullptr;return nullptr;}""")
    s = once(s, "  e->frame=frame;", "  if(action==1 || action==2)owner[cache]=e;\n  e->frame=frame;")
    s = once(s, "  auto* e=log.changes+log.count++;", "  auto* e=log.changes+log.count++;")
    s += """namespace probe6 {
inline void bytes(U kind,U size){if(hot && owner[kind])owner[kind]->bytes+=size;}
inline U capacity(U n){return 1536+2*n;}
inline U needed(U n){return 32+sizeof(Detail)*n+sizeof(Change)*capacity(n);}
inline unsigned char* raw;
inline void attach(unsigned char* base,U n){
  raw=base;limit=capacity(n);log.details=(Detail*)(raw+32);log.changes=(Change*)(log.details+n);
}
}"""
    return s


def probe_header():
    return header()+"""
namespace s6 {
inline U probeBytes(U n){return probe6::needed(n);}
inline void probeInit(unsigned char* p,U n){probe6::attach(p,n);}
inline void probeStart(U f){probe6::open(f,h.turn);probe6::start();}
inline void probeEnd(){probe6::finish();}
inline void probeClose(){
  probe6::close();probe6::log.bytes=h.probe;
  std::memcpy(probe6::raw,&probe6::log,32);
}
}
"""


def measured(name,s):
    if name=="stapip_bag_packages_bbox":
        s='#include "probe.hpp"\n'+s
        s=bracket(s,"bboxParts = new std::vector<CoreBBox>;","BoxAlloc")
        s=bracket(s,"mainBBox = new RenderBBox(*bboxParts, 0, partsCount);","BoxMerge")
        s=bracket(s,"rebuildCoarseBounds();","BoxCoarse")
        s=s.replace("  for (u32 i = 0; i < partsCount; i++) {", "  {probe6::Scope scan(probe6::BoxScan);\n  for (u32 i = 0; i < partsCount; i++) {",3)
        s=s.replace("  { probe6::Scope measure(probe6::BoxMerge);","  }\n  { probe6::Scope measure(probe6::BoxMerge);")
        s=once(s,"  *mainBBox = RenderBBox", "  }\n  *mainBBox = RenderBBox")
        s=after(s,"void StaPipBagPackagesBBox::rebuildCoarseBounds() {","")
        s=once(s, "  const u32 groups = (partsCount + 23) / 24;", """  const u32 groups = (partsCount + 23) / 24;
  if(probe6::hot) {
    u32 n=sizeof(*this)+sizeof(*mainBBox)+sizeof(*bboxParts)+bboxParts->capacity()*sizeof(CoreBBox)+
      (partBounds.capacity()+groups*2)*sizeof(Vec4);
    probe6::hot->boxBytes+=n;probe6::bytes(1,n);
  }""")
        return s
    s=old.patch(name,s)
    if name=="stapip_bag_bboxes_cacher":
        s=scope(s,"void StapipBagBBoxesCacher::onFrameEnd()", "BoxSweep")
    if name=="vif1_queue":
        s=scope(s,"bool Vif1Queue::registerImmutableSpan(", "Register")
        s=once(s,"  return immutableSpans.add(address, qwords);", """  bool ok=immutableSpans.add(address,qwords);
  if(auto* d=probe6::hot){d->registrations++;d->registered+=ok?qwords*16:0;d->rejected+=!ok;}
  return ok;""")
    if name=="stapip_qbuffer_renderer":
        for sig,k in [("void StaPipRetainedCommands::onFrameEnd()", "RetainSweep"),
                      ("void StaPipBakedStreams::onFrameEnd()", "BakeSweep"),
                      ("void StaPipBakedStreams::retire(", "Retire")]:
            s=scope(s,sig,k)
        s=after(s,"  Vif1Queue::retireImmutableSpan(item.arena);\n  const u32 qw = item.arenaQw;", "if(probe6::hot)probe6::hot->retiredBytes+=qw*16;")
        s=once(s,"  entry.data = std::unique_ptr<qword_t[]>(new qword_t[wanted]);", """  probe6::Scope ra(probe6::RetainAlloc);
  probe6::bytes(3,wanted*16+key.packages);
  entry.data = std::unique_ptr<qword_t[]>(new qword_t[wanted]);""")
        s=after(s,"    if (retainable && entry->ready[retainIdx]) {","probe6::Scope hit(probe6::RetainReuse);")
        s=once(s,"      const u32 blockStart = packet2_get_qw_count(currentPacket);", """      probe6::Scope write(probe6::RetainBuild);
      const u32 blockStart = packet2_get_qw_count(currentPacket);""")
        s=after(s,"          entry->ready[retainIdx] = 1;", "if(probe6::hot)probe6::hot->retainedBytes+=blockQw*16;")
        s=once(s,"    bakeScratch.push_back(header);", """    probe6::Scope write(probe6::Scratch);
    bakeScratch.push_back(header);""")
        s=after(s,"  baked.countBuild();", """if(probe6::hot){
    probe6::hot->scratchBytes+=emitted*16;
    if(probe6::owner[2])++probe6::owner[2]->blocks;
  }""")
        alloc="entry->raw = std::unique_ptr<u8[]>(new u8[qw * 16 + 15]);"
        s=s.replace(alloc, "{probe6::Scope alloc(probe6::Allocate);"+alloc+"if(probe6::hot)probe6::hot->allocatedBytes+=qw*16+15;}")
        s=once(s,"      memcpy(entry->arena, bakeScratch.data(), qw * 16);", """      {probe6::Scope cp(probe6::Copy);
      memcpy(entry->arena, bakeScratch.data(), qw * 16);
      if(probe6::hot)probe6::hot->copiedBytes+=qw*16;probe6::bytes(2,qw*16);}""")
        s=after(s,"    Vif1Queue::registerImmutableSpan(entry->arena, total);",
                "if(probe6::hot)probe6::hot->clipBytes+=total*16;")
    return s


def instrument(run, arm, probes):
    units=old.UNITS+("stapip_bag_packages_bbox",) if probes else ("stapip_bag_packages_bbox","stapip_qbuffer_renderer")
    def patch(name,body):
        if probes:body=measured(name,body)
        if arm.startswith("R"):
            from render_options import change
            body=change(arm,name,body,probes)
        return body
    # Fingerprint actual transformed source. The original objects must compare
    # byte-for-byte before replacement, including the packet2 assertion strings.
    h=hashlib.sha256()
    for unit in units:
        h.update(patch(unit,old.base(unit)[1]).encode())
    if probes:h.update(header().encode())
    key=h.hexdigest()
    dest=run.w/("s7-library-"+key[:16])
    dest.mkdir(exist_ok=True)
    if probes:(dest/"probe.hpp").write_text(header(),newline="\n")
    code=inspect.getsource(old.instrument)
    code=code[:code.index("    key =")]+"    key=identity\n"+code[code.index("    dest ="):]
    code=code.replace("s6-library-", "s7-library-")
    env=dict(vars(old),patch=patch,UNITS=units,HERE=dest,identity=key)
    exec(compile(code,"stage7_members","exec"),env)
    return env["instrument"](run)
