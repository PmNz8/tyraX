"""Reconstruct the frozen untextured sky depth before terrain draws."""
import numpy as np
from raster_oracle import image


def depth(cam):
    # Frozen s2 buildSkyDome: 6 rings above the lower rim, 14 longitudinal cells.
    stacks,slices=6,14
    r=np.float32(450)
    f=np.float32;pi=f(np.pi)
    verts=[]
    for i in range(stacks+1):
        lat=f(-.06)+f((pi*f(.5)+f(.06))*f(i)/f(stacks))
        for j in range(slices+1):
            lon=f(f(2)*pi*f(j)/f(slices))
            verts.append([r*np.cos(lat)*np.cos(lon),r*np.sin(lat),r*np.cos(lat)*np.sin(lon)])
    a=np.arange((stacks+1)*(slices+1),dtype='i4').reshape(stacks+1,slices+1)[:-1,:-1].ravel()
    fcs=np.concatenate([np.column_stack([a,a+slices+1,a+slices+2]),np.column_stack([a,a+slices+2,a+1])])
    return image(cam,[(np.asarray(verts)+cam.eye,fcs)])


def visible_ground(floor,dome):
    # Both rasters use inverse camera depth. Larger samples pass the usual GEQUAL test.
    return (floor>0)&(floor>=dome)
