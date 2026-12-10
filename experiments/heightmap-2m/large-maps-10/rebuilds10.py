"""Check a fresh set of linked executables against the measured images."""
from restore10 import *
index=verify()
out={}
for arm,b in index['builds'].items():
    path=Path(sys.argv[1])/arm
    rec=load(path/'rebuilt.json')
    assert rec['sourceCommit']==b['commit'] and rec['expected']==b['elf']==rec['elf']==sha(path/'H6.elf')
    out[arm]={k:rec[k]for k in ['sourceCommit','expected','elf']}
save(R/'rebuilds.json',out)
print(len(out),'identical stripped executables')
