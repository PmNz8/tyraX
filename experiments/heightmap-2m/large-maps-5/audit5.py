"""Read the exact unstripped object and link evidence from native.py."""
from native import D, Path, sha, sys, re, json
from collections import Counter

def inspect(folder,receipt):
    assert sha(folder/'h4.o')==receipt['object']
    calls={};examples={};sizes={};section=None
    for line in (folder/'listing.txt').read_text(errors='replace').splitlines():
        fun=re.match(r'^([0-9a-f]+) <(.*)>:$',line)
        if fun:
            section=fun[2] if re.match(r'study::|\(anonymous namespace\)::(links|sequence)\(',fun[2]) else None
            if section:calls[section]=Counter()
        if not section:continue
        if m:=re.search(r'\bjal\s+\w+ <(__[a-z0-9_]+)>',line):
            calls[section][m[1]]+=1
            examples.setdefault(m[1],line.strip())
        elif m:=re.search(r'\b((?:add|mul|sub|div|cvt\.w)\.s)\s',line):calls[section][m[1]]+=1
    for line in (folder/'symbols.txt').read_text(errors='replace').splitlines():
        parts=line.split(maxsplit=3)
        if len(parts)!=4:continue
        addr,n,kind,key=parts
        if key in calls or key.startswith('tx::') and kind in 'bBdD' or key.endswith('::pool'):
            sizes[key]=int(n,16)
    parts=[]
    for line in (folder/'h4.map').read_text().splitlines():
        m=re.search(r'(0x[0-9a-f]{8})\s+(0x[0-9a-f]+) h4\.o\s*$',line)
        if m and int(m[1],16)>=0x100000 and int(m[2],16):
            parts.append([line.strip(),int(m[2],16)])
    payload=(D/'ee/replay.bin').stat().st_size
    own=sum(n for s,n in parts if not s.startswith('.bss'))-payload
    assert 20000<own<300000 and sizes['(anonymous namespace)::pool']>700000
    stack=[re.sub(r'^.*[/\\]([^\\/]+:\d+:\d+:)',r'\1',s)for s in (folder/'h4.su').read_text().splitlines()]
    return dict(elf=receipt['elf'],object=receipt['object'],stack=stack,sizes=sizes,sites=calls,
                examples=examples,map=parts,ownNonBssExcludingReplay=own)

def main(work,final,out):
    evidence={}
    for path in sorted(out.glob('*-time')):
        key=path.name;folder=(final if '-all-' in key else work)/'build'/key
        record=inspect(folder,json.loads((path/'build.json').read_text()))
        evidence[key]=record
        total=sum(record['sites'].values(),Counter())
        print(key,record['ownNonBssExcludingReplay'],*(total[x]for x in ['__fixsfdi','__floatdisf','__adddf3','__muldf3']))
    (out.parent/'audit.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',newline='\n')

if __name__=='__main__':main(*map(Path,sys.argv[1:4]))
