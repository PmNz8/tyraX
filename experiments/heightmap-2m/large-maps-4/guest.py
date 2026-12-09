"""Run one local ELF with a private copy of PCSX2. Never writes the installed profile."""
from pathlib import Path
import configparser,shutil,os,subprocess,sys,time,json
from ee_build import sha,D
def run(elf,work,done='H4.done',timeout=480):
    original=Path(os.environ['TYRAX_PCSX2']);ini=Path(os.environ['TYRAX_PCSX2_INI'])
    runtime=work.parent/'pcsx2-runtime'/sha(original)[:12]
    runtime.mkdir(exist_ok=True,parents=True)
    if not (runtime/original.name).exists():
        for f in original.parent.iterdir():
            if f.is_dir() and f.name in ['D3D12','QtPlugins','resources','translations']:
                shutil.copytree(f,runtime/f.name,dirs_exist_ok=True)
            if f.suffix=='.dll' or f.name=='qt.conf':shutil.copy2(f,runtime/f.name)
        shutil.copy2(original,runtime/original.name)
    exe=runtime/original.name
    assert sha(original)==sha(exe) and not (runtime/'portable.ini').exists()
    data=work/'data';base=data/'PCSX2';staged=work/'elf'/elf.name
    short=done=='--check'
    if short:done='H4.done'
    staged.parent.mkdir(exist_ok=False,parents=True);shutil.copy2(elf,staged)
    if short:(staged.parent/'H4.test').write_bytes(b'check')
    target=base/'inis/PCSX2.ini';target.parent.mkdir(parents=True)
    cfg=configparser.ConfigParser(interpolation=None,strict=False);cfg.optionxform=str
    cfg.read(ini,encoding='utf-8-sig')
    bios=ini.parent.parent/cfg['Folders']['Bios']/cfg['Filenames']['BIOS']
    assert bios.exists()
    profile=configparser.ConfigParser(interpolation=None,strict=False);profile.optionxform=str
    profile.read(D/'benchmark-profile.ini',encoding='utf-8-sig')
    profile['Folders']={}
    for key in 'Bios Snapshots SaveStates MemoryCards Logs Cheats Patches UserResources Cache Textures InputProfiles Videos Covers'.split():
        dest=base/key;dest.mkdir();profile['Folders'][key]=str(dest)
    shutil.copy2(bios,base/'Bios'/bios.name);profile['Filenames']={'BIOS':bios.name}
    profile['UI']=dict(SettingsVersion='1',SetupWizardIncomplete='false',StartPaused='false',
                       PauseOnFocusLoss='false',PauseOnControllerDisconnection='false')
    profile['Logging']=dict(EnableFileLogging='true',EnableEEConsole='true',EnableIOPConsole='true')
    profile['EmuCore'].update(HostFs='true',EnablePINE='false')
    profile['EmuCore/GS'].update(Renderer='13',upscale_multiplier='1',VsyncEnable='false',UseVSyncForTiming='false')
    profile['EmuCore/GS'].pop('Adapter',None)
    profile['EmuCore/Speedhacks'].update(EECycleRate='0',EECycleSkip='0')
    with target.open('w',encoding='utf-8') as f:profile.write(f)
    logfile=work/'emulog.txt'
    cmd=[str(exe),'-batch','-nogui','-nofullscreen','-datapath',str(data),'-logfile',str(logfile),'-elf',str(staged),'-unlimited']
    info=dict(application=sha(exe),elf=sha(staged),bios=sha(bios),profile=sha(D/'benchmark-profile.ini'),
        gs=dict(profile['EmuCore/GS']),speed=dict(profile['EmuCore/Speedhacks']),cpu=dict(profile['EmuCore/CPU/Recompiler']),
        hostfs=True,pine=False,flags=cmd[1:4]+['-unlimited'])
    (work/'run.json').write_text(json.dumps(info,indent=2))
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    with (work/'stdout.txt').open('wb') as f:
        proc=subprocess.Popen(cmd,cwd=runtime,stdout=f,stderr=f,startupinfo=startup)
        start=time.monotonic()
        try:
            while time.monotonic()-start<timeout and proc.poll() is None:
                marker=staged.parent/done
                if (staged.parent/'H4.fail').exists():raise RuntimeError('Guest failure, see H4.fail')
                if marker.exists() and marker.stat().st_size:
                    time.sleep(.45);print('Guest complete',work,flush=True);return
                time.sleep(.2)
            raise RuntimeError((work,proc.poll(),logfile.read_text(errors='replace')[-700:]))
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=10)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),*sys.argv[3:])
