"""Compare raw GS readbacks before compression. Capture traffic invalidates timing."""
from base8 import SEVEN
from metrics7 import *
import hashlib
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def compare(work,name,control,windows):
    videos=[];poses=[];sources={}
    for arm in [control,'final']:
        file=work[0 if arm==control else 1]/'final'/name/'elf/H6.gs'
        folder=(SEVEN/'results' if arm==control else R)/'final'/name
        mp4=folder/(name+'.mp4')
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_frames','-of','json',mp4]))
        m,_,rows=read(folder)
        video=np.memmap(file,'u1','r').reshape(-1,448,448,4)
        assert len(probe['streams'])==1
        st=probe['streams'][0]
        assert st['width']==st['height']==448 and int(st['nb_frames'])==len(video)==m['frames']//2
        pose=np.array([[r[k] for k in ('x','z','yaw','pitch','eye')] for r in rows[m['prepare']::2]])
        sources[arm]=dict(raw=digest(file),mp4=digest(mp4),probe=st)
        videos.append(video);poses.append(pose)
    deltas=np.abs(poses[0]-poses[1]).max(axis=0).tolist()
    assert max(deltas[:4])<1e-6
    groups={}
    for label,(start,end) in windows.items():
        frames=[]
        for i in range((start+1)//2,(end+1)//2):
            a,b=[v[i,:,:,:3] for v in videos]
            sky=[np.all(img==[132,182,218],axis=-1)for img in (a,b)]
            top=[np.where((~s).any(0),(~s).argmax(0),448)for s in sky]
            # Count islands of sky with terrain above. The height field can
            # occlude far background. Check the matched difference as well.
            islands=[int((np.maximum.accumulate(~s,axis=0)&s).sum())for s in sky]
            frames.append(dict(step=2*i,rgb=float(np.abs(b.astype('i2')-a).mean()),
                different=int(np.any(a!=b,axis=-1).sum()),skyPixels=int(np.logical_xor(*sky).sum()),
                maxEdge=int(abs(top[1]-top[0]).max()),skyUnderTerrain=islands))
        groups[label]=dict(frames=frames,peakRGB=max(frames,key=lambda x:x['rgb']),meanRGB=statistics.mean(x['rgb']for x in frames),
            peakSky=max(frames,key=lambda x:x['skyPixels']),peakEdge=max(x['maxEdge']for x in frames),
            maxInterior=np.max([x['skyUnderTerrain']for x in frames],axis=0).tolist())
    return dict(sources=sources,maxPoseDeltaXZAnglesEye=deltas,groups=groups)
if __name__=='__main__':
    work=list(map(Path,sys.argv[1:3]))
    output=dict(flight=compare(work,'gsFlight','control',dict(outbound=(0,345),turn=(345,415),back=(415,650),descent=(650,700),land=(700,800))),
                restore=compare(work,'gsRestore','control',dict(pressure=(0,215),release=(215,245),after=(245,460))))
    prior=json.loads((SEVEN/'results/gs.json').read_bytes())
    for k,item in output.items():
        assert item['sources']['control']==prior[k]['sources']['final']
    save(R/'gs.json',output)
    lines=['# Paired GS captures','','Raw RGB differences in 8-bit channel values at the same logical step. Clear pixels use the exact GS sky colour. The edge column gives the largest vertical displacement of the top terrain pixel across all 448 columns. The last columns count sky pixels under terrain. Compare software GS readbacks at every available sample, before video compression. Recheck both control streams against the hashes from the stage 7 archive.']
    lines+=table('Matched frames','Route Window N Mean-RGB Peak-RGB Step Max-sky-XOR Edge-px Interior-before Interior-after')
    for name,v in output.items():
        for label,g in v['groups'].items():
            row(lines,name,label,len(g['frames']),g['meanRGB'],g['peakRGB']['rgb'],g['peakRGB']['step'],g['peakSky']['skyPixels'],g['peakEdge'],*g['maxInterior'])
    lines+=['','[Flight control](../../large-maps-7/results/final/gsFlight/gsFlight.mp4) · [Flight candidate](final/gsFlight/gsFlight.mp4) · [Restoration control](../../large-maps-7/results/final/gsRestore/gsRestore.mp4) · [Restoration candidate](final/gsRestore/gsRestore.mp4) · [Per-frame differences](gs.json)','','The videos sample every second logical step at 30000/1001 fps. Readback follows the flip. The EE waits for the transfer, so these captures are unsuitable for service, DVD or pacing measurements. Matching controls do not force identical page or morph state. A difference alone does not establish a visible defect.']
    for name,i,key in [('gsFlight',199,'turn'),('gsRestore',122,'restore')]:
        args=['ffmpeg','-v','error','-y']
        for root in work:args+=['-f','rawvideo','-pix_fmt','rgba','-s','448x448','-i',root/'final'/name/'elf/H6.gs']
        vf=rf'[0:v]select=eq(n\,{i})[a];[1:v]select=eq(n\,{i})[b];[a][b]hstack=inputs=2,format=rgb24'
        subprocess.run(args+['-filter_complex',vf,'-frames:v','1','-update','1',R/(key+'.png')],check=True)
    lines+=['','[Turn at 398](turn.png) | [Restoration at 244](restore.png). Left is stage 7. Right is stage 8. At the peak RGB difference, the downward view shows small changes in the texture pattern. The restoration pair shows the same ridge and foreground. The material repeats visibly in both. The two samples cannot rule out every temporal artifact.']
    write('GS.md',lines)
