// Conservative reuse of vertical masks between translations at exactly the
    // same orientation. The current tile must independently pass the full XZ test.
    struct Certificate {U epoch,mask;float x,y,z,travel;};
    Certificate certificate[4*Max]{};
    U viewEpoch=0;
    I stableAngle=0;
    bool useCertificates=false;
    double previousViewYaw=0,previousViewPitch=0;
    void startView(const Camera& c){
        if(c.reset||previousViewYaw!=c.yaw||previousViewPitch!=c.pitch){++viewEpoch;stableAngle=0;}
        else ++stableAngle;
        previousViewYaw=c.yaw;previousViewPitch=c.pitch;
        useCertificates=false;
    }
    void saveMask(I key,U mask,float gap){
        // Each stored plane normal has every coefficient < 2. A translation
        // changes its intercept by less than twice the L1 distance. The 1/8 m
        // guard also covers classify's float and exact-fallback bands.
        if(key>=0)certificate[key]={viewEpoch,mask,clip.x,clip.y,clip.z,std::max(0.f,(gap-.125f)*.5f)};
    }
    U certify(I active,float gap,I key,I X,I Z,I size,const float* lo,const float* hi,I row){
        U possible=65535,certain=65535;
        for(I j=0;j<4;++j)if(active&(1<<j)){
            const auto p=clip.p[j];const float* heights=p.y<0?lo:hi;
            float dx[5],prev[5]{};
            for(I u=0;u<5;++u)dx[u]=p.x*(float(X+u*size)-clip.x);
            for(I v=0;v<5;++v){
                float dz=p.z*(float(Z+v*size)-clip.z),cur[5];
                for(I u=0;u<5;++u)cur[u]=dx[u]+dz+p.y*(heights[v*row+u]-clip.y);
                if(v)for(I u=0;u<4;++u){
                    float upper=std::max(std::max(prev[u],prev[u+1]),std::max(cur[u],cur[u+1]));
                    U bit=1u<<((v-1)*4+u);
                    if(upper < -band)possible&=~bit;
                    if(upper <= band)certain&=~bit;
                    gap=std::min(gap,std::abs(upper));
                }
                std::copy_n(cur,5,prev);
            }
        }
        for(U maybe=possible&~certain;maybe;maybe&=maybe-1){
            I t=__builtin_ctz(maybe),u=t&3,v=t>>2,k=v*row+u;
            if(!intersects(X+u*size,Z+v*size,size,lo+k,hi+k,row)) possible&=~(1u<<t);
        }
        saveMask(key,possible,gap);
        return possible;
    }

