"""Run one authenticated PCSX2 guest at a time with the original optical harness."""
from pathlib import Path
import os,json,sys,shutil,gzip
import stats16 as stats
from paths17 import TRIPS
import lab16
lab16.ROUTES.update({q['name']:(q['id'],q['steps']) for q in TRIPS})
# lab12.configuration intentionally resets the photo field on route 28.
# A distinct name in the current parser keeps the old records immutable.
lab16.ROUTES['rephoto']=(28,1140)
from lab16 import launch,baseline,RESULTS,WORK,sha,read_json
from bake17 import BASE,BAKE,save

def disc(name):
    image=BASE/'candidate.iso' if name=='base' else WORK/(name+'.iso')
    assert image.is_file()
    baseline.base.old.MEDIA=image
    os.environ['H2ISO']=str(image)
    return image

def control(arm):
    manifest=read_json(BASE/'results/SOURCES.json')
    src=BASE/'builds'/arm
    dst=WORK/'builds'/arm
    dst.mkdir(parents=True,exist_ok=True)
    for n,key in (('H6.elf','elf'),('build.json','receipt'),('map.json','layout')):
        if not (dst/n).exists():shutil.copyfile(src/n,dst/n)
        assert sha(dst/n)==manifest['builds'][arm][key]
    baseline.base.lab.keep(arm)

def job(disk,arm,*labels):
    image=disc(disk)
    if disk=='base' and arm in read_json(BASE/'results/SOURCES.json')['builds']:control(arm)
    b=read_json(WORK/'builds'/arm/'build.json')
    if b.get('bake17')=='control':assert disk=='base'
    elif 'bake17' in b:
        packed=read_json(BAKE/('pack-'+b['bake17']+'.json'))
        assert packed['outputs']['pages64.bin']['sha256']==read_json(image.with_suffix('.json'))['files']['PAGES.BIN']['sha256']
    for label in labels:
        print('Start',disk,arm,label,flush=True)
        launch(arm,label)
        log=(WORK/'runs'/arm/label/'emulog.txt').read_text(errors='replace')
        markers=[line.split('H17 ',1)[1] for line in log.splitlines() if 'H17 ' in line]
        if markers:
            (RESULTS/arm/label/'H17.log').write_text('\n'.join(markers)+'\n',encoding='utf-8',newline='\n')
        if b.get('mip17') and label!='disc':
            assert not any('resident=0' in line for line in markers),markers[-2:]
        if b.get('mip17') and b['validation']:
            path=WORK/'runs'/arm/label/'elf/H17.bin'
            assert path.stat().st_size>0
            with path.open('rb') as src, gzip.GzipFile(str(RESULTS/arm/label/'H17.bin.gz'),'wb',compresslevel=3,mtime=0) as dst:
                shutil.copyfileobj(src,dst,1<<20)
        if b['logger'] in (1,2) and label!='disc':
            rec=stats.reduce(arm,label)
            stats.show(rec)
            v=rec['pop']['visible']
            if v.get('n'):
                print('Service',v['service'],'pack',round(v['pack']['mean'],3),'bake',round(v['bake']['mean'],3),
                      'uv',round(v['uv']['mean'],3),'send',round(v['send']['mean'],3),'GS',v['bytesGS']['peak'],flush=True)
if __name__=='__main__':
    for s in sys.argv[1:]:job(*s.split(':'))
