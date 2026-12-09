"""Recompute the evidence in a fresh directory with the pinned analysis checkout."""
from campaign import *
import screen,main_series,diagnose,views4,tables4

def replay(w,source):
    assert __debug__
    assert (w/'q/experiments/terrain-dvd-stage7/read7.py').is_file()
    assert not (w/'stage4').exists() and not list((w/'runs').glob('s4-*'))
    for name in ('game.zip','measurements.zip'):
        with zipfile.ZipFile(source/name) as z:z.extractall(w)
    base(w)
    archive3(w)
    t=w/'stage4'
    screen.screen(w,OPTIONS)
    diagnose.verify_short(w,FINAL)
    main_series.reduce(w,FINAL)
    diagnose.diagnose(w,FINAL)
    views4.validate(w,FINAL)
    tables4.tables(t,t/'TABLES.md')
    for p in (t/'screen.json',t/'confirmation.json',t/'primary.json',t/'diagnostics.json',
              t/'visual/visual.json',t/'visual/comparisons.png',t/'TABLES.md'):
        ref=source/p.name if p.suffix!='.md' else source.parent/p.name
        if p.suffix=='.md':assert p.read_text(encoding='utf-8')==ref.read_text(encoding='utf-8')
        else:assert sha(p)==sha(ref),p
        print('matched',p.name,sha(p))
if __name__=='__main__':
    replay(Path(sys.argv[1]).resolve(),Path(sys.argv[2]) if len(sys.argv)>2 else HERE/'results')
