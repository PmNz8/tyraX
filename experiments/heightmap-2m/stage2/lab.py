"""Build and run isolated overlays of the frozen H2 experiment."""
import json,shutil,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE))
from build import replace,between,write,sha
from run import MAIN
def overlay(dst,variant):
    for f in (BASE/'runtime').iterdir():
        if f.is_file():write(dst/f.name,f.read_text())
    if variant=='base':return
    file=dst/'height_selection.hpp'
    s=file.read_text()
    s=between(s,'inline bool separated(', 'inline std::uint8_t coarseCornerMask(', '')
    s=between(s,'inline bool balance(', 'template <typename Provider>\nvoid buildInto', (HERE/'grid.hpp').read_text()+'\n')
    if variant in ('resident','direct','compact'):
        # The H2 provider is immutable and resident after the load CRC.
        provider=dst/'resident.hpp'
        write(provider,between(provider.read_text(),'  src.state=', '  setStreamingSource(src);',''))
        cpp=dst/'height_flight.cpp'
        write(cpp,replace(cpp.read_text(),'    options.splitSquared=', '''    options.resident=!streamSource.state && !streamSource.revision &&
        !streamSource.tileRevision && !selectionAuditEnabled;
    options.splitSquared='''))
        s=replace(s,'struct Options {','struct Options {\n  bool resident=false;')
        s=replace(s,'  auto visitIdeal =', '''  std::uint32_t residentLimit=nearCapacity;
  auto visitIdeal =''')
        s=replace(s,'    if (level < options.enabledLevels && mask != AllQuadrants)', '''    // With no unavailable groups, an ideal cut that fits every
    // applicable limit is independent of the order of admission.
    if (options.resident && (mask || level==RootLevel)) {
      plan.masks[nodeKey(level,x,z)]=mask;
      plan.admittedChildren+=popcount(mask);
      if(mask && nodeDistance>options.nearDistanceSquared)residentLimit=capacity;
    }
    if (level < options.enabledLevels && mask != AllQuadrants)''')
        s=replace(s,'  switchPhase(Audit::Admission);','''  switchPhase(Audit::Admission);
  if (!options.resident || plan.admittedChildren>residentLimit) {
    // Overflow must still get the original nearest-first admission.
    plan.masks.clear();
    plan.admittedChildren=0;''')
        s=replace(s,'  if (audit) audit->rawNodes=', '  }\n  if (audit) audit->rawNodes=')
    if variant in ('direct','compact'):
        s=replace(s,"struct Plan {",(HERE/"direct.hpp").read_text()+"\nstruct Plan {")
        s=s.replace("std::unordered_map<std::uint64_t, std::uint8_t> coarseCorners","NodeBytes<0> coarseCorners")
        s=s.replace("std::unordered_map<std::uint64_t, std::uint8_t>", "NodeBytes<1>")
    if variant=='compact':
        r=replace(provider.read_text(),'inline void prepare(float* map)',(HERE/'upper.hpp').read_text()+'\ninline void prepare(float* map)')
        r=replace(r,'  StreamingSource src{};', '  prepareUpper();\n  StreamingSource src{};')
        r=between(r,'    int n=selection::span(level);','    return true;','    auto b=region(level,x,z); *low=b.low; *high=b.high;\n')
        write(provider,r)
        s=replace(s,'const int step=stride(fine.level);','const int shift=fine.level;')
        for expr in ['px','pz','fine.x','fine.z']:
            s=replace(s,expr+'/step','('+expr+'>>shift)')
    write(file,s)

def scripts(w,variant):
    root=w/'stage2'/variant
    dst=root/'runtime'
    overlay(dst,variant.split('-')[0])
    build=(BASE/'build.py').read_text()
    build=replace(build,'HERE=Path(__file__).resolve().parent',f'HERE=Path({str(BASE)!r})')
    build=replace(build,'RT=HERE/"runtime"','RT=Path(__file__).resolve().parent/"runtime"')
    build=between(build,'    fixture=w/','    dest.mkdir','''    fixture=RT.parent/"game"
    m=generate(w,fixture,base)
    dest=RT.parent/"build"
''')
    run=(BASE/'run.py').read_text()
    run=between(run,'    root=w/','    elf=root/', '''    root=Path(__file__).resolve().parent/"build"
''')
    run=replace(run,'quick=(240,0)','quick=(240,0),cross=(480,31)')
    if variant=='base':
        run=replace(run,'    root=Path(__file__).resolve().parent/"build"','    root=w/"H2-final"')
    if variant.endswith(('-film','-fast')):
        cap=dst/'capture.hpp'
        write(cap,between(cap.read_text(),'inline bool watching()', 'inline void culled', (HERE/('fast.hpp' if variant.endswith('-fast') else 'film.hpp')).read_text()))
        cpp=dst/'height_flight.cpp'
        write(cpp,replace(cpp.read_text(),'  ++s.frame;s.draws.clear();',"""  // Pressure injection is restricted to the separate 96-slot film.
  if(s.frame==160 && s.config.logicalTileSlots==96)s.config.logicalTileSlots=384;
  ++s.frame;s.draws.clear();"""))
        run=replace(run,'film=name in ("legacy","central")','film=True')
        build=replace(build,'    write(inc/"sample.hpp",between',"""    s=between(s,'  h.captures=', '  if(!count', '  h.captures=8;h2trace::speed=pacedSpeed;\\n')
    s=between(s,'  if(h.captures &&', '    auto& core=e->renderer.core;', '  if(h2trace::shot(f)){\\n')
    write(inc/"sample.hpp",between""")
    if variant.endswith('-fast'):
        build=replace(build,'h2trace::speed=pacedSpeed','h2trace::speed=count')
    write(root/'build.py',build)
    write(root/'run.py',run)
    return root

def lab(w,variant,cases):
    assert variant.split('-')[0] in ('base','grid','resident','direct','compact')
    if variant=='base' and 'build' in cases:
        raise ValueError('Build the control once with the frozen parent build.py')
    root=scripts(w,variant)
    def call(script,*args):
        subprocess.run([sys.executable,'-B',root/script,w,*args],check=True)
    if 'build' in cases:
        call('build.py',*(['--object'] if variant.endswith('-object') else []))
        cases.remove('build')
    if not cases:return
    if 'all' in cases:cases=MAIN+['zero-T1','zero-T2','zero-circuit','central','legacy','m0-flight','m0-turn','play','bad']
    if 'screen' in cases:cases=['flight','turn']
    call('run.py','--label','s2-'+variant,*cases)
def controls(w):
    lab(w,'compact',['--banks','64','pressure-turn'])
    for a in ['base','compact']:
        lab(w,a,['cross','m0-trace-flight','m0-trace-turn'])
        lab(w,a,['zero-T320','zero-T340'])
        lab(w,a+'-fast',['T2-1','T340-1'])
        lab(w,a+'-film',['flight','turn','lap','cross'])
        lab(w,a+'-film',['--banks','64','pressure-turn'])
        lab(w,a+'-film',['--logical','96','recovery-cross'])
    lab(w,'compact-object',['central'])
    lab(w,'compact',['trace-flight','trace-turn','trace-lap'])

if __name__=='__main__':
    w=Path(sys.argv[1]).resolve()
    if sys.argv[2]=='controls':controls(w)
    else:lab(w,sys.argv[2],sys.argv[3:])
