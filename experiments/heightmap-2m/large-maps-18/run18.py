"""Run one original optical harness at a time and preserve every deferred trace."""
from paths18 import *
import run17,lab16,routes18,stats16
import gzip,shutil

for name in set(lab16.ROUTES).intersection(routes18.TRIPS):
    lab16.ROUTES[name+'17']=lab16.ROUTES[name]
lab16.ROUTES.update(routes18.TRIPS)
# The older ridge route belongs to the lower-level driver.
lab16.ROUTES['ridge17']=(25,1000)
# east-40 also uses the lower-level driver. The new east camera is route 133.
lab16.ROUTES['east17']=(33,3380)
def job(disk,arm,*labels):
    ref=disk=='original'
    image=PARENT/'playq/final/candidate.iso' if ref else WORK/(disk+'.iso')
    lab16.baseline.base.old.MEDIA=image
    os.environ['H2ISO']=str(image)
    b=doc(RESULTS/arm/'build.json')
    assert ref==('pages18' not in b)
    if not ref:
        receipt=doc(image.with_suffix('.json'))
        page=receipt['files']['PAGES.BIN']
        assert all(page[k]==v for k,v in b['pages18'].items())
    for label in labels:
        print('Start',disk,arm,label,flush=True)
        lab16.launch(arm,label)
        source=WORK/'runs'/arm/label
        target=RESULTS/arm/label
        s=(source/'emulog.txt').read_text(errors='replace')
        for tag in ('H17','H18'):
            status=[line.split(tag+' ',1)[1]for line in s.splitlines() if tag+' ' in line]
            if status:write(target/(tag+'.log'),'\n'.join(status)+'\n')
            if tag=='H17' and label!='disc':assert not any('resident=0' in line for line in status)
        if label=='disc':continue
        for tag,required in [('H17',b['validation']),('H18',not ref and b['logger'] in (1,2))]:
            if required:
                raw=(source/'elf'/(tag+'.bin')).read_bytes()
                assert raw
                write(target/(tag+'.bin.gz'),gzip.compress(raw,compresslevel=3,mtime=0))
        anchors=source/'elf/H18.sites'
        if anchors.exists():write(target/'H18.sites.gz',gzip.compress(anchors.read_bytes(),compresslevel=3,mtime=0))
        if b.get('settings18',{}).get('PROFILE'):
            write(target/'H18.cost',(source/'elf/H18.cost').read_bytes())
        if b['logger'] in (1,2):
            rec=stats16.reduce(arm,label)
            stats16.show(rec)
            v=rec['pop']['visible']
            if v.get('n'):print('Service',v['service'],'GS',v['bytesGS']['peak'],flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]:job(*s.split(':'))
