"""Build Lark in a new directory. Reuse the stock Merlin DVD and a mastered bank."""
import argparse
from pathlib import Path
import shutil
import struct
import sys

HERE = Path(__file__).resolve().parent
PARENT = "4cf509f1501c04d6c4a33aebad711a0cf770dd7f"
NAME = "TyraX_H2_23a_Lark_PLAY-Q"
DISC = "TyraX_H2_22_Merlin_PLAY-Q.iso"
SECTOR = 2048
LEAD = 262


def sources(args, src, patch):
    for name in ("spu23.hpp", "mix23.hpp"):
        shutil.copyfile(HERE / name, src / name)
    shutil.copyfile(args.bank / "bank23.hpp", src / "bank23.hpp")

    def edit(file, *pairs):
        p = src / file
        text = p.read_text(encoding="utf-8")
        for old, new in pairs:
            text = patch(text, old, new)
        p.write_text(text, encoding="utf-8", newline="\n")

    edit("dvd.hpp", ("Word lba=0,sectors=0;", "Word lba=0,sectors=0,air=0,airBytes=0;"),
         ('            if(p[32]==11&&!std::memcmp(p+33,"PAGES.BIN;1",11)){', '''            if(p[32]==9&&!std::memcmp(p+33,"AIR.BIN;1",9)){
                air=le(p+2);airBytes=le(p+10);
            }
            if(p[32]==11&&!std::memcmp(p+33,"PAGES.BIN;1",11)){'''))
    # The EE compiler otherwise outlines these lookups in the per-grid loops.
    edit("picker.hpp", ("inline U bank(U k){", "__attribute__((always_inline)) inline U bank(U k){"))
    edit("residency.hpp",
         ("I find(U k)const{return resident.get(k,ready)-1;}",
          "__attribute__((always_inline)) I find(U k)const{return resident.get(k,ready)-1;}"),
         ("    void plan(Planner& p,U frame,double x,double z,double vx,double vz){\n"
          "        count=0;demand.clear();request(foot(x,z));\n"
          "        if(vx||vz)request(foot(x+.4*vx,z+.4*vz));",
          (HERE / "cross23a.inc").read_text(encoding="utf-8").rstrip()))
    edit("h5.cpp", ("media.plan(p,k,a.x,a.z,a.vx,a.vz);", "media.plan(p,k,a.x,a.z,a.vx,a.vz,dt);"))
    if not args.old_look:
        flight = (src / "flight20.hpp").read_text(encoding="utf-8")
        begin = flight.index("        // Stick displacement")
        end = flight.index("        // A little horizontal lag", begin)
        edit("flight20.hpp", ("float orbit=0,tilt=0,", "float lookHold=0,orbit=0,tilt=0,"),
             (flight[begin:end], (HERE / "look23a.inc").read_text(encoding="utf-8")))
    if not args.trace:
        edit("h5.cpp", ('            post17::report(k,', '''            sound23::report(k,staging);
            post17::report(k,'''))
    edit("h5.cpp",
         ('#include "talon19.hpp"', '#include "talon19.hpp"\n#define H23_WAIT ' +
          str(int(args.blocking)) + '\n#include "mix23.hpp"'),
         ('    media.index();a.chase=chase;a.start(route);', '''    media.index();a.chase=chase;a.start(route);
    sound23::init(media.dvd);'''),
         ('        U finished=stamp();', '''        sound23::tick(k,parts==3&&!arrival.pending,shot,scene,s,media,float(dt));
        U finished=stamp();'''),
         ('    save16();', '''    sound23::save();
    save16();'''))


