"""Reproduce the selected renderer, pressure probes and optical controls."""
from build17 import build,master,metadata,BAKE,WORK,sha,read_json
import sys
# Names refer to stage 16 source receipts, not an installed copy of the game.
PROGRAMS={
    'play17':'minC','C17':'C16','X17':'CX','minX17':'minCX',
    'proof17':'proofC','verifyX':'proofCX','trip17':'tripC','return17':'returnC',
    'id17':'idC','light17':'CX','control17':'CX',
    'raw17':'CX','local17':'CX','sun17':'CX','flat17':'CX',
    'trace17':'returnC','verifyLight':'proofCX'
}
TOURS={'light17','control17','raw17','local17','sun17','flat17','verifyLight'}
MODES={'control17':'control','raw17':'albedo','local17':'local','sun17':'sun'}
IMAGES={'candidate':'play17','albedo':'raw17','local':'local17','sun':'sun17'}
TRIALS={'flat17':'flat','trace17':'trace'}

def parameters(arm):
    parent=PROGRAMS[arm]
    if arm=='control17':return (arm,parent,'control','clay','0','-1','0','0','1','0','base')
    # The marker probe encodes identity in colour. Do not mix its codes
    # with atmospheric colour. The independent CX/X17 photographs still
    # use the production colour state in each build.
    haze='0' if arm=='id17' else '1'
    return (arm,parent,MODES.get(arm,'full'),'heath',haze,'3','1','74',str(int(arm in TOURS)),
            '0' if arm=='flat17' else '1',TRIALS.get(arm,'flight'),'brief+retry+indexed')

def release(steps):
    assert (BAKE/'flight.bin').stat().st_size==33025
    assert sha(BAKE/'flight.bin')==read_json(BAKE/'flight.json')['sha256']
    metadata()
    for name in steps or [*PROGRAMS,*IMAGES]:
        print('Build',name,flush=True)
        if name in IMAGES:
            assert not (WORK/(name+'.iso')).exists()
            master(IMAGES[name],name)
        else:
            build(*parameters(name))
if __name__=='__main__':release(sys.argv[1:])
