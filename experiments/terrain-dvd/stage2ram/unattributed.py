"""Bound ELF anonymous statics by charging every uncovered byte in allocated sections."""
import argparse,collections,json,struct
from pathlib import Path
def estimate(path):
    b=path.read_bytes();hdr=struct.unpack_from('<16sHHIIIIIHHHHHH',b)
    off=hdr[6];ent=hdr[-3];num=hdr[-2];strings=hdr[-1]
    sections=[struct.unpack_from('<10I',b,off+ent*i) for i in range(num)]
    base=sections[strings][4]
    pairs=[]
    for sect in sections:
        if sect[2]&2 and sect[5]:
            name=b[base+sect[0]:b.index(0,base+sect[0])].decode()
            pairs.append((sect[3],sect[3]+sect[5],name))
    symbols=[]
    for tab in sections:
        if tab[1]!=2:continue
        for at in range(tab[4],tab[4]+tab[5],tab[9]):
            name,addr,size,info,other,idx=struct.unpack_from('<IIIBBH',b,at)
            if not name or not size or idx>=len(sections) or info%16 not in (1,2):continue
            owner=sections[idx]
            if owner[2]&2 and addr>=owner[3] and addr+size<=owner[3]+owner[5]:
                symbols.append((addr,addr+size))
    symbols.sort()
    maxima=collections.defaultdict(int);gap=0;last=0
    for start,end,name in sorted(pairs):
        if last:gap+=max(0,start-last)
        last=max(last,end)
        lastSym=start;coverage=0
        for lo,hi in symbols:
            if lo>=end:break
            if hi<=start:continue
            coverage+=max(0,min(hi,end)-max(lastSym,start,lo));lastSym=max(lastSym,min(end,hi))
        key=name.split('.gcc_except_table')[0] or '.gcc_except_table'
        maxima[key]+=end-start-coverage
    return dict(uncoveredAllocatedSections=dict(maxima),sectionGaps=gap,extraAllowanceBytes=sum(maxima.values())+gap)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('elf',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();obj=estimate(a.elf);print(obj);a.out.write_text(json.dumps(obj,indent=2)+'\n')
