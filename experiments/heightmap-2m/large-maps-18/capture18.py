"""Reproject the same textured meshes into alpha cutouts for the PS2."""
import math,random
import numpy as np
from PIL import Image,ImageDraw

def capture(shape,texture,size,yaw):
    # Orthographic, looking slightly down into the crown. Each source
    # cutout contributes depth only where the corresponding leaf exists.
    p,uv,light,norm=shape
    right=p[:,0]*math.cos(yaw)-p[:,2]*math.sin(yaw)
    depth=p[:,2]*math.cos(yaw)+p[:,0]*math.sin(yaw)
    y=p[:,1]+depth*(.22 if texture.shape[0]==256 else .105)
    n=size*4
    x0,x1=right.min(),right.max()
    y0,y1=y.min(),y.max()
    sx=(x1-x0)/(size-3)
    sy=(y1-y0)/(size-3)
    x0-=sx*1.5;x1+=sx*1.5
    y0-=sy*1.5;y1+=sy*1.5
    x=(right-x0)*(n/(x1-x0))
    y=(y1-y)*(n/(y1-y0))
    colour=np.zeros((n,n,4),dtype='u1')
    z=np.full((n,n),np.inf)
    d=texture.shape[0]
    light=light+norm[:,1]*.45
    for k in range(0,len(p),3):
        part=slice(k,k+3)
        xx=x[part];yy=y[part]
        l,r=int(xx.min()),int(xx.max())+1
        t,b=int(yy.min()),int(yy.max())+1
        u,v=np.meshgrid(np.arange(l,r)+.5-xx[0],np.arange(t,b)+.5-yy[0])
        ax,bx=xx[1:]-xx[0];ay,by=yy[1:]-yy[0]
        det=ax*by-bx*ay
        if abs(det)<.00001:continue
        a=(u*by-v*bx)/det;c=(v*ax-u*ay)/det
        j,i=np.nonzero((a>=0)&(c>=0)&(a+c<=1))
        if not len(i):continue
        w=np.array([1-a[j,i]-c[j,i],a[j,i],c[j,i]]).T
        ix,iy=np.clip((w@uv[part]*d).astype(int).T,0,d-1)
        rgb=texture[iy,ix]
        dz=w@depth[part]
        xx=l+i;yy=t+j
        keep=(rgb[:,3]>=104)&(dz<z[yy,xx])
        if not keep.any():continue
        xk=xx[keep];yk=yy[keep]
        z[yk,xk]=dz[keep]
        colour[yk,xk,:3]=np.clip(rgb[keep,:3]*(w[keep]@light[part])[:,None],0,255)
        colour[yk,xk,3]=255
    return Image.fromarray(colour).resize((size,size),Image.Resampling.BOX),(x0,y0,x1,y1)

def herbs(i,size):
    rng=random.Random(231+i);r=rng.uniform
    n=size*5
    a=Image.new('RGBA',(n,n))
    draw=ImageDraw.Draw(a)
    for k in range(48):
        x=r(.14,.86)
        tipx=min(.955,max(.045,x+r(-.175,.175)))
        y=r(.13,.74)+.35*abs(x-.5)
        width=r(.012,.036)
        level=r(.59,1.31)
        rgb=(104,153,58) if i!=25 else (170,143,69)
        shade=tuple(int(c*level) for c in rgb)
        draw.polygon([((x-width)*n,.96*n),(tipx*n,y*n),((x+width)*n,.96*n)],fill=shade)
        if i==24 and not k%2:
            draw.ellipse(((tipx-.048)*n,(y-.054)*n,(tipx+.048)*n,(y+.054)*n),
                         fill=rng.choice(((255,208,135),(250,180,212),(255,237,203))))
        elif i==25 and k%3==0:
            draw.line((tipx*n,y*n,tipx*n,(y-.085)*n),(231,194,122),5)
    scale=(1.61,1.34,1.26)[i-23]
    return a.resize((size,size),Image.Resampling.BOX),(-scale/2,-.12,scale/2,(.60,.67,.92)[i-23])

