"""Build Merlin from the final Cirrus overlay and repack only the height stream."""
import argparse
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PARENT = "a629c17d816d7c4562d0b3ea1b7f9dccec3f35f5"
DISC = "TyraX_H2_21_Cirrus_PLAY-Q.iso"
NAME = "TyraX_H2_22_Merlin_PLAY-Q"
WORLD = 1325236224
SLOTS = 51


def pack(work, disc, raw):
    """The host tool is independent of the PS2 SDK. Run in an x64 MSVC shell."""
    exe = work / "pack22.exe"
    subprocess.run(["cl", "/nologo", "/O2", "/std:c++17", "/EHsc",
                    "/D_CRT_SECURE_NO_WARNINGS", str(HERE / "pack22.cpp")],
                   cwd=work, check=True)
    stream = work / "PAGES.BIN"
    subprocess.run([exe, disc, raw, stream], cwd=work, check=True)
    return stream


def root_grid(path):
    original = path.read_bytes()
    codes = [int(y*(65535./2000.)+.5) for y in struct.unpack_from("<16641f", original)]
    # Aligned input for the unchanged scene loader. Only the ready-to-draw
    # 129-square root is expanded at startup, never the streaming cache.
    path.write_bytes(struct.pack("<16641H", *codes).ljust(33344, b"\0") + original[66624:])


def changes(src, patch, slots):
    for name in ("layout22.hpp", "page22.inc", "morph22.hpp", "update22.inc"):
        shutil.copyfile(HERE / name, src / name)

    def read(name):
        return (src / name).read_text(encoding="utf-8")

    def save(name, value):
        (src / name).write_text(value, encoding="utf-8", newline="\n")

    def edit(name, *pairs):
        value = read(name)
        for before, after in pairs:
            value = patch(value, before, after)
        save(name, value)

    def segment(text, start, end, replacement):
        left = text.index(start)
        return text[:left] + replacement + text[text.index(end, left):]

    save("config.hpp", f"#define H22_SLOTS {slots}\n" + read("config.hpp"))
    surface = read("surface.hpp").replace('#include "tint17.hpp"',
                                          '#include "morph22.hpp"\n#include "tint17.hpp"')
    surface = segment(surface, "#if H8_OPT & 2", '#include "recover-color17.inc"',
                      '    alignas(64) I fixed22[Max][81];\n#include "numbers.hpp"\n')
    surface = segment(surface, "#if H7_VARIANT & 2", "    void bake(",
                      '#include "update22.inc"\n')
    surface = segment(surface, "        float t=float(i)/n;", "    void triangle(",
                      """        if(i==n)return b;
        assert(i==1&&n==2);
        return {h22::middle(a.x,b.x),h22::middle(a.y,b.y),h22::middle(a.z,b.z)};
    }
""")
    surface = patch(surface, "void update(I k,const float* raw)", "void update(I k,const h22::Code* raw)")
    save("surface.hpp", patch(surface, "const float* const* native", "const h22::Code* const* native"))

    edit("seed18.hpp", ("extended(l)?17:9", "extended(l)?15:7"), ("9*start(l)", "7*start(l)"))
    edit("dvd.hpp", ("staging[17*", "staging[15*"), ("n>17", "n>15"),
         ("1683128320", str(WORLD)))
    cover = read("pages18.hpp")
    for old, new in (("18424", "h22::Cover"), ("18432", "h22::Bytes"), ("34816", "30720")):
        cover = cover.replace(old, new)
    cover = patch(cover, "covers18[51]", "covers18[H22_SLOTS]")
    cover = patch(cover, "    B extra[512];", "    B extra[512];\n    B steep[h22::SlopeBytes];")
    save("pages18.hpp", patch(cover, "        std::memcpy(extra,",
         "        if(l==2)copy18<h22::SlopeBytes>(steep,src+h22::Slopes);\n        std::memcpy(extra,"))
    edit("tint17.hpp", ("pages17[51]", "pages17[H22_SLOTS]"), ("staging17[4225],", ""))
    edit("district18.inc", ("hints[51]", "hints[H22_SLOTS]"))

    cache = read("residency.hpp").replace("[51]", "[H22_SLOTS]").replace("i<51;", "i<H22_SLOTS;")
    cache = segment(cache, '#include "page17.inc"', "        I i=victim(",
                    '#include "page22.inc"\n')
    cache = segment(cache, "        return u+v<=1?", "    void request(", """        auto h=[&](I n){return double(h22::metres(y[n]));};
        return u+v<=1?h(0)*(1-u-v)+h(1)*u+h(65)*v:h(66)*(u+v-1)+h(65)*(1-u)+h(1)*(1-v);
    }
""")
    save("residency.hpp", cache)
    edit("residency.hpp", ("float h[4225]", "h22::Code h[4225]"), ("16960", "8512"),
         ("dst.h,src+16", "dst.h,src+h22::Heights"),
         ("index,staging17", "index,src+h22::Colors"), ("src+16916", "src+h22::Kinds"))

    edit("birds19.inc", ("const float* field", "const h22::Code* field,const B* steep"),
         ("cache.slots[slot].h);", "cache.slots[slot].h,covers18[slot].steep);"),
         ("q.y=field[j*65+i]", "q.y=h22::metres(field[j*65+i])"),
         ("std::max(peak,field[b*65+a])", "std::max(peak,h22::metres(field[b*65+a]))"),
         ("auto p=field+j*65+i;", """auto p=field+j*65+i;
                float a=h22::metres(p[0]),b=h22::metres(p[1]),c=h22::metres(p[65]),d=h22::metres(p[66]);"""),
         ("float lo=std::min({p[0],p[1],p[65],p[66]}),hi=std::max({p[0],p[1],p[65],p[66]});",
          "float lo=std::min({a,b,c,d}),hi=std::max({a,b,c,d});"),
         ("float dx=p[1]-p[0],dz=p[65]-p[0],ex=p[66]-p[65],ez=p[66]-p[1];",
          "// Use the FP32 survey's steepness decision at this exact candidate."),
         ("if(std::max(dx*dx+dz*dz,ex*ex+ez*ez)>4.6f*4.6f)continue;",
          "if(steep[j*8+i/8]&(1u<<(i&7)))continue;"))
    scenery = read("scenery18.hpp").replace("order[51]", "order[H22_SLOTS]").replace("i<51;", "i<H22_SLOTS;")
    save("scenery18.hpp", segment(scenery, "                y=f+g<=1?p[0]", "#if H18_MODE>=14", """                auto v=[&](I k){return h22::metres(p[k]);};
                y=f+g<=1?v(0)+f*(v(1)-v(0))+g*(v(65)-v(0)):
                    v(66)+(1-f)*(v(65)-v(66))+(1-g)*(v(1)-v(66));
"""))
    main = read("h5.cpp").replace("66624", "33344").replace("66564", "33282")
    main = patch(main, "const float* raw[Max]", "const h22::Code* raw[Max]")
    save("h5.cpp", patch(main, "auto base=reinterpret_cast<const float*>(input);", """alignas(64) static float base[129*129];
    for(I i=0;i<129*129;i++){
        h22::Code q;std::memcpy(&q,input+2*i,2);
        base[i]=h22::metres(q);
    }"""))
    root_grid(src.parent / "input.bin")


