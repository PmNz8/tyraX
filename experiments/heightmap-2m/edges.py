"""Check submitted patch edges including T junctions, after morphing."""
from analyze import *
from collections import defaultdict

def strips(mask):
    packets=[[]]
    for j in range(8):
        cols=[i for i in range(8) if not mask&(1<<(j//4*2+i//4))]
        if not cols:continue
        row=[9*z+i for i in range(min(cols),max(cols)+2) for z in [j,j+1]]
        a=packets[-1]
        if len(a)+2+len(row)>99:
            a.extend([a[-1]]*(99-len(a)));a=[];packets.append(a)
        if a:a.extend([a[-1],row[0]])
        a.extend(row)
    a.extend([a[-1]]*(-len(a)%3))
    faces=[]
    for a in packets:
        for i in range(len(a)-2):
            u,v,t=a[i:i+3]
            if len({u,v,t})<3:continue
            if i%2:u,v=v,u
            assert (v%9-u%9)*(t//9-u//9)-(t%9-u%9)*(v//9-u//9)==-1
            faces.append(sorted([u,v,t]))
    expected=mesh(np.array([0,0,0,0,mask]+[0]*91,dtype="<u4"))[1]
    assert sorted(faces)==sorted(map(sorted,expected.tolist()))
    return sum(map(len,packets))

def audit(path):
    h,r,m,cams,b=decode(path)
    off=h["offset"]+h["pixels"]
    n,lost=struct.unpack_from("<2I",b,off)
    data=np.frombuffer(b,"<u4",n*96,off+8).reshape(-1,96)
    assert not lost and not data[:,14].any()
    patterns=[strips(i) for i in range(15)]
    hm=np.fromfile(HERE/"inputs/HEIGHT.BIN",dtype="<f4").reshape(513,513)
    out={}
    sys.path.insert(0,str(w/"inputs/kit/offline/scripts"))
    from compare_cameras import Depth
    cam=Depth(w/"helpers")
    for f in np.unique(data[:,0]):
        edges=defaultdict(list)
        count=ordinary=mid=culled=suspect=0
        cam.set_camera(cams[f].astype(float))
        area=np.zeros((512,512),dtype="B")
        for p in data[data[:,0]==f]:
            _,l,x,z,mask=map(int,p[:5])
            if mask==16:
                span=8<<l
                low,high=map(float,p[12:14].view("<f4"))
                X,Z=x*span,z*span
                area[Z:Z+span,X:X+span]+=1
                culled+=1
                suspect+=int(cam.visible(np.array([2*X-512,low-.1,2*Z-512,2*(X+span)-512,high+.1,2*(Z+span)-512])))
                continue
            assert patterns[mask]==p[7]
            d=1<<l
            a,b0=x*8*d,z*8*d
            y=p[15:].view("<f4").reshape(9,9)
            if np.all(p[8:12]==1024):
                assert np.array_equal(y,hm[b0:b0+9*d:d,a:a+9*d:d])
                ordinary+=int(l==0)
            mid+=int(any(0<w<1024 for w in p[8:12]))
            for k in range(4):
                if mask&(1<<k):continue
                i,j=k%2*4,k//2*4
                X,Z=a+i*d,b0+j*d
                area[Z:Z+4*d,X:X+4*d]+=1
                for side in [0,4]:
                    for axis,line,start,v in [(0,Z+side*d,X,y[j+side,i:i+5]),(1,X+side*d,Z,y[j:j+5,i+side])]:
                        if line in (0,512):continue
                        for q in range(4*d):
                            t=q//d;u=q%d
                            ya,yb=map(float,v[t:t+2])
                            edges[axis,line,start+q].append((ya+(yb-ya)*u/d,ya+(yb-ya)*(u+1)/d))
            count+=int(p[7])
        assert area.min()==area.max()==1 and all(len(e)<=2 for e in edges.values())
        assert count==r[f]["records"]
        e=np.array([v for v in edges.values() if len(v)==2])
        err=abs(e[:,0]-e[:,1]).max(axis=1)
        out[int(f)]=dict(culled=culled,suspect=suspect,records=count,fullLOD0=ordinary,partial=mid,edges=len(err),max=float(err.max()),over1mm=int((err>.001).sum()))
    print(path,len(out),max(e["max"] for e in out.values()),sum(e["over1mm"] for e in out.values()),sum(e["fullLOD0"] for e in out.values()))
    write(path/"edges.json",json.dumps(out,indent=2))
if __name__=="__main__":
    w=Path(sys.argv[1]).resolve();setup(w)
    for label in sys.argv[2:]:
        for case in ["central","legacy"]:audit(w/"runs"/label/case)
