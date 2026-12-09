"""Apply a small renderer delta after the locked R1 overlay, including in probes."""
from s4lab import *

def make(w,tag):
    name,_,mode=tag.partition('-')
    opts=name.split('_')
    assert set(opts)<={'links','bounds','keep','dwell','base','idle'}
    assert mode in ('','film','fast','object','live','probe','reveal','audit')
    template=experiment.make(w/'stage4/templates',WIN+('-'+mode if mode not in ('','audit') else ''))
    path=build_path(w,tag)
    shutil.copytree(template/'runtime',path/'runtime',dirs_exist_ok=True)
    shutil.copyfile(template/'run.py',path/'run.py')
    build=(template/'build.py').read_text()
    build=replace(build,'        members.append(src)',f'''        if name in ('stapip_qbuffer_renderer','stapip_bag_packages_bbox'):
            sys.path.insert(0,{str(HERE)!r})
            from changes import apply
            write(src,apply(name,src.read_text(),{opts!r},{mode=='audit'}))
        members.append(src)''')
    if mode=='audit':
        build=replace(build,'    lib=dest/"libtyra.a"', '''    p=fixture/"inc/sample.hpp"
    write(p,"extern unsigned s4BoxChecks,s4PacketChecks;\\n"+replace(p.read_text(),"h.reserved[2]=eventCap;h.reserved[3]=memoryCap;", "h.reserved[2]=s4BoxChecks;h.reserved[3]=s4PacketChecks;"))
    lib=dest/"libtyra.a"''')
    write(path/'build.py',build)
    call(w,path,'build.py',*(['--probe'] if mode=='probe' else ['--object'] if mode in ('object','live') else []))
    meta=read(path/'build/build.json')
    old=read(S3/'results/manifest.json')['builds'][WIN]
    if mode in ('','audit'):
        for file in ('height_flight.cpp','height_flight_vu.cpp','terrain_game.cpp','game_physics.gen.cpp'):
            assert meta['sources'][file]==old['sources'][file],file
    if mode=='':stat(path/'build')

if __name__=='__main__':
    w=Path(sys.argv[1]).resolve()
    for tag in sys.argv[2:]:
        make(w,tag)
        cases(w,tag,SHORT+['zero-'+c for c in SHORT]+['central','legacy'])
