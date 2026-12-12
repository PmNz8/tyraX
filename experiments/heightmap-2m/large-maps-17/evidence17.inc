// Validation executables only. Record exactly what was sent, after the
// existing frame fences. No colour oracle or extra witness I/O in PLAY.
static FILE* evidence17;
struct Witness17 {std::uint16_t r,g,b,u,v;};
alignas(64) static Witness17 strip17[3*7168];
void witness17(U k,U n){
    U offset=0;
    for(U i=0;offset<n;i++){
        auto& bag=tx::bags[i];
        if(!bag.count||offset+bag.count>n)fail(51,k);
        auto* colors=bag.color->many;
        if(!colors||reinterpret_cast<const void*>(colors)!=paint17+offset)fail(52,k);
        for(U j=0;j<bag.count;j++,offset++){
            auto& w=strip17[offset];
            const auto& c=paint17[offset];
            if(!(c.a==128&&c.r>=0&&c.r<=255&&c.g>=0&&c.g<=255&&c.b>=0&&c.b<=255))fail(53,k);
            auto Q=[](float channel){return std::uint16_t(channel*256.f+.5f);};
            w.r=Q(c.r);w.g=Q(c.g);w.b=Q(c.b);
            if(bag.texture){
                const auto& t=bag.texture->coordinates[j];
                if(!(t.x>=0&&t.x<=1&&t.y>=0&&t.y<=1&&t.z==1&&t.w==1))fail(54,k);
                w.u=std::uint16_t(t.x*4096.f);w.v=std::uint16_t(t.y*4096.f);
            }else w.u=w.v=65535;
        }
    }
    const U meta[]={k,n,U(segments17),U(mipReady17),mipSends17};
    write(evidence17,meta,sizeof(meta));
    const auto& s=pool.mesh;
    U included[6]{};
    for(I i=0;i<s.n;i++)if(!s.emergency&&(s.take>=s.n||s.rank[i]<s.take))
        included[i>>5]|=(1u<<(i&31));
    write(evidence17,included,sizeof(included));
    write(evidence17,strip17,n*sizeof(Witness17));
}
