from screen import *
def sub():
    for model in (5,6,7):
        for rt in ('turn','ridge','lap','long','walk','high','descent','pressure','jitter','stress','arc'):
            yield 'pick'+str(model)+'b',config(rt,model=model,math=2,foot='bounded',local=True)
if __name__=='__main__':
    src,work,out=map(Path,sys.argv[1:4])
    with ProcessPoolExecutor(5) as pool:
        for record in pool.map(tryone,[(src,work,a,c)for a,c in sub()]):
            trial=record['trial'];rt=record['config']['route']
            record['id']=digest(record['id'],sha(HERE/'refine.py'))
            dump(out/'refine'/(trial+'-'+rt+'.json.gz'),record)
            ps=route(rt,Atlas(src,work).src)
            due={i+30 for i,p in enumerate(ps) if p[-1]}
            print(trial,rt,'bad',len(record['relapse']),'over',record['total']['discarded'],
                 [round(r[1],4) if r[1]!=None else None for r in record['views'] if r[0] in due],flush=True)
