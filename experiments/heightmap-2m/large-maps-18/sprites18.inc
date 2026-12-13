// Path 3 follows the normal VIF1 drain and Path 1 FINISH. A second FINISH
// orders the sprites before the release fence, panel and flip. Never skip
// the terrain, sky, controller or settlement draw in a populated view.
struct Sprites {
    struct ST {U first,second,mirrorFirst,mirrorSecond;};
    ST texture[64];
    static constexpr I MaxSprites=2304;
    alignas(64) qword_t packet[6+3*MaxSprites+2];
    float wx,wy,wz,rx,rz,ux,uy,uz,width,depth,offset;
    float cx,cy,cz,height;
    I count;
#if H18_ORDER==2
    // A front silhouette may blend against sky and then hide the stand
    // behind it. Only reorder the near sprites. Each list has a bounded
    // reserve and spills to the ordinary stream without dropping a sprite.
    static constexpr int Near=448,Depths=48;
    qword_t foreground[Near*3];
    H next[Near],head[Depths];
    I saved;
    qword_t* request(float w){
        if(w>=192.f||saved>=Near)return packet+6+(count++-saved)*3;
        I bin=std::clamp(I(w*.25f),0,Depths-1);
        I n=saved++;
        next[n]=head[bin];head[bin]=H(n+1);++count;
        return foreground+n*3;
    }
    void order(){
        qword_t* p=packet+6+(count-saved)*3;
        for(I i=Depths-1;i>=0;--i)for(I j=head[i];j;j=next[j-1]){
            auto* in=foreground+3*(j-1);
            asm volatile(
                "lq $8,0(%0)\n\tlq $9,16(%0)\n\tlq $10,32(%0)\n\t"
                "sq $8,0(%1)\n\tsq $9,16(%1)\n\tsq $10,32(%1)"
                : : "r"(in),"r"(p) : "$8","$9","$10","memory");
            p+=3;
        }
    }
#else
    qword_t* request(float){return packet+6+count++*3;}
#endif

