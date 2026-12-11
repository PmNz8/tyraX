"""Use isolated scratch for both sides of each measured GS image comparison."""
import time
from lab15 import *
from matrix15 import pair

def acquire():
    for a in ("filmA","filmB","filmAX","filmBX"):
        while not (WORK/"builds"/a/"build.json").is_file():time.sleep(2)
    for a,b,l,swap in (("filmA","filmB","nw-40-film_10_1_3_1006",True),("filmAX","filmBX","cornerband-film_10_1_3_1006",False),
                       ("filmAX","filmBX","interiorband-film_10_1_3_1003",True)):
        pair(l,a,b,swap)
    (WORK/"clean-film15").write_text("Completed six independent GS readback controls.\n")
if __name__=="__main__":
    while not (WORK/"last-optical15").exists():time.sleep(2)
    acquire()
