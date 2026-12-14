"""Run one targeted diagnostic on the optical stream. Keep user PCSX2 data separate."""
import argparse,configparser,json,os,shutil,subprocess,time,zipfile
from pathlib import Path
from build19 import NAME,DISC

def cfg():
    p=configparser.ConfigParser(interpolation=None,strict=False)
    p.optionxform=str
    return p

def runtime(root,rush,user,disc=False):
    rt=root/'runtime'
    exe=rt/'emulator/pcsx2-qt.exe'
    with zipfile.ZipFile(rush/'surowe/narzedzia.zip') as ar:
        if not (rt/'ready').exists():
            for n in ar.namelist():
                if n.startswith('emulator/'):ar.extract(n,rt)
            (rt/'ready').touch()
        ini=cfg()
        ini.read_string(ar.read('benchmark-profile.ini').decode('utf-8-sig'))
    assert exe.exists() and not (exe.parent/'portable.ini').exists()
    group='disc' if disc else 'test'
    data=rt/group
    base=data/'PCSX2'
    local=cfg()
    local.read(user,encoding='utf-8-sig')
    bios=user.parent.parent/local['Folders']['Bios']/local['Filenames']['BIOS']
    if not bios.is_file():raise FileNotFoundError('Select a working local BIOS in PCSX2')
    ini['Folders']={}
    for key in 'Bios Snapshots SaveStates MemoryCards Logs Cheats Patches UserResources Cache Textures InputProfiles Videos Covers'.split():
        dest=base/key
        dest.mkdir(exist_ok=True,parents=True)
        ini['Folders'][key]=str(dest)
    # Private scratch, outside all source, results and release directories.
    temp=base/'Bios'/bios.name
    if not temp.exists():shutil.copyfile(bios,temp)
    ini['Filenames']={'BIOS':temp.name}
    ini['UI']=dict(SettingsVersion='1',SetupWizardIncomplete='false',StartPaused='false',
                   PauseOnFocusLoss='false',PauseOnControllerDisconnection='false')
    ini['Logging']=dict(EnableFileLogging='true',EnableEEConsole='true',EnableIOPConsole='true')
    ini['EmuCore'].update(HostFs='false' if disc else 'true',EnablePINE='false')
    ini['EmuCore/GS'].update(Renderer='13',upscale_multiplier='1',VsyncEnable='false',UseVSyncForTiming='false')
    ini['EmuCore/GS'].pop('Adapter',None)
    ini['EmuCore/Speedhacks'].update(EECycleRate='0',EECycleSkip='0',fastCDVD='false')
    dst=base/'inis/PCSX2.ini'
    dst.parent.mkdir(exist_ok=True)
    with dst.open('w',encoding='utf-8') as f:ini.write(f)
    return exe,data

def process(exe,data,path,args):
    cmd=[str(exe),'-batch','-nogui','-nofullscreen','-datapath',str(data),'-logfile',str(path/'emulog.txt'),*map(str,args)]
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=0
    with (path/'output.txt').open('wb') as log:
        return subprocess.Popen(cmd,cwd=exe.parent,startupinfo=si,stdout=log,stderr=log)

def close(p):
    if p.poll() is None:p.terminate()
    p.wait(timeout=12)

def run(root,rush,user,arm,key,line,controls='',image=None,timeout=240):
    exe,data=runtime(root,rush,user)
    path=root/'runs'/arm/key
    path.mkdir(parents=True,exist_ok=False)
    elf=path/'H6.elf'
    shutil.copyfile(root/'build'/arm/(NAME+'.elf'),elf)
    (path/'H6.cfg').write_text(line+'\n')
    if controls:(path/'T19.cfg').write_text(controls+'\n')
    start=time.monotonic()
    p=process(exe,data,path,['-elf',elf,'-unlimited',image or rush/DISC])
    try:
        log=path/'emulog.txt'
        done=path/'H6.done'
        while time.monotonic()-start<timeout and p.poll() is None:
            if done.exists() and done.stat().st_size>=40 and (path/'H19.bin').is_file():
                print(arm,key,'done',round(time.monotonic()-start,1),'s',flush=True)
                return path
            if (path/'H6.fail').exists():break
            time.sleep(.15)
        raise RuntimeError((str(path),p.poll(),log.read_text(errors='replace')[-900:] if log.exists() else 'startup error'))
    finally:
        close(p)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('area',type=Path)
    parser.add_argument('rush',type=Path)
    parser.add_argument('ini',type=Path)
    parser.add_argument('build')
    parser.add_argument('name')
    parser.add_argument('--config',default='29 7168 1 540 0 0 1 3 10 0')
    parser.add_argument('--input',default='')
    parser.add_argument('--image',type=Path)
    a=parser.parse_args()
    run(a.area.resolve(),a.rush.resolve(),a.ini.resolve(),a.build,a.name,a.config,a.input,a.image)
