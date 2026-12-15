"""Build the four StaPip images in a private archive and audit linked VU1 ranges."""
from pathlib import Path
import csv
import shutil
import struct
import tempfile
import subprocess as sp
import zipfile

PIN = "94361b28b29f8439fdeafb25d39496d482fe4cbc"
BENCH = "TyraX_H2_23a_Oxide_VU1.zip"
# Alias, member of libtyra.a, program symbol, Oxide scheduling mode.
PROGRAMS = [
    ("cullC", "stapip_cull_c_vu1", "StaPipVU1Cull_C", "B"),
    ("cullTC", "stapip_cull_tc_vu1", "StaPipVU1Cull_TC", "B"),
    ("clipC", "stapip_clip_c_fold_vu1", "StaPipVU1Clip_C_FOLD", "C"),
    ("clipTC", "stapip_clip_tc_fold_vu1", "StaPipVU1Clip_TC_FOLD", "C"),
]
# Order in StaPipQBufferRenderer::setProgramsCache, after deduplicating
# clip images whose start and end symbols are shared by multiple classes.
ORDER = ["Cull_C", "Clip_C_FOLD", "Cull_D_FOLD", "Cull_TD_FOLD",
         "Clip_TC_FOLD", "Cull_TC", "Cull_TCE_ENVN", "Billboard_C", "Billboard_T"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def section(data, name):
    require(data[:6] == b"\x7fELF\x01\x01", "Expected ELF32 LE")
    base, = struct.unpack_from("<I", data, 32)
    width, count, index = struct.unpack_from("<3H", data, 46)
    table = [struct.unpack_from("<10I", data, base+i*width) for i in range(count)]
    names = table[index][4]
    for ent in table:
        if data.startswith(name.encode()+b"\0", names+ent[0]):
            return data[ent[4]:ent[4]+ent[5]], ent[3], ent[4]
    raise ValueError(f"{name} missing")


def symbols(text):
    return {f[2]: int(f[0], 16) for line in text.splitlines()
            if len(f := line.split()) == 3 and f[2].endswith(("_CodeStart", "_CodeEnd"))}


def read_archive(tools, original):
    # Extract the selected four members as bytes. Never edit the SDK's libtyra.
    # MinGW ar p writes through a text-mode stdout. Extract as binary files.
    with tempfile.TemporaryDirectory(dir=tools.work) as tmp:
        tools("ar","x",original,*(member+".o" for _,member,_,_ in PROGRAMS),cwd=tmp)
        return {sym: section((Path(tmp)/(member+".o")).read_bytes(), ".vutext")[0]
                for _,member,sym,_ in PROGRAMS}


def hybrid(args, tools, original, folder, base):
    """The ordinary H path uses Oxide. A release can also reuse the verified objects."""
    require(PIN in args.bench_doc, "Wrong experiment revision")
    if args.objects is None:
        src = args.oxide.resolve()
        oid = sp.check_output(["git", "-C", src, "rev-parse", "HEAD"], text=True).strip()
        require(oid == PIN, "Unexpected oxide-vcl commit")
        compiler = src/"target/release/oxide-vcl.exe"
        require(compiler.is_file(), "Build the pinned release compiler first")
    obj = folder/"micro"
    obj.mkdir()
    (obj/"inputs").mkdir()
    result = {}
    files = []
    with zipfile.ZipFile(args.bench) as z:
        for key, member, sym, mode in PROGRAMS:
            require(z.read("inputs/"+key+".bin") == base[sym], f"Wrong 23a library: {key}")
            dest = obj/(member+".o")
            code = Path("inputs",key+".vcl")
            (obj/code).write_bytes(z.read(code.as_posix()))
            if args.objects:
                shutil.copyfile(args.objects/dest.name, dest)
            else:
                flags = ["--mode=vcl"] if mode=="B" else ["--mode=oxide","--opt=all"]
                listing = key+"_"+mode+".vsm"
                sp.run([compiler, *flags, "-o"+listing, code], cwd=obj, check=True)
                sp.run([args.dvp_as, listing, "-o", dest.name], cwd=obj, check=True)
            data = section(dest.read_bytes(), ".vutext")[0]
            require(data == z.read(f"work/{key}_{mode}.bin"), f"Wrong H bytes: {key}")
            syms = symbols(tools("nm","-g",dest).decode())
            require(syms.get(sym+"_CodeStart") == 0 and syms.get(sym+"_CodeEnd")==len(data),
                    f"Wrong symbols: {dest}")
            result[sym] = data
            files.append(dest)
    lib = obj/"libtyra.a"
    shutil.copyfile(original, lib)
    tools("ar","rcs",lib,*files)
    require(read_archive(tools, lib) == result, "Archive replacement failed")
    return lib, result


def audit(tools, symfile, elf, expected, arm, base_elf_code, base_elf=None):
    """Trust offsets from the linked ELF, never offsets from an older link."""
    names = symbols(tools("nm","-g",symfile).decode())
    data = elf.read_bytes()
    text, va, ofs = section(data, ".vutext")
    require(text == section(symfile.read_bytes(), ".vutext")[0], "Strip changed VU text")
    ranges = {}
    for symbol,start in names.items():
        if not symbol.endswith("_CodeStart") or not va <= start < va+len(text):
            continue
        name = symbol.removesuffix("_CodeStart")
        end = names[name+"_CodeEnd"]
        require(start % 16 == 0 and start < end <= va+len(text) and (end-start)%16==0, name)
        ranges[name] = (start, text[start-va:end-va])
    require(sum(len(b) for _,b in ranges.values())==len(text), "Unaccounted .vutext data")
    for sym, code in expected.items():
        require(ranges[sym][1] == code, f"Bad final code for {sym}")
    if base_elf:
        a = section(Path(base_elf).read_bytes(), ".vutext")[0]
        # All other VU bytes, in the same link order, must be identical.
        ordered = sorted((address, name, code) for name,(address,code) in ranges.items())
        ref = b"".join(base_elf_code[name] if name in base_elf_code else code
                       for _,name,code in ordered)
        require(ref == a, "Unexpected changes in the other VU programs")
    addr = 0
    layout = {}
    for suffix in ORDER:
        name = "StaPipVU1"+suffix
        layout[name] = addr
        addr += len(ranges[name][1])//8
    ceiling = 2048-len(ranges["VU1DrawFinish"][1])//8
    layout["VU1DrawFinish"] = ceiling
    require(ceiling == 2042 and addr == {"A":1918,"H":1958}[arm] and addr <= ceiling,
            f"Unexpected occupancy: {addr}/{ceiling}")
    with (elf.parent/"vu1.csv").open("w",newline="") as f:
        out = csv.writer(f,lineterminator="\n")
        out.writerow(["symbol","elf_offset","ee_va","bytes","pairs","vu1_start","vu1_end_exclusive","source"])
        for name,(start,code) in sorted(ranges.items(),key=lambda x:x[1][0]):
            mode = next((mode for _,_,sym,mode in PROGRAMS if arm=="H" and sym==name), "A")
            out.writerow([name,hex(ofs+start-va),hex(start),len(code),len(code)//8,
                          layout.get(name,""),layout[name]+len(code)//8 if name in layout else "",mode])
    hdr = struct.unpack_from("<I",data,28)[0]
    width,count = struct.unpack_from("<HH",data,42)
    loads = [struct.unpack_from("<8I",data,hdr+i*width) for i in range(count)]
    load, = [h for h in loads if h[0]==1]
    return dict(variant=arm, elf_bytes=len(data), load=load[5], file=load[4], bss=load[5]-load[4],
                vu1_pairs=addr, ceiling=ceiling, free=ceiling-addr, billboards=True,
                reference_checked=bool(base_elf), images=len(ranges))
