#pragma once
#include "spu23.hpp"

// All levels are linear, per channel. Pitch multipliers are relative to the
// recorded clock. Only this file drives the mix. It never advances game state.
namespace sound23 {
using flight20::range;
using flight20::unit;
using flight20::lag;
namespace gain {
constexpr float master=.93f;
constexpr float wind=.132f, pressure=.391f, silk=.243f, grove=.14f;
constexpr float stroke=.738f, skin=.33f, fold=.191f, brake=.45f;
constexpr float paws=.462f, jump=.53f, ground=.734f, breath=.246f;
constexpr float catchUp=.645f, miss=.305f, wildlife=.243f, birds=.132f;
constexpr float village=.159f, high=.126f;
}
// Two different speeds decorrelate each pair of slipstreams without
// a second copy in sound RAM. Seven steady voices leave eleven for events.
constexpr Cue bedsFrom[]={ValeWest,ValeEast,Pressure,Silk,Canopy,Pressure,Silk};
constexpr U Beds=std::size(bedsFrom);
static_assert(Beds==7&&Voices>Beds);
inline bool crossed(float old,float now,float mark){
    return now>=old ? old<mark&&now>=mark : old<mark||now>=mark;
}
inline U pitch(Cue c,float speed){
    return U(clips[c].hz*(4096.f/48000)*speed+.5f);
}
struct Stereo {
    U l,r;
    Stereo(float amp,float pan){
        pan=std::clamp(pan,-.96f,.96f);
        float g=amp*(16383*gain::master);
        l=U(std::min(16383.f,g*sqrtf(1-pan))+.5f);
        r=U(std::min(16383.f,g*sqrtf(1+pan))+.5f);
    }
};
struct Bed {
    float amp=0,pan=0,rate=1;
    U l=0,r=0,hz=0;
    void follow(float vol,float balance,float speed,float dt,float smooth){
        amp=lag(amp,vol,dt,smooth);
        pan=lag(pan,balance,dt,.19f);
        rate=lag(rate,speed,dt,.16f);
    }
    void write(U v){
        Stereo g(amp,pan);
        U p=pitch(bedsFrom[v],rate);
        auto& b=link.packet;
        auto update=[&](U id,U& value,U x,U step){
            if(U(std::abs(I(x)-I(value)))>=step||(!x&&value)){
                value=x;b.param(v,id,x);
            }
        };
        update(SD_VPARAM_VOLL,l,g.l,5);
        update(SD_VPARAM_VOLR,r,g.r,5);
        update(SD_VPARAM_PITCH,hz,p,2);
    }
};
struct Note {
    Cue cue;
    float amp,pan,rate;
};
struct Mixer {
    Bed beds[Beds];
    float left[Voices-Beds]{};
    Note notes[8]{};
    U count=0,cursor=0,drops=0,voices=0,highWater=0,queued=0,keys=0,cues=0;
    U state=0x65af24cdu;
    U stroke=0,skin=0,fold=0,paw=0,song=0;
    float lastPhase=0,lastFoot=-1,lastBrake=0,wingLock=0,brakeLock=0;
    float breathIn=6.7f,callIn=.53f,songIn=3.64f,townIn=1.48f,highIn=2.45f;
    float town=0,shelter=.35f,green=0,stone=0,houseX=0,houseZ=0,under=0;
    U lastAnimal=0,age=0,swings=0,catches=0,landings=0,launches=0,steps=0;
    bool started=false,wasTired=false,missed=false,wasTown=false;
    flight20::Mode mode=flight20::Hover;
    U random(){state^=state<<13;state^=state>>17;state^=state<<5;return state;}
    float between(float a,float b){return a+(b-a)*float(random()>>16)*(1.f/65536);}
    Cue change(Cue start,U& variant,U n,U stride=1){
        variant=(variant+1+random()%(n-1))%n;
        return Cue(U(start)+variant*stride);
    }
    void note(Cue cue,float amp,float pan=0,float rate=1){
        if(amp<.007f)return;
        if(count==std::size(notes)){++drops;return;}
        notes[count++]={cue,amp,pan,rate};
    }
    // Query the published cover, never the drive. Cells are eight metres
    // across. Missing neighbours fade to the available survey.
    void landscape(const study::Shot& q,const study::Scene& scene,const study::Cache& cache){
        float px=float(q.px),pz=float(q.pz);
        int x=I(px)>>3,z=I(pz)>>3;
        float wooded=0,grassy=0,bare=0,total=0;
        for(int j=z-2;j<=z+2;j+=2)for(int i=x-2;i<=x+2;i+=2){
            if(U(i)>=4096||U(j)>=4096)continue;
            int slot=cache.find(study::code(2,i>>6,j>>6));
            if(slot<0)continue;
            auto cell=study::covers18[slot].sites[(j&63)*64+(i&63)];
            U h=(cell>>28)&7;
            float w=i==x&&j==z?3.f:1.f;
            bool trees=h==seed18::Wood||seed18::tall((cell>>16)&31);
            wooded+=trees?w:h==seed18::Glade?.55f*w:0;
            grassy+=h<=seed18::Wood?w:h==seed18::Ochre?.37f*w:0;
            bare+=h==seed18::Town||h==seed18::Talus||h==seed18::Highland?w:0;
            total+=w;
        }
        if(total>0){
            green=grassy/total;shelter=wooded/total;stone=bare/total;
        }
        float nearest=132*132;
        // The small settlement directory is resident. Reject whole districts
        // by their world bounds before touching individual houses.
        for(const auto& g:scene.data->group){
            if(std::abs(g.box.x-px)>132+g.box.hx||std::abs(g.box.z-pz)>132+g.box.hz)continue;
            for(int i=g.start;i<g.start+g.count;i++){
                const auto& home=scene.data->site[i];
                float dx=home.x-px,dz=home.z-pz,dy=home.base-q.actorY;
                float d=dx*dx+dz*dz+dy*dy;
                if(d<nearest){nearest=d;houseX=home.x;houseZ=home.z;}
            }
        }
        town=1-range(sqrtf(nearest),23,132);
    }
    void air(const flight20::Ride& r,float dt){
        float v=unit(r.speed/40)*r.airMix;
        float falling=range(-r.rise,3,33);
        float vertical=range(std::abs(r.rise),3,29);
        float aloft=range(r.height,9,175);
        float bend=r.bank/48;
        float flow=unit(v+.29f*vertical+.12f*std::abs(bend)*v);
        under=1-range(r.height,6,74);
        float sheltering=under*shelter;
        float breeze=gain::wind*(.74f+.59f*aloft+.38f*v-.19f*sheltering);
        beds[ValeWest].follow(breeze,-.79f,.86f+.15f*aloft+.155f*v,dt,.31f);
        beds[ValeEast].follow(breeze,.79f,.96f+.17f*aloft+.13f*v,dt,.35f);
        float rush=flow*(.46f+.45f*v+.24f*falling);
        float whoosh=.707f*gain::pressure*rush;
        float rate=.70f+.48f*v+.21f*vertical;
        float turn=bend*cosf(r.orbit*flight20::Rad);
        beds[Pressure].follow(whoosh*(1+.14f*turn),-.62f-.18f*turn,rate,dt,.17f);
        beds[5].follow(whoosh*(1-.14f*turn),.62f-.18f*turn,rate*.913f,dt,.163f);
        float edge=.67f*flow*flow+.55f*falling+.27f*std::abs(bend)*flow+.22f*r.braking*v;
        float hiss=.707f*gain::silk*edge;
        float freq=.69f+.40f*v+.37f*falling;
        beds[Silk].follow(hiss*(1+.26f*turn),.87f,freq,dt,.145f);
        beds[6].follow(hiss*(1-.26f*turn),-.87f,freq*1.117f,dt,.154f);
        beds[Canopy].follow(gain::grove*under*(.27f*green+.88f*shelter),
            -.15f,.93f+.13f*v,dt,.69f);
    }
    void body(const flight20::Ride& r,const study::Scene& scene,const study::Shot& q,float dt){
        using namespace flight20;
        bool ground=r.mode==Walk;
        float thrust=r.flap*r.airMix;
        float bank=r.bank/48;
        wingLock-=dt;brakeLock-=dt;breathIn-=dt;
        if(started&&mode!=Walk&&ground){
            note(Land,gain::ground,0,between(.94f,1.04f));
            ++landings;breathIn=.52f;
        }
        if(started&&mode==Walk&&r.mode==flight20::Launch){
            note(sound23::Launch,gain::jump,0,between(.94f,1.045f));
            ++launches;wingLock=0;lastPhase=0;breathIn=between(7,14);
        }
        if(ground&&q.clip==1){
            // The 25-frame walking clip plants diagonal pairs close to
            // frames 12 and 24. Trigger on the crossing, not on equality.
            float f=float(scene.time)*.8f;
            bool fore=lastFoot<0||crossed(lastFoot,f,.956f);
            if(fore||crossed(lastFoot,f,.47f)){
                note(change(stone>.48f?Stone0:Turf0,paw,4,2),
                     gain::paws*(.62f+.093f*r.speed)*between(.83f,1.05f),
                     fore?.17f:-.17f,between(.84f,1.06f));
                ++steps;
            }
            lastFoot=f;
        }else lastFoot=-1;
        if(!ground){
            // Phase .46 is the physical impulse maximum. Allow for the
            // sample attack and a slightly later, softer hovering beat.
            float phase=r.phase, load=unit(r.motor+.42f*r.braking+.31f*range(r.rise,2,18));
            float hz=1.20f-.16f*r.cruise+.18f*r.motor;
            float onset=.46f-.168f*hz+.058f*(1-r.cruise);
            if(wingLock<=0&&crossed(lastPhase,phase,onset)&&thrust>.14f){
                float effort=load*(1-.58f*range(r.speed,16,40));
                float drive=thrust*(.614f+.39f*effort)*between(.78f,1.05f);
                float rate=.89f+.13f*load+between(-.044f,.054f);
                float side=((swings&1)?.254f:-.254f)-.12f*bank;
                note(change(Stroke0,stroke,5),gain::stroke*drive,side,rate);
                note(change(Sail0,skin,4),gain::skin*drive*between(.7f,1.05f),
                     -2.91f*side,rate*between(.88f,1.13f));
                wingLock=.36f;++swings;
            }
            if(crossed(lastPhase,phase,.775f)&&thrust>.29f){
                note(change(Fold0,fold,3),gain::fold*thrust*between(.63f,1.13f),
                     between(-.44f,.44f),between(.88f,1.14f));
            }
            if(lastBrake<.45f&&r.braking>=.45f&&r.speed>9&&brakeLock<=0){
                note(Flare,gain::brake*(.48f+.012f*r.speed),-.18f*bank,between(.86f,1.04f));
                brakeLock=1.28f;
            }
        }
        bool tired=study::tired19;
        if(!wasTired&&tired){note(Grunt,gain::breath*1.35f);breathIn=3.85f;}
        if(breathIn<=0&&(ground||tired||r.mode==Hover)){
            Cue c=ground&&r.speed<.3f&&!tired?Purr:Chuff;
            note(c,gain::breath*(tired?1.13f:c==Purr?.78f:.68f),.055f,between(.84f,1.06f));
            breathIn=tired?between(3.2f,5.4f):between(8.7f,18.f);
        }
        lastPhase=r.phase;lastBrake=r.braking;mode=r.mode;wasTired=tired;started=true;
    }
    void world(const study::Shot& q,const study::Surface& surf,float dt){
        const auto& g=hunt19::game;
        const auto& f=g.focus;
        const auto& r=flight20::ride;
        auto pan=[&](float dx,float dz){
            float along=-float(surf.dz)*dx+float(surf.dx)*dz;
            return .9f*along/sqrtf(dx*dx+dz*dz+9.f);
        };
        callIn-=dt;songIn-=dt;townIn-=dt;
        if(g.hit){
            note(g.trophy>=hunt19::Gull?CatchHigh:CatchLow,gain::catchUp,
                 .32f*pan(f.dx,f.dz),between(.975f,1.025f));
            ++catches;callIn=1.54f;
        }else if(g.miss&&!missed)note(Snap,gain::miss,0,between(.94f,1.07f));
        missed=g.miss>0;
        // A real, currently tracked animal. Avoid triggering a new voice
        // just because two candidates exchange priority or a page returns.
        if(!g.hit&&f.id&&callIn<=0&&f.range<(f.kind>=hunt19::Gull?51.f:24.f)&&
           (lastAnimal!=f.id||callIn< -5.f)){
            bool bird=f.kind>=hunt19::Gull;
            float w=1-range(f.range,7,bird?58.f:29.f);
            Cue c=f.kind==hunt19::Hare?Hare:f.kind==hunt19::Boar?Boar:
                  f.kind==hunt19::Gull?Cue(GullA+(random()&1)):Cue(RavenA+(random()&1));
            note(c,gain::wildlife*(.26f+.74f*w)*(c==Hare?.69f:1),pan(f.dx,f.dz),between(.84f,1.07f));
            lastAnimal=f.id;callIn=between(2.84f,5.67f);
        }
        if(songIn<=0&&under>.12f&&green>.16f){
            note(change(Song0,song,4),gain::birds*under*(.44f+.53f*green),
                 between(-.85f,.85f),between(.82f,1.12f));
            songIn=between(4.23f,10.6f);
        }
        if(townIn<=0&&town>.13f){
            note(wasTown?Smith:Belfry,gain::village*town,
                 pan(houseX-float(q.px),houseZ-float(q.pz)),wasTown?between(.79f,1.04f):1.f);
            wasTown=!wasTown;
            townIn=between(8.7f,17.4f);
        }
        if(r.height>94.f){
            highIn-=dt;
            if(highIn<=0){
                note(Cue(High0+(random()&1)),gain::high*range(r.height,71,165),
                     between(-.59f,.59f),1);
                highIn=between(13.7f,26.4f);
            }
        }
    }
    void dispatch(float dt,U k){
        voices=Beds;cues=keys=0;
        for(float& t:left)if(t>0){t-=dt;if(t>0)++voices;}
        if(!link.acquire())return;
        auto& b=link.packet;
        // At most three new sounds. One KON starts the whole set at the
        // same instant. Pending layers take priority over bed modulation.
        U sent=0;
        for(U i=0;i<Voices-Beds&&sent<count&&sent<3;i++){
            if(left[i]>0)continue;
            U v=Beds+i;
            auto n=notes[sent++];
            const auto& sample=clips[n.cue];
            Stereo g(n.amp,n.pan);
            U p=pitch(n.cue,n.rate);
            b.param(v,SD_VPARAM_VOLL,g.l);b.param(v,SD_VPARAM_VOLR,g.r);
            b.param(v,SD_VPARAM_PITCH,p);b.address(v,sample.offset);
            keys|=1u<<v;
            cues=(cues<<8)|(n.cue+1);
            // Reserve the entire pitched tail, including decoder padding.
            left[i]=float(sample.frames+56)*(4096.f/48000)/float(p)+.050f;
            ++voices;
        }
        highWater=std::max(highWater,voices);
        count-=sent;
        if(count){
            queued+=count;
            for(U i=0;i<count;i++)notes[i]=notes[i+sent];
        }
        if(keys)b.keys(keys);
        for(U i=0;i<Beds&&b.count<=12;i++){
            beds[cursor].write(cursor);
            if(++cursor==Beds)cursor=0;
        }
#if H19_TRACE
        // Sample actual SPU2 bed envelopes, one at a time in spare packet space.
        if((k&7)==0&&b.count<15){
            U v=(k>>3)%Beds;
            b.list[b.count++]={SD_BATCH_GETPARAM,u16(SD_VOICE(Core,v)|SD_VPARAM_ENVX),0};
            link.monitor=b.count;
        }
#else
        (void)k;
#endif
        if(!link.submit(H23_WAIT)){++link.errors;link.ready=false;}
    }
};
static Mixer mix;
inline void init(Drive& dvd){
    U begin=stamp();
    link.ready=link.load(dvd);
    if(link.ready){
        auto& b=link.packet;
        for(U v=0;v<Beds;v++){
            b.param(v,SD_VPARAM_PITCH,pitch(bedsFrom[v],1.f));
            b.address(v,clips[bedsFrom[v]].offset);
        }
        b.keys((1u<<Beds)-1);
        link.ready=link.submit(true);
        link.longest=link.requests=0;
    }
    printf("H23 ready=%d ticks=%u wait=%u\n",int(link.ready),stamp()-begin,H23_WAIT);
}

#if H19_TRACE
struct Row {
    U cycles,delay,issued,cues,keys,voices;
    U busy,errors,drops,queued,checks,quiet;
    float air,silk,wood,town;
};
static Row rows[5100];
static U size;
inline void save(){
    FILE* f=fopen("host:H23.bin","wb");
    if(!f||fwrite(rows,sizeof(Row),size,f)!=size||fclose(f))abort();
}
#else
inline void report(U k,bool staging){
    if(!staging&&k%300==0)
        post17::add("H23 k=%u rpc=%u busy=%u err=%u drop=%u queue=%u max=%u rt=%u wing=%u step=%u land=%u jump=%u hit=%u\n",
            k,link.requests,link.busy,link.errors,mix.drops,mix.queued,mix.highWater,
            link.longest,mix.swings,mix.steps,mix.landings,mix.launches,mix.catches);
}
#endif
inline void tick(U k,bool play,const study::Shot& q,const study::Scene& scene,
                 const study::Surface& surf,const study::Cache& cache,float dt){
#if H19_TRACE
    U start=stamp();
    link.ops=link.latency=0;
#endif
    if(play&&link.ready){
        dt=std::clamp(dt,.0001f,.10f);
        if(mix.age++%9==0)mix.landscape(q,scene,cache);
        auto& r=flight20::ride;
        mix.air(r,dt);
        mix.body(r,scene,q,dt);
        mix.world(q,surf,dt);
        mix.dispatch(dt,k);
    }
#if H19_TRACE
    U cycles=stamp()-start;
    if(k>=std::size(rows))abort();
    rows[k]={cycles,link.latency,link.ops,
             play?mix.cues:0,play?mix.keys:0,mix.voices,link.busy,link.errors,mix.drops,
             mix.queued,link.checks,link.quiet,mix.beds[Pressure].amp,mix.beds[Silk].amp,
             mix.beds[Canopy].amp,mix.town};
    size=k+1;
#endif
}
}
