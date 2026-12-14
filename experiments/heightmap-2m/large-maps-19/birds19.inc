// Included in hunt19. IDs refer to the unbounded-in-time population, not render slots.
enum Species : I { Hare, Boar, Gull, Raven };
constexpr U Air=1u<<21;
constexpr U Tick=1024,Rest=84*Tick;
struct Den {
    U id=0,seed=0;
    I kind=-1,biome=0;
    float x,z,y,scale,radius;
    U hidden=0;
};
struct Trail {
    // At most one successful catch per second. 128 entries cover every
    // unexpired cooldown, independently of position, page, or LOD.
    struct Catch { U id,at; };
    Catch history[128]{};
    U tail=0;
    void take(U id,U now){history[tail++&127]={id,now};}
    U remaining(U id,U now) const {
        for(U j=0;j<std::min(tail,128u);j++){
            auto t=history[(tail-1-j)&127];
            if(now-t.at>=Rest)break;
            if(t.id==id)return Rest-(now-t.at);
        }
        return 0;
    }
};
struct Wild {
    Trail trail;
    Den near[3][8][8]{};
    U missing=0,arrivals=0;
    static constexpr I G=32;
    static U identity(I x,I z,I sky){return (sky*Air)|(1+U(x+z*1024));}
    static void choose(Den& q,I x,I z,I sky,const U* cells,const float* field){
        const U h=seed18::hash(x,z,sky==2?131:sky?97:81);
        q.seed=h;q.kind=-1;
        if(sky==2){
            I i=(x&3)*16+8,j=(z&3)*16+8;
            U sample=cells[j*64+i];
            q.biome=(sample>>28)&7;
            q.kind=q.biome==seed18::Wood||q.biome==seed18::Talus||
                   q.biome==seed18::Highland||q.biome==seed18::Snow?Raven:Gull;
            q.x=x*128+64;q.z=z*128+64;
            q.radius=25.f+float(h&7);
            q.y=field[j*65+i]+73.f+float((h>>16)&15);
            q.scale=2.f+float((h>>21)&7)*.06f;
        }else if(sky){
            // Circles stay inside their home block. A low route over a road
            // and higher paths over treetops use the *actual* surveyed cover.
            I i=(x&7)*8+3+I(h&1),j=(z&7)*8+3+I((h>>1)&1);
            U sample=cells[j*64+i];
            I habitat=(sample>>28)&7;
            bool town=habitat==seed18::Town;
            if(!town&&((h>>8)&15)>=11)return;
            q.biome=habitat;
            q.kind=habitat==seed18::Wood||habitat==seed18::Glade||habitat==seed18::Highland||
                habitat==seed18::Talus?Raven:Gull;
            q.x=x*64+float(i%8*8+4);q.z=z*64+float(j%8*8+4);
            q.radius=11.f+float((h>>13)&7);
            float peak=-2000.f;
            I tall=0;
            for(I b=j-2;b<=j+2;b++)for(I a=i-2;a<=i+2;a++){
                peak=std::max(peak,field[b*65+a]);
                tall+=seed18::tall((cells[b*64+a]>>16)&31);
            }
            U level=(h>>20)&15;
            float band=town?11.f:level<2?53.f:level<5?37.f:tall>2?21.f:10.f;
            q.y=peak+band+float((h>>17)&7)*.65f;
            q.scale=1.62f+float((h>>24)&7)*.053f;
        }else{
            // A permutation of 16 potential 8 m homes. Empty clearings near
            // woods can support boar. Reject roads, structures and steep slopes.
            I start=h&15,step=((h>>4)&14)|1;
            for(I t=0;t<5;t++){
                I cell=(start+t*step)&15;
                I i=(x&15)*4+(cell&3),j=(z&15)*4+(cell>>2);
                U sample=cells[j*64+i];
                I habitat=(sample>>28)&7;
                if(habitat==seed18::Town||((sample>>16)&31))continue;
                if(habitat==seed18::Snow||habitat==seed18::Talus)continue;
                auto p=field+j*65+i;
                float lo=std::min({p[0],p[1],p[65],p[66]}),hi=std::max({p[0],p[1],p[65],p[66]});
                float dx=p[1]-p[0],dz=p[65]-p[0],ex=p[66]-p[65],ez=p[66]-p[1];
                if(std::max(dx*dx+dz*dz,ex*ex+ez*ez)>4.6f*4.6f)continue;
                bool forest=habitat==seed18::Wood;
                bool boar=forest||(habitat==seed18::Glade&&((h>>10)&1));
                I odds=forest?14:habitat==seed18::Glade?13:habitat==seed18::Meadow?10:
                       habitat==seed18::Highland?6:5;
                if(I((h>>17)&15)>=odds)return;
                q.kind=boar?Boar:Hare;q.biome=habitat;
                q.x=x*32+(cell&3)*8+4;q.z=z*32+(cell>>2)*8+4;q.y=.5f*(lo+hi);
                q.scale=(boar?1.32f:1.75f)+float((h>>24)&7)*.048f;
                q.radius=boar?1.48f:1.16f;
                return;
            }
        }
    }
    Den* get(const Cache& cache,I x,I z,I sky,U now){
        auto& q=near[sky][z&7][x&7];
        U key=identity(x,z,sky);
        if(q.id!=key){
            I shift=4-sky;
            I slot=cache.find(code(2,x>>shift,z>>shift));
            // An absent page is unknown. Do not cache a false negative, roll
            // substitute meadow animals or retain a pointer into an evicted slot.
            if(slot<0){++missing;return nullptr;}
            q.id=key;
            choose(q,x,z,sky,covers18[slot].sites,cache.slots[slot].h);
            q.hidden=trail.remaining(key,now);
            if(q.hidden)q.hidden=now+q.hidden;
            ++arrivals;
        }
        if(q.kind<0)return nullptr;
        if(q.hidden){
            if(I(now-q.hidden)<0)return nullptr;
            q.hidden=0;
        }
        return &q;
    }
    void consume(U id,U now){
        trail.take(id,now);
        U cell=(id&(Air-1))-1;
        auto& q=near[id>>21][(cell>>10)&7][cell&7];
        if(q.id==id)q.hidden=now+Rest;
    }
};
struct Pose {
    float x,y,z,c,s,bank,phase,scale;
    // Tangent heading and skin time share one clock across all LODs.
    void move(const Den& d,U now){
        U h=d.seed;
        bool air=d.kind>=Gull;
        U angle;
        if(air){
            U speed=d.radius>20?3650u:5900u;
            angle=h+(now*(speed+((h>>5)&2047))<<6);
            U frames=d.kind==Raven?12:16;
            phase=float((now*24+(h>>16))%(frames*Tick))*(1.f/Tick);
        }else{
            // Interleave a short walking arc with a sniffing rest. Complete
            // whole stride cycles so that feet touch down as the animal stops.
            U local=now+((h>>8)&65535);
            U lap=local/4096,slot=local&4095;
            U span=d.kind==Boar?2304:1536;
            float t=std::min(1.f,float(slot)/float(span));
            float stride=t*t*(3.f-2.f*t);
            U turn=d.kind==Boar?0x35000000u:0x41000000u;
            angle=h+lap*turn+U(stride*float(turn));
            float clip=stride*(d.kind==Boar?3.f:2.f);
            phase=(clip-I(clip))*float(d.kind==Boar?12:16);
        }
        float a=float(angle>>9)*(.00000074901405658f);
        float dx=cosf(a),dz=sinf(a);
        // All arcs advance in increasing angle. The +Z nose follows the
        // tangent and the outer wing rises, independently of start phase.
        x=d.x+dx*d.radius;z=d.z+dz*d.radius;
        c=-dz;s=dx;
        bank=air?.21f+dx*.06f:0.f;
        scale=d.scale;
        y=d.y+(air?1.35f*dx*dz:0.f);
    }
};
