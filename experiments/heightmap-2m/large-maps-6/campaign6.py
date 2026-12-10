"""Independent cold launches, including matched material diagnostics and actual GS recordings."""
from trace6 import *
from guest6 import run
import shutil,re,subprocess
CASES={
    # route, cap, material, controlled updates, preparation, witness stride
    'walk':(1,7168,1,640,180,0),'flight':(2,7168,1,800,180,0),
    'walk4500':(1,4500,1,420,180,0),'walk3000':(1,3000,1,420,180,0),
    'color':(7,7168,0,320,320,0),'texture':(7,7168,1,320,320,0),
    'start':(1,7168,1,220,0,13),'fault':(3,7168,1,430,0,17),
    'pressure':(4,7168,1,460,180,17),'holdout':(6,7168,1,800,180,31),
    'long':(5,7168,1,21700,180,0),
    'checkFlight':(2,7168,1,800,180,19),'checkWalk':(1,7168,1,350,180,19),
    'checkColor':(7,7168,0,320,320,0),'checkTexture':(7,7168,1,320,320,0),
    'checkCut':(4,7168,1,460,180,19),
    'gsFlight':(8,7168,1,800,180,0),'gsWalk':(9,7168,1,300,180,0),
    'traverse':(1,7168,1,2450,180,0)}
def names():
    return (['start','fault','pressure','walk-1','flight-1','color-1','texture-1','long','holdout']+
        [name+'-'+str(i) for i in range(1,4)for name in list(CASES)[:6] if i>1 or name.startswith('walk4')or name.startswith('walk3')]+
        list(CASES)[11:-1]+['traverse-1','traverse-2','traverse-3'])
def sha(path):
    with open(path,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def collect(work,out,name):
    boot=work/name;folder=out/name;folder.mkdir(exist_ok=True,parents=True)
    for f in ('run.json',):shutil.copyfile(boot/f,folder/f)
    lines=(boot/'emulog.txt').read_text(errors='replace').splitlines()
    keep=[x for x in lines if re.search('PCSX2 v[0-9]|Set GS CRTC configuration|H6 |Framebuffers|RendererCore3D initialized|PS2 Disc =|ELF Loading:|CDVD: Opening',x)]
    (folder/'guest.txt').write_text('\n'.join(keep)+'\n',newline='\n')
    if name=='disc':
        assert any('H6 play frame=900' in x for x in keep)
        return
    for f in ('H6.cfg','H6.done'):shutil.copyfile(boot/'elf'/f,folder/f)
    for f in ('H6.bin','H6.xyz'):
        src=boot/'elf'/f
        if not src.is_file():continue
        with src.open('rb') as fi,gzip.GzipFile(str(folder/(f+'.gz')),'wb',compresslevel=5,mtime=0)as fo:shutil.copyfileobj(fi,fo)
    m,t,rows=read(folder)
    if name.startswith('gs'):
        raw=boot/'elf/H6.gs';movie=folder/(name+'.mp4')
        assert raw.stat().st_size==m['frames']//2*448*448*4
        subprocess.run(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s','448x448',
            '-framerate','30000/1001','-i',raw,'-an','-vcodec','libx264','-preset','medium','-threads','4','-crf','16',
            '-pix_fmt','yuv420p','-movflags','+faststart',movie],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries',
              'stream=codec_type,codec_name,avg_frame_rate,nb_read_frames,duration,width,height','-of','json',movie]))
        assert len(probe['streams'])==1 and int(probe['streams'][0]['nb_read_frames'])==m['frames']//2
        probe.update(rawRGBA=sha(raw),mp4=sha(movie))
        (folder/'video.json').write_text(json.dumps(probe,indent=2)+'\n',newline='\n')
    print(name,len(rows),'max resident',max(r['resident']for r in rows),'legs',t['legs'],'live',rows[-1]['live'],'peak',t['heap'],flush=True)
def launch(work,out,image,name):
    executable=D/'game'/('check'if name.startswith('check')else 'time')/'H6.elf'
    config='disc'if name=='disc'else ' '.join(map(str,CASES[name.split('-')[0]]))
    run(executable,work/name,image,config,timeout=1000 if name=='long' else 150)
    collect(work,out,name)
if __name__=='__main__':
    work,out,image=[Path(x).resolve() for x in sys.argv[1:4]]
    assert sha(image)==json.loads((D/'game/disc.json').read_text())['sha256']
    for name in (sys.argv[4:] or ['disc']+names()):
        if not (out/name/'run.json').is_file():launch(work,out,image,name)