def wild(i,size):
    # Three botanical silhouettes instead of an even strip of cut stems.
    # Their expanded horizontal extents are also used by the road audit.
    rng=random.Random(3107+i);r=rng.uniform
    n=size*8
    out=Image.new('RGBA',(n,n))
    draw=ImageDraw.Draw(out)
    def pt(x,y):return round(n*x),round(n*y)
    def colour(c,t):return tuple(min(255,round(v*t))for v in c)
    def dot(x,y,d,c):
        draw.ellipse([pt(x-d,y-d),pt(x+d,y+d)],fill=c)
    straw=i==25
    for j in range(5):
        cx=(.23,.66,.48,.76,.35)[j]
        cy=r(.86,.95)
        height=(.56,.84,.68,.44,.49)[j]
        for k in range(12):
            dx=r(-.16,.19);x=cx+dx*.53
            spread=r(.011,.026)
            y=cy-r(.38,.96)*height
            tip=min(.964,max(.036,x+dx+r(-.06,.04)))
            mid=.62*x+.38*tip
            my=y+(cy-y)*.40
            light=r(.66,1.30)
            palette=((137,164,54),(156,161,63),(85,126,42)) if not straw else ((188,139,61),(183,157,86))
            c=colour(rng.choice(palette),light)
            draw.polygon([pt(x-spread,cy),pt(mid-spread,my),pt(tip,y),
                          pt(mid+spread*.33,my),pt(x+spread,cy)],fill=c)
            if not k%3:
                draw.line([pt(x,cy),pt(mid,my),pt(tip,y)],colour(c,1.25),3)
            if i==24 and not k%4:
                petal=rng.choice(((255,223,150),(250,172,212),(255,237,221)))
                for a in range(5):
                    dot(tip+.031*math.cos(1.2566*a),y+.034*math.sin(1.2566*a),.026,petal)
                dot(tip,y,.023,(255,169,48))
            if straw and not k%3:
                draw.polygon([pt(tip-.016,y+.035),pt(tip+.028,y-.080),
                              pt(tip+.020,y+.028)],fill=(246,200,119))
    pic=np.array(out.resize((size,size),Image.Resampling.BOX))
    gain=np.linspace(1.08,.61,size)
    pic[:,:,:3]=np.clip(pic[:,:,:3]*gain[:,None,None],0,255)
    w=(1.03,.86,.88)[i-23]
    return Image.fromarray(pic),(-w,-.18,w,(.91,.96,1.12)[i-23])

def group(cards,species,variant):
    # Stored in 64 by 32 pixels, but with a metric aspect ratio per group.
    rng=random.Random(509+variant+species*31);r=rng.uniform
    n=((1,2,3,5) if species>=4 else (1,3,6,13))[variant]
    sources=((2,3,2,1),(4,5,4,4),(1,1,3,2),(6,6,6,6),(20,19,20,19),(19,20,19,19))[species]
    extent=((0,6,9,13) if species>=4 else (0,11,22,32))[variant]
    span=extent+(14 if species in (1,4) else 10)
    bottom=(-7 if species>=4 else -4.25)
    top=(23,20,23,16,15,17)[species]
    m=4
    out=Image.new('RGBA',(64*m,32*m))
    for k in range(n):
        tile,(x0,y0,x1,y1)=cards[rng.choice(sources) if n>1 else sources[0]]
        scale=r(.76,1.21) if n>1 else 1
        # A strip of equal-height crowns reads as a rail in flight.
        row=(k*7)%n if n!=7 else (k*3)%n
        x=0 if n==1 else (row/(n-1)-.5)*extent+r(-1.45,1.45)
        y=(.5-k/max(1,n-1))*min(8,n*.67)+r(-1.15,1.15) if n>1 else 0
        if species>=4:y=min(y,.5)-.55
        if rng.randrange(2):tile=tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT);x0,x1=-x1,-x0
        l=round((.5+(x+x0*scale)/span)*out.width)
        t=round((top-y-y1*scale)/(top-bottom)*out.height)
        width=round((x1-x0)*scale/span*out.width)
        height=round((y1-y0)*scale/(top-bottom)*out.height)
        part=np.array(tile.resize((width,height),Image.Resampling.BILINEAR))
        part[:,:,:3]=np.clip(part[:,:,:3]*(r(.83,1.16) if n>1 else 1),0,255)
        out.alpha_composite(Image.fromarray(part),(l,t))
    return out.resize((64,32),Image.Resampling.BOX),(-span*.5,bottom,span*.5,top)

