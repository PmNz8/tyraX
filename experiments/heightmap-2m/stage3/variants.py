"""Individual optimizations and explicit combinations. Keep the parent engine untouched."""
from compact import *

def modify(variant,dst,b):
    options=variant.split('_')
    assert set(options)<=set(('box','copy','blend','pack'))
    units=[]
    if 'box' in options:units.append('stapip_bag_packages_bbox')
    if 'copy' in options:units.append('stapip_qbuffer_renderer')
    if units:
        b=replace(b,'if r1 else []',f'if "stapip_bag_packages_bbox" in {units!r} else []')
        b=replace(b,'        if r1:',f'        if name in {units!r}:')
    if 'blend' in options or 'pack' in options:
        from kernels import generate
        generate(dst,options)
    return b
