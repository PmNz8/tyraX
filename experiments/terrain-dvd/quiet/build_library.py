"""Rebuild one stock archive member with the 120-frame VIF report disabled."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

STOCK="1643553c15feaa98dcf52b609065507518eb7946c0e9d75de3668ed65b2c0040"
def sha(data): return hashlib.sha256(data).hexdigest()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ["source","repo","library","out"]:p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--ps2dev",type=Path,default=Path(os.environ["LOCALAPPDATA"])/"tyra-editor/toolchain/ps2dev")
    a=p.parse_args()
    stock=a.library.resolve(strict=True)
    assert sha(stock.read_bytes())==STOCK
    out=a.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    engine=a.source.resolve()/"vendor/tyra/engine"
    dev=a.ps2dev.resolve()
    ee=dev/"ee/bin"
    prefix=ee/"mips64r5900el-ps2-elf-"
    env=dict(os.environ,PATH=os.pathsep.join(map(str,[ee,dev/"bin",a.repo.resolve()/".tyrax-tools/msys64/mingw32/bin",os.environ["PATH"]])))
    commands=[]
    def run(args,cwd):
        commands.append(list(map(str,args)))
        return subprocess.check_output(args,cwd=cwd,env=env)
    ext=".exe" if os.name=="nt" else ""
    gcc=str(prefix)+"g++"+ext
    ar=str(prefix)+"ar"+ext
    obj="vif1_queue.o"
    unit="src/renderer/core/paths/path1/vif1_queue.cpp"
    with tempfile.TemporaryDirectory() as work:
        work=Path(work)
        def compile(quiet):
            flags=["-DTYRA_DISABLE_VIF_ARENA_REPORT=1"] if quiet else []
            run([gcc,"-D_EE","-G0","-Wall","-O3","-Iinc",*["-I"+str(dev/"ps2sdk"/d/"include") for d in ("ee","common","ports")],
                *flags,"-c","-o",work/obj,unit],engine)
            return (work/obj).read_bytes()
        run([ar,"x",stock,obj],work)
        original=(work/obj).read_bytes()
        assert compile(False)==original,"the stock control must reproduce the archived member"
        modified=compile(True)
        assert original!=modified
        new=out/"libtyra.a"
        shutil.copyfile(stock,new)
        run([ar,"rD",new,work/obj],work)
        run([ar,"x",new,obj],work)
        assert (work/obj).read_bytes()==modified
        assert run([ar,"t",new],work)==run([ar,"t",stock],work)
    info={"stockSHA256":STOCK,"librarySHA256":sha(new.read_bytes()),"originalObjectSHA256":sha(original),
          "quietObjectSHA256":sha(modified),"sourceSHA256":sha((engine/unit).read_bytes()),"commands":commands}
    (out/"library.json").write_text(json.dumps(info,indent=2)+"\n")
    print(new,info["librarySHA256"])
