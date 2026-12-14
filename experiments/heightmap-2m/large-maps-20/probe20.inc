// Instrumented build only. Input segments exercise the very same integration
// as the pad. Frozen optical tours still own their original poses and views.
struct Test {
    struct Cmd {
        I duration,keys;
        float roll,pull,look,tilt,trim;
    };
    Cmd plan[64];
    I count=0,current=0,held=0,tick=-1;
    struct Row {
        U step,panel,service,interval,control,fauna,draw,active,drawn,birds,tris,lod0,limit,missing,mask;
        U id,kind,biome,ready,tap,hit,total,tired,started,done,invalid,bytes,blocked,reason,gs,heap;
        U roofs,leaves,rocks,quads,overflow,terrainTris,clip,pages,clock;
        float px,pz,py,h,yaw,range,dx,dz,dy,energy,move,speed;
        U evicted,mode,pressure,hud;
        float vy,phase,beat,roll,nose,heading,course,orbit,pitch,eye,fov,boom,raised,ground,next,
              error,required,wing,clear,rate,air,flap,cruise,pan,eyeClear,camX,camZ;
        I command;
        U actor,choose,align,queue;
    };
    static_assert(sizeof(Row)==88*4);
    Row rows[5100];
    U length=0;
    void start(Pilot& p){
        auto* cfg=fopen("host:T19.cfg","r");
        if(!cfg)abort();
        float x,z,yaw,height,initial,e;
        auto& r=flight20::ride;
        auto& t=r.tune;
        int n=fscanf(cfg,"%f %f %f %f %f %f %f %f %f %f",&x,&z,&yaw,&height,&initial,&e,
                     &t.spread,&t.zoom,&t.inertia,&t.sink);
        if(n!=10)abort();
        while(count<I(std::size(plan))){
            Cmd& c=plan[count];
            n=fscanf(cfg,"%d %d %f %f %f %f %f",&c.duration,&c.keys,&c.roll,&c.pull,&c.look,&c.tilt,&c.trim);
            if(n!=7)break;
            ++count;
        }
        fclose(cfg);
        p.x=x;p.z=z;p.yaw=p.heading=yaw;p.h=height;p.pitch=18;p.fly=height>2;
        r.start(yaw,height,initial);game.energy=e;tired19=e<=0;
    }
    void control(Pilot& p,bool pending,double dt,bool&){
        if(pending){p.vx=p.vz=0;return;}
        ++tick;
        flight20::Stick u;
        if(current<count){
            const auto& c=plan[current];
            u={c.roll,c.pull,c.look,c.tilt,c.trim,bool(c.keys&1),bool(c.keys&2),!held&&bool(c.keys&4)};
            bite19=(!held&&(c.keys&8))||((c.keys&16)&&game.focus.ready);
            if(++held==c.duration){++current;held=0;}
        }
        flight20::ride.step(p,u,dt,tired19);
    }
    void trace(const Camera& cam,U controlTicks,U k,bool staging,U first,U end,U interval,U control,
               U packed,U send,U uv,const Events& e,const Contact& foot,const Shot& q,const Pilot& a,
               Surface& s,const Cache& m,const flora::Report& r,U choice,U fence){
        const auto& g=game;const auto& t=g.focus;
        const auto& f=flight20::ride;
        if(k>=std::size(rows))abort();
        length=k+1;
        float gap=999;
        if(f.active&&!staging){
            gap=float(cam.eye-ahead(s,cam.x,cam.z));
        }
        rows[k]={k,U(staging),end-first,interval,controlTicks,g.cpu,g.draw,g.active,g.drawn,
                 g.sky,g.mesh.faces,g.mesh.nearLod,g.mesh.limited,g.unknown,g.mask,
                 t.id,U(t.kind),U(t.biome),U(t.ready),U(bite19),g.hit,g.caught,U(tired19),
                 e.start,e.done,e.invalid,e.bytes,e.blocked,foot.reason,q.bytesGS,__malloc_max_total_mem,
                 q.submitted,U(flora::forest.leaves.used),U(flora::forest.stone.used),
                 U(flora::forest.sprites.count),r.overflow,U(s.m.sent),q.clip,U(m.n),g.now,
                 float(q.px),float(q.pz),q.actorY,float(a.h),float(a.yaw),
                 t.range,t.dx,t.dz,t.dy,g.energy,float(foot.moved),sqrtf(float(a.vx*a.vx+a.vz*a.vz)),
                 e.evicted,U(f.mode),U(s.extras[7]),g.panel.n,
                 f.rise,f.phase,f.pulse,f.bank,f.nose,float(a.heading),f.course,f.orbit,float(cam.pitch/rad),
                 float(cam.eye),f.fov,f.boom,q.cameraRaise,float(foot.ground),float(foot.nextGround),
                 float(foot.visible-foot.ground),float(foot.asked),q.wing,q.clearance,
                 f.rate,f.airMix,f.flap,f.cruise,f.pan,gap,float(cam.x),float(cam.z),
                 tick,q.actorTicks,choice,fence,e.missing};
    }
    void save(){
        auto* out=fopen("host:H19.bin","wb");
        if(!out||fwrite(rows,sizeof(Row),length,out)!=length)abort();
        fclose(out);
    }
};
static Test test;
