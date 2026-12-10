"""Read the supplied low-poly .blend in background Blender, without scripts or saving."""
import bpy, sys, json, hashlib, math
from pathlib import Path
import numpy as np
assets,out=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
src=assets/'Arokh_PS2/Arokh_oryginal_PSX.blend'
other=assets/'Arokh_PS2/Arokh_PS2.blend'
def file(p):
    return {'path':p.relative_to(assets).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def openAsset(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    obj=next(o for o in sc.objects if o.type=='MESH' and o.find_armature()==rig)
    mesh=obj.data;mesh.calc_loop_triangles()
    info=dict(file(p),points=len(mesh.vertices),triangles=len(mesh.loop_triangles),bones=len(rig.data.bones),
              materials=[m.name for m in mesh.materials],uv=len(mesh.uv_layers),normals=len(mesh.vertex_normals),
              fps=sc.render.fps/sc.render.fps_base,actions=[a.name for a in bpy.data.actions],
              matrix=[list(row) for row in obj.matrix_world],origin=list(obj.location))
    return sc,rig,obj,info
out.mkdir(parents=True,exist_ok=True)
if other.exists():
    otherInfo=openAsset(other)[-1]
else:
    # Optional reference, inspected during selection. This file contributes
    # no geometry, textures, animation or bytes to the executable.
    otherInfo=json.loads((Path(__file__).parent/'results/assets.json').read_bytes())['comparison']
    print('Using recorded comparison metadata. No fresh inspection of the alternative model.')
sc,rig,obj,info=openAsset(src)
assert (info['points'],info['triangles'],info['bones'])==(287,568,50)
assert otherInfo['triangles']==2788 and otherInfo['bones']==71
mesh=obj.data;uv=mesh.uv_layers.active.data
corners=[]
for tri in mesh.loop_triangles:
    for point,corner in zip(tri.vertices,tri.loops):
        corners.append([point,tri.material_index,*uv[corner].uv])
textures=[]
for mat in mesh.materials:
    nodes=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    image=next(n.image for n in nodes if n.outputs['Color'].is_linked and 'bump' not in n.image.name)
    raw=image.packed_file.data
    (out/image.name).write_bytes(raw)
    textures.append(dict(name=image.name,size=list(image.size),sha256=hashlib.sha256(raw).hexdigest(),
                         bytes=len(raw),mode=mat.surface_render_method,channels=image.channels))
info.update(images=textures,blender=bpy.app.version_string)
deps=bpy.context.evaluated_depsgraph_get()
clips=[]
for name in ['Ready [545]','walk [554]','hover [541]','fly [535]']:
    action=bpy.data.actions[name];rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    assert action['petla_w_grze'] and not action['dodatkowa_z_innego_smoka']
    length=action['czas_sekundy'];start,end=action.frame_range
    curves=action.layers[0].strips[0].channelbag(action.slots[0]).fcurves
    times=sorted({round(k.co.x,5) for c in curves for k in c.keyframe_points})
    frames=[];roots=[]
    for f in times:
        sc.frame_set(math.floor(f),subframe=f-math.floor(f))
        dep=obj.evaluated_get(deps)
        v=np.empty(3*info['points'],'f4')
        dep.data.vertices.foreach_get('co',v)
        root=np.array(rig.evaluated_get(deps).pose.bones['Dragon'].head[:])
        roots.append(root);frames.append(v.reshape(-1,3))
    v=np.array(frames);roots=np.array(roots)
    assert np.isfinite(v).all() and np.isfinite(roots).all()
    # Local Y is up and -Z is forward. Remove root travel, retaining the original rest offset.
    v-=((roots-roots[0])*[1,0,1])[:,None,:]
    np.save(out/(str(action['oryginalne_id'])+'.npy'),v)
    jumps=np.linalg.norm(np.diff(v,axis=0),axis=-1).max(1)
    clip=dict(action=name,id=action['oryginalne_id'],range=[start,end],duration=length,loop=True,
              times=[(t-start)/info['fps'] for t in times],tracks=len(curves),
              interpolation=sorted({k.interpolation for c in curves for k in c.keyframe_points}),
              rootRange=[roots.min(0).tolist(),roots.max(0).tolist()],travel=(roots[-1]-roots[0]).tolist(),
              bounds=[v.min((0,1)).tolist(),v.max((0,1)).tolist()],peakMotion=float(jumps.max()),
              seam=float(np.linalg.norm(v[-1]-v[0],axis=1).max()),bytes=v.nbytes)
    print('POSE',name,'frames',len(v),'length',length,'first/last',clip['times'][0],clip['times'][-1],
          'root',clip['travel'],'bounds',clip['bounds'],'seam/peak',clip['seam'],clip['peakMotion'],flush=True)
    clips.append(clip)
(out/'corners.json').write_text(json.dumps(corners))
(out/'sample.json').write_bytes((json.dumps(dict(player=info,comparison=otherInfo,clips=clips),indent=2)+'\n').encode())
