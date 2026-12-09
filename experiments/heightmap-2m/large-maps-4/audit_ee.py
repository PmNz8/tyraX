"""Static evidence from the exact unstripped guest build. No simulated invocation counts."""
from ee_build import D,sha,Path,sys,re,json
from collections import Counter
import gzip
def extract(work):
    folder=work/'ee';kit=D/'ee';receipt=json.loads((kit/'build.json').read_text())
    assert sha(folder/'h4.o')==receipt['object'] and sha(kit/'H4.elf')==receipt['elf']
    stack=[re.sub(r'^.*[/\\]([^\\/]+:\d+:\d+:)',r'\1',s)for s in (folder/'h4.su').read_text().splitlines()]
    calls={};sample={};section=None
    for line in (folder/'listing.txt').read_text(errors='replace').splitlines():
        fun=re.match(r'^([0-9a-f]+) <(.*)>:$',line)
        if fun:
            section=fun[2] if re.match(r'study::(Planner|Surface|Budget)::|\(anonymous namespace\)::(links|sequence)\(',fun[2]) else None
            if section:calls[section]=Counter()
        if not section:continue
        match=re.search(r'\bjal\s+\w+ <(__[a-z0-9_]+)>',line)
        if match:
            name=match[1];calls[section][name]+=1
            if name in ['__fixsfdi','__floatdisf','__adddf3','__muldf3','__divdf3']:sample.setdefault(name,line.strip())
        elif m:=re.search(r'\b((?:add|mul|sub|div|cvt\.w)\.s)\s',line):calls[section][m[1]]+=1
    assert '__fixsfdi' in sample and '__floatdisf' in sample and '__muldf3' in sample
    sizes={};other={}
    for line in (folder/'symbols.txt').read_text(errors='replace').splitlines():
        parts=line.split(maxsplit=3)
        if len(parts)!=4:continue
        addr,n,kind,key=parts
        if key in calls or key.startswith('study::') or key.endswith('::pool') or key.startswith('tx::') and kind in 'bBdD':
            sizes[key]=int(n,16)
        if key.startswith('Tyra::') and kind in 'bBdD':other[key]=int(n,16)
    rec=dict(elf=receipt['elf'],object=receipt['object'],stack=stack,sizes=sizes,tyraStatic=other,sites=calls,examples=sample,
             compile=(folder/'compile.log').read_text(),link=(folder/'link.log').read_text())
    (kit/'audit.json').write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n',newline='\n')
    print(sample,[(k[:30],x['__fixsfdi'],x['__floatdisf'],x['__muldf3'])for k,x in calls.items()if x['__fixsfdi'] or x['__muldf3']])
if __name__=='__main__':extract(Path(sys.argv[1]))