def compile_game(args):
    def release(stage):
        return args.project / ("Etap" + str(stage)) / ("Wydanie_Kamera" if stage == 20 else "Wydanie")
    args.rush, args.talon, args.kestrel, args.cirrus, args.merlin = map(release, (18, 19, 20, 21, 22))
    sys.path.insert(0, str(args.merlin / "src"))
    import build22
    base = build22.changes
    args.slots, args.profile, args.reference = 51, False, False
    args.pages = args.merlin / DISC  # Already packed, never run the host converter.

    def input_from_disc(dest):
        with args.pages.open("rb") as f:
            f.seek(LEAD*SECTOR + 2400960)
            image = f.read(786856)
        if image[33344:33352] != b"HVL6\x01\0\0\0":
            raise ValueError("Expected the PR 30 Merlin payload")
        dest.write_bytes(image)

    def changes(src, patch, slots):
        base(src, patch, slots)
        sources(args, src, patch)

    build22.root_grid, build22.changes = input_from_disc, changes
    build22.NAME, build22.PARENT = NAME, PARENT
    return build22.compile_game(args)


def master(merlin, elf, bank):
    # The sound extent sits immediately before the untouched page stream.
    program = elf.read_bytes()
    air = bank.read_bytes()
    if not air or len(air) % SECTOR or len(air) > 0x1e0000:
        raise ValueError("Expected a padded SPU2 bank")
    sound = LEAD + (len(program)+SECTOR-1)//SECTOR
    pages = sound + len(air)//SECTOR
    delta = pages - 2468
    image = elf.with_suffix(".iso")
    with merlin.open("rb") as src:
        head = bytearray(src.read(LEAD*SECTOR))
        if head[16*SECTOR+1:16*SECTOR+6] != b"CD001" or src.seek(0, 2) != 649557*SECTOR:
            raise ValueError("Unexpected Merlin disc")

        def both(n):
            return struct.pack("<I", n) + struct.pack(">I", n)

        def put(k, old, new):
            if head[k:k+8] != both(old):
                raise ValueError(f"Unexpected ISO field at {k}")
            head[k:k+8] = both(new)

        put(16*SECTOR+80, 649557, 649557+delta)
        for block, off, name, old, new, size, after in (
            (259, 106, b"PAGES.BIN;1", 2468, pages, 1325236224, 1325236224),
            (260, 68, b"PAGES.SHA;1", 649556, 649556+delta, 77, 77),
            (259, 196, b"TYRAX.ELF;1", LEAD, LEAD, 4517160, len(program))):
            k = block*SECTOR+off
            if head[k+33:k+33+head[k+32]] != name:
                raise ValueError(f"Missing {name!r}")
            put(k+2, old, new)
            put(k+10, size, after)
        # Sorted root entry, same date and flags as PAGES.BIN.
        root = 259*SECTOR
        entry = head[root+106:root+106+33] + b"AIR.BIN;1"
        entry[0], entry[32] = 42, 9
        entry[2:10], entry[10:18] = both(sound), both(len(air))
        head[root+110:root+282] = head[root+68:root+240]
        head[root+68:root+110] = entry
        src.seek(2468*SECTOR)
        with image.open("xb") as out:
            out.write(head)
            out.write(program)
            out.write(bytes(-len(program) % SECTOR))
            out.write(air)
            assert out.tell() == pages*SECTOR
            shutil.copyfileobj(src, out, 4 << 20)
            assert out.tell() == (649557+delta)*SECTOR
    print(image, "sound LBA", sound, "world LBA", pages, "bytes", image.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=lambda s: Path(s).resolve())
    p.add_argument("work", type=Path)
    p.add_argument("--kit", type=Path)
    p.add_argument("--bank", type=Path, default=HERE / "bank")
    p.add_argument("--dvd", action="store_true")
    p.add_argument("--trace", action="store_true")
    p.add_argument("--old-look", action="store_true", help="Isolate the page fix in diagnostics")
    p.add_argument("--blocking", action="store_true", help="Compare synchronous dispatch")
    args = p.parse_args()
    if args.dvd and args.trace:
        p.error("Use a retail DVD with the trace ELF override")
    if args.dvd and (args.work / (NAME + ".iso")).exists():
        p.error("Please select a new output directory")
    if args.dvd:
        size = (args.bank / "AIR.BIN").stat().st_size
        if f"BankBytes={size};" not in (args.bank / "bank23.hpp").read_text(encoding="utf-8"):
            p.error("Mismatched bank extent and header")
    binary = compile_game(args)
    if args.dvd:
        master(args.merlin / DISC, binary, args.bank / "AIR.BIN")
