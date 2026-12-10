// Separate diagnostic executable. Tape entries contain no heights. Reinstall
// the recorded keys from PAGES.BIN before entering each measured bracket.
struct Step {
    double x,z,eye,yaw,pitch;
    unsigned cap,n,count,page,hash,tri,kept,reset;
};
static_assert(sizeof(Step)==72);
int main(){
    using namespace study;
    auto& p=pool.picker;auto& s=pool.mesh;auto& b=pool.banks[0];
    tx::init();if(!media.dvd.mount())fail(5,0);
    mat.init(true);s.local=true;s.arithmetic=2;
    for(auto& g:s.grids)for(auto* arr:{&g.h,&g.lo,&g.hi})arr->reserve(81);
    for(U i=0;i<16;i++)b.guard[i]=b.tail[i]=0x57cde4a9;
    static U samples[1500][21];
    const B* ptr=input+66564;
    U length=Drive::le(ptr);ptr+=4;
    if(!length||length>1500)fail(60,length);
    for(U k=0;k<length;k++){
        Step a;std::memcpy(&a,ptr,sizeof(a));ptr+=sizeof(a);
        if(a.reset){
            for(auto& slot:media.slots)slot.key=none;
            media.index();p.reset({0,0,32768,4096,7168,192,972,16,3,1});
        }
        if(a.page!=none){
            Events e;media.count=0;media.demand.clear();media.request(a.page);
            media.service(k,e,false,false,0);
            if(media.pending!=a.page)fail(61,k);
            int state=0;
            for(I j=0;j<600&&!state;j++){state=media.dvd.poll();if(!state)graph_wait_vsync();}
            if(state!=1||!media.install(k,e)||e.hash!=a.hash||e.done!=a.page)fail(62,k);
            media.pending=none;
        }
        p.n=a.n;p.count=a.count;
        if(a.n>Max||a.count>Max)fail(63,k);
        std::memcpy(p.active,ptr,p.n*8);ptr+=p.n*8;
        std::memcpy(p.plan,ptr,p.count*8);ptr+=p.count*8;
        for(I i=0;i<p.n;i++){
            auto [key,q]=p.active[i];I e=level(key),x=ix(key),z=iz(key);
            I idx=media.find(bank(key));if(idx<0)fail(64,k);
            pool.nodes[i]={e,x,z,2,q};
            pool.raw[i]=media.slots[idx].h+65*((z*8)%64)+(x*8)%64;
        }
        Camera cam{a.x,a.z,a.yaw*rad,a.pitch*rad,a.eye,4096,0,0,32768,16,I(a.cap),2,I(a.reset)};
        U first=stamp();
        s.start(cam,pool.nodes,p.n,reinterpret_cast<const float*>(input),pool.tiles,b.buf);
        s.bake(pool.raw);
        U baked=stamp();
        Budget{s,p}.submit(true);
        U packed=stamp();
        if(s.m.overflow||s.m.sent!=I(a.tri)||s.extras[15]!=a.kept||!s.captured)fail(65,k);
        U begin=stamp();
        tx::begin(cam.x,cam.z,cam.eye,cam.yaw,cam.pitch);
        U begun=stamp();
        I n=3*s.m.sent;
        mat.map(b.buf,n);
        U mapped=stamp();
        U before=H5_VALIDATE?digest(b.buf,n*16):0;
        U seq=Tyra::Vif1Queue::lastSequence();
        waits=commands=calls=insideWait=zeroSize=0;
        U ready=stamp();
        tx::send(n,b.buf);
        U sent=stamp();
        Tyra::Vif1Queue::drain();
        U drained=stamp();
        tx::view.core.sync.align3D();
        for(I j=0;j<(n+tx::span-1)/tx::span;j++){
            auto& bag=tx::bags[j];
            if(!bag.immutableRegistered)fail(47,k);
            bag.releaseImmutableStreams();
            if(bag.immutableRegistered)fail(48,k);
        }
        U finished=stamp();
        U issued=Tyra::Vif1Queue::lastSequence()-seq;
        tx::finish();
        check(k,n,before);
        const U row[]={baked-first,packed-baked,begun-begin,mapped-begun,sent-ready,drained-sent,
            finished-drained,a.tri,a.kept,digest(b.buf,n*16),digest(mat.uv,n*16),issued,
            U(s.m.vertices),U(s.m.changed),U(s.m.cellTests),U(s.m.tiles),U(s.m.extra),calls,commands,insideWait,U(s.extras[18])};
        static_assert(sizeof(row)==sizeof(samples[k]));
        std::memcpy(samples[k],row,sizeof(row));
    }
    if(ptr!=inputEnd)fail(66,length);
    auto f=fopen("host:H6.bin","wb");if(!f)fail(67,0);
    write(f,samples,length*sizeof(samples[0]));fclose(f);
    auto end=fopen("host:H6.done","wb");write(end,&length,4);fclose(end);
    SleepThread();return 0;
}
