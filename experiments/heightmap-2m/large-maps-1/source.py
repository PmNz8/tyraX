"""Check the exact native channel, affine probe, four borders and canonical metre file."""
from terrain import *
from PIL import Image,ImageDraw
import shutil,re
def inspect(root,out):
    out.mkdir(exist_ok=True,parents=True)
    master=root/'H2-32768.f32'
    n=16385
    assert master.stat().st_size==n*n*4
    a=np.memmap(master,dtype='<f4',mode='r',shape=(n,n))
    with OpenEXR.File(str(root/'probe.exr'),separate_channels=True) as f:
        p=f.channels()['Y'].pixels
        assert p.dtype==np.float32 and p.shape==(65,65)
        z,x=np.indices(p.shape)
        target=-.5+2*(np.sqrt(3)*x+z)/(64*(1+np.sqrt(3)))
        err=float(abs(p-target).max())
        assert err<1e-6 and np.all(np.diff(p,axis=0)>0) and np.all(np.diff(p,axis=1)>0)
    with OpenEXR.File(str(root/'world.exr'),separate_channels=True) as f:
        raw=f.channels()['Y'].pixels
        assert raw.shape==a.shape and raw.dtype==a.dtype
        for z in range(0,n,128):
            b=a[z:z+128]
            assert np.isfinite(b).all() and np.array_equal(b,(raw[z:z+128]-np.float32(.235))*np.float32(1100))
    def border(b):
        return dict(sha256=hashlib.sha256(b.tobytes()).hexdigest(),min=float(b.min()),max=float(b.max()),count=b.size)
    point=lambda x,z:dict(i=x,j=z,X=2*x-16384,Z=2*z-16384,Y=float(a[z,x]))
    points=[point(x,z) for z in (0,8192,n-1) for x in (0,8192,n-1)]+[point(8193,8192),point(8192,8193)]
    assert points[9]['X']-points[4]['X']==points[10]['Z']-points[4]['Z']==2
    checks=dict(filename=master.name,sha256=sha(master),bytes=master.stat().st_size,width=n,height=n,
        samples=a.size,format='FP32 little-endian metres, no header or padding',origin=[-16384,-16384],last=[16384,16384],
        step=[2,2],axes=['rows +Z','columns +X'],transform='float32((Y - 0.235f) * 1100.0f)',finite=True,
        minimum=float(a.min()),maximum=float(a.max()),fractionFlat=float(np.count_nonzero(a==0)/a.size),
        probePlaneMaxError=err,anchors=points,borders={k:border(b) for k,b in zip(['top','bottom','left','right'],[a[0],a[-1],a[:,0],a[:,-1]])},
        hesiod='0.6.0 Windows',commit='c9877dd2dbeadcf8999e9a13a194ea5fb3e8e9d6',
        highmap='4fb63ae6ccd793b6e1e3bfa86a2c1a124c7a43dd',seed=42193,tiling=[1,1],overlap=0,
        backend='CoherentNoise / Ridged CPU, Clamp CPU, native EXR Y. OpenCL initialized on Intel UHD 730.',
        hostVerificationPeakRSS=psutil.Process().memory_info().peak_wset)
    save(out/'master.json',checks)
    for k in ['probe','preview','world']:
        shutil.copyfile(root/(k+'.json'),out/(k+'.json'))
        save(out/(k+'.hsd'),graph(Path(k+'.exr'),k=='probe',{'probe':65,'preview':1025,'world':16385}[k]))
    for k in ['probe','preview','world','native-batch']:
        if k=='native-batch' and not (root/(k+'.log')).exists():continue
        s=(root/(k+'.log')).read_text(encoding='utf-8',errors='replace')
        s=re.sub(r'(?i)C:[/\\]Users[/\\][^/\\\n]+',r'%USERPROFILE%',s)
        s=re.sub(r'(?i)F:[/\\]CD[/\\]PS2_ALT[/\\]LargeMap-1',r'$WORK',s)
        (out/(k+'.log.txt')).write_text('\n'.join(line.rstrip() for line in s.splitlines())+'\n',encoding='utf-8',newline='\n')
    shutil.copyfile(root/'probe.exr',out/'probe.exr')
    def image(a,name):
        h=np.array(a,dtype='f4')
        z,x=np.gradient(h)
        sun=np.clip((.78+.011*x+.016*z)/np.sqrt(1+(x/32)**2+(z/32)**2),.32,1.15)
        palette=np.array([[30,80,89],[67,128,95],[148,172,111],[222,193,140],[155,132,113],[250,248,240]])
        rgb=np.stack([np.interp(h,[0,15,155,345,520,840],col) for col in palette.T],-1)
        Image.fromarray(np.clip(rgb*sun[...,None],0,255).astype('u1')).save(out/name)
    image(a[::16,::16],'master.png')
    with OpenEXR.File(str(root/'preview.exr'),separate_channels=True) as f:
        image((f.channels()['Y'].pixels-.235)*1100,'preview.png')
    print(checks['sha256'],checks['minimum'],checks['maximum'],checks['fractionFlat'],err)
if __name__=='__main__':inspect(Path(sys.argv[1]),Path(sys.argv[2]))
