void range(I e,I i,I j,I first,I owner=-1,I planes=15,bool inside=false){
    if constexpr(Stats)++s.extras[18];
    I size=1<<e,X=i*size*4,Z=j*size*4;
    float h=2*size,x=float(X)-s.clip.x+h,z=float(Z)-s.clip.z+h;
    if(!inside && s.cam.all!=1){
        I zone=s.horizontal(x,z,h);
        if(zone<0)return;
        inside=zone>0;
    }
    I t=s.childSlot(owner,e,i,j),end=t<0?s.n+1:1+s.rank[s.remap[t]];
    assert(first<end);
    I row=129,slot=-1;
    const float* lo;const float* hi;
    if(e==8)lo=hi=s.base+4*(j*129+i);
    else{
        slot=owner;row=9;
        auto& g=s.grids[slot];I k=4*((j&1)*9+(i&1));
        lo=g.lo.data()+k;hi=g.hi.data()+k;
    }
    if(t>=0 && planes && s.cam.all==2){
        auto bound=s.subtree[t];
        if(slot>=0){
            auto parent=s.ranges[slot][(i&1)*2+(j&1)];
            bound.lo=std::min(bound.lo,parent.lo);bound.hi=std::max(bound.hi,parent.hi);
        }else{
            for(I v=0;v<5;++v)for(I u=0;u<5;++u){
                bound.lo=std::min(bound.lo,lo[v*row+u]);bound.hi=std::max(bound.hi,hi[v*row+u]);
            }
        }
        planes=s.subtreePlanes(planes,x,z,h,bound);
        if(planes<0)return;
    }
    U mask;
    if(!planes && inside){
        mask=65535;
        I key=e==8?(i%9)*9+j%9:81+slot*4+(i&1)*2+(j&1);
        s.masks[key]=65536|mask;
    }else mask=s.visibility(e,i,j,slot,X,Z,size,lo,hi,row);

