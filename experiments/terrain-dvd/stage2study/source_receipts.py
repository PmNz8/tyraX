"""Export an incremental Git bundle and verify that the ordered mail patches reconstruct the final tree."""
import argparse,hashlib,json,os,subprocess,tempfile
from pathlib import Path
BASE="9f7143ffd26cc793e8d73ce6ef3caf21351dfef5"
def main(a):
    s=a.source.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    def git(*args,env=None):
        return subprocess.check_output(["git","-C",str(s),*map(str,args)],env=env).decode("utf-8").strip()
    head=git("rev-parse","HEAD");branch=git("symbolic-ref","--short","HEAD")
    if branch!="codex/quadtree-dvd-stage2":raise ValueError(branch)
    if git("status","--short","--untracked-files=normal"):raise ValueError("the tracked and untracked experiment must be settled first")
    commits=git("rev-list","--reverse",BASE+".."+head).splitlines()
    patches=[]
    with tempfile.TemporaryDirectory() as t:
        env=os.environ.copy();env["GIT_INDEX_FILE"]=str(Path(t)/"replay-index")
        git("read-tree",BASE,env=env)
        for i,c in enumerate(commits,1):
            p=out/f"{i:02d}-{c[:12]}.patch"
            with p.open("wb") as file:subprocess.run(["git","-C",str(s),"format-patch","-1",c,"--stdout","--binary","--full-index","--no-signature"],stdout=file,check=True)
            git("apply","--cached","--whitespace=nowarn",p,env=env)
            tree=git("write-tree",env=env)
            expected=git("rev-parse",c+"^{tree}");assert tree==expected,(p,tree,expected)
            patches.append(dict(file=p.name,commit=c,title=git("show","-s","--format=%s",c),tree=tree,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    bundle=out/"stage2.bundle"
    git("bundle","create",bundle,branch,"^"+BASE)
    check=git("bundle","verify",bundle)
    (out/"commits.json").write_text(json.dumps(dict(base=BASE,head=head,branch=branch,tree=expected,
          patchReplay="each intermediate tree equals its commit tree",patches=patches,bundleVerification=check),indent=2)+"\n")
    print(head,len(patches),"verified trees")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);main(p.parse_args())

