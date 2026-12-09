"""Small independent replay from a checkout or extracted archive and the original media."""
from tables import *
from run import run,Judge
from parity import replay
from proof import layout
def check(src,work,out):
    evidence=read(out/'proof.json.gz');assert layout(src)==evidence['source']
    obs=Judge(src,work)
    for c in (case(),case('axis','jitter'),finalist('hull','ridge'),finalist('belt'),
              finalist('belt','turn',ladder='sparse'),dict(finalist('belt','pressure'),foot='track')):
        ref=read(out/'raw'/(name(c)+'.json.gz'))
        got=run(src,work,c,obs)
        for k in ('events','config','memory','score','errors','samples','lifetimes','tail'):
            assert got[k]==ref[k],(name(c),k)
        x,y=counts(ref),counts(got)
        fields={k for k in x.keys()|y.keys() if not k.endswith('Ns')}
        for k in fields:assert np.array_equal(x[k],y[k]),(name(c),k)
        if c['strategy'] in ('hull','belt') and c['ladder']=='full':
            replay(src,work,c,obs,ref)
    print('Matched all six deterministic replays and three native decision streams.')
if __name__=='__main__':check(*map(Path,sys.argv[1:4]))
