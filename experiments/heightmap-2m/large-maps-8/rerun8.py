"""Launch a verified game build in a new scratch path without touching any archived result."""
from restore8 import *
from base8 import runner
def run(work,iso,arm,names):
    index=verify(True)
    db=index['builds'][arm]
    assert not db['frozen'] and arm!='replay'
    expected=index['disc'] if arm in ['dvd','heap','final','check']else load(SEVEN/'results/SOURCES.json')['disc']
    assert expected==load(iso.with_suffix('.json'))
    where=work/'builds'/arm;elf=where/'H6.elf'
    if not elf.exists():
        if (D/db['path']).exists():
            where.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(D/db['path'],elf)
        else:restore(arm,where,True)
    assert native.sha(elf)==db['elf']
    shutil.copyfile(D/db['receipt'],where/'build.json')
    runner.D=work
    runner.R=work/'results'
    for name in names:
        if (runner.R/arm/name).exists():raise FileExistsError(name)
    runner.execute(work/'runs',iso,arm,names)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],sys.argv[4:])
