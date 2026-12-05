"""Read EE object-layout sizes from the matching unstripped DWARF ELF."""
import argparse,json,os,re,subprocess,tempfile
from pathlib import Path
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("elf",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--gdb",type=Path,default=Path(os.environ["LOCALAPPDATA"])/"tyra-editor/toolchain/ps2dev/ee/bin/mips64r5900el-ps2-elf-gdb.exe")
    a=p.parse_args()
    expressions={"Store":"qdvd_game::store","Slot":"qdvd_game::store.slots[0]","allSlots":"qdvd_game::store.slots","oneGrid":"qdvd_game::store.slots[0].grid","Pages":"qdvd_game::store.disc","Cut":"qdvd_game::store.cut","byId":"qdvd_game::store.byId","drawn":"qdvd_game::store.drawn","spans":"qdvd_game::store.spans","Topology":"qdvd_game::layout","job":"qdvd_game::job"}
    with tempfile.TemporaryDirectory() as t:
        f=Path(t)/"types.gdb"
        f.write_text("\n".join(f'printf "{k} %lu\\n", (unsigned long)sizeof({e})' for k,e in expressions.items())+"\n")
        result=subprocess.run([a.gdb,"-nx","--batch","-x",f,a.elf],capture_output=True,check=True)
    found={m[1]:int(m[2]) for m in re.finditer(r"^(\w+) (\d+)\s*$",result.stdout.decode(),re.M)}
    assert set(expressions)<=found.keys()
    a.out.write_text(json.dumps(found,indent=2)+"\n")
