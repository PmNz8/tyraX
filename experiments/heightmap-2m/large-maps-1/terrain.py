"""Run the pinned Hesiod project loader on Qt's offscreen platform."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time
import numpy as np
import OpenEXR,psutil
HERE=Path(__file__).resolve().parent
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,v):
    Path(p).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
def attr(label,typ,name,value,**kw):
    return dict(label=label,type=typ,type_string=name,value=value,**kw)
def graph(path,probe=False,side=513):
    def span(a,b):return attr('Range',11,'Value range',[a,b],is_active=True)
    if probe:
        nodes=[dict(label='Slope',angle=attr('Angle',6,'Float',30.),post_remap=span(-.5,1.5))]
    else:
        nodes=[dict(label='NoiseRidged',kw=attr('Spatial Frequency',17,'Wavenumber',[6.,9.],link_xy=False),
                    seed=attr('Seed',12,'Random seed number',42193),octaves=attr('Octaves',10,'Integer',10),
                    persistence=attr('Persistence',6,'Float',.46),lacunarity=attr('Lacunarity',6,'Float',2.08),
                    weight=attr('Weight',6,'Float',.65),k_smoothing=attr('k_smoothing',6,'Float',.13),
                    post_remap=span(0.,1.)),dict(label='Clamp',clamp=span(.235,1.))]
    nodes.append(dict(label='ExportHeightmap',fname=attr('Filename',5,'Filename',path.as_posix(),filter='*',for_saving=True),
        format=attr('File Format',4,'Enumeration',3,choice='exr (32 bit), Preserve absolute values'),
        auto_export=attr('Auto Export',0,'Bool',True)))
    links=[];ui=[];edges=[]
    for i,n in enumerate(nodes):
        n['id']=str(i+1)
        ui.append({'id':n['id'],'caption':n['label'],'is_widget_visible':True,'scene_position.x':i*390.,'scene_position.y':0.})
        if i:
            links.append(dict(node_id_from=str(i),node_id_to=n['id'],port_id_from='output',port_id_to='input'))
            edges.append(dict(node_out_id=str(i),node_in_id=n['id'],port_out_id='output',port_in_id='input',link_type=2))
    cfg={'shape.x':side,'shape.y':side,'tiling.x':1,'tiling.y':1,'overlap':0.0}
    g=dict(id='graph',id_count=len(nodes)+1,links=links,nodes=nodes,origin=[0.,0.],rotation_angle=0.,
           size=[1.,1.],model_config=dict(cfg,hmap_transform_mode_cpu=0,hmap_transform_mode_gpu=2))
    view=dict(id='graph',links=edges,nodes=ui,comments=[],groups=[],current_link_type=2)
    return {'Hesiod version':'v0.6.0','comment':'H2 regional terrain study',
        'bake_config':dict(force_auto_export=True,force_distributed=False,nvariants=0,rename_export_files=False,resolution=side),
        'graph_manager':dict(graph_nodes=dict(graph=g),graph_order=['graph'],
        id_count=0,export_param=dict(cfg,export_path='',ids=[])),
        'graph_manager_widget':dict(frames=dict(graph=dict(current_bg_tag='NONE'))),
        'graph_tabs_widget':dict(graph_node_widgets=dict(graph=view))}
def run(home,out,kind):
    out.mkdir(exist_ok=True,parents=True)
    n={'probe':65,'preview':1025,'world':16385}[kind]
    exr=out/(kind+'.exr')
    assert not exr.exists(),exr
    g=out/(kind+'.hsd')
    save(g,graph(exr,kind=='probe',n))
    exe=home/'hesiod.exe'
    args=[str(exe),'-f',str(g)]
    plugin=out.parent/'qt/platforms/qoffscreen.dll'
    assert plugin.exists() and (home/'portable.flag').exists()
    env=dict(os.environ,OPENCV_IO_ENABLE_OPENEXR='1',OMP_NUM_THREADS='6',
             QT_QPA_PLATFORM='offscreen',QT_QPA_PLATFORM_PLUGIN_PATH=str(plugin.parent))
    start=time.perf_counter();peak=0
    with (out/(kind+'.log')).open('wb') as f:
        p=subprocess.Popen(args,cwd=home,stdout=f,stderr=subprocess.STDOUT,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        proc=psutil.Process(p.pid)
        finished=False
        while p.poll() is None:
            try:peak=max(peak,proc.memory_info().rss)
            except psutil.NoSuchProcess:break
            if exr.exists() and exr.stat().st_size>100 and time.time()-exr.stat().st_mtime>2:
                # The project loader enters Qt's event loop. Wait for the writer to close.
                if not any(Path(o.path)==exr for o in proc.open_files()):
                    finished=True
                    p.terminate()
                    break
            if time.perf_counter()-start>(1200 if kind=='world' else 40):
                p.terminate()
                break
            time.sleep(.1)
        ret=p.wait()
    meta=dict(exe=sha(exe),version=(home/'data/git_version.txt').read_text().strip(),requested=n,
        elapsed=time.perf_counter()-start,peakRSS=peak,exit=ret,stoppedAfterExport=finished,qtPlugin=sha(plugin))
    print(meta,flush=True)
    assert (ret==0 or finished) and exr.exists()
    with OpenEXR.File(str(exr),separate_channels=True) as f:
        print(f.channels().keys(),f.header()['dataWindow'])
        channel,=f.channels().values()
        a=channel.pixels
        assert a.shape==(n,n) and a.dtype==np.float32
        meta.update(channel=channel.name,dtype=a.dtype.str,shape=list(a.shape),minimum=float(a.min()),maximum=float(a.max()),
            corners=a[::n-1,::n-1].tolist(),exrSHA=sha(exr),fractionAtFloor=float((a==a.min()).mean()))
        print(meta,flush=True)
        if kind!='world':print(np.percentile(a,[1,5,10,25,50,75,90,95,99]))
        if kind=='world':
            assert np.isfinite(a).all() and not (out/'H2-32768.f32').exists()
            a-=np.float32(.235)
            a*=np.float32(1100.)
            a.astype('<f4',copy=False).tofile(out/'H2-32768.f32')
    save(out/(kind+'.json'),meta)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3])
