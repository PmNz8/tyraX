    // Do not change the mesh, phase tags, cut or admission policy. Use the
    // tail of the just-finished request as a predictor only for colour.
    void newTint17(I slot){
        until17[slot]=0;
        if(frame<=tight17){
            until17[slot]=frame+16;
            release17=std::max(release17,until17[slot]);
        }
    }
    template<class P> void omitted17(const P& request){
        priorHot17=frame<=release17;
        if(m.sent+256>=cam.cap||take<n||emergency)tight17=frame+5;
        if(take>=n&&!emergency)return;
        release17=frame+1+H17_HOLD+16;
        // An omitted grid returns through its parent. The last few retained
        // requests can cross the cut on the next step. Reduce their weight
        // gradually while the cap is binding. Stable interior grids remain
        // native, and a stationary unconstrained image always converges.
        for(I i=0;i<n;++i)if(emergency||rank[i]>=take)until17[positions[i]]=release17;
        const I first=std::max<I>(0,request.count-(n-take)-6);
        for(I j=first;j<request.count;++j){
            I slot=find(request.plan[j].k);
            if(slot<0)continue;
            I& end=until17[slot];
            end=std::min<I>(release17,std::max<I>(frame,end)+3);
        }
    }
