"""Static scientific figures drawn directly from the raw time series."""
from reduce3 import *
from film import Image,ImageDraw,text
PAPER='#fafaf7';DARK='#152c3a';MUTED='#536b79';LINE='#d2dddf'
BLUE='#2166ac';GREEN='#008678';AMBER='#c55d27';VIOLET='#684998'
def sheet(title,sub,h=850):
    im=Image.new('RGB',(1400,h),PAPER);d=ImageDraw.Draw(im)
    text(d,52,32,title,32,DARK,True);text(d,54,84,sub,20,MUTED)
    return im,d
def plot(d,rect,lines,xt,yt,title,limit=None):
    x,y,w,h=rect
    lo,hi=xt[0],xt[-1];a,b=yt[0],yt[-1]
    X=lambda f:x+(f-lo)*w/(hi-lo);Y=lambda v:y+(b-v)*h/(b-a)
    text(d,x,y-37,title,20,DARK,True)
    for k in yt:
        d.line((x,Y(k),x+w,Y(k)),fill=LINE,width=1)
        text(d,x-14,Y(k),f'{k:g}',16,MUTED,False,'rm')
    for f in xt:
        text(d,X(f),y+h+11,str(f),16,MUTED,False,'mt')
        d.line((X(f),y+h,X(f),y+h+4),fill=MUTED,width=1)
    if limit is not None:
        for i in range(0,w,12):d.line((x+i,Y(limit),x+i+6,Y(limit)),fill=DARK,width=2)
    for arr,c in lines:
        d.line([(X(i),Y(np.clip(arr[i],a,b))) for i in range(lo,hi+1)],fill=c,width=3)
def legend(d,entries,y):
    for i,(name,col) in enumerate(entries):
        x=90+405*i
        d.line((x,y+11,x+42,y+11),fill=col,width=5)
        text(d,x+55,y,name,19,DARK)
def charts(out):
    dst=out/'figures';dst.mkdir(exist_ok=True)
    data=read(out/'metrics.json.gz')
    im,d=sheet('01    /    Deadline at frame 270','Turn after restart   ·   identical camera and page arrivals   ·   48 × 48 rays',850)
    legend(d,[('Trial M1',GREEN),('Trial M2 even',BLUE),('Trial M2 odd',AMBER)],131)
    curves=[(pull(out,k,'turn')['trace'],col) for k,col in [('F1',GREEN),('F20',BLUE),('F21',AMBER)]]
    for j,key in enumerate(('ratio','blendVertices')):
        box=(100,221+300*j,1200,211)
        plot(d,box,[(np.array(t[key])*(100 if j==0 else .001),col)for t,col in curves],
             list(range(240,301,10)),[80,85,90,95,100] if not j else [0,1,2,3,4,5],
             'Accepted reference hits   /   %' if not j else 'Height writes   /   thousands',95 if not j else None)
        d.line((700,box[1],700,box[1]+box[3]),fill=DARK,width=2)
    text(d,92,789,'Vertical marker   +30 ticks   ·   dashed line   95%   ·   horizontal axis   display frame',19,MUTED)
    im.save(dst/'deadline.png')
    im,d=sheet('02    /    Motion near the camera','Maximum absolute change in height at visible world positions within 32 m   ·   144 × 144 rays',850)
    legend(d,[('Belt M1',GREEN),('Belt M2 even',BLUE),('Belt M2 odd',AMBER)],131)
    for j,(rt,ticks,yt) in enumerate([('walk',list(range(0,64,7)),[0,.15,.3,.45,.6]),('arc',list(range(0,120,17)),[0,.3,.6,.9,1.2])]):
        source=read(out/'film'/(rt+'.json.gz'))['cases']
        plot(d,(100,221+300*j,1200,211),[(source[k]['trace']['closeMax'],color)for k,color in
             [('B1',GREEN),('B20',BLUE),('B21',AMBER)]],ticks,yt,
             ('Walk' if not j else 'Pitch and reversal')+'   /   metres')
    text(d,92,789,'Each point is a displayed frame. A zero also occurs when no matched close sample moved.',19,MUTED)
    im.save(dst/'motion.png')
    im,d=sheet('03    /    Geometry work and end-to-end time','Turn, ridge and descent   ·   three sequential runs after warm-up   ·   host measurements',795)
    bench=read(out/'latency.json.gz')['data']
    for j,(name,extract,unit) in enumerate([
        ('Mean writes per tick',lambda a:sum(data['cases'][spool(a,variant(a,r))]['metrics']['blendVertices'][1] for r in P['timing']['routes'])/3993,''),
        ('Mean host time',lambda a:bench[a]['all']['stages']['hostNs'][2],' ms'),
        ('P99 host time',lambda a:bench[a]['all']['stages']['hostNs'][5],' ms')]):
        x=136+424*j;y=175
        text(d,x,y-37,name,20,DARK,True)
        values=[extract(a)for a in ARMS];peak=max(values)
        for i,(value,a) in enumerate(zip(values,ARMS)):
            yy=y+i*80+(30 if i>=3 else 0)
            if not j:text(d,52,yy+11,a,21,DARK,True)
            w=245*value/peak
            d.rectangle((x,yy,x+245,yy+43),fill='#e8eeed')
            d.rectangle((x,yy,x+w,yy+43),fill=(GREEN,BLUE,AMBER)[i%3])
            text(d,x+256,yy+11,(f'{value:,.0f}' if not j else f'{value:.3f}')+unit,18,DARK)
    text(d,52,722,'B   original belt     /     F   joint trial     /     1   full rate     /     20   even     /     21   odd',20,MUTED)
    im.save(dst/'work.png')
if __name__=='__main__':charts(Path(sys.argv[1]))
