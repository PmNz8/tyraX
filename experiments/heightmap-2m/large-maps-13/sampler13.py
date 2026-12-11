"""Compile the measured point sampler and compare first/last grid addresses to the FP32 master."""
import ctypes as C
from pathlib import Path
import subprocess
from lab13 import *
from build13 import source
from routes import ground

def check():
    folder=WORK/"host"/"sampler";folder.mkdir(parents=True,exist_ok=True)
    _,_,files=source(11,0,1)
    src=files["residency.hpp"].decode()
    key=src[src.index("inline U foot("):src.index("struct alignas")]
    sample=src[src.index("    double sample("):src.index("    void request(")]
    cpp=folder/"sample.cpp"
    cpp.write_text("""#include <algorithm>
#include <cmath>
using U=unsigned;
using I=int;
inline U code(I e,I x,I z){return U(e<<24|x<<12|z);}
inline I ix(U k){return k>>12&4095;}
inline I iz(U k){return k&4095;}
"""+key+"""struct Slot{const float* h;};
struct Cache{Slot slots[1];U resident;
int find(U k)const{return k==resident?0:-1;}
"""+sample+"""};
extern "C" __declspec(dllexport) unsigned address(double x,double z){return foot(x,z);}
extern "C" __declspec(dllexport) double get(double x,double z,U id,const float* page){
    return Cache{{{page}},id}.sample(x,z);
}
""",newline="\n")
    dll=folder/"sampler.dll"
    subprocess.run(["g++","-std=c++20","-O2","-ffp-contract=off","-shared",str(cpp),"-o",str(dll)],check=True)
    lib=C.CDLL(str(dll));lib.address.argtypes=[C.c_double]*2;lib.address.restype=C.c_uint
    lib.get.argtypes=[C.c_double,C.c_double,C.c_uint,C.c_void_p];lib.get.restype=C.c_double
    source_dir=Path(os.environ["H2SRC"])
    master=np.memmap(source_dir/"gen/H2-32768.f32","<f4","r",shape=(16385,16385))
    pages=np.memmap(source_dir/"pages64.bin","u1","r")
    values=(-32.,-.125,0.,.125,127.999,128.,32640.,32767.875,32768.,32768.125,32800.)
    out=[];errors=[]
    for x in values:
        for z in values:
            key=lib.address(x,z)
            px=min(255,max(0,int(x)//128));pz=min(255,max(0,int(z)//128))
            assert key==(px<<12|pz)
            if 0<=x<=32768 and 0<=z<=32768:
                page=np.frombuffer(pages,"<f4",4225,(pz*256+px)*16960+16)
                val=lib.get(x,z,key,page.ctypes.data)
                delta=abs(val-ground(master,x,z));errors.append(delta)
                assert delta<=.0001 and np.isnan(lib.get(x,z,key^1,page.ctypes.data))
            else:val=None
            out.append([x,z,key,val])
    save(RESULTS/"sampler13.json",dict(addresses=out,heights=len(errors),maxHeightError=max(errors)))
if __name__=="__main__":check()

