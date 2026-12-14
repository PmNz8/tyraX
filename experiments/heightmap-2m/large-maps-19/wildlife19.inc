// Colour-only triangles in the existing GS context. Use the same homogeneous
// divide, depth units and viewport as the stage 18 near vegetation path.
struct Point3 {float x,y,z;};
struct Face {B a,b,c,pad;};
struct Model {U points,faces,frames,vertices,indices,paint;};
struct Screen {float x,y,w;};
struct Projection {
    float x,y,z,wx,wy,wz,rx,rz,ux,uy,uz,depth,offset;
    void start(const Surface& surf){
        auto& core=tx::view.core.renderer3D;
        const auto* p=core.getViewProj().data;
        const auto* proj=core.getProjection().data;
        wx=p[3];wy=p[7];wz=p[11];
        rx=p[0]*32768.f;rz=p[8]*32768.f;
        ux=p[1]*32768.f;uy=p[5]*32768.f;uz=p[9]*32768.f;
        depth=proj[14]*8388607.5f;
        offset=(1.f-proj[10])*8388607.5f;
        x=surf.clip.x;y=surf.clip.y;z=surf.clip.z;
    }
    Screen project(float a,float b,float c) const{
        return {rx*a+rz*c,ux*a+uy*b+uz*c,wx*a+wy*b+wz*c};
    }
    using D=unsigned long long;
    D pixel(Screen p) const{
        if(p.w<.65f)return 0;
        float inv=1.f/p.w;
        float u=32768.f+p.x*inv,v=32768.f+p.y*inv;
        // Allow hardware scissoring outside the TV rectangle, but never wrap
        // a GS coordinate for an animal crossing behind the chase camera.
        if(u<=0||v<=0||u>=65535.f||v>=65535.f)return 0;
        return GS_SET_XYZ(U(u),U(v),U(depth*inv+offset));
    }
};
struct Mesh : Projection {
    static constexpr I MaxFaces=1100;
    alignas(64) qword_t packet[MaxFaces*2+8];
    D pixels[128];
    U faces,limited,nearLod;
    void begin(const Surface& s){
        start(s);faces=limited=nearLod=0;
    }
    void tri(U color,D a,D b,D c){
        if(!a||!b||!c)return;
        auto out=packet+4+faces*2;
        out[0].dw[0]=0x3f80000000000000ull|color;
        out[0].dw[1]=a;
        out[1].dw[0]=b;
        out[1].dw[1]=c;
        ++faces;
    }
    bool animal(const Den& d,const Pose& m,float w,float slopeX,float slopeZ){
        if(w<=1.15f)return false;
        bool coarse=w>(d.kind==Hare?19.f:d.kind==Boar?28.f:34.f);
        const auto& model=reinterpret_cast<const Model*>(wild19)[d.kind*2+coarse];
        if(faces+model.faces+6>MaxFaces){++limited;return false;}
        nearLod+=!coarse;
        U i=U(m.phase);
        assert(i<model.frames&&model.points<=128);
        float mix=m.phase-float(i);
        auto base=reinterpret_cast<const Point3*>(wild19+model.vertices);
        auto p=base+model.points*i;
        auto q=i+1==model.frames?base:p+model.points;
        auto index=reinterpret_cast<const Face*>(wild19+model.indices);
        auto rgb=reinterpret_cast<const U*>(wild19+model.paint)+model.faces*i;
        float ox=m.x-x,oy=m.y-y,oz=m.z-z;
        float sy=m.scale,cs=m.c*sy,sn=m.s*sy;
        if(!coarse&&d.kind<Gull&&w>3.5f){
            // A small depth-tested, translucent footprint shares the body
            // packet. Opaque face colours carry GS alpha 128.
            constexpr float a[]={1,.5f,-.5f,-1,-.5f,.5f,1};
            constexpr float b[]={0,.866f,.866f,0,-.866f,-.866f,0};
            float r=d.kind==Boar?.48f:.21f;
            float w=d.kind==Boar?.23f:.115f;
            D previous=0;
            D center=pixel(project(ox,oy+.022f,oz));
            for(I j=0;j<=6;j++){
                float dx=cs*r*a[j]+sn*w*b[j],dz=sn*r*a[j]-cs*w*b[j];
                D next=pixel(project(ox+dx,oy+.022f+slopeX*dx+slopeZ*dz,oz+dz));
                if(j)tri(0x390e1213u,center,previous,next);
                previous=next;
            }
        }
        // The GLB looks along +Z. Apply the same root translation to both
        // skins. Use a first-order slope frame only over a single footprint.
        for(U j=0;j<model.points;j++){
            float a=p[j].x+mix*(q[j].x-p[j].x);
            float b=p[j].y+mix*(q[j].y-p[j].y);
            float c=p[j].z+mix*(q[j].z-p[j].z);
            float dx=cs*c+sn*a,dz=sn*c-cs*a;
            float dy=sy*(b+m.bank*a)+slopeX*dx+slopeZ*dz;
            pixels[j]=pixel(project(ox+dx,oy+dy,oz+dz));
        }
        // Two-sided wing and ear surfaces are intentional in the supplied rigs.
        // A bird can pass between the camera and the dragon. Soften very
        // close silhouettes, without changing reach or excluding the catch.
        U fade=w>=3.5f?0u:(128u-U((w-1.15f)*(128.f/2.35f)))<<24;
        for(U j=0;j<model.faces;j++){
            auto t=index[j];
            tri(rgb[j]-fade,pixels[t.a],pixels[t.b],pixels[t.c]);
        }
        return true;
    }
    void submit(){
        if(!faces)return;
        qword_t* p=packet;
        p[0].dw[0]=GIF_SET_TAG(2,0,0,0,GIF_FLG_PACKED,1);
        p[0].dw[1]=GIF_REG_AD;
        p[1].dw[0]=GS_SET_TEST(0,0,0,0,0,0,1,2);
        p[1].dw[1]=GS_REG_TEST_1;
        p[2].dw[0]=GS_SET_PRIM(3,0,0,0,1,0,0,0,0);
        p[2].dw[1]=GS_REG_PRIM;
        p[3].dw[0]=GIF_SET_TAG(faces,0,0,0,GIF_FLG_REGLIST,4);
        p[3].dw[1]=0x5551u;
        auto e=p+4+faces*2;
        e[0].dw[0]=GIF_SET_TAG(1,1,0,0,GIF_FLG_PACKED,1);
        e[0].dw[1]=GIF_REG_AD;
        e[1].dw[0]=GS_SET_TEST(1,7,0,0,0,0,1,2);
        e[1].dw[1]=GS_REG_TEST_1;
        Tyra::path3Fence();
        dma_channel_wait(DMA_CHANNEL_GIF,0);
        dma_channel_send_normal(DMA_CHANNEL_GIF,p,6+faces*2,0,0);
        dma_channel_wait(DMA_CHANNEL_GIF,0);
    }
};
