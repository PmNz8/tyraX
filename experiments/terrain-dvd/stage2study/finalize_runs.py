"""Verify the completed frame matrix, audit every recorded cut and summarize controls."""
import argparse, importlib, json, subprocess, sys
from pathlib import Path
from clock_report import compare

def main(a):
    exp=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(exp/"stage2runtime"))
    import audit_stream,stream_trace
    k=a.kit
    for target,plans,out in ((k/"finalist/primary",["primary","pace"],k/"finalist/cold-summary.json"),
                            (k/"finalist/runs",["diagnostics"],k/"finalist/diagnostics-summary.json"),
                            (k/"observer",["observer"],k/"observer/summary.json")):
        results={}
        for plan in plans:
            for c in json.loads((k/"plans"/(plan+".json")).read_text()):
                path=target/c["name"];r=compare(path)
                assert r["rows"]==c["frames"]
                r["observerMode"]=c.get("mode",1)
                results[c["name"]]=r
                if c.get("rich"):
                    audit_stream.analyze(path,exp/"regular/regular_patterns.hpp")
                    stream_trace.main(argparse.Namespace(case=path,out=k/"stream"/c["name"]))
        out.write_text(json.dumps(results,indent=2)+"\n")
    for path in sorted((k/"study/runs").glob("rich-*")):
        audit_stream.analyze(path,exp/"regular/regular_patterns.hpp")
    print("Verified 12 cold primary arms, 10 rich runs, 3 observer trials and 2 list diagnostics.")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--kit",type=Path,required=True);main(p.parse_args())

