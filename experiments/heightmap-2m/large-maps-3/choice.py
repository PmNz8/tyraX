from runtime3 import *
def variant(arm,rt,**kw):
    cadence,offset={'1':(1,0),'20':(2,0),'21':(2,1)}[arm[1:]]
    return config(rt,cadence=cadence,offset=offset,**kw,**(
        dict(model=8,math=2,local=True,foot='fringe') if arm[0]=='F' else {}))
ARMS=['B1','B20','B21','F1','F20','F21']
if __name__=='__main__':
    from screen import tryone,ProcessPoolExecutor
    src,work,out=map(Path,sys.argv[1:4])
    with ProcessPoolExecutor(5) as pool:
        for record in pool.map(tryone,[(src,work,'check',variant('F1',rt))
                for rt in ('turn','ridge','lap','long','walk','high','descent','pressure','jitter','stress','arc')]):
            rt=record['config']['route'];record['id']=digest(record['id'],sha(HERE/'choice.py'))
            dump(out/'refine'/('check-'+rt+'.json.gz'),record)
            due={i+30 for i,p in enumerate(route(rt,Atlas(src,work).src)) if p[-1]}
            print(rt,'relapse',len(record['relapse']),'over',record['total']['discarded'],
                 [round(r[1],4) if r[1]!=None else None for r in record['views'] if r[0] in due],flush=True)
