"""Plot measured whole-cut and queue histories over the original stop and restart."""
import argparse,csv,gzip,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
def rows(p):
    with gzip.open(p,'rt') as h:return list(csv.DictReader(h))
def produce(w):
    image=Image.new('RGB',(1080,585),'#f8fafc');d=ImageDraw.Draw(image)
    try:
        regular=ImageFont.truetype('arial.ttf',18);small=ImageFont.truetype('arial.ttf',15);title=ImageFont.truetype('arialbd.ttf',24)
    except OSError:regular=small=title=ImageFont.load_default()
    d.text((25,15),'A stationary view and the return to flight',font=title,fill='#171e2b')
    d.text((25,53),'Published leaves on the 40 m/s optical route. Each point is one guest frame.',font=regular,fill='#29394b')
    left,right=88,1040;begin,end=1320,2039
    x=lambda f:left+(right-left)*(f-begin)/(end-begin)
    src={'Q2':w/'baseline-witness','S1c':w/'check/S1c','S2b':w/'check/S2b','S3b':w/'check/S3b'}
    colors=['#b4473b','#67748a','#906306','#117667']
    for j,(k,path) in enumerate(src.items()):
        r=rows(path/'signatures.csv.gz')[begin:end+1];counts=[int(a['leaves']) for a in r]
        top=104+j*99;bottom=top+66
        lo=min(counts)-1;hi=max(counts)+1
        y=lambda val:bottom-(val-lo)/(hi-lo)*(bottom-top)
        d.rectangle((x(1800),top,x(1920),bottom),fill='#e2e8ef')
        d.line((left,bottom,right,bottom),fill='#99a6b5')
        d.line((x(1920),top,x(1920),bottom),fill='#3b5466',width=2)
        d.text((15,top+15),{'S1c':'S1','S2b':'S2','S3b':'S3'}.get(k,k),font=regular,fill=colors[j])
        d.text((55,top),str(hi),font=small,fill='#394858');d.text((55,bottom-10),str(lo),font=small,fill='#394858')
        d.line([(x(begin+i),y(val)) for i,val in enumerate(counts)],fill=colors[j],width=2)
    for f in (1320,1560,1800,1920,2039):d.text((x(f)-18,505),str(f),font=small,fill='#263646')
    d.text((left,545),'Gray band = final 120 held frames. Vertical line = movement resumes at frame 1920.',font=regular,fill='#344557')
    image.save(w/'stability.png')
    # Adapter-only refinement comparison on the same controls, before the final
    # service-slice change. Drop diagnostic access counters from the comparison.
    a=w/'scale/S2';b=w/'scale/measured-S2';pairs={}
    if a.exists() and b.exists():
        for path in a.glob('*.csv.gz'):
            aa=rows(path);bb=rows(b/path.name)
            columns=('frame','leaves','drawn','surface','slots','signature','publication')
            assert len(aa)==len(bb) and all(all(x[c]==y[c] for c in columns) for x,y in zip(aa,bb)),path
            pairs[path.name]=dict(identicalSurfaceFrames=len(aa),liveByteDifferences=sum(x['live']!=y['live'] for x,y in zip(aa,bb)),
                largestLiveByteDifference=max(abs(int(x['live'])-int(y['live'])) for x,y in zip(aa,bb)))
        (w/'scale/equivalent.json').write_text(json.dumps(dict(columnComparison=columns,identical=pairs),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('work',type=Path);produce(p.parse_args().work)