def compile_game(args):
    sys.path.insert(0, str(args.cirrus.resolve() / "src"))
    import build21
    apply = build21.changes

    def overlay(src, patch):
        apply(src, patch)
        if args.dvd and not args.pages:
            args.pages = pack(src.parent, args.cirrus.resolve() / DISC, src.parent / "input.bin")
        if not args.reference:
            changes(src, patch, args.slots)
        if args.profile:
            from profile22 import instrument
            instrument(src, patch)
    build21.changes = overlay
    build21.NAME, build21.PARENT = NAME, PARENT
    return build21.compile_game(args)


def master(disc, elf, pages):
    sector, lead = 2048, 262
    program = elf.read_bytes()
    start = lead + (len(program)+sector-1)//sector
    end = start + WORLD//sector
    image = elf.with_suffix(".iso")
    with disc.open("rb") as src:
        head = bytearray(src.read(lead*sector))
        if head[16*sector+1:16*sector+6] != b"CD001" or src.seek(0, 2) != 824333*sector:
            raise ValueError("Unexpected Cirrus DVD")
    if pages.stat().st_size != WORLD:
        raise ValueError("Wrong page extent")

    def both(n):
        return struct.pack("<I", n) + struct.pack(">I", n)

    def update(pos, before, after):
        if head[pos:pos+8] != both(before):
            raise ValueError(f"Unexpected ISO field at {pos}")
        head[pos:pos+8] = both(after)

    update(16*sector+80, 824333, end+1)
    for block, offset, name, lba, new, size, after in (
            (259, 106, b"PAGES.BIN;1", 2492, start, 1683128320, WORLD),
            (260, 68, b"PAGES.SHA;1", 824332, end, 77, 77),
            (259, 196, b"TYRAX.ELF;1", lead, lead, 4565800, len(program))):
        k = block*sector+offset
        if head[k+33:k+33+head[k+32]] != name:
            raise ValueError(f"Missing {name!r}")
        update(k+2, lba, new)
        update(k+10, size, after)
    with image.open("xb") as out, pages.open("rb") as source:
        out.write(head)
        out.write(program)
        out.write(bytes(-len(program) % sector))
        digest = hashlib.sha256()
        while data := source.read(4 << 20):
            digest.update(data)
            out.write(data)
        out.write((digest.hexdigest().encode()+b"  PAGES.BIN\r\n").ljust(sector, b"\0"))
        assert out.tell() == (end+1)*sector
    print(image, "world LBA", start, "sectors", end-start, "total", end+1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rush", "talon", "kestrel", "cirrus", "work"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--kit", type=Path)
    parser.add_argument("--pages", type=Path, help="Reuse a previously packed Merlin extent")
    parser.add_argument("--slots", type=int, choices=(51, 63), default=SLOTS)
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--dvd", action="store_true")
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--reference", action="store_true")
    args = parser.parse_args()
    if args.reference and (args.dvd or not args.profile) or args.profile and not args.trace:
        parser.error("Use --reference only for matched --trace --profile with the Cirrus DVD")
    binary = compile_game(args)
    if args.dvd:
        master(args.cirrus / DISC, binary, args.pages)
