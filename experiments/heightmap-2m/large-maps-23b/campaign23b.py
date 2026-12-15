"""One serial A/H campaign. Both diagnostics mount the same existing Lark DVD."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import sys
import time
import zipfile

from build23b import NAME

# Fixed controller input in active simulation steps. The corner case and GS
# readbacks are separate from the timed populations. Ground controls isolate
# the inherited 10 ms budget without changing the full-scene measurements.
TIMED=("town","low-bend","sweep","wallwood","spokes","ridge")
SCREENS=("villa-gs","forest-gs","dive-gs")
REGRESSION=("corner",)+SCREENS
GROUND=("sweep-ground","wallwood-ground","spokes-ground","ridge-ground")


def cases():
    from campaign20 import TOWN,script,duration
    result={}
    def flight(key,legs,photos=0,**options):
        result[key]=(f"29 7168 1 {duration(legs)+110} 0 0 1 3 10 {photos}",
                     script(legs,**options))
    angle=math.radians(-220.02)
    flight("corner",[(160,)],x=17665.399-25*math.cos(angle),z=11263.784-25*math.sin(angle),
           yaw=-220.02,height=242.518,speed=32)
    flight("town",TOWN)
    flight("low-bend",[(1820,1,0,-.8),(324,1,1,-.8),(1820,1,0,-.8)],
           x=18624,z=12982,height=7,speed=40,yaw=45,energy=100)
    flight("sweep",[(63,),(192,0,0,0,1,.65),(310,0,0,0,-1,.3),(305,0,0,0,1,-.25),
                    (105,0,0,0,-.45,.75),(273,)],x=19106,z=13137,yaw=40,height=17)
    result["wallwood"]=("161 7168 1 870 0 0 1 3 10 0","")
    result["spokes"]=("156 7168 1 870 0 0 1 3 10 0","")
    flight("ridge",[(120,1,0,0,0,.68),(124,1,0,0,1,.95),(143,1,0,0,-1,.69),(90,1),
                    (800,0,0,-1),(260,4)],x=18752,z=12649,yaw=48,speed=39,height=256)
    # Independent image cases. Readbacks are after the flip, never in the timed routes.
    flight("villa-gs",[(50,1,0,-.55),(165,1,.38,-.55,.89,.45),
                       (235,1,-.4,-.78,-1,.37),(118,0,0,-1)],photos=41,
           x=19106,z=13137,yaw=40,height=13,speed=27)
    flight("forest-gs",[(140,1,0,-.9),(140,1,.85,-.9,.8,.42),
                        (167,1,-.8,-.9,-1,-.24)],photos=29,
           x=31291,z=7734,yaw=195,height=8,speed=37)
    flight("dive-gs",[(100,1,0,0,.6,.78),(122,1,.35,0,-.15,.84),
                      (520,0,0,-1),(132,4)],photos=63,x=18752,z=12649,yaw=48,speed=36,height=208)
    for key in GROUND:
        cfg,controls=result[key.removesuffix("-ground")]
        result[key]=(cfg.replace(" 1 3 10 0"," 1 0 10 0"),controls)
    # Optional tiebreaker. Same commands through the step 1257 spike, plus
    # a short tail. Both ridge pairs have even indices and run A then H.
    result["ridge-check"]=("29 7168 1 1406 0 0 1 3 10 0",result["ridge"][1])
    return result


def profile(a,disc=False):
    import fly19
    user=fly19.cfg()
    user.read(a.ini,encoding="utf-8-sig")
    bios=a.ini.parent.parent/user["Folders"]["Bios"]/user["Filenames"]["BIOS"]
    if not bios.is_file():
        raise FileNotFoundError("A local PCSX2 BIOS must be configured")
    cfg=fly19.cfg()
    if a.template:
        cfg.read(a.template,encoding="utf-8-sig")
    else:
        with zipfile.ZipFile(a.project/"Etap18/Wydanie/surowe/narzedzia.zip") as z:
            cfg.read_string(z.read("benchmark-profile.ini").decode("utf-8-sig"))
    group="disc" if disc else "measure"
    data=a.area/"runtime"/group
    p=data/"PCSX2"
    cfg["Folders"]={"Bios":str(bios.parent)}
    for k in "Snapshots SaveStates MemoryCards Logs Cheats Patches UserResources Cache Textures InputProfiles Videos Covers".split():
        (p/k).mkdir(exist_ok=True,parents=True)
        cfg["Folders"][k]=str(p/k)
    cfg["Filenames"]={"BIOS":bios.name}
    cfg["UI"]=dict(SettingsVersion="1",SetupWizardIncomplete="false",StartPaused="false",
                   PauseOnFocusLoss="false",PauseOnControllerDisconnection="false")
    cfg["Logging"]=dict(EnableFileLogging="true",EnableEEConsole="true",EnableIOPConsole="true")
    settings={
        "EmuCore":dict(HostFs="false" if disc else "true",EnablePINE="false",EnableFastBoot="true"),
        "EmuCore/GS":dict(Renderer="13",upscale_multiplier="1",VsyncEnable="false",UseVSyncForTiming="false"),
        "EmuCore/Speedhacks":dict(EECycleRate="0",EECycleSkip="0",fastCDVD="false",vuThread="true",vu1Instant="true"),
        "EmuCore/CPU/Recompiler":dict(EnableEE="true",EnableVU1="true",EnableVU0="true"),
        "SPU2/Output":dict(Backend="Null",OutputMuted="false",StandardVolume="100"),
    }
    for k,fields in settings.items():
        if k not in cfg:cfg[k]={}
        cfg[k].update(fields)
    cfg["EmuCore/GS"].pop("Adapter",None)
    cfg["Hotkeys"].update(TogglePause="",OpenPauseMenu="")
    (p/"inis").mkdir(exist_ok=True)
    with (p/"inis/PCSX2.ini").open("w",encoding="utf-8") as f:cfg.write(f)
    settings_path=a.area/("dvd-settings.json" if disc else "settings.json")
    settings_path.write_text(json.dumps(settings,indent=2)+"\n")
    return data


def run(a):
    sys.path[:0]=[str(a.project/d/"src") for d in ("Etap19/Wydanie","Etap20/Wydanie_Kamera")]
    import fly19
    if a.disc_flight:
        if a.only or a.arm or a.image.suffix.lower()!=".iso":
            raise ValueError("DVD-only flight requires an ISO and no diagnostic options")
        sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"large-maps-23"))
        import capture23
        # The existing controller driver starts PCSX2 with -fastboot <ISO>.
        # Reuse the installed emulator. Keep a separate profile with HostFS off.
        def disc_runtime(folder,rush,ini,disc):
            if not disc:
                raise ValueError("DVD required")
            return a.exe,profile(a,disc=True)
        fly19.runtime=disc_runtime
        a.tag=a.disc_flight
        return capture23.record(a)
    plan=cases()
    data=profile(a)
    for i,(name,(cfg,controls)) in enumerate(plan.items()):
        if not a.only and name=="ridge-check":continue
        if a.only and name not in a.only:continue
        for arm in ("AH" if i%2==0 else "HA"):
            if a.arm and a.arm!=arm:continue
            dest=a.area/"runs"/arm/name
            done=dest/"H6.done"
            if done.exists() and done.stat().st_size==40:
                if ((dest/"H6.cfg").read_text().strip()!=cfg or
                    (controls and (dest/"T19.cfg").read_text().strip()!=controls.strip())):
                    raise RuntimeError(f"Different input in {dest}")
                continue
            dest.mkdir(parents=True,exist_ok=False)
            source=a.area/"pair"/arm/(NAME+".elf")
            elf=dest/"H6.elf"
            try:os.link(source,elf)
            except OSError:shutil.copyfile(source,elf)
            (dest/"H6.cfg").write_text(cfg+"\n")
            if controls:(dest/"T19.cfg").write_text(controls+"\n")
            print("Starting",name,arm,flush=True)
            start=time.monotonic()
            proc=fly19.process(a.exe,data,dest,["-elf",elf,"-unlimited",a.image])
            try:
                while time.monotonic()-start<250 and proc.poll() is None:
                    if done.exists() and done.stat().st_size==40 and (dest/"H23.bin").is_file():break
                    if (dest/"H6.fail").exists():break
                    time.sleep(.15)
            finally:fly19.close(proc)
            log=(dest/"emulog.txt").read_text(errors="replace")
            if (not done.is_file() or done.stat().st_size!=40 or "H23 ready=1" not in log
                    or "H23B resident=" not in log or "H6 FAIL" in log):
                raise RuntimeError(str(dest)+"\n"+log[-1400:])
            print("Complete",name,arm,round(time.monotonic()-start,1),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    path=lambda s:Path(s).resolve()
    for arg in ("project","area","exe","ini","image"):p.add_argument(arg,type=path)
    p.add_argument("--template",type=path)
    p.add_argument("--only",nargs="+",choices=TIMED+REGRESSION+GROUND+("ridge-check",))
    p.add_argument("--arm",choices=("A","H"))
    p.add_argument("--disc-flight",metavar="TAG",help="Retail ISO only, no HostFS or ELF override")
    p.add_argument("--frames",type=int,default=2280)
    run(p.parse_args())
