    inline bool project(const Plant18& q,float dx,float dy,float dz,float alpha,Report& r
#if H18_MODE>=16
                        ,U wood=0
#endif
    ){
        const auto& g=q.icon;
        float w=wx*dx+wy*dy+wz*dz;
        if(w<=1.5f)return false;
        float a=rx*dx+rz*dz;
        float extent=3600.f*w;
        if(a+width*g.right < -extent||a+width*g.left > extent)return false;
        float inv=1.f/w;
        float px=32768.f+a*inv,py=(ux*dx+uy*dy+uz*dz)*inv;
        float k=inv*(uy-wy*py);
        float b=32768.f+py+k*g.bottom,top=32768.f+py+k*g.top;
        if(top>36360||b<29176||b<=top)return false;
        float u=width*inv;
        float l=px+u*g.left,x1=px+u*g.right;
        if(l<1||x1>65534||top<1||b>65534)return false;
        if(count>=MaxSprites){++r.overflow;return false;}
        U fog=w<=230.f?255:U((8240.f-w)*(255.f/8010.f));
        U zf=U(depth*inv+offset)|(fog<<24);
        qword_t* dst=request(w);
        dst[0].dw[0]=0x3f80000000000000ull|(g.rgb|(U(alpha*128.f)<<24));
        dst[0].dw[1]=g.uv0;
        dst[1].dw[0]=GS_SET_XYZ(U(l),U(top),zf);
        dst[1].dw[1]=g.uv1;
        dst[2].dw[0]=GS_SET_XYZ(U(x1),U(b),zf);
        dst[2].dw[1]=0;
#if H18_MODE>=16
        if(wood)softUV(q,wood,dst);
#endif
#if H18_PROFILE
        timing.area+=U(std::max(0.f,std::min(x1,36352.f)-std::max(l,29184.f))*
            std::max(0.f,std::min(b,36352.f)-std::max(top,29184.f))*(1.f/256));
#endif
        r.cardV+=2;
        return true;
    }
