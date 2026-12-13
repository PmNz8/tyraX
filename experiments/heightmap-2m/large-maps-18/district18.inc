// Camera-independent recipes for recently traversed 4 x 4 blocks. The index
// is a hint only. Check both the full world key and local block on every hit.
// No speculative reads or delayed jobs. A miss rebuilds from that same slot.
struct Plant18 {
    float x,y,z,size;
    U word,hash;
    float width,light;
};
struct District {
    U key,part;
    int count;
    Plant18 p[16];
};
struct Directory {
    static constexpr int Capacity=384;
    H hints[51][256];
    District cache[Capacity];
    I next;
    template<bool individual> const District& find(const Cover18& cover,U key,I slot,I i,I j,I side,I l){
        I part=i+16*j;
        auto& handle=hints[slot][part];
        auto& maybe=cache[handle];
        if(maybe.key==key&&maybe.part==U(part))return maybe;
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
            if constexpr(individual){
                out.x=x*8+s::offset(h);out.z=z*8+s::offset(h>>5);
                out.size=s::size(p>>25);
                out.y=float(p&65535u)*(1.f/64);
                out.width=1.f/square(out.size*(.88f+.00092f*((h>>16)&255u)));
                out.light=52.f+4.9f*((p>>21)&15u);
#if H18_MODE>=5
                out.light*=.908f+.00072f*(h>>24);
#endif
            }else{
                out.x=x*side+(float((p>>12)&7)+.5f)*side*.125f;
                out.z=z*side+(float((p>>15)&7)+.5f)*side*.125f;
                out.size=.78f+(p>>30)*.147f;
                out.y=float(p&4095)*.25f;
                U count=((p>>24)&63)*(l==6?4:1);
                out.width=count<2?out.size:count<5?(l==4?1.f:1.28f):count<10?(l==4?1.f:1.5f):
                    (l==4?1.04f:l==5?1.82f:3.37f);
                out.light=54.f+10.4f*((p>>18)&7);
#if H18_MODE>=5
                U kind=(p>>21)&7;
                float patch=.86f+.00112f*(h>>24);
                out.size*=patch;
                out.light*=.917f+.000655f*((h>>8)&255);
                if(kind>=4){
                    // A wall that spans the whole 128 m footprint floats
                    // against the incline. Keep only a compact rocky knot.
                    out.width=out.size*(count<3?1.f:1.04f);
                    out.y-=l==4?1.1f:l==5?2.3f:3.2f;
                }else if(count>1){
                    out.width*=patch*(l==4?1.04f:l==5?.92f:.82f);
                    out.size*=l==4?1.10f:1.02f;
                }
#endif
            }
        }
        return row;
    }
};
static Directory catalogue;
