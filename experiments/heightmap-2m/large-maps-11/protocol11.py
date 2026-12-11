"""Run one stage at a time. Never schedule a build or reduction inside a timed interval."""
from lab11 import *
def both(name,reverse=False,arms=('base','live')):
    jobs([a+':'+name for a in (arms[::-1] if reverse else arms)])
def disc():
    image=Path(os.environ['H11_DISC']).resolve()
    spec=load(image.with_suffix('.json'))
    assert spec['files']['PAGES.BIN']['sha256']==load(R/'pin.json')['pages']
    assert spec['files']['TYRAX.ELF']['sha256']==load(W/'builds/play/build.json')['elf']
    assert sha(image)==spec['sha256']
    old.MEDIA=image
def long(index,speed,arms=('base','live')):
    assert index in (1,2,3) and speed in (20,40)
    both(f'long{speed}-{index}_10_1_3',bool(index%2==0)^(speed==40),arms)
def execute(step):
    if step=='preflight':
        jobs('pin original:disc base:speed40-check_10_1_3:start_10_1_3:blind_10_1_3 before:blind_10_1_3:start_10_1_3'.split())
        return
    if step=='screen':
        jobs('gate:start_10_1_3 sweep:start_10_1_3:blind_10_1_3 gate:blind_10_1_3 sweep:hover_10_1_3:relocate_10_1_3:start_10_1_3_1 panel:start_10_1_3_1:blind_10_1_3_1004'.split())
        return
    disc()
    if step=='boot':jobs(['play:disc'])
    elif step=='meter':
        jobs(['meter:start-new_10_1_3:blind-new_10_1_3:relocate_10_1_3:hover_10_1_3'])
    elif step=='short':
        for k in (1,2,3):
            for speed in ((40,20) if k!=2 else (20,40)):
                both(f'speed{speed}-{k}_10_1_3',bool(k%2==0)^(speed==20))
    elif step=='terrain':
        both('speed20_10_1_0')
        both('speed40_10_1_0',True)
    elif step=='terrainReturn':
        # Reverse the short terrain-only order once. Test the observed
        # service difference without pooling minimal and logger builds.
        both('speed40-reverse_10_1_0')
        both('speed20-reverse_10_1_0',True)
    elif step=='entry':
        for j,key in enumerate(['start','blind']):
            both(key+'-new_10_1_3',bool(j))
        for j,key in enumerate(['relocate','hover','pad']):
            both(key+'_10_1_3',bool(j),('script','live'))
    elif step=='quality':
        for i,k in enumerate(['flight_10_0_0','diagonal_10_0_0','reserve_10_0_0',
                    'pivot_10_0_0','pivot_10_1_3','mix_10_1_3','pressure_10_1_3','fault_10_1_3']):
            both(k,bool(i%2))
    elif step in ('long1','long2'):
        for speed in ((20,40)if step=='long1' else (40,20)):long(int(step[-1]),speed)
    elif step in ('split20','split40'):long(3,int(step[-2:]),('tracedA','tracedB'))
    elif step=='minimal':
        for j,key in enumerate(['start','mix','blind','speed40']):
            both(key+'_10_1_3',bool(j%2),('original','play'))
        jobs(['play:relocate_10_1_3:pad_10_1_3:hover_10_1_3',
              'bare:speed20_10_1_0','terrain:speed20_10_1_0:speed40_10_1_0','bare:speed40_10_1_0',
              'memory:relocate_10_1_3:mix_10_1_3'])
    elif step=='witness':
        jobs(['before:mix_10_1_3:speed40_10_1_3',
          'proof:start_10_1_3:blind_10_1_3:relocate_10_1_3:mix_10_1_3:pad_10_1_3:pivot_10_1_3:speed20_10_1_3:speed40_10_1_3:pressure_10_1_3:fault_10_1_3'])
    elif step=='larger':
        for a,b in [('more','full'),('oldmore','big')]:
            both('speed40_10_1_3',False,(a,b))
            both('pivot_10_1_3',True,(a,b))
    elif step=='pixels':
        for a in ('oldids','colours'):
            jobs([a+':blind_10_1_3_1002:speed40_10_1_3_4:start_10_1_3_1'])
    elif step=='films':
        for a in ['base','live']:
            jobs([a+':start_10_1_3_1:blind_10_1_3_1002:mix_10_1_3_2:speed40_10_1_3_4'])
        for a in ['script','live']:
            jobs([a+':relocate_10_1_3_1002:pad_10_1_3_2:hover_10_1_3_1'])
        for a in ['more','full']:jobs([a+':speed40_10_1_3_1004'])
    else:raise ValueError(step)
if __name__=='__main__':
    for step in sys.argv[1:]:
        print('BEGIN',step,flush=True)
        execute(step)
        print('DONE',step,flush=True)
