// Each finite split carries the union of all descendant envelopes in its
    // currently published subtree. The immutable page bounds survive M1 changes.
    Range subtree[Max];
    bool boundsDirty=true;
    void refreshBounds(){
        if(!boundsDirty)return;
        for(I k=0;k<n;++k){
            const I slot=positions[k];
            Range bound=ranges[slot][0];
            for(I q=1;q<4;++q){
                bound.lo=std::min(bound.lo,ranges[slot][q].lo);
                bound.hi=std::max(bound.hi,ranges[slot][q].hi);
            }
            subtree[slot]=bound;
        }
        for(I e=2;e<8;++e)for(I k=0;k<n;++k){
            const auto& a=nodes[k];
            if(a.e!=e)continue;
            const I parent=at(e+1,a.i/2,a.j/2);
            const auto src=subtree[positions[k]];
            auto& dst=subtree[parent];
            dst.lo=std::min(dst.lo,src.lo);dst.hi=std::max(dst.hi,src.hi);
        }
        boundsDirty=false;
    }
    // Local conservative bounds on all 25 corners of the coarse tile and every
    // possible published descendant. Discard only outside the existing guards.
    I subtreePlanes(I active,float x,float z,float h,Range bounds)const{
        float low=bounds.lo-clip.y,high=bounds.hi-clip.y;
        for(I j=0;j<4;++j)if(active&(1<<j)){
            const auto& p=clip.p[j];
            float mid=p.x*x+p.z*z,ext=h*(std::abs(p.x)+std::abs(p.z));
            if(mid+ext+p.y*(p.y<0?low:high)<-.125f)return -1;
            if(mid-ext+p.y*(p.y<0?high:low)>.125f)active^=1<<j;
        }
        return active;
    }