def layered(cards,species,variant):
    # A shallow front row and an uneven back row. At 1 km a single trunk
    # falls below half a pixel. Break up the long light slit beneath it.
    if species>=4 or variant==0:return group(cards,species,variant)
    rng=random.Random(40819+variant*19+species*71);r=rng.uniform
    n=(1,3,8,19)[variant]
    span=(12,23,33,45)[variant];low=-5.5;hi=25.
    options=((1,2,2,3,5),(5,4,4,2,5,4),(1,1,1,2,3),(6,6,6,1))[species]
    size=6
    out=Image.new('RGBA',(64*size,32*size))
    for k in range(n):
        xx=r(-.5,.5)*(span-11)
        if k<min(n-1,4):
            xx=((k+.5)/min(n-1,4)-.5)*(span-9)
        tile,(x0,y0,x1,y1)=cards[rng.choice(options)]
        far=1.-k/max(1,n-1)
        scale=r(.85,1.3)*(1.08 if k==1 else 1.)
        if rng.randrange(2):tile=tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT);x0,x1=-x1,-x0
        yy=far*(2.5+variant*1.95)-4.5+r(-1.6,1.6)
        top=yy+scale*y1
        if top>hi-1:yy-=top-hi+1
        l=round((.5+(xx+x0*scale)/span)*out.width)
        t=round((hi-yy-y1*scale)/(hi-low)*out.height)
        width=round((x1-x0)*scale/span*out.width)
        height=round((y1-y0)*scale/(hi-low)*out.height)
        part=np.array(tile.resize((width,height),Image.Resampling.BILINEAR))
        gradient=(r(.86,1.14)*np.linspace(1.09,.74,height))[:,None,None]
        part[:,:,:3]=np.clip(part[:,:,:3]*gradient,0,255)
        out.alpha_composite(Image.fromarray(part),(l,t))
    return out.resize((64,32),Image.Resampling.BOX),(-span*.5,low,span*.5,hi)

def sheet(shapes,raw,out,layers=False,mip=False,wood=False,grass=False):
    def soft_tree(src,n,power):
        leaf=np.array(src.resize((n,n),Image.Resampling.BOX))
        alpha=leaf[:,:,3].astype(float)/255.
        leaf[:,:,3]=np.rint(255*alpha**power)
        return Image.fromarray(leaf)
    dst=Image.new('RGBA',(512,256))
    for i in [1,2]:
        dst.paste(Image.fromarray(raw[i]).resize((128,128),Image.Resampling.LANCZOS),(0,(i-1)*128))
    cards={}
    coords=[(0.,)*8]
    def place(x,y,card):
        a,bounds=card
        w,h=a.size
        dst.paste(a,(x,y))
        coords.append(((x+.5)/512,(y+.5)/256,(x+w-.5)/512,(y+h-.5)/256,*bounds))
    for i in range(1,26):
        if i<=7:
            u=i-1
            x,y,n=128+64*(u%4),64*(u//4),64
        elif i<=11:
            u=i-8
            x,y,n=320+32*(u%2),64+32*(u//2),32
        else:
            u=i-12
            x,y,n=384+32*(u%4),32*(u//4),32
        if i>=23:card=(wild if grass else herbs)(i,n)
        else:
            angle=.23 if i in (3,13) else .92 if i in (20,21) else .62
            card=capture(shapes[i,0],raw[1 if 14<=i<=21 else 0],n,angle)
        cards[i]=card
        place(x,y,card)
    render=layered if layers else group
    stands=[render(cards,k,v) for k in range(6) for v in range(4)]
    def reduced(index,w,h):
        # The GS filters texel neighbours. Pre-integrate the larger footprint
        # of a stand for each optical level and keep fractional coverage.
        tile,box=stands[index]
        rgba=np.array(tile.resize((w,h),Image.Resampling.BOX))
        alpha=rgba[:,:,3].astype(float)/255
        rgba[:,:,3]=np.rint(255*alpha**(.88 if h==24 else .76 if h==16 else .70))
        return Image.fromarray(rgba),box
    for i,card in enumerate(stands):
        if mip:place(128+48*(i%8),128+(i//8)*24,reduced(i,48,24))
        else:place(128+(i//4)*64,128+(i%4)*32,card)
    # The last two 32 px cells carry actual overhead foliage, avoiding
    # edge-on stems when looking steeply down past the actor.
    for j,i in enumerate((2,4)):
        p,uv,light,normal=shapes[i,0]
        top=p[:,[0,2,1]].copy()
        top[:,2]*=-1
        face,extent=capture((top,uv,light,normal),raw[0],32,0)
        if wood:face=soft_tree(face,24,.82).resize((32,32),Image.Resampling.BILINEAR)
        place(448+j*32,96,(face,extent))
    if mip:
        # Keep the first 52 indices stable, including the overhead pair.
        for i in range(24):place(128+(i%12)*32,200+(i//12)*16,reduced(i,32,16))
        if wood:
            for i in range(24):place(128+(i%12)*16,232+(i//12)*12,reduced(i,16,12))
            for i in range(7):
                pict,ext=cards[1+i]
                place(320+i*24,232,(soft_tree(pict,24,.60),ext))
        else:
            for i in range(24):place(128+(i%16)*24,232+(i//16)*12,reduced(i,24,12))
    dst.save(out/'projection.png')
    return np.array(dst),coords
