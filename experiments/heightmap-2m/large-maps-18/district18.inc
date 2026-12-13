// Camera-independent recipes for recently traversed 4 x 4 blocks. The index
// is a hint only. Check both the full world key and local block on every hit.
// No speculative reads or delayed jobs. A miss rebuilds from that same slot.
#if H18_MODE>=7
#include "cloud18.inc"
static const Tile18* cutouts;
#endif
struct alignas(H18_MODE>=8?16:4) Plant18 {
    float x,y,z,size;
    U word,hash;
#if H18_MODE>=17
    // Within a single 64 B cache line. For an individual the lower cut
    // is always zero. Its field instead holds the squared visual scale.
    Transition change;
    Form icon;
#else
    float width,light;
#if H18_MODE>=7
    Form icon;
    Transition change;
#endif
#endif
};
#if H18_MODE>=17
static_assert(sizeof(Plant18)==64);
#endif
#if H18_MODE>=17
struct alignas(64) District {
    Plant18 p[16];
    U key,part;
    int count;
};
#else
struct District {
    U key,part;
    int count;
    Plant18 p[16];
};
#endif
struct Directory {
    static constexpr int Capacity=H18_MODE>=8?244:H18_MODE>=7?300:384;
    H hints[51][256];
    District cache[Capacity];
    I next;
    template<bool individual> const District& find(const Cover18& cover,U key,I slot,I i,I j,I side,I l){
        I part=i+16*j;
        auto& handle=hints[slot][part];
        auto& maybe=cache[handle];
        if(maybe.key==key&&maybe.part==U(part)){
#if H18_PROFILE
            ++timing.hit;
#endif
            return maybe;
        }
#if H18_PROFILE
        ++timing.miss;
#endif
        handle=next;
        if(++next>=Capacity)next=0;
        auto& row=cache[handle];
        row.key=key;row.part=part;row.count=0;
        I bx=ix(key)*64+i*4,bz=iz(key)*64+j*4;
        for(I v=0;v<4;v++)for(I u=0;u<4;u++){
            U p=cover.sites[j*256+i*4+v*64+u];
            if(individual?!((p>>16)&31):!p)continue;
            auto& out=row.p[row.count++];
            int x=bx+u,z=bz+v;
            U h=s::hash(x,z,individual?0:l);
            out.hash=h;out.word=p;
#if H18_MODE>=17
            float light;
            float& width=out.change.lowerSq;
#else
            auto& light=out.light;
            auto& width=out.width;
#endif
            if constexpr(individual){
                out.x=x*8+s::offset(h);out.z=z*8+s::offset(h>>5);
                out.size=s::size(p>>25);
                out.y=float(p&65535u)*(1.f/64);
                width=1.f/square(out.size*(.88f+.00092f*((h>>16)&255u)));
                light=52.f+4.9f*((p>>21)&15u);
#if H18_MODE>=5
                light*=.908f+.00072f*(h>>24);
#endif
            }else{
                out.x=x*side+(float((p>>12)&7)+.5f)*side*.125f;
                out.z=z*side+(float((p>>15)&7)+.5f)*side*.125f;
                out.size=.78f+(p>>30)*.147f;
                out.y=float(p&4095)*.25f;
                U count=((p>>24)&63)*(l==6?4:1);
                width=count<2?out.size:count<5?(l==4?1.f:1.28f):count<10?(l==4?1.f:1.5f):
                    (l==4?1.04f:l==5?1.82f:3.37f);
                light=54.f+10.4f*((p>>18)&7);
#if H18_MODE>=5
                U kind=(p>>21)&7;
                float patch=.86f+.00112f*(h>>24);
                out.size*=patch;
                light*=.917f+.000655f*((h>>8)&255);
                if(kind>=4){
                    // A wall that spans the whole 128 m footprint floats
                    // against the incline. Keep only a compact rocky knot.
                    width=out.size*(count<3?1.f:1.04f);
                    out.y-=l==4?1.1f:l==5?2.3f:3.2f;
                }else if(count>1){
                    width*=patch*(l==4?1.04f:l==5?.92f:.82f);
                    out.size*=l==4?1.10f:1.02f;
#if H18_MODE>=14 && H18_VEIL
                    if(l==6){
                        width*=.89f;
                        out.size*=1.24f;
                    }
#endif
                }
#endif
            }
#if H18_MODE>=7
            U kind=(p>>21)&7,count=((p>>24)&63)*(l==6?4:1);
            U vsize=count<2?0:count<5?1:count<10?2:3;
            U id=individual?((p>>16)&31u):26+4*kind+vsize;
#if H18_MODE>=15
            if(!individual&&l>4)id+=2+24*(l-4);
#endif
            const auto& t=cutouts[id];
            bool flip=h&16384;
            float w=individual?out.size:width;
            auto& g=out.icon;
            g.left=(flip?-t.r:t.l)*w;g.right=(flip?-t.l:t.r)*w;
            g.top=t.h*out.size;g.bottom=t.b*out.size;
            U x0=U(t.s*8192),x1=U(t.u*8192);
            g.uv0=(U(t.t*4096)<<16)|(flip?x1:x0);
            g.uv1=(U(t.v*4096)<<16)|(flip?x0:x1);
            g.rgb=U(light*.974f)*0x10101u;
            g.cutoff=individual&&!s::tall(id)&&!s::outcrop(id)?
                square((id>=s::Granite&&id<=s::Crag?75.f:52.f)+.12f*((h>>16)&255u)):1e10f;
#if H18_MODE>=17
            if(!individual)out.change.lowerSq=square(reach(out.x,out.z,l,side));
#else
            out.change.lowerSq=individual?0:square(reach(out.x,out.z,l,side));
#endif
            out.change.upperSq=l==6?square(H18_FAR_R):square(reach(out.x,out.z,individual?4:l+1,individual?32:2*side));
#if H18_MODE>=14 && H18_VEIL
            if(l==6){
                // Small islands dissolve sooner. Keep the densest stands
                // nearly to the horizon with a soft atmospheric falloff.
                float density=std::min(1.f,float(count)*(1.f/60));
                float row=.77f+.21f*density+.00028f*((h>>8)&255);
                out.change.upperSq=square(float(H18_FAR_R)*row);
            }
#endif
#if H18_MODE>=8
            if(!individual)out.change.lowerSq=1.f/out.change.lowerSq;
            out.change.upperSq=1.f/out.change.upperSq;
#endif
#endif
        }
        return row;
    }
};
static Directory catalogue;
