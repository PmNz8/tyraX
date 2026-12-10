"""Launch serial A/B pairs using the same optical image for both members."""
import lab10 as lab
from lab10 import *
from pathlib import Path
def verify():
    hashes=load(R/'pin.json')
    for key,file in [('master',SRC/'gen/H2-32768.f32'),('pages',SRC/'pages64.bin'),
                     ('scene',Path(os.environ['H9_MEDIA'])/'scene.bin')]:
        assert sha(file)==hashes[key],key
    data=np.fromfile(Path(os.environ['H9_MEDIA'])/'scene.bin','<u4',2*65536,offset=64).reshape(2,-1)
    assert [len(np.unique(x))for x in data]==hashes['colours']==[17607,244]
    for name,value in load(N/'results/offline.json')['observer'].items():assert sha(HOST/name)==value
    for arm in ['live','proof','play']:
        assert load(N/'results/SOURCES.json')['builds'][arm]['commit']=='b192ebd6fefd131bd0816791c673c55b5ef399da'
    print('Verified map, existing atlases, measured revision and observer',flush=True)
def pairs(jobs):
    for line in jobs.strip().splitlines():
        if line.startswith('+'):continue
        for word in line.split():
            arm,*names=word.split(':')
            series(arm,names)
def long(index):
    jobs=[]
    for speed in [20,40] if index%2 else [40,20]:
        order=[('base',2),('live',10)]
        if (index%2==0)^(speed==40):order.reverse()
        jobs+=[f'{arm}:long{speed}-{index}_{pol}_1_3'for arm,pol in order]
    pairs(' '.join(jobs))
SHORT="""base:speed40-1_2_1_3 live:speed40-1_10_1_3:speed20-1_10_1_3 base:speed20-1_2_1_3
base:mix_2_1_3:pivot_2_1_3:flight_2_0_0:pivot_2_0_0:diagonal_2_0_0
live:mix_10_1_3:pivot_10_1_3:flight_10_0_0:pivot_10_0_0:diagonal_10_0_0
live:speed40-2_10_1_3 base:speed40-2_2_1_3:speed20-2_2_1_3 live:speed20-2_10_1_3
base:blind_2_1_3:start_2_1_3:pressure_2_1_3:fault_2_1_3 live:blind_10_1_3:start_10_1_3:pressure_10_1_3:fault_10_1_3
base:speed20-3_2_1_3 live:speed20-3_10_1_3:speed40-3_10_1_3 base:speed40-3_2_1_3
live:speed40_10_1_0:speed40_10_1_1:speed40_10_1_2:speed20_10_1_0
base:speed40_2_1_0:speed40_2_1_1:speed40_2_1_2:speed20_2_1_0
base:speed20_2_0_0:speed40_2_0_0 live:speed20_10_0_0:speed40_10_0_0"""
def disc():
    image=Path(os.environ['H10_DISC']).resolve()
    spec=load(image.with_suffix('.json'))
    assert spec['files']['PAGES.BIN']['sha256']==load(R/'pin.json')['pages']
    old.MEDIA=image
def larger():
    disc()
    for i in [1,2,3]:
        p=[f'fullbase:speed40-{i}_2_1_3',f'fulllive:speed40-{i}_10_1_3']
        pairs(' '.join(p if i%2 else reversed(p)))
    pairs('heavy0:speed40_2_1_3 heavy1:speed40_10_1_3')
    pairs('fullbase:speed40_2_1_3_2 fulllive:speed40_10_1_3_2')
    pairs('idbase:speed40_2_1_3_1 idlive:speed40_10_1_3_1 ids:speed40_10_1_3_1')
    pairs('live:speed40_10_1_2_4 fulllive:speed40_10_1_2_4')
if __name__=='__main__':
    for action in sys.argv[1:]:
        if action=='verify':verify()
        elif action=='short':pairs(SHORT)
        elif action=='pin':
            assert sha(old.MEDIA)==load(R/'pin.json')['disc']
            pairs('pin-play:disc pin-live:speed40_2_1_3:diagonal_2_0_0:start_2_1_3:blind_2_1_3')
        elif action=='dvd':disc();pairs('play:disc')
        elif action=='reserve':disc();pairs('base:reserve_2_0_0 live:reserve_10_0_0')
        elif action=='long':disc();long(1);long(2)
        elif action=='extra':disc();long(3)
        elif action=='larger':larger()
        elif action=='minimal':
            disc()
            pairs('pin-play:mix_2_1_3:speed40_2_1_3 play:mix_10_1_3:speed40_10_1_3')
            pairs('pin-play:long20_2_1_3 play:long20_10_1_3:long40_10_1_3 pin-play:long40_2_1_3')
            pairs('terrain:long20_10_1_0:long40_10_1_0 memory:mix_10_1_3:speed40_10_1_3')
        elif action=='witness':
            disc()
            pairs('baseproof:blind_2_1_3:start_2_1_3:mix_2_1_3:speed40_2_1_3')
            pairs('proof:blind_10_1_3:start_10_1_3:mix_10_1_3:speed40_10_1_3:speed20_10_1_3:pivot_10_1_3:pressure_10_1_3:fault_10_1_3')
        elif action=='capture':
            disc()
            for arm,pol in [('base',2),('live',10)]:
                pairs(arm+':'+':'.join([f'{case}_{pol}_1_3_{rate}' for case,rate in
                    [('speed40',2),('mix',2),('blind',1002),('start',1),('pressure',2)]]))
        else:raise ValueError(action)
