// Included after the Stage 6 monotonic Clock in namespace s6.
struct Row {
  T due, set, cut, draw;
  U camera[6], wait, ended, loop, end, stall, select, prepare, service, submit, decode, poll, terrain;
  U operation, flags, triangles, packages, records, hash, transaction, job, funding, page, live, retired;
  U generation, sequence, recording, address, present, flips, read0, read1, warm, warmCount;
  U top, journal, reasons, scan, progress, heapHigh, tags, io, crc, sent, ready, physical;
};
struct Event { U frame,tick,kind,id,gen,birth,detail; };
struct Memory {
  U frame, ticks, heap, free, ram, high, top, aux, grave, graveN, entries, table, retained, boxes, stamps,
    scratch,terrainBaked,terrainBounds,crossSlots,crossBounds,active,pinned,pending,cached,retired,
    largest,freeArena,gaps,used,peak,held,waiting,evictions,refusals,waste,records,stack;
};
struct Head {
  U magic, count, turn, fields, mode, video, buffers, blank[12], size, stride, events, lost, mem, memSize,
    captures, pixels, probe, boot, origin, wraps, maxGap, noTerrain, initialized, full, maxHeap, ioBytes,
    ramStart, topError, frameCount, reserved[8];
};
inline Head h{};
inline Row *rows=nullptr,*current=nullptr;
inline Event* events=nullptr;
inline Memory* memories=nullptr;
inline U* pixels=nullptr;
inline unsigned char* blob=nullptr;
inline U eventCap=0, memoryCap=0, step=field, stackBase=0, stackPeak=0, evictions=0, refusals=0;
inline T zero=0,shift=0;
inline bool hold=false, resident=false, fault=false, cancelled=false, errorSent=false;
inline U ticks7(){U t;asm volatile("mfc0 %0,$9":"=r"(t)::"memory");return t;}
inline void markStack(){
  U sp;asm volatile("move %0,$sp":"=r"(sp));
  if(!stackBase)stackBase=sp;
  if(sp<=stackBase && stackBase-sp>stackPeak)stackPeak=stackBase-sp;
}
inline void log(U frame,U kind,U id,U gen,U birth,U detail){
  if(!events || (!h.full && kind!=62))return;
  if(h.events==eventCap){++h.lost;return;}
  events[h.events++]={frame,ticks7(),kind,id,gen,birth,detail};
}
inline void until(T target){while(clock.now()<target){}}
inline void pose(U frame,U index,U epoch){
  Row& r=rows[frame];current=&r;
  const T wait=clock.now();
  if(!frame)zero=wait;
  r.due=zero+T(frame)*step;
  until(r.due+shift);
  r.set=clock.now();r.wait=U(r.set-wait);
  if(r.set>r.due+shift+ms/10)shift=r.set-r.due;
  if(frame!=epoch || index!=(hold && frame>h.turn?h.turn:frame))++h.topError;
  markStack();
}
}  // namespace s6
