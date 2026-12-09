"""Independent byte-preserving construction and byte-limited Baked retention."""
from compose7 import once

COPY = r"""
// QWC and aligned cached segments only. Ownership, lifetime and registration
// are unchanged. Retain the original path for a misaligned source.
static inline void streamCopy7(qword_t* to,const qword_t* from,u32 n){
  if((reinterpret_cast<u32>(to)|reinterpret_cast<u32>(from))&15u){
    memcpy(to,from,n*16);return;
  }
  while(n>=4){
    asm volatile("lq $8,0(%1)\n lq $9,16(%1)\n lq $10,32(%1)\n lq $11,48(%1)\n"
                 "sq $8,0(%0)\n sq $9,16(%0)\n sq $10,32(%0)\n sq $11,48(%0)"
                 ::"r"(to),"r"(from):"$8","$9","$10","$11","memory");
    n-=4;to+=4;from+=4;
  }
  while(n--)*to++=*from++;
}
"""


def change(arm,name,body,probes):
    arm=arm.removesuffix("X").split("P")[0]
    limit="98304u" if arm=="R123L" else "131072u"
    arm=arm.removesuffix("L")
    build = arm in ("R1","R12","R123","R13")
    retain = arm in ("R2","R12","R123")
    if name=="stapip_bag_packages_bbox" and build:
        body=body.replace("bboxParts = new std::vector<CoreBBox>;", "bboxParts = new std::vector<CoreBBox>;bboxParts->reserve(partsCount);")
        body=once(body,"bboxParts->push_back(RenderBBox(t_vertices + i * splitPartSize, partSize));",
                  "bboxParts->emplace_back(t_vertices + i * splitPartSize, partSize);")
    if name=="stapip_qbuffer_renderer":
        if build:
            body=once(body,"bool StaPipQBufferRenderer::bakeBlock(", COPY+"\nbool StaPipQBufferRenderer::bakeBlock(")
            body=once(body,"      memcpy(entry->arena, bakeScratch.data(), qw * 16);",
                      "      streamCopy7(entry->arena,bakeScratch.data(),qw);")
            body=once(body,"    entry->runs.clear();\n    for (u32& q : entry->runQw)", """    entry->runs.clear();
    entry->runs.reserve(2*entry->packages);
    for (u32& q : entry->runQw)""")
            body=once(body,"    for (u32 q = 0; q < qwc; ++q) bakeScratch.push_back(payload[q]);",
                      """    if(qwc){
      const size_t start=bakeScratch.size();
      bakeScratch.resize(start+qwc);
      streamCopy7(bakeScratch.data()+start,payload,qwc);
    }""")
        if retain:
            # Preserve the structural key, current-frame protection, bounded
            # eviction count, stamp invalidation and immutable-bank graveyard.
            lo=body.index("bool StaPipBakedStreams::evictFor")
            hi=body.index("void StaPipQBufferRenderer::",body.index("  countMiss(MissNewEntry);"))
            branch=body[lo:hi].replace("kLifetimeFrames","720").replace("kMaxQwords",limit)
            body=body[:lo]+branch+body[hi:]
            body=body.replace("StaPipBakedStreams::kLifetimeFrames","720")
    return body
