"""Build the Lark sound library from the CC0 takes listed in AUDIO.md.

Only for sound design. Retail builds copy the already mastered bank.
"""
import argparse
from functools import lru_cache
from pathlib import Path
import math
import subprocess
import numpy as np
from scipy import signal
from adpcm23 import Bank


SR = 48000
TAU = np.pi*2
rng = np.random.default_rng(23)
bank = Bank()


def n(t):
    return int(round(t*SR))


def clock(t):
    return np.arange(n(t))/SR


def level(x, rms=1.):
    return x*(rms/(np.sqrt(np.mean(x*x))+1e-12))


def shape(x, hp=0, lp=0, poles=3):
    for cutoff,kind in ((hp,"highpass"),(lp,"lowpass")):
        if cutoff:
            sos=signal.butter(poles,cutoff,btype=kind,fs=SR,output="sos")
            x=signal.sosfilt(sos,x)
    return x


def noise(t, hp, lp):
    return level(shape(rng.normal(size=len(t)),hp,lp))


def envelope(t, *knots):
    return np.interp(t,knots[::2],knots[1::2])


def fade(x, attack, release):
    m,nr = min(len(x),n(attack)),min(len(x),n(release))
    x=x.copy()
    if m:
        x[:m]*=np.sin(np.linspace(0,np.pi/2,m))**2
    if nr:
        x[-nr:]*=np.cos(np.linspace(0,np.pi/2,nr))**2
    return x


@lru_cache(maxsize=3)
def read(id):
    # All selected excerpts fit within the first minute.
    path=args.takes/f"{id}.mp3"
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-t","60",
                                 "-ar",str(SR),"-ac","2","-f","f32le","-"])
    return np.frombuffer(raw,"<f4").reshape(-1,2).astype(float)


def take(id, start, dur, speed=1., ch=None):
    a=read(id)
    pos=start*SR+speed*np.arange(n(dur))
    if pos[0]<0 or pos[-1]>=len(a):
        raise ValueError((id,start,dur,speed,len(a)/SR))
    i=pos.astype(int)
    f=pos-i
    y=a[i]*(1-f[:,None])+a[np.minimum(i+1,len(a)-1)]*f[:,None]
    return y.mean(1) if ch is None else y[:,ch]


def lay(x, at, y, gain=1):
    i=n(at)
    m=min(len(x)-i,len(y))
    if m>0:
        x[i:i+m]+=gain*y[:m]


def cloud(x, delay=.036, length=.38, amount=.18):
    # Offline early reflections and a band-limited diffuse tail.
    t=clock(length)
    ir=shape(rng.normal(size=len(t)),140,4100)*np.exp(-5*t/length)
    ir/=np.linalg.norm(ir)
    out=np.pad(x,(0,len(t)))
    lay(out,delay,signal.fftconvolve(x,ir),amount)
    return out


