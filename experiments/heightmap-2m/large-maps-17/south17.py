"""Revisit the new repeatable southern wait without suppressing any fence.

Each diagnostic draws the already prepared frame three more times after the
normal flip. Repeat measurements never enter qualification. Host log ordering
can give context for the first visit, not a physical VU or GS measurement.
"""
from pathlib import Path
import sys
import hashlib
import build17
from build17 import HERE, WORK, RESULTS, read_json, save, sha, metadata
from release17 import parameters
from matrix17 import ready, run17
from seal17 import signature

TESTS = {'sOld17': ('control17','base'), 'sNew17': ('light17','candidate'),
         'sFlat17': ('flat17','candidate')}
REFERENCE = 'south-40-q1_10_1_3'
SITES = [(18032.000073589763,32749.019820843227,6623),
         (17917.599478345808,32527.806585885235,6850)]
OUT = RESULTS / 'tables'
ANCHOR = b'        summary.recordCycles+=stamp()-recording;'

# This code runs after the original flip, releases and record. The original
# measurements remain intact. Extra flips affect the following interval, so
# exclude the whole diagnostic run from population statistics.
PROBE = r"""
        if(route==35&&((k>=1840&&k<=1870)||(k>=2370&&k<=2400))){
            printf("S17 done k=%u tri=%u wait=%u service=%u seq=%u\n",k,U(n/3),aligned-drained,finished-first,seqEnd-seq);
            const bool southA=std::abs(shot.px-18032.0)<.01&&std::abs(shot.pz-32749.01982)<.01;
            const bool southB=std::abs(shot.px-17917.59948)<.01&&std::abs(shot.pz-32527.80659)<.01;
            if(southA||southB){
                auto checkSouth=[&](){
                    U hash=crc32(0,reinterpret_cast<const Bytef*>(b.buf),16*n);
#if defined(H17_NEAR)
                    hash=crc32(hash,reinterpret_cast<const Bytef*>(paint17),16*n);
#endif
                    for(I i17=0;i17*tx::span<n;++i17){
                        auto& part=tx::bags[i17];
                        if(part.texture)
                            hash=crc32(hash,reinterpret_cast<const Bytef*>(part.texture->coordinates),16*part.count);
                    }
                    if(parts)hash^=scene.verify(1);
                    return hash;
                };
                const U fingerprint=checkSouth();
                for(U repeat=1;repeat<=3;repeat++){
                    Shot copy=shot;
                    U beforeRepeat=stamp();
                    tx::begin(cam.x,cam.z,cam.eye,cam.yaw,cam.pitch);
                    owned=true;
                    U firstSequence=Tyra::Vif1Queue::lastSequence();
                    tx::send(n,b.buf);
                    if(parts)scene.send(copy);
                    Tyra::Vif1Queue::drain();
                    U startWait=stamp();
                    tx::view.core.sync.align3D();
                    U endWait=stamp();
                    for(I j=0;j<(n+tx::span-1)/tx::span;j++){
                        auto& bag=tx::bags[j];
                        if(!bag.immutableRegistered)fail(47,k);
                        bag.releaseImmutableStreams();
                        if(bag.immutableRegistered)fail(48,k);
                    }
                    if(parts)scene.release();
                    const U usedSequences=Tyra::Vif1Queue::lastSequence()-firstSequence;
                    owned=false;
                    U beforeFlip=stamp();
                    tx::finish();
                    if(fingerprint!=checkSouth())fail(117,k);
                    printf("S17 repeat k=%u n=%u crc=%u wait=%u draw=%u seq=%u\n",
                         k,repeat,fingerprint,endWait-startWait,beforeFlip-beforeRepeat,usedSequences);
                }
            }
        }
""".encode()


def inject(path, probe=PROBE):
    raw = path.read_bytes()
    assert raw.count(ANCHOR)==1 and probe not in raw
    path.write_bytes(raw.replace(ANCHOR, probe + ANCHOR))


def produce(arm, original, probe=PROBE):
    previous = build17.link17
    def controlled(native,folder,*args):
        assert folder.name == arm
        for file in ('game.cpp','h5.cpp'):
            inject(folder / 'src' / file, probe)
        return previous(native,folder,*args)
    args = list(parameters(original))
    args[0] = arm
    build17.link17 = controlled
    try:
        build17.build(*args)
    finally:
        build17.link17 = previous


def identify(tests=TESTS, probe=PROBE):
    manifest = read_json(HERE / 'results/release.json')
    result = {}
    for arm,(original,disc) in tests.items():
        b = read_json(RESULTS / arm / 'build.json')
        prior = manifest['programs'][original]
        p = WORK / 'build' / arm
        src = p / 'src'
        files = {f:sha(src/f) for f in b['source']}
        assert b['source']==files
        binary = (src/'game.cpp').read_bytes()
        assert binary.count(probe)==1 and binary==(src/'h5.cpp').read_bytes()
        baseline = binary.replace(probe,b'')
        files['game.cpp'] = hashlib.sha256(baseline).hexdigest()
        assert signature(files)==prior['source']
        assert b['input']==prior['input']
        assert b['material17']==sha(p/'material.bin')==prior['texture']
        assert b['elf']==sha(WORK/'builds'/arm/'H6.elf')
        result[arm] = dict(elf=b['elf'], original=original, restoredSource=signature(files),
                           texture=b['material17'], disc=disc)
    return result


def prepare():
    metadata()
    for arm,(original,disc) in TESTS.items():
        if not (WORK/'builds'/arm/'build.json').is_file():
            produce(arm,original)
    info = identify()
    save(OUT/'south17-source.json',info)
    print(info,flush=True)


def schedule():
    for part in ('3','0'):
        for arm, (_, disc) in TESTS.items():
            yield arm, REFERENCE[:-1]+part, disc


def acquire():
    assert identify()==read_json(OUT/'south17-source.json')
    for arm, label, disc in schedule():
        if not ready(arm,label):
            run17.job(disc,arm,label)
        assert ready(arm,label)


if __name__ == '__main__':
    for op in sys.argv[1:]:
        assert WORK.name=='focus17'
        if op=='prepare':prepare()
        elif op=='acquire':acquire()
        else:raise ValueError(op)
