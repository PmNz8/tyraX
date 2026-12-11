"""Close the archive controls after the primary optical driver exits, then reduce the full evidence."""
import subprocess
import sys
import time
from lab15 import *
import matrix15

def wait_for(p):
    while not p.exists():time.sleep(4)

def call(script,*args):
    print(script,*args,flush=True)
    subprocess.run([sys.executable,"-B",D/script,*args],cwd=D,check=True)
def main():
    wait_for(WORK/"optics-done")
    for a,l in (("bareA","nw-40-mem_10_1_0"),("bareA","start-mem_10_1_0")):launch(a,l)
    matrix15.pair("start-entry_10_1_3","A14","B15")
    (WORK/"last-optical15").write_text("Completed supplementary archived minimal terrain and entry controls.\n")
    import recapture15,native_picture15
    recapture15.acquire();native_picture15.run()
    # The original watcher has stopped at optics-done. Completed receipts remain idempotent.
    call("observe15.py")
    call("inspect15.py","side","profile","matched")
    call("gs15.py")
    call("coverage15.py","whole")
    call("results15.py","quality","memory","journeys","campaign")
    call("supply15.py")
    call("coverage15.py","compare")
    call("decision15.py")
    call("diagnosis15.py","gs","input")
    call("films15.py")
    call("detail15.py","film")
    call("capture_proof15.py")
    call("audit15.py")
    call("package15.py","record")
    call("handoff15.py")
    call("report15.py")
    call("public15.py")
    print("All qualification reductions and handoff files written.",flush=True)
if __name__=="__main__":main()
