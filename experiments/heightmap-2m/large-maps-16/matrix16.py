"""One optical guest at a time. Never use capture or validation traces for service claims."""
from lab16 import *
import subprocess

HIGH=list(baseline.CASES)
EDGES=[f"{s['name']}-{s['speed']}" for s in baseline.base.sites[:8]]
WORLD=["home","market","valley","dense","shuttle","soar","land","swivel","reveal","pan","fort",
       "walkway","rock","bob"]
STATE=["border","relocate","revisit","pressure","fault","pad","reserve","pivot","slope","ridge","blind"]
LONG=["long20-q1","long40-q1","long40-east"]
RELEASE={"minC":("minB","play"),"C16":("B15","play"),"CX":("bx15","play"),
         "tripC":("tripB","play"),"returnC":("returnB","play"),"minCX":("minBX","play"),
         "proofC":("proofB","play"),"proofCX":("proofBX","play"),"idC":("bx15","paint"),
         "switchC":("bx15","current"),"switchOld":("bx15","prior"),"anchoredTrial":("bx15","trial")}
DISC=Path(os.environ.get("H16_DISC",OUT/(TAG+"_DVD.iso")))
CONTROL=Path(os.environ.get("H16_CONTROL_DISC",GATE/"replay/candidate.iso"))


def build_release(arms):
    import build16
    for arm in arms:
        src,mode=RELEASE[arm]
        p=WORK/"builds"/arm
        if not (p/"build.json").exists():build16.build(arm,src,mode,"3584","3","anchored")
        rec=read_json(p/"build.json")
        assert rec["catalogue16"]=="anchored" and rec["elf"]==sha(p/"H6.elf")
        assert rec["scene"]==sha(WORK/"assets/anchored.bin")
        assert rec["parent16"]==src and rec["mode16"]==mode and rec["cap16"]==3584 and rec["flow"]==3


def master():
    elf=WORK/"builds/minC/H6.elf"
    if not DISC.exists():
        subprocess.run([sys.executable,"-B",GATE/"kit/large-maps-6/disc6.py",MAP,WORK/"writer",elf,DISC],check=True)
    spec=read_json(DISC.with_suffix(".json"))
    assert spec["sha256"]==sha(DISC) and spec["files"]["TYRAX.ELF"]["sha256"]==sha(elf)
    assert spec["files"]["PAGES.BIN"]["sha256"]==sha(MAP/"pages64.bin")
    save_json(RESULTS/"dvd16.json",spec)


def use_disc(candidate):
    path=DISC if candidate else CONTROL
    baseline.base.old.MEDIA=path
    os.environ["H2ISO"]=str(path)


def scenario(arm,name,parts=3,tag="q1",chase=1,stride=0):
    label=name+("-"+tag if tag else "")+f"_10_{chase}_{parts}"+(f"_{1000+stride}" if stride else "")
    launch(arm,label)


def run(group):
    # The first comparisons share the byte-identical gate disc. Switch both
    # sides to the new game disc for optical release comparisons and travel.
    use_disc(group in ("disc","travel","memory","dvd","world","proof","film","switch","depth"))
    if group=="disc":
        launch("minC","disc")
    elif group=="short":
        for v in (20,40):
            for a,p in (("terrainB",0),("B15",3),("C16",3),("C16",1),("C16",0)):
                scenario(a,"speed"+str(v),p)
    elif group=="dvd":
        for v in (40,20):
            for a,p in (("C16",1),("C16",3),("B15",3),("C16",0),("terrainB",0)):
                scenario(a,"speed"+str(v),p,"q2")
        for a in ("B15","C16"):
            scenario(a,"nw-40",3,"q2")
    elif group=="high":
        for name in HIGH:
            for a in ("bx15","CX"):scenario(a,name)
    elif group=="edges":
        for name in EDGES:
            for a in ("B15","C16"):scenario(a,name)
        for rep in ("q1","q2"):
            for v in (20,40):
                for a in (("terrainB","C16") if rep=="q1" else ("C16","terrainB")):
                    scenario(a,"nw-"+str(v),0,rep)
    elif group=="state":
        for name in STATE:
            for a in ("B15","C16"):
                scenario(a,name,0 if name in ("reserve","pressure") else 3,
                         "q1" if name in ("border","pivot","slope","ridge","blind") else "",
                         int(name!="reserve"))
    elif group=="world":
        for i,name in enumerate(WORLD):
            order=[("compareB",3),("CX",1),("CX",3)]
            for a,p in (order if i%2==0 else reversed(order)):scenario(a,name,p)
        for name in ("dense","shuttle","soar","walkway"):
            for a,p in (("CX",3),("CX",1),("compareB",3)):scenario(a,name,p,"q2")
    elif group=="proof":
        for name in ("nw-40","pressure","border","pad","relocate","interiorband","reverseband",
                     "highorbit","cornerband","highbank","speed40","land","dense","soar","walkway"):
            scenario("proofCX" if name in HIGH+WORLD else "proofC",name,0 if name=="pressure" else 3,"w")
    elif group=="travel":
        for name in LONG:
            arms=("returnB","returnC") if name.endswith("east") else ("tripB","tripC")
            for arm in (reversed(arms) if "40-q1" in name else arms):scenario(arm,name,3,"")
    elif group=="memory":
        for name in ("start","relocate","pressure","west-40","north-20","nw-40","nw-20","long40","speed40",
                     "interiorband","highorbit","highbank","dense","soar","land","walkway","shuttle","pan","fort",
                     "east-40","south-40","sw-40","se-40","ne-40"):
            extra=name in HIGH+WORLD
            for arm,parts in (("minCX" if extra else "minC",3),("bareBX" if extra else "bareB",0),
                              ("minC",1),("minB",3)):
                if extra and arm in ("minB","minC"):continue
                if name in ("east-40","south-40","sw-40","se-40","ne-40") and (arm=="minB" or parts==1):continue
                if name in WORLD and parts==0:continue
                if name=="long40" and arm in ("minB","minC") and parts==1:continue
                scenario(arm,name,parts,"mem")
    elif group=="depth":
        for name,stride in (("home",48),("market",48),("valley",48),("soar",21),("shuttle",17),
                            ("reveal",13),("dense",14),("walkway",26),("fort",18),("land",20),("pan",22)):
            scenario("idC",name,3,"depth",stride=stride)
        for distance in (1750,1500,1300,1100,950,800,600,400,250,150,80):
            for arm in ("idC","CX"):scenario(arm,"far"+str(distance),3,"depth",stride=64)
    elif group=="switch":
        for a in ("switchC","switchOld"):
            for name in ("shuttle","soar","fort","dense","reveal"):scenario(a,name,3,"swap",stride=999)
    elif group=="film":
        for name in ("soar","shuttle","land","fort"):
            for arm in ("compareB","CX"):scenario(arm,name,3,"film",stride=3)
        for name in ("walkway","reveal","pan","dense"):scenario("CX",name,3,"film",stride=4)
        for arm in ("filmB","C16"):scenario(arm,"speed40",3,"film",stride=4)
    else:raise KeyError(group)


if __name__=="__main__":
    for job in sys.argv[1:]:
        if job.startswith("build:"):build_release(job.split(":")[1:])
        elif job=="build":build_release(RELEASE)
        elif job=="master":master()
        else:run(job)
