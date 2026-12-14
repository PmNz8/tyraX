"""Build Cirrus from the position-look Kestrel sources and its existing optical stream."""
import argparse
from pathlib import Path
import shutil
import struct
import sys

PARENT = "4c8c9e799935a8ed9367134de39fec783a864d37"
DISC = "TyraX_H2_20_Kestrel_PLAY-Q.iso"
NAME = "TyraX_H2_21_Cirrus_PLAY-Q"


def changes(src, patch):
    flight = src / "flight20.hpp"
    text = flight.read_text(encoding="utf-8")
    if "follow(orbit,pan,178.f*u.look" not in text:
        raise ValueError("Use the position-look version of Kestrel (PR #28 head)")
    text = patch(text, "Ceiling=96.f", "Ceiling=256.f")
    flight.write_text(text, encoding="utf-8", newline="\n")

    birds = src / "birds19.inc"
    text = patch(birds.read_text(encoding="utf-8"),
                 "q.y=field[j*65+i]+73.f+float((h>>16)&15);",
                 """// Redistribute only the wide circles. Keep the low hunting
            // layer intact, with a continuous tail up to 199 m at the centre.
            const float t=float(seed18::mix(h)>>16)*(1.f/65535.f);
            q.y=field[j*65+i]+72.f+t*(74.f+53.f*t);""")
    birds.write_text(text, encoding="utf-8", newline="\n")

    # A full batch can fill the remaining slots on the next step. A 4x4
    # to 8x8 split adds 96 interior faces. Predict half a batch in view.
    budget = src / "budget.hpp"
    text = patch(budget.read_text(encoding="utf-8"),
                 "auto predict=[&](){return s.cam.pitch>.70&&s.n>=176&&m.sent>=6912;};",
                 """auto predict=[&](){
            if(s.cam.pitch<=.70)return false;
            if(s.n>=176&&m.sent>=6912)return true;
            if(p.h<=96||p.prepared!=12||s.n>=p.f.units)return false;
            return m.sent+96*std::min(p.f.units-s.n,p.prepared/2)>=s.cam.cap;
        };""")
    budget.write_text(text, encoding="utf-8", newline="\n")


def compile_game(args):
    sys.path.insert(0, str(args.kestrel.resolve() / "src"))
    import build20

    # Extend the staging hook in this process only. Neither parent release is written.
    apply = build20.overlay

    def overlay(src, trace, previous):
        apply(src, trace, previous)
        changes(src, previous.patch)

    build20.overlay = overlay
    build20.NAME, build20.PARENT = NAME, PARENT
    return build20.compile_game(args)


def master(kestrel, elf):
    """Replace the program. Preserve the Kestrel stream including PAGES.SHA."""
    sector = 2048
    lead, old = 262, 2491
    program = elf.read_bytes()
    pages = lead + (len(program) + sector - 1) // sector
    delta = pages - old
    image = elf.with_suffix(".iso")
    with (kestrel / DISC).open("rb") as src:
        head = bytearray(src.read(lead * sector))
        if head[16*sector+1:16*sector+6] != b"CD001" or src.seek(0, 2) != 824332 * sector:
            raise ValueError("Unexpected Kestrel DVD")

        def update(pos, before, after):
            if head[pos:pos+8] != struct.pack("<I", before) + struct.pack(">I", before):
                raise ValueError(f"Unexpected ISO field at {pos}")
            head[pos:pos+8] = struct.pack("<I", after) + struct.pack(">I", after)

        update(16*sector+80, 824332, 824332+delta)
        for block, offset, name, lba in [(259, 106, b"PAGES.BIN;1", old),
                                          (260, 68, b"PAGES.SHA;1", 824331),
                                          (259, 196, b"TYRAX.ELF;1", lead)]:
            k = block*sector+offset
            if head[k+33:k+33+head[k+32]] != name:
                raise ValueError(f"Missing {name!r}")
            if lba == lead:
                update(k+10, 4564776, len(program))
            else:
                update(k+2, lba, lba+delta)
        src.seek(old*sector)
        with image.open("xb") as out:
            out.write(head)
            out.write(program)
            out.write(bytes(-len(program) % sector))
            shutil.copyfileobj(src, out, 4 << 20)
            assert out.tell() == (824332+delta)*sector
    print(image, "world LBA", pages)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("rush", "talon", "kestrel", "work"):
        parser.add_argument(path, type=Path)
    parser.add_argument("--kit", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--trace", action="store_true")
    mode.add_argument("--dvd", action="store_true")
    args = parser.parse_args()
    binary = compile_game(args)
    if args.dvd:
        master(args.kestrel, binary)
