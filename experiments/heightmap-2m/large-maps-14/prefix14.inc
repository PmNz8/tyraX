if(mask){
        const bool full=mask==65535;
        add(first,end,full?32:2*__builtin_popcount(mask));
        if(e>=2){
            constexpr U sides[]={0x1111,0x8888,0x000f,0xf000};
            for(I side=0;side<4;++side){
                U bits=mask&sides[side];
                if(!bits)continue;
                I other=s.adjacentSlot(owner,e,i,j,side);
                if(other>=0)add(std::max(first,1+I(s.rank[s.remap[other]])),end,
                                full?4:__builtin_popcount(bits));
            }
        }
    }

