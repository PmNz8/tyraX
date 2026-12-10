"""Replay the exact 2,120 publications with native validation and the independent C1 witness."""
from build8 import *
import verify5
def replay(work):
    folder=D/'results/replay';dst=folder/'Frozen-all-check'
    verify5.D=OLD
    native.TAGS=['']*12+['Frozen']
    src=work/'replay-source';(src/'ee').mkdir(parents=True,exist_ok=True)
    inputs={f.name:f for root in (OLD,SEVEN,D) for f in root.glob('*.hpp')}
    for name,p in inputs.items():shutil.copyfile(p,src/name)
    (src/'config.hpp').write_bytes(b'#define H7_VARIANT 5122\n#define H7_LOG 0\n#define H8_OPT 11\n#define H8_POLICY 0\n'+(OLD/'config.hpp').read_bytes())
    # The legacy field "blend" counts all samples of dirty grids (9 by 9).
    # Physical stores to those grids are now sparse. Keep the logical check.
    main=(OLD/'h5.cpp').read_text()
    assert main.count('U(m.vertices)')==2
    (src/'h5.cpp').write_text(main.replace('U(m.vertices)','U(81*m.changed)'),newline='\n')
    shutil.copyfile(OLD/'ee/replay.bin',src/'ee/replay.bin')
    native.D=src;native.SOURCES=sorted(inputs)+['h5.cpp']
    if not (dst/'H4.done').is_file():native.execute(work,folder,'Frozen','all',1)
    actual=verify5.compare(dst,work,None,(dst/'measure.json.gz').is_file())
    control=verify5.decode(OLD/'results/bench/Both-all-check')[2]
    fields='tape frame crc tri active ready under seams kept'.split()
    assert len(control)==len(actual['rows'])==2120
    for a,b in zip(control,actual['rows']):
        for k in fields:assert a[k]==b[k],(k,a['frame'],a[k],b[k])
    save(folder/'proof.json',dict(steps=len(control),fields=fields,variant=5122,opt=11,policy=0,
        input=native.sha(src/'ee/replay.bin'),harness=native.sha(src/'h5.cpp'),
        witness=native.sha(work/'witness.bin'),program=native.sha(dst/'H5.elf'),
        control=native.sha(OLD/'results/bench/Both-all-check/H5.elf'),
        commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=D,text=True).strip()))
if __name__=='__main__':replay(Path(sys.argv[1]).resolve())
