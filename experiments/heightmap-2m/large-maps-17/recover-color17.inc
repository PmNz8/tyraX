    // A clipped refinement can miss one publication and come back fully
    // morphed. Retain the geometric priority, deadline and contact bits.
    // Only the colour contribution of that refinement starts again at zero.
    void omitted17(){
        priorHot17=frame<=release17;
        if(take>=n&&!emergency)return;
        release17=frame+1+H17_HOLD+16/H17_RATE;
        for(I i=0;i<n;++i)if(emergency||rank[i]>=take)until17[positions[i]]=release17;
    }
    inline I cap17(I slot)const{
        return std::clamp(16-(until17[slot]-frame)*H17_RATE,0,16);
    }
    inline void recovering17(const B*& p,B (&limited)[5],I& previous,bool& edge,I slot){
        const B* old=priorHot17?stored17[slot]:grids[slot].ph;
        previous=old[0];
        I own=std::min<I>(p[0],cap17(slot));
        limited[0]=B(own);
        for(I i=0;i<4;i++){
            const I adj=neighbours[slot][i];
            // p already handles absent nodes and real map boundaries.
            const I weight=std::min<I>(own,p[i+1]);
            limited[i+1]=B(adj<0?0:std::min(weight,cap17(adj)));
        }
        edge=!std::equal(limited+1,limited+5,old+1);
        std::copy_n(limited,5,stored17[slot]);
        p=limited;
    }