    void init(const Tile18* tiles,U n){
        assert(n<=64);
        for(U i=0;i<n;++i){
            const auto& t=tiles[i];
            U u=U(8192*t.s),v=U(8192*t.u),a=U(4096*t.t)<<16,b=U(4096*t.v)<<16;
            texture[i]={u|a,v|b,v|a,u|b};
        }
    }
#if H18_MODE>=16
    void registerWood(const Tile18* t){
        for(int i=0;i<7;i++){
            U u=U(8192*t[i].s),v=U(8192*t[i].u),a=U(4096*t[i].t)<<16,b=U(4096*t[i].v)<<16;
            texture[i+53]={u|a,v|b,v|a,u|b};
        }
    }
    inline void softUV(const Plant18& q,U id,qword_t* p)const{
        auto& m=texture[52+id];
        bool flip=q.hash&16384;
        p[0].dw[1]=flip?m.mirrorFirst:m.first;
        p[1].dw[1]=flip?m.mirrorSecond:m.second;
    }
#endif
    void begin(const Surface::Clip& clip){
        auto& core=tx::view.core.renderer3D;
        const auto* p=core.getViewProj().data;
        const auto* proj=core.getProjection().data;
        wx=p[3];wy=p[7];wz=p[11];
        rx=p[0]*32768.f;rz=p[8]*32768.f;
        ux=p[1]*32768.f;uy=p[5]*32768.f;uz=p[9]*32768.f;
        width=proj[0]*32768.f;height=-proj[5]*32768.f;
        depth=proj[14]*8388607.5f;
        offset=(1.f-proj[10])*8388607.5f;
        cx=clip.x-16384.f;cy=clip.y;cz=clip.z-16384.f;
#if H18_MODE>=8 && H18_VECTOR
        vectorSetup(clip);
#endif
        count=0;
#if H18_ORDER==2
        std::memset(head,0,sizeof(head));saved=0;
#endif
    }
    bool quad(const Tile18& t,U id,float x,float y,float z,float sx,float sy,float light,U h){
        x-=cx;y-=cy;z-=cz;
        float w=wx*x+wy*y+wz*z;
        if(w<=.8f)return true;
        float inv=1.f/w;
        float px=32768.f+(rx*x+rz*z)*inv,py=(ux*x+uy*y+uz*z)*inv;
        float inc=sx*width*inv;
        bool flip=h&16384;
        float l=px+inc*(flip?-t.r:t.l),r=px+inc*(flip?-t.l:t.r);
        if(l>36360||r<29176)return true;
        // First order vertical derivative of the perspective divide.
        const float k=sy*inv*(uy-wy*py);
        float b=32768.f+py+k*t.b,a=32768.f+py+k*t.h;
        if(a>36360||b<29176||b<=a)return true;
        if(count>=MaxSprites)return false;
        U col=U(light*.974f);
        U fog=w<=230?255:U((8240.f-w)*(255.f/8010.f));
        U zf=U(depth*inv+offset)|(fog<<24);
        auto& v=texture[id];
        qword_t* q=request(w);
        q[0].dw[0]=(0x3f80000080000000ull|(col*0x010101u));
        q[0].dw[1]=flip?v.mirrorFirst:v.first;
        q[1].dw[0]=GS_SET_XYZ(U(l),U(a),zf);
        q[1].dw[1]=flip?v.mirrorSecond:v.second;
        q[2].dw[0]=GS_SET_XYZ(U(r),U(b),zf);
        q[2].dw[1]=0;
        return true;
    }
#if H18_MODE>=7
#if H18_MODE>=8 && H18_VECTOR
#include "vector18.inc"
#else
#include "fast18.inc"
#endif
#endif
#if H18_MODE>=9
#include "roof18.inc"
#endif
    void send(Tyra::Texture* texture,Report& r){
        if(!count)return;
        U start=tx::stamp();
#if H18_ORDER==2
        order();
#endif
        auto& renderer=tx::view.core;
        auto& mgr=renderer.texture;
        auto buffers=mgr.useTexture(texture);
        mgr.updateClutBuffer(buffers.clut);
        const auto& tb=*buffers.core;
        const auto& cl=mgr.clut;
        // GS alpha test on filtered texels. Reject leaves below the chosen
        // coverage. A failed pixel writes neither colour nor depth.
        auto* p=packet;
        p[0].dw[0]=GIF_SET_TAG(4,0,0,0,GIF_FLG_PACKED,1);
        p[0].dw[1]=GIF_REG_AD;
        p[1].dw[0]=GS_SET_TEX0(tb.address>>6,tb.width>>6,tb.psm,tb.info.width,tb.info.height,
                  tb.info.components,0,cl.address>>6,cl.psm,cl.storage_mode,cl.start,cl.load_method);
        p[1].dw[1]=GS_REG_TEX0_1;
        p[2].dw[0]=GS_SET_TEX1(1,0,1,1,0,0,0);
        p[2].dw[1]=GS_REG_TEX1_1;
        p[3].dw[0]=GS_SET_TEST(1,6,H18_ALPHA,0,0,0,1,2);
        p[3].dw[1]=GS_REG_TEST_1;
        p[4].dw[0]=GS_SET_PRIM(6,0,1,1,(H18_MODE>=7&&H18_BLEND),0,1,0,0);
        p[4].dw[1]=GS_REG_PRIM;
        p[5].dw[0]=GIF_SET_TAG(count,0,0,0,GIF_FLG_REGLIST,6);
        p[5].dw[1]=0xf43431u;
        auto* end=p+6+count*3;
        end[0].dw[0]=GIF_SET_TAG(1,1,0,0,GIF_FLG_PACKED,1);
        end[0].dw[1]=GIF_REG_AD;
        end[1].dw[0]=GS_SET_TEST(1,7,0,0,0,0,1,2);
        end[1].dw[1]=GS_REG_TEST_1;
        dma_channel_wait(DMA_CHANNEL_GIF,0);
        dma_channel_send_normal(DMA_CHANNEL_GIF,p,8+count*3,0,0);
        dma_channel_wait(DMA_CHANNEL_GIF,0);
#if H18_PROFILE
        U wait=tx::stamp();timing.sprite=wait-start;
#endif
        renderer.sync.align2D();
#if H18_PROFILE
        timing.spTail=tx::stamp()-wait;
#endif
        ++r.bags;r.submit+=tx::stamp()-start;
    }
};
