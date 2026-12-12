    static void root17(Tint17* out,I i,I j){
        auto src=atlas17.root+4*(j*129+i);
        for(I z=0;z<5;++z)for(I x=0;x<5;++x)
            out[z*5+x]=atlas17.palette[src[z*129+x]];
    }

    // Only an active grid needs expanded colours. Match the parent's
    // anti-diagonal and the slower adjacent phase on each exterior edge.
    void update17(I k,const B* p){
        auto& t=nodes[k];
        I slot=positions[k];
        Tint17* out=shade17[slot];
        const B* raw=native17[k];
        Tint17 root[25];
        const Tint17* old;
        I row;
        if(t.e==8){root17(root,t.i,t.j);old=root;row=5;}
        else{old=shade17[support15[slot][0]]+4*((t.j&1)*9+(t.i&1));row=9;}
        for(I z=0;z<9;z++)for(I x=0;x<9;x++){
            I w=x==0?p[1]:x==8?p[2]:z==0?p[3]:z==8?p[4]:p[0];
            const Tint17& native=atlas17.palette[raw[z*65+x]];
            auto& target=out[z*9+x];
            if(w==16){target=native;continue;}
            const auto* pair=old+(z>>1)*row+(x>>1);
            if(!((x|z)&1)){target=*pair;continue;}
            const auto mid=middle17(pair[x&1],pair[(z&1)*row]);
            target=w?fade17(mid,native,w):mid;
        }
    }

    const Tint17* patch17(Tint17* tmp,I i,I j,I slot,unsigned collapse){
        if(slot<0){root17(tmp,i,j);return tmp;}
        auto* raw=shade17[slot]+4*((j&1)*9+(i&1));
        if(!collapse)return raw;
        for(I z=0;z<5;z++)for(I x=0;x<5;x++)tmp[z*5+x]=raw[z*9+x];
        for(I n=1;n<4;n+=2){
            I b=n*5;
            if(collapse&1)tmp[b]=middle17(tmp[b-5],tmp[b+5]);
            if(collapse&2)tmp[b+4]=middle17(tmp[b-1],tmp[b+9]);
            if(collapse&4)tmp[n]=middle17(tmp[n-1],tmp[n+1]);
            if(collapse&8)tmp[n+20]=middle17(tmp[n+19],tmp[n+21]);
        }
        return tmp;
    }
