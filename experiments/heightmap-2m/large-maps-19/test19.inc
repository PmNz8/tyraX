// Diagnostic driver only. Same movement edges and hunt buffer as on the disc.
struct Test {
    struct Row {
        U step,panel,service,interval,terrain,fauna,draw,active,drawn,birds,tris,lod0,limit,missing,mask;
        U id,kind,biome,ready,tap,hit,total,tired,started,done,invalid,bytes,blocked,reason,gs,heap;
        U roofs,leaves,rocks,quads,overflow,terrainTris,clip,pages,clock;
        float px,pz,py,h,yaw,range,dx,dz,dy,energy,move,speed;
        U evicted,waiting,focusLod,age;
    };
    static_assert(sizeof(Row)==56*4);
    Row rows[6000];
    U length=0;
    float x=19449.5f,z=13324.25f,yaw=0,height=10,pitch=18,energy=72,forward=1;
    I mode=0,tap=-1,step=0;
    U erased=0,loadedAgain=0;
    void start(Pilot& p){
        if(FILE* cfg=fopen("host:T19.cfg","r")){
            int n=fscanf(cfg,"%f %f %f %f %f %f %f %d %d",&x,&z,&yaw,&height,&pitch,&energy,&forward,&mode,&tap);
            fclose(cfg);assert(n==9);
        }
        p.x=x;p.z=z;p.yaw=p.heading=yaw;p.h=height;p.pitch=pitch;p.fly=height>2;
        game.energy=energy;
    }
    void control(Pilot& p,bool pending,double dt,bool& jump){
        if(pending){p.vx=p.vz=0;return;}
        I k=step++;
        if(mode==8&&(k==100||k==200||k==300||k==400||k==500)){
            // The short trip fits in 51 optical slots. Force both the 8x8
            // animal window and the installed L2 slot to be replaced.
            const float stops[5][2]={{23168,14464},{9600,23936},{32608,7488},{19449.5f,13324.25f},{x,z}};
            auto& target=stops[k/100-1];
            p.x=target[0];p.z=target[1];p.h=height;
            p.admitted=false;p.previous=NAN;p.vx=p.vz=0;
            jump=true;return;
        }
        if(mode==2&&(k==105||k==230)){
            p.x=k==105?23168:x;p.z=k==105?14464:z;p.h=height;
            p.admitted=false;p.previous=NAN;p.vx=p.vz=0;
            jump=true;return;
        }
        bite19=k==tap||(mode==8&&k==39)||(mode==1&&game.focus.ready)||(mode==2&&(k==39||k==260||k==5120));
        bool toggle=mode==5&&(k==135||k==515);
        p.drive(dt,forward,0,mode==6?.7:0.,0,toggle,k==0&&mode==7,false,0);
    }
    void trace(U k,bool staging,U first,U end,U interval,U control,U packed,U send,U uv,
               const Events& e,const Contact& foot,const Shot& q,const Pilot& a,const Surface& s,
               const Cache& m,const flora::Report& r){
        const auto& g=game;auto t=g.focus;
        assert(k<std::size(rows));
        length=k+1;
        U waiting=0,age=0,lod=none;
        auto& history=g.population.trail;
        if(history.tail){
            auto& previous=history.history[(history.tail-1)&127];
            waiting=history.remaining(previous.id,g.now);
            age=g.now-previous.at;
            if(mode==8&&!staging){
                U id=previous.id;
                auto& local=g.population.near[0][((id-1)>>10)&7][(id-1)&7];
                if(local.id!=id&&!erased)erased=k;
                if(erased&&local.id==id&&local.hidden&&!loadedAgain)loadedAgain=k;
            }
        }
        for(I i=0;i<g.count;i++){
            const auto& v=g.visible[i];
            if(v.home->id==t.id)lod=v.depth>(t.kind==Hare?19.f:t.kind==Boar?28.f:34.f);
        }
        rows[k]={k,U(staging),end-first,interval,packed-control+send+uv,g.cpu,g.draw,g.active,g.drawn,
                 g.sky,g.mesh.faces,g.mesh.nearLod,g.mesh.limited,g.unknown,g.mask,
                 t.id,U(t.kind),U(t.biome),U(t.ready),U(bite19),g.hit,g.caught,U(tired19),
                 e.start,e.done,e.invalid,e.bytes,e.blocked,foot.reason,q.bytesGS,__malloc_max_total_mem,
                 q.submitted, U(flora::forest.leaves.used),U(flora::forest.stone.used),
                 U(flora::forest.sprites.count),r.overflow,U(s.m.sent),q.clip,U(m.n),g.now,
                 float(q.px),float(q.pz),q.actorY,float(a.h),float(a.yaw),
                 t.range,t.dx,t.dz,t.dy,g.energy,float(foot.moved),sqrtf(float(a.vx*a.vx+a.vz*a.vz)),e.evicted,waiting,lod,age};
    }
    void save(){
        if(mode==8)printf("H19 den evicted=%u loadedAgain=%u\n",erased,loadedAgain);
        auto* out=fopen("host:H19.bin","wb");
        if(!out||fwrite(rows,sizeof(Row),length,out)!=length)abort();
        fclose(out);
    }
};
static Test test;