def send(name, x, rate=24000, attack=.005, release=.055, echo=0, seam=0,
         crest=3.9):
    if echo:
        x=cloud(x,length=echo,amount=.22)
    x=shape(x,33,min(13500,.47*rate))
    d=math.gcd(rate,SR)
    x=signal.resample_poly(x,rate//d,SR//d)
    if seam:
        # Wrap to a block boundary through a constant power crossfade.
        m=(len(x)-round(rate*seam))//28*28
        k=len(x)-m
        angle=np.linspace(0,np.pi/2,k)
        x=np.r_[x[:k]*np.sin(angle)+x[-k:]*np.cos(angle),x[k:m]]
    else:
        x=fade(x,attack*rate/SR,release*rate/SR)
    # Peak-normalize after mild soft saturation. This also keeps layers
    # with a loud, isolated crack from disappearing on a small speaker.
    x=np.tanh(level(x,1./crest))
    x=x*(.88/np.max(np.abs(x)))
    if args.review:
        from scipy.io import wavfile
        args.review.mkdir(exist_ok=True,parents=True)
        wavfile.write(args.review/(name+".wav"),rate,np.round(x*32767).astype('<i2'))
    bank.add(name,rate,x,bool(seam))


def weather():
    # Different cycle lengths and field positions avoid a stationary mono
    # centre. Slow modulation lives in the recording, not on the EE.
    for i,(name,at,secs) in enumerate((("ValeWest",3,11.21),("ValeEast",22,12.61))):
        t=clock(secs)
        leaf=take(523389,at,secs,ch=i)
        air=level(shape(leaf,125,6300))
        roll=noise(t,55,390)
        eddy=np.sin(TAU*(.16*t+.12*np.sin(1.7*t)+.18*i))
        drift=np.sin(TAU*(.20*t+.16*np.sin(.8*t)+.3*i))
        x=.84*air + (.54+.15*eddy+.10*drift)*roll
        # A soft hollow edge as the wind passes over the ridge.
        x+=noise(t,285,426)*(.16+.075*drift)
        send(name,x,14400,seam=1.22,crest=3.4)
    t=clock(10.73)
    rush=noise(t,48,212)*.94+noise(t,165,850)*.62+noise(t,400,3200)*.24
    roll=noise(t,0,2.1)*.067+noise(t,0,8.)*.047
    send("Pressure",rush*(1+roll)+noise(t,90,168)*.27,12000,seam=1.20)
    t=clock(9.37)
    silk=.68*noise(t,325,1800)+.60*noise(t,1300,6700)+.10*noise(t,5000,9700)
    silk*=1+.07*noise(t,0,6)+.036*noise(t,0,55)
    tone=level(shape(rng.normal(size=len(t)),952,985,5))
    silk+=tone*(.062+.041*np.sin(4.12*t)) + .15*noise(t,610,770)
    silk+=.135*level(shape(take(701647,1.,9.37,.78),410,4400))
    send("Silk",silk,22050,seam=.78)
    t=clock(15.71)
    wave=take(523389,29,15.71,ch=0)
    grass=take(488328,32,15.71,ch=1)
    green=level(shape(wave,345,6800))+.105*level(shape(grass,1800,7400))
    send("Canopy",green,16000,seam=1.46,crest=5)


def wings():
    # The low stroke and the outer membrane pass on opposite sides. The
    # body peaks ~168 ms after the cue, a few ms later at hover pitch.
    for i,(p,q) in enumerate(zip((.287,1.005,1.767,2.547,3.309),
                                 (1.22,2.58,3.86,5.30,6.58))):
        t=clock(.588)
        push=take(596541,p-.167*.84,.588,.84)
        sheet=take(670509,q-.16*.74,.588,.74)
        s=level(shape(push,44,890))*.93 + level(shape(sheet,50,680))*.57
        attack=envelope(t,0,0,.055,.12,.124,.67,.168,1,.21,.76,.32,.30,.51,0)
        rush=noise(t,95,415)+.5*noise(t,315,1200)+.16*noise(t,1500,4400)
        flex=level(shape(sheet,440,4400))
        f=98.-7*i+61*np.exp(-t*9)+10*np.sin(12*t)
        tension=np.sin(TAU*np.cumsum(f)/SR)
        s+=attack*(.94*rush+.52*tension)+.28*flex
        s*=envelope(t,0,0,.072,.77,.148,1,.31,.89,.54,0)
        send("Stroke"+str(i),s,24000,echo=.23,crest=3.6)
    for i,p in enumerate((.88,2.40,3.86,5.70)):
        t=clock(.55)
        flap=take(701647,p-.115,.55,.69)
        flag=take(670509,(1.14,2.54,3.84,5.28)[i]-.086,.55,.57)
        f=level(shape(flap,225,3700))+.41*level(shape(flap,1900,8700))
        f+=level(shape(flag,400,7100))*.74+noise(t,330,1300)*.56
        f*=envelope(t,0,0,.09,.38,.153,.82,.188,1,.246,.78,.29,.43,.45,.17,.55,0)
        send("Sail"+str(i),f,24000,echo=.14,crest=3.85)
    for i,peak in enumerate((2.24,3.48,4.80)):
        t=clock(.36)
        fold=level(shape(take(670509,peak-.083,.36,.78),99,3900))
        wrinkle=level(shape(take(701647,(4.95,6.33,8.05)[i],.36,.71),360,5400))
        s=(.75*fold+.66*wrinkle+.54*noise(t,195,840))
        s*=envelope(t,0,0,.08,.54,.127,1,.22,.52,.36,0)
        send("Fold"+str(i),s,19200,echo=.13)
    # Opening the wing against the wind while braking.
    t=clock(.76)
    x=level(shape(take(701647,9.81,.76,.65),110,6200))
    x+=.86*level(shape(take(670509,9.83,.76,.64),58,3600))
    x+=.51*noise(t,136,930)
    send("Flare",x*envelope(t,0,0,.10,.55,.187,1,.256,.64,.41,.8,.76,0),echo=.32)


def weight(t,f0=104,damp=12):
    env=(1.-np.exp(-270*t))*np.exp(-t*damp)
    freq=f0*(.63+.80*np.exp(-25*t))
    angle=TAU*np.cumsum(freq)/SR
    return level(env*(np.sin(angle)+.48*np.sin(1.72*angle)+.79*noise(t,42,183)))


def paws():
    for i,(p,q) in enumerate(zip((1.16,2.7,3.52,5.08),(.84,2.02,3.56,4.8))):
        t=clock(.47)
        rock=take(452629,p-.041,.47,.77)
        grass=take(149233,q-.04,.47,.8)
        impact=weight(t,100+i*5)
        stone=level(shape(rock,70,6300))
        turf=level(shape(grass,120,6800))
        trail=fade(level(shape(np.roll(rock,n(.05)),380,5900)),.12,.2)
        send("Stone"+str(i),.84*stone+.81*impact+.27*trail+.24*turf,22050,echo=.18)
        send("Turf"+str(i),.43*stone+.89*impact+.65*turf,22050,echo=.17)
    # A heavier staggered pair of contacts for landing, and rear push-off.
    t=clock(1.09)
    earth=level(shape(take(149233,7.42,1.09,.61),128,5300))
    spray=level(shape(take(452629,5.958,1.09,.60),260,3900))
    chest=level(shape(take(479380,15.53,1.09,1.17),68,4100))
    push=level(shape(take(149233,2.4,1.09,.68),182,4750))
    jump=.56*fade(push,.032,.64)+1.2*fade(chest,.104,.75)
    lay(jump,.072,weight(clock(.66),116,10),.76)
    send("Launch",jump,24000,echo=.39,crest=3.94)
    ground=np.zeros_like(t)
    for j,(at,g) in enumerate(((.004,1.),(.136,.624),(.308,.272))):
        low=weight(clock(.746),84+6*j,7.1)
        stone=level(shape(take(452629,(1.13,7.46,4.29)[j],.746,.54+.08*j),76,1700))
        lay(ground,at,fade(low+.41*stone,.012,.27),g)
    ground+=.29*fade(earth,.18,.55)+.13*fade(spray,.28,.75)
    send("Land",ground,22050,echo=.62,crest=4.15)
    breath=level(shape(take(676477,0,.98,.828),62,2800))
    air=level(shape(take(670509,7.39,.98,.92),140,6100))
    send("Chuff",breath+.43*air,19200,attack=.078,release=.31,echo=.4)
    rumble=level(shape(take(479380,17.90,2.49,.97),49,3600))
    rumble+=.22*fade(noise(clock(2.49),140,1220),.34,.92)
    send("Purr",rumble,16000,attack=.19,release=.43,echo=.6)
    send("Grunt",take(479380,15.59,1.97,1.10),16000,attack=.095,release=.73,echo=.44)


def bell(t, f, tau=1.65):
    # Slightly stretched partials and beating pairs, soft felt attack.
    x=np.zeros_like(t)
    for k,g in ((.5,.51),(1,.89),(1.004,.37),(1.19,.25),(1.505,.37),
                (2.002,.69),(2.74,.15),(3.015,.29),(4.07,.15),(6.81,.062)):
        x+=np.sin(TAU*f*k*t)*g*np.exp(-t*(.77+.52*k)/tau)
    return x*(1-np.exp(-160*t))


def hunt():
    # Keep successful captures brief. The same soft interval figures in
    # the distant village bells, with much less metal on the catch.
    for i,name in enumerate(("CatchLow","CatchHigh","Snap")):
        t=clock(1.28 if i<2 else .48)
        s=np.zeros(len(t))
        jaw=level(shape(take(676477,.008,.42,1.12+.05*i),145,4200))
        shut=level(shape(take(452629,(1.13,3.49,4.27)[i],.29,.91),112,6200))
        lay(s,.002,fade(jaw,.015,.15),.62)
        lay(s,.024,fade(shut,.003,.15),.86)
        lay(s,.035,weight(clock(.31),134,22),.83)
        lay(s,0,fade(noise(clock(.32),410,2900),.042,.23),.49)
        if i<2:
            lay(s,.068,bell(t,659.255,.51),.565)
            lay(s,.183,bell(t,987.77 if i else 880,.57),.435)
        send(name,s,24000,echo=.25,crest=4.8)
    for i,(bird,sec,len_,hp) in enumerate(((798340,3.27,.727,645),(798340,6.61,.76,560),
                                           (346318,.17,.69,370),(346318,1.10,.75,360))):
        name=("GullA","GullB","RavenA","RavenB")[i]
        x=shape(take(bird,sec,len_,.94),hp,7600,5)
        if i>=2:
            x*=envelope(clock(len_),0,.04,.161,.13,.215,1.,.412,1.,.545,.24,.63,.03)
        send(name,x,19200,attack=.13,release=.225,echo=.55)
    send("Boar",shape(take(233159,.68,.94,.87),92,4800),19200,attack=.105,release=.26,echo=.265)
    send("Hare",shape(take(149233,9.52,1.02,1.24),224,7700),22050,attack=.092,release=.25,echo=.19)


def distance():
    for i,(start,dur) in enumerate(((11.03,2.55),(14.26,1.64),(1.78,2.8),(19.28,2.43))):
        song=shape(take(488328,start,dur),1090,8300)
        send("Song"+str(i),song,19200,attack=.198,release=.39,echo=.325,crest=5.)
    t=clock(4.5)
    chime=bell(t,293.665,1.18)+.31*bell(t,440.,1.4)
    send("Belfry",cloud(chime,.057,1.31,.73),12000,release=.67)
    t=clock(2.08)
    smith=np.zeros(len(t))
    for j,at in enumerate((.015,.472,1.12)):
        q=clock(.935)
        p=1.+rng.uniform(-.046,.046)
        hit=(bell(q,p*1121,.235)+.48*bell(q,p*620.,.14))
        hit+=noise(q,560,5500)*np.exp(-49*q)*.91
        hit+=weight(q,300,45)*.19
        lay(smith,at,hit,(.94,.76,1.)[j])
    send("Smith",cloud(shape(smith,90,4800),.06,.92,.78),19200,crest=7.)
    # Aeolian wisps above the treeline, fading in and out independently.
    for j,(base,duration) in enumerate(((146.832,6.41),(110.,5.72))):
        t=clock(duration)
        x=np.zeros_like(t)
        for k,r in enumerate((1.,1.5,2.,2.005,3.,4.,5.,6.)):
            if j and k==1:
                r=4./3.
            phi=TAU*base*r*t+.31*np.sin(t*(3.34+k*.46))
            wav=np.sin(phi)+.23*np.sin(2*phi)
            swell=np.sin(np.pi*t/duration)**(1.9+.3*k)
            x+=wav*swell*(.92+.19*np.sin(1.74*t+k)+noise(t,0,11)*.082)/(r**.92)
        x=shape(x,200,3700)+.58*noise(t,163,870)+.18*noise(t,810,2910)
        send("High"+str(j),x,12000,attack=1.83,release=2.39,echo=.715)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("takes",type=Path)
    p.add_argument("dest",type=Path)
    p.add_argument("--review",type=Path)
    args=p.parse_args()
    weather()
    wings()
    paws()
    hunt()
    distance()
    bank.save(args.dest)
