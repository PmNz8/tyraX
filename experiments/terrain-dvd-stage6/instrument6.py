"""Rebuild six exact members first. Replace just those members in a copy of quiet."""
import hashlib
from pathlib import Path
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

from compose import HERE, once, portable

ENGINE = portable.REPO / "vendor/tyra/engine"
UNITS = ("renderer_core", "renderer_core_sync", "vif1_queue", "stapip_core",
         "stapip_bag_bboxes_cacher", "stapip_qbuffer_renderer")


def after(code, anchor, statement):
    return once(code, anchor, anchor + "\n  " + statement)


def scope(code, signature, kind):
    pos = code.index("{", code.index(signature)) + 1
    return code[:pos] + "\n  probe6::Scope s6" + kind + "(probe6::" + kind + ");" + code[pos:]


def bracket(code, statement, kind):
    return code.replace(statement, "{ probe6::Scope measure(probe6::" + kind + "); " + statement + " }")


def patch(name, s):
    if name == "renderer_core":
        s = scope(s, "void RendererCore::completePipelineFrame() {", "Complete")
        s = bracket(s, "gs.flipBuffers(isFrameLimitOn);", "Flip")
        s = after(s, "pipelineFramePending = false; // waits must not recursively present this job",
                  "if(probe6::hot)probe6::hot->gsSequence=pipelineSequence;")
    if name == "renderer_core_sync":
        s = bracket(s, "while (!check()) {\n  }", "FenceWait")
    if name == "vif1_queue":
        s = scope(s, "void Vif1Queue::endRecordingFrame()", "EndRecord")
        s = scope(s, "u32 Vif1Queue::submit(const void*", "Submit")
        s = scope(s, "void Vif1Queue::flushRecording()", "Flush")
        s = after(s, "void Vif1Queue::start(u32 chain, u32 sequence) {", "if(probe6::hot)++probe6::hot->transfers;")
        s = after(s, "void Vif1Queue::waitFor(u32 sequence) {", "if(probe6::hot)probe6::hot->lastWaited=sequence;")
        s = bracket(s, "while (static_cast<s32>(completed - sequence) < 0) advanceIfIdle();", "SequenceWait")
        s = bracket(s, "while (running) advanceIfIdle();", "DrainWait")
        s = bracket(s, "dma_channel_wait(DMA_CHANNEL_VIF1, 0);", "DmaWait")
        s = bracket(s, "FlushCache(0);", "Writeback")
        s = after(s, "const u32 qwords = nativeWriter->finish();", """if(auto* d=probe6::hot){
    d->bank=currentBank;d->sequence=sequence;d->nativeQwords+=qwords;++d->batches;
  }""")
    if name == "stapip_core":
        s = scope(s, "void StaPipCore::flushDeferredRun()", "Replay")
        s = scope(s, "void StaPipCore::renderNow(", "DrawNow")
        s = scope(s, "void StaPipCore::onFrameEnd()", "Cleanup")
        s = scope(s, "void StaPipCore::computeStageBounds(", "Bounds")
        s = after(s, "if (++recordSeq == 0) recordSeq = 1;  // Modified by TyraX: recordMark",
                  "probe6::replay(recorded,recordSeq);")
    if name == "stapip_bag_bboxes_cacher":
        s = scope(s, "StapipBagBBoxesCacher::getCache(", "BoxLookup")
        s = after(s, "      item.framesLeftToDestroy--;",
                  "if(!item.framesLeftToDestroy)probe6::box(3,item.id,item.bboxes->getVertexCount(),item.vu1MaxVertCount,item.version);")
        s = after(s, "  auto* cache = getCache(maxVertCount, id, count);",
                  "if(probe6::hot)probe6::hot->boxPackages+=(count+maxVertCount-1)/maxVertCount;")
        s = after(s, "        TYRA_CACHER_INC(recalcs);",
                  "probe6::box(2,id,count,maxVertCount,version);probe6::Scope rebuild(probe6::BoxRecalc);")
        s = after(s, "        TYRA_CACHER_INC(fresh);",
                  "probe6::box(2,id,count,maxVertCount,version);probe6::Scope rebuild(probe6::BoxReplace);")
        s = after(s, "      TYRA_CACHER_INC(hits);", "probe6::box(5,id,count,maxVertCount,version);")
        s = after(s, "\n  TYRA_CACHER_INC(fresh);",
                  "probe6::box(1,id,count,maxVertCount,version);probe6::Scope rebuild(probe6::BoxNew);")
    if name == "stapip_qbuffer_renderer":
        for signature, kind in [
            ("StaPipBakedStreams::acquire(", "BakedLookup"),
            ("StaPipRetainedCommands::acquire(", "RetainedLookup"),
            ("::bakeBlock(packet2_t*", "BakeBlock"), ("::endBakedBag() {", "BakeCommit"),
            ("::patchBakedBag(StaPipBag*", "Patch"), ("::sendObjectData(", "Object"),
            ("::addBuffersDataToPacket(", "Packet"), ("::sendPacket() {", "Send"),
            ("::replayWholeBakedBag() {", "Whole"), ("::emitPartialRuns(const u8*", "Runs")]:
            s = scope(s, signature, kind)
        s = after(s, "  if (entry->complete && !baked.verifying(entry)) return true;",
                  "probe6::Scope buildPartial(probe6::BuildPartial);")
        s = after(s, "  if (!clip->complete) {", "probe6::Scope buildClip(probe6::BuildClip);")
        s = after(s, "  countMiss(MissNewEntry);", "probe6::baked(1,key);probe6::Scope allocate(probe6::BakedAllocate);")
        s = after(s, "      MissReason reason = MissCountOrSize;", "probe6::baked(2,key);")
        s = after(s, "          ++colourRefreshes;", "probe6::baked(6,key);if(probe6::hot)++probe6::hot->refreshes;")
        s = after(s, "        retire(*item);\n        noteDestroyed(item.get());", "probe6::baked(3,*item);")
        s = after(s, "    if (victim < 0) return false;\n    noteDestroyed(storage[victim].get());", "probe6::baked(4,*storage[victim]);")
        s = after(s, "        if (item.framesLeftToDestroy > 0) return false;", "probe6::entry(3,3,item);")
        s = once(s, "    if (victim < 0) return false;\n    const u32 freed =",
                 "    if (victim < 0) return false;\n    probe6::entry(3,4,storage[victim]);const u32 freed =")
        s = after(s, "  StaPipRetainedEntry entry;", "probe6::entry(3,1,key);")
        hit = "if (keyMatches(item, key)) return &item;"
        if s.count(hit) != 2:
            raise ValueError("Cache lookup paths changed")
        s = s.replace(hit, "if(keyMatches(item,key)){probe6::entry(3,5,key);return &item;}probe6::entry(3,2,key);", 1)
        s = once(s, hit, "if(keyMatches(item,key)){probe6::baked(5,key);return &item;}")
        for original, counter in (("baked.countBuild();","bakedBuilds"), ("retained.countHit();","retainedHits"),
                                  ("retained.countBuild();","retainedBuilds")):
            s = after(s, original, f"if(probe6::hot)++probe6::hot->{counter};")
        # A cached REF can contain many already-encoded VU starts/continues.
        # Count packages from their actual live routes, excluding scratch-only builds.
        hits = s.split("baked.countHit();")
        assert len(hits) == 8
        s = hits[0]
        for i, (tail, launches) in enumerate(zip(hits[1:], ["1","0","entry->packages","s->entry->packages",
                                                           "s->entry->packages","s->entry->packages","next-i"])):
            stamp = "++d->stampHits;" if 3 <= i <= 5 else ""
            s += "baked.countHit();if(auto* d=probe6::hot){++d->bakedHits;d->launches+=" + launches + ";" + stamp + "}" + tail
        dispatch = "    while (j < count && routes[j] == r) ++j;\n    StaPipBakedEntry* e = entries[r];"
        assert s.count(dispatch) == 2
        s = s.replace(dispatch, dispatch+"\n    if(probe6::hot)probe6::hot->launches+=j-i;")
        s = after(s, "    Verbose(\"Send \", program->getStringName(), \"[\", i, \"]: \", buffers[i]->size);",
                  "if(probe6::hot)++probe6::hot->launches;")
        s = after(s, "probe6::Scope s6Send(probe6::Send);\n  auto* currentPacket = packets[context];",
                  """if(auto* d=probe6::hot){++d->packets;d->vifQwords+=packet2_get_qw_count(currentPacket);}
  else if(probe6::selected)++probe6::selected->preSends;""")
        s = bracket(s, "frameWaitGif(DMA_CHANNEL_GIF, 0);", "GifWait")
    return '#include "probe.hpp"\n' + s


