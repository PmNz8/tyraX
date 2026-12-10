// Included inside Surface. The camera, immutable source revision and all
// conservative grid intervals are fixed between start() and final submission.
struct Plane {float x,y,z;};
struct Clip {
    float x,z,y,r2,ax,bx,az,bz;
    Plane p[4];
    bool wedge;
    void set(const Surface& s){
        x=float(s.cam.x);z=float(s.cam.z);y=float(s.cam.eye);r2=float(s.cam.r*s.cam.r);
        ax=s.a0;az=s.b0;bx=s.a1;bz=s.b1;
        wedge=s.a0!=0||s.b0!=0;
        constexpr double t=.5773502691896258;
        double a=t*s.cs,b=-t*s.sn;
        p[0]={float(a*s.dx+s.dz),float(b),float(a*s.dz-s.dx)};
        p[1]={float(a*s.dx-s.dz),float(b),float(a*s.dz+s.dx)};
        p[2]={float((a-s.sn)*s.dx),float(b-s.cs),float((a-s.sn)*s.dz)};
        p[3]={float((a+s.sn)*s.dx),float(b+s.cs),float((a+s.sn)*s.dz)};
    }
};
Clip clip;
bool captured=false;
#if H6_LIST
struct Range {float lo,hi;};
Range ranges[Max][4];
void setRanges(I slot,const Grid& g){
    for(I i=0;i<2;i++)for(I j=0;j<2;j++){
        I k=i*4+j*36;
        auto& r=ranges[slot][i*2+j];
        r={g.lo[k],g.hi[k]};
        for(I v=0;v<5;v++)for(I u=0;u<5;u++){
            I t=k+v*9+u;
            r.lo=std::min(r.lo,g.lo[t]);r.hi=std::max(r.hi,g.hi[t]);
        }
    }
}
#endif
#if H5_REUSE
// 81 root positions, then four disjoint children of each grid slot. Bit 16
// distinguishes empty from uncomputed. Never reuse across separate frames.
U masks[81+4*Max];
#endif
// At 32 km each absolute coordinate loses under .002 m in EE float.
// The filter remains wider than the combined dot-product and origin error.
static constexpr float band=H6_BATCH?.03125f:.125f;
static constexpr float radial=H6_BATCH?256.f:512.f;
static float sq(float x){return x*x;}
// -1 outside, +1 inside, 0 straddling a plane or a rounding guard.
I horizontal(float x,float z,float h)const{
    float a=std::abs(x),b=std::abs(z);
    if(sq(std::max(a-h,0.f))+sq(std::max(b-h,0.f))>clip.r2+radial)return -1;
    bool full=sq(a+h)+sq(b+h)<clip.r2-radial;
    if(clip.wedge){
        float l=clip.ax*x+clip.az*z,r=clip.bx*x+clip.bz*z;
        float u=h*(std::abs(clip.ax)+std::abs(clip.az)),v=h*(std::abs(clip.bx)+std::abs(clip.bz));
        if(l+u < -band||r+v < -band)return -1;
        full=full&&l-u>band&&r-v>band;
    }
    return full;
}
bool cellXZ(I x,I z,I size){
    float h=.5f*size,X=(float(x)-clip.x)+h,Z=(float(z)-clip.z)+h;
    float rr=sq(std::max(std::abs(X)-h,0.f))+sq(std::max(std::abs(Z)-h,0.f))-clip.r2;
    if(rr>radial)return false;
    bool test=rr>=-radial;
    if(clip.wedge){
        float a=clip.ax*X+clip.az*Z+h*(std::abs(clip.ax)+std::abs(clip.az));
        float b=clip.bx*X+clip.bz*Z+h*(std::abs(clip.bx)+std::abs(clip.bz));
        if(a < -band||b < -band)return false;
        test|=a<=band||b<=band;
    }
    if(!test)return true;
    if constexpr(Stats)++extras[21];
    return visible(x,z,size);
}
U classify(I X,I Z,I size,const float* lo,const float* hi,I row,I key){
    H6_SPAN(Classify);
    if(cam.all==1)return 65535;
    float h=2*size,x=float(X)-clip.x+h,z=float(Z)-clip.z+h;
    I zone=horizontal(x,z,h);
    if(zone<0)return 0;
    // The horizontal sector rejects leaves before fetching any heights.
    // The local vertical interval uses all 25 pairs of bounds.
    I active=0;
    if(cam.all==2){
        float low=lo[0],high=hi[0];
#if H6_LIST
        if(key>=0){
            auto r=ranges[key/4][key%4];low=r.lo;high=r.hi;
        }else
#else
        (void)key;
#endif
        for(I v=0;v<5;v++)for(I u=0;u<5;u++){
            low=std::min(low,lo[v*row+u]);high=std::max(high,hi[v*row+u]);
        }
        low-=clip.y;high-=clip.y;
        for(I j=0;j<4;j++){
            auto p=clip.p[j];
            float mid=p.x*x+p.z*z;
            float ext=h*(std::abs(p.x)+std::abs(p.z));
            if(mid+ext+p.y*(p.y<0?low:high) < -band)return 0;
            if(mid-ext+p.y*(p.y<0?high:low)<=band)active|=1<<j;
        }
    }
    if(!active&&zone>0)return 65535;
#if H7_VARIANT & 1024
    // Adjacent cells share vertices. Evaluate each supporting half-space at
    // the 25 extrema once, then OR the two columns in two neighbouring rows.
    // The original double-precision fallback resolves the entire guard band.
    if(active){
        U maybe=65535,certain=65535;
        for(I j=0;j<4;j++)if(active&(1<<j)){
            auto p=clip.p[j];const float* heights=p.y<0?lo:hi;
            U possible=0,inside=0,prev=0;
            float dx[5];
            for(I u=0;u<5;u++)dx[u]=p.x*(float(X+u*size)-clip.x);
            for(I v=0;v<5;v++){
                float dz=p.z*(float(Z+v*size)-clip.z);U mask=0;
                for(I u=0;u<5;u++){
                    float y=dx[u]+dz+p.y*(heights[v*row+u]-clip.y);
                    mask|=((y>=-band?1u:0u)|(y>band?256u:0u))<<u;
                }
                U rowBits=(mask|(mask>>1))&0x0f0f;
                if(v){
                    U a=prev|rowBits;
                    possible|=(a&15)<<((v-1)*4);inside|=(a>>8)<<((v-1)*4);
                }
                prev=rowBits;
            }
            maybe&=possible;certain&=inside;
            if(!maybe)return 0;
        }
        U todo=zone?maybe&~certain:maybe;
        while(todo){
            I idx=__builtin_ctz(todo);todo&=todo-1;
            I u=idx&3,v=idx>>2,a=X+u*size,b=Z+v*size,k=v*row+u;
            if((!zone&&!cellXZ(a,b,size))||
                (!(certain&(1u<<idx))&&!intersects(a,b,size,lo+k,hi+k,row)))maybe&=~(1u<<idx);
        }
        return maybe;
    }
#endif
    U bits=0;
    for(I v=0;v<4;v++)for(I u=0;u<4;u++){
        I a=X+u*size,b=Z+v*size;
        if constexpr(Stats)++m.cellTests;
        if(!zone&&!cellXZ(a,b,size))continue;
        bool pass=true,exact=false;
        if(active){
            float xx=float(a)-clip.x,zz=float(b)-clip.z;
            I k=v*row+u;
            for(I j=0;j<4;j++)if(active&(1<<j)){
                if constexpr(Stats)++extras[6];
                const auto p=clip.p[j];
                auto y=(p.y<0?lo:hi)+k;
                float at0=p.x*xx+p.z*zz,du=p.x*size,dv=p.z*size;
                float upper=std::max(std::max(at0+p.y*(y[0]-clip.y),at0+du+p.y*(y[1]-clip.y)),
                    std::max(at0+dv+p.y*(y[row]-clip.y),at0+du+dv+p.y*(y[row+1]-clip.y)));
                if(upper < -band){pass=false;break;}
                exact|=upper<=band;
            }
            if(pass&&exact){
                if constexpr(Stats)++extras[21];
                pass=intersects(a,b,size,lo+k,hi+k,row);
            }
        }
        if(pass)bits|=1u<<(v*4+u);
    }
    return bits;
}
U visibility(I e,I i,I j,I slot,I X,I Z,I size,const float* lo,const float* hi,I row){
    if(cam.all==1)return 65535;
#if H5_REUSE
    I idx=e==8?(i%9)*9+j%9:81+slot*4+(i&1)*2+(j&1);
    U& entry=masks[idx];
    if(entry){if constexpr(Stats)++extras[19];return entry&65535u;}
#endif
    U bits=classify(X,Z,size,lo,hi,row,slot<0?-1:slot*4+(i&1)*2+(j&1));
#if H5_REUSE
    entry=65536|bits;
#endif
    if constexpr(Stats)extras[20]+=bits==0;
    return bits;
}
