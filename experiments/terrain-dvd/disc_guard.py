"""Skip the file-backed debugger channel on read-only optical media."""
from pathlib import Path

def apply_disc_guard(project: Path, out_source: Path):
    name = Path("src/gen/live_debug.gen.cpp")
    source = (project / name).read_text(encoding="utf-8")
    anchor = "void pollCommand() {"
    helper = """// A debugger command file requires writable media. A missing cdrom0:
 // file lookup can serialize against a terrain sceCdRead in flight.
bool writableDebuggerFiles() {
  static const bool writable = Tyra::FileUtils::getCwd().rfind("cdrom", 0) != 0;
  return writable;
}

""".replace("\n //", "\n//")
    edits = [(anchor, helper + anchor)]
    for name_in_game, mode, indentation in (("livedbg.cmd","rb","    "),("livedbg.bin","wb","  ")):
        old = f'{indentation}FILE* f = fopen(Tyra::FileUtils::fromCwd("{name_in_game}").c_str(), "{mode}");'
        edits.append((old, indentation + "if (!writableDebuggerFiles()) return;\n" + old))
    for before, after in edits:
        if source.count(before) != 1:
            raise ValueError(f"Native debugger anchor count {source.count(before)}: {before}")
        source = source.replace(before, after)
    destination = out_source / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source, encoding="utf-8", newline="\n")