def base(name):
    path, = (ENGINE / "src").rglob(name + ".cpp")
    body = path.read_text(encoding="utf-8")
    if name == "vif1_queue":
        body = once(body, "if (++frames % 120 == 0) {", "if (!TYRA_DISABLE_VIF_ARENA_REPORT && ++frames % 120 == 0) {")
    return path.relative_to(ENGINE), body


def instrument(run):
    key = hashlib.sha256(Path(__file__).read_bytes() + (HERE / "probe.hpp").read_bytes()).hexdigest()
    dest = run.w / ("s6-library-" + key[:16])
    dest.mkdir(exist_ok=True)
    lib = dest / "libtyra.a"
    manifest = dest / "library.json"
    if manifest.exists():
        if portable.read(manifest)["sha256"] != portable.sha(lib):
            raise ValueError("Stale probe library")
        return lib
    prefix = run.sdk / "ee/bin/mips64r5900el-ps2-elf-"
    gcc, ar = (str(prefix)+tool+".exe" for tool in ("g++","ar"))
    plain, probe = dest / "plain", dest / "probe"
    for folder in (plain, probe):
        folder.mkdir(exist_ok=True)
    members = [name + ".o" for name in UNITS]
    extract = [ar, "x", str(run.library), *members]
    subprocess.run(extract, cwd=dest, check=True)
    commands = []
    # __FILE__ inside packet2 assertions must match the SDK prefix in quiet.
    sdk = run.sdk.as_posix()
    flags = ["-D_EE","-G0","-Wall","-O3","-DTYRA_DISABLE_VIF_ARENA_REPORT=1",
             "-fmacro-prefix-map="+sdk+"=C:/Users/Laptok/AppData/Local/tyra-editor/toolchain/ps2dev",
             "-I"+(ENGINE/"inc").as_posix(), *["-I"+sdk+"/ps2sdk/"+d+"/include" for d in ("ee","common","ports")]]
    def compile_unit(task):
        name, folder = task
        rel, body = base(name)
        src = folder / rel
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(patch(name, body) if folder == probe else body, encoding="utf-8", newline="\n")
        obj = folder / (name + ".o")
        cmd = [gcc,*flags,"-I"+HERE.as_posix(),"-c",rel.as_posix(),"-o",str(obj)]
        commands.append(dict(cwd=str(folder), argv=cmd, source=portable.sha(src)))
        with obj.with_suffix(".log").open("wb") as file:
            subprocess.run(cmd, check=True, cwd=folder, stdout=file, stderr=subprocess.STDOUT)
        if folder == plain and obj.read_bytes() != (dest / obj.name).read_bytes():
            raise ValueError(f"{name} differs from quiet before inserting probes")
    with ThreadPoolExecutor(3) as pool:
        for folder in (plain,probe):
            list(pool.map(compile_unit, [(name,folder) for name in UNITS]))
    shutil.copyfile(run.library,lib)
    replace = [ar, "rD", str(lib), *members]
    subprocess.run(replace, cwd=probe, check=True)
    portable.write(manifest, dict(quiet=portable.sha(run.library), sha256=portable.sha(lib),
                                   baseline={m:portable.sha(plain/m) for m in members},
                                   probes={m:portable.sha(probe/m) for m in members},
                                   extract=extract, compile=commands, replace=replace, source=key))
    return lib
