// Untimed host reconstruction. Build against D2 without the new classifications.
#include "topology.cpp"
static constexpr I room=48000;
static Node nodes[Max];
static const float* raw[Max];
static Tile all[81+3*Max];
static Record expanded[3*room];
API void rebuild(double* pose,Mark* plan,I count,Mark* active,I length,I cap,const B* pages,const float* base,
                 Tile* tiles,Record* bank,I* counts,double* ground,std::int64_t* stats){
    picker.reset({0,0,32768,4096,7168,192,972,16,3,1});
    picker.count=count;std::copy_n(plan,count,picker.plan);
    core.local=true;core.arithmetic=2;
    for(I i=0;i<length;i++){
        auto [key,q]=active[i];I e=level(key),x=ix(key),z=iz(key);
        nodes[i]={e,x,z,2,q};
        // Count all preceding complete levels directly, independently of the EE index.
        I l=e-2,dim=256>>l;
        U offset=0;for(I size=256;size>dim;size/=2)offset+=size*size;
        auto src=reinterpret_cast<const float*>(pages+16960*(offset+(z/8)*dim+x/8)+16);
        raw[i]=src+65*(z%8)*8+(x%8)*8;
    }
    Camera cam{pose[0],pose[1],pose[2],pose[3],pose[4],4096,0,0,32768,16,cap,2,1};
    core.start(cam,nodes,length,base,tiles,bank);
    core.bake(raw);Budget{core,picker}.submit(true);
    counts[0]=core.m.sent;counts[1]=core.m.tiles;counts[2]=core.extras[7];counts[3]=core.extras[15];
    ground[0]=probe(core,pose[0],pose[1]);ground[1]=probe(core,pose[5],pose[6]);
    verifyCut(stats);
}
API I proof(Record* out){return closed(out,all,room);}
API I uncut(Tile* tiles){
    core.stream=expanded;core.output=tiles;core.cam.cap=room;core.cam.all=2;
    core.take=Max;core.emergency=false;core.rewind();core.pack();
    assert(!core.m.overflow);
    return core.m.tiles;
}
