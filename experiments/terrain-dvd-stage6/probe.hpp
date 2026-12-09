#pragma once
#include <cstdint>

// All scopes observe the existing control flow. They never retire a buffer,
// synchronise a channel, consume a pending frame or reset an engine counter.
namespace probe6 {
using U=std::uint32_t;
enum Kind {
  Replay, Bounds, BoxLookup, BoxNew, BoxRecalc, BoxReplace, BakedLookup, RetainedLookup,
  BakedAllocate, BakeBlock, BakeCommit, BuildPartial, BuildClip, Patch, Object, Packet, Send,
  DrawNow, Whole, Runs, Submit, Flush, Writeback, Complete, SequenceWait, FenceWait,
  DmaWait, GifWait, Cleanup, EndRecord, DrainWait, Flip, Count
};
struct Span { U calls,inclusive,self; };
struct Detail {
  U iteration,bank,sequence,recordSeq,commands,bags,commandHash,markers,boxPackages,
    bakedBuilds,bakedHits,retainedBuilds,retainedHits,refreshes,stampHits,packets,
    vifQwords,nativeQwords,batches,transfers,launches,lastWaited,gsSequence,
    begin,end,preReplay,preSends;
  Span span[Count];
};
struct Change {
  U frame,tick,cache,action,pos,count,size,box,content,program,prim,depth,colors,sts,normals,variant;
};
constexpr U limit=8192;
struct Ledger {
  U magic,bytes,rowBytes,eventBytes,count,lost,level,overflow;
  Detail details[12];
  Change changes[limit];
};
inline Ledger log{};
inline U frame=~0u;
inline Detail* selected=nullptr;
inline Detail* hot=nullptr;
inline U ticks(){U t;asm volatile("mfc0 %0,$9":"=r"(t)::"memory");return t;}
inline void open(U index,U turn){
  frame=index;
  selected=index+4>=turn && index<turn+8?&log.details[index+4-turn]:nullptr;
  if(selected){selected->iteration=index;selected->commandHash=2166136261u;}
}
inline void start(){
  hot=selected;
  if(hot)hot->begin=ticks();
}
inline void finish(){
  if(hot)hot->end=ticks();
  hot=nullptr;
  selected=nullptr;
}
inline void close(){
  log.magic=0x36525042;log.bytes=sizeof(log);log.rowBytes=sizeof(Detail);log.eventBytes=sizeof(Change);
}
struct Scope {
  inline static Scope* top=nullptr;
  Scope* parent;
  Span* slot;
  U begin,children;
  explicit Scope(Kind kind):slot(hot?hot->span+kind:nullptr){
    if(!slot)return;
    parent=top;top=this;children=0;begin=ticks();
  }
  ~Scope(){
    if(!slot)return;
    U elapsed=ticks()-begin;
    if(children>elapsed)++log.overflow;
    ++slot->calls;slot->inclusive+=elapsed;slot->self+=elapsed-children;
    top=parent;
    if(parent)parent->children+=elapsed;
  }
};
inline void mix(U value){
  hot->commandHash=(hot->commandHash^value)*16777619u;
}
template<class List> inline void replay(const List& list,U seq){
  if(!hot){if(selected)++selected->preReplay;return;}
  hot->recordSeq=seq;hot->commands+=list.size();
  for(const auto& item:list){
    mix(item.op);mix(U(item.reception));
    if(item.op || !item.bag){++hot->markers;continue;}
    ++hot->bags;
    const auto* b=item.bag;
    mix(U(b->vertices));mix(b->count);mix(b->bboxVersion);mix(b->packageSize);
    mix(U(b->info));mix(U(b->texture));mix(U(b->color));mix(U(b->lighting));
    mix(b->contentVersion?*b->contentVersion:0);
  }
}
inline Change* event(U cache,U action){
  if(frame==~0u || (!hot && action==5))return nullptr;
  if(log.count==limit){++log.lost;return nullptr;}
  auto* e=log.changes+log.count++;
  e->frame=frame;e->tick=ticks();e->cache=cache;e->action=action;
  return e;
}
inline void box(U action,U pos,U count,U size,U version){
  if(auto* e=event(1,action)){e->pos=pos;e->count=count;e->size=size;e->box=version;}
}
template<class Entry> inline void entry(U cache,U action,const Entry& k,U content=0,U address=0){
  if(auto* e=event(cache,action)){
    e->pos=U(k.vertices);e->count=k.count;e->size=k.maxVertCount;e->box=k.bboxVersion;
    e->program=U(k.program);e->prim=k.primKey;e->depth=k.depthScaleBits;e->content=content;
    e->colors=U(k.colors);e->sts=U(k.sts);e->normals=U(k.normals);
    e->variant=(address<<2)|(U(k.singleColor)<<1)|U(k.stripped);
  }
}
template<class Entry> inline void baked(U action,const Entry& k){
  entry(2,action,k,k.contentVersion,k.programAddr);
}
} // namespace probe6
