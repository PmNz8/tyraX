"""Patch only the two generated renderer units in the external build tree."""
from pathlib import Path
HERE=Path(__file__).resolve().parent

def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

def apply(unit,s,options,audit=False):
    if unit=='stapip_qbuffer_renderer':
        if 'links' in options:
            # Only retained pointer commands qualify. Bounds, copies of actual
            # stream contents, clip expansions and stamps keep the true version.
            s=once(s,'  key.bboxVersion = bag->bboxVersion;\n  // The prim state', '''  // The standard strip command holds DMA references. The current arrays
  // are read on issue, with fixed slices, program and primitive key.
  const bool pointerStrip = bag->stripped && !bag->texture && !bag->lighting &&
      !bag->immutableStreams && !bag->patch && !bag->refineStrips &&
      bag->color->many && !bag->color->single && bag->contentVersion &&
      bag->contentVersion == bag->color->contentVersion &&
      RendererCoreDepth::screenScaleX == 2048.f && RendererCoreDepth::screenScaleY == 2048.f;
  key.bboxVersion = pointerStrip ? 0u : bag->bboxVersion;
  // The prim state''')
        if 'keep' in options:
            # Double only the existing baked countdown. Keep size and eviction bounds.
            start=s.index('bool StaPipBakedStreams::evictFor')
            stop=s.index('  entry->framesLeftToDestroy = kLifetimeFrames;',start)+len('  entry->framesLeftToDestroy = kLifetimeFrames;')
            part=s[start:stop]
            assert part.count('kLifetimeFrames')==3
            s=s[:start]+part.replace('kLifetimeFrames','(2*kLifetimeFrames)')+s[stop:]
            s=s.replace('StaPipBakedStreams::kLifetimeFrames','(2*StaPipBakedStreams::kLifetimeFrames)')
        if 'dwell' in options:
            # A stable strip set has live whole-body reads. During continuous
            # rewrites this renderer bypasses baking, and idle entries age normally.
            s=once(s,'  bool expired = false;\n  for (auto& item : storage) {\n#if TYRA_STAPIP_PREPARED_STATIC',
                '''  const bool reuse = (frameNow & 1u) && std::any_of(storage.begin(), storage.end(),
      [](const std::unique_ptr<StaPipBakedEntry>& e) {
        return e->stripped && e->complete && e->framesLeftToDestroy == kLifetimeFrames;
      });
  bool expired = false;
  for (auto& item : storage) {
    if (reuse && item->stripped && item->complete &&
        item->framesLeftToDestroy < kLifetimeFrames) continue;
#if TYRA_STAPIP_PREPARED_STATIC''')
        if 'idle' in options:
            sig='void StaPipBakedStreams::onFrameEnd() {'
            s=once(s,sig,'''// Single EE renderer. A moving strip set disables the extended grace
// period even when some other object continues to replay cached bodies.
static bool updatingStrips = false;
void StaPipBakedStreams::onFrameEnd() {
  const bool grace = !updatingStrips && (frameNow & 1u);
  updatingStrips = false;''')
            pos='  if (bag == nullptr || !bag->cacheWholeBody || packageSize == 0) return false;'
            s=once(s,pos,'  if (bag && bag->stripped && !bag->cacheWholeBody) updatingStrips = true;\n'+pos)
            pos='  bool expired = false;\n  for (auto& item : storage) {\n#if TYRA_STAPIP_PREPARED_STATIC'
            s=once(s,pos,'''  bool expired = false;
  for (auto& item : storage) {
    if (grace && item->stripped && item->complete &&
        item->framesLeftToDestroy < kLifetimeFrames) continue;
#if TYRA_STAPIP_PREPARED_STATIC''')
        if audit:
            s='unsigned s4PacketChecks=0;\n'+s
            s=once(s,'      retained.countHit();',(HERE/'check_packet.inc').read_text()+'\n      retained.countHit();')
    elif unit=='stapip_bag_packages_bbox':
        if 'bounds' in options:
            sig='void StaPipBagPackagesBBox::recalculate('
            s=once(s,sig,(HERE/'bounds.inc').read_text()+'\n'+sig)
            s=once(s,'    (*bboxParts)[i] = CoreBBox(t_vertices + i * splitPartSize, partSize);',
                '    updatePart((*bboxParts)[i], t_vertices + i * splitPartSize, partSize);')
        if audit:
            s='unsigned s4BoxChecks=0;\n'+s
            pos='  *mainBBox = RenderBBox(*bboxParts, 0, partsCount);'
            s=once(s,pos,'''  for (u32 i=0; i<partsCount; ++i) {
    u32 count=i+1==partsCount?vertexCount-i*splitPartSize:splitPartSize;
    CoreBBox check(t_vertices+i*splitPartSize,count);
    if (__builtin_memcmp(check.vertices,(*bboxParts)[i].vertices,sizeof(check.vertices))) __builtin_trap();
    ++s4BoxChecks;
  }
'''+pos)
    return s
