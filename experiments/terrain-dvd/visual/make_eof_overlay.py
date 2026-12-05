"""Instrument only a dedicated ISO probe. The game reads the final node using its production page/slot path."""
import argparse
from pathlib import Path
import shutil
from make_visual_overlay import insert


def make(src,out):
    shutil.copytree(src,out)
    pages=out/"qdvd_pages.hpp"
    anchor="  enum Result { Wait, Hit, Error };"
    insert(pages,anchor,anchor+"""
  Word probePageOffset() const { return reading; }
  Word probePageBytes() const { return span; }
""")
    runtime=out/"qdvd_runtime.hpp"
    anchor="  store.disc.delay=faultDelay; store.disc.injectEvery=faultRate;"
    insert(runtime,anchor,'''  {
    // At this point the normally admitted root is already GeometryReady.
    static Word result[26]{};
    const Word id=store.count-1;
    const auto& node=store.nodes[id];
    const int index=store.reserve(id);
    if(index<0) { fail(107); return; }
    Slot& slot=store.slots[index];
    const Word beforeReads=qdvd_mailbox.reads, beforeBytes=qdvd_mailbox.readBytes;
    const Word waitStart=ticks();
    while(!store.ready(id) && slot.state!=State::Failed) {
      store.advance(index,id,slot.generation,shade,true);
      if(ticks()-waitStart>8u*294912000u) { fail(108); return; }
    }
    const unsigned char* text=nullptr; Word available=0;
    const auto beyond=store.disc.lookup(store.disc.length,text,available,true);
    result[0]=0x31464f45u; result[1]=id; result[2]=slot.generation;
    result[3]=slot.version; result[4]=node.offset; result[5]=node.bytes;
    result[6]=store.disc.length; result[7]=store.disc.lba;
    result[8]=store.disc.probePageOffset(); result[9]=store.disc.probePageBytes();
    result[10]=store.disc.probePageBytes()/2048;
    result[11]=store.disc.lba+store.disc.probePageOffset()/2048;
    result[12]=node.crc; result[13]=slot.crc;
    result[14]=store.ready(id); result[15]=store.ready(0);
    result[16]=store.cut.isPublished(0); result[17]=qdvd_mailbox.reads-beforeReads;
    result[18]=qdvd_mailbox.readBytes-beforeBytes; result[19]=slot.attempts;
    result[20]=qdvd_mailbox.crcFailures; result[21]=qdvd_mailbox.retries;
    result[22]=beyond==Pages::Error; result[23]=slot.state==State::Failed;
    result[24]=slot.done; result[25]=node.records;
    qdvd_mailbox.address=reinterpret_cast<Word>(result);
    qdvd_mailbox.bytes=sizeof(result); asm volatile("" ::: "memory");
    qdvd_mailbox.state=1;
    return;
  }
'''+anchor)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();make(a.source,a.out)
