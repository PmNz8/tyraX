"""Keep the first actual PAD trace and repeat the corrected camera-orbit return after the optical queue."""
import time
from lab15 import *
from package13 import copyfile
import finish15

def run():
    first=RESULTS/"controller15.json"
    backup=RESULTS/"standalone/first-attempt"
    if not (backup/"controller15.json").exists():
        rec=load(first);assert not rec["complete"]
        copyfile(first,backup/"controller15.json");copyfile(Path(rec["logPath"]),backup/"emulog.txt")
        save(backup/"status.json",dict(status="operator stopped at map edge",cause="the driver released orbit while parked, then reversed relative to the rotated heading",gameFix=False))
    while not (WORK/"optics-done").exists():time.sleep(3)
    finish15.controller()
if __name__=="__main__":run()
