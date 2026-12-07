"""Exercise ordinary controls, then inventory the IOP after verified game frames."""
import importlib.util,os
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
def sequence(proc,pine,symbols,output,cfg):
    spec=importlib.util.spec_from_file_location('stage2_flight_controls',BASE/'stage2flight/calibrate.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=module.sequence(proc,pine,symbols,output,cfg)
    source=(Path(os.environ['TYRAX_STAGE1'])/'controls/iop_inventory.py').read_text()
    a=source.index('    deadline=time.monotonic()+120');b=source.index('    def packet',a)
    scope={};exec(compile(source[:a]+'    log=(output/"emulog.txt").read_text(errors="replace")\n'+source[b:],'iop_after_normal_flight','exec'),scope)
    result['IOP']=scope['sequence'](proc,pine,symbols,output,cfg)
    return result
