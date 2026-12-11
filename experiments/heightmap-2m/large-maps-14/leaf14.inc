const I w=includedRatio(adjacentSlot(slot,e,i,j,0));
        const I east=includedRatio(adjacentSlot(slot,e,i,j,1));
        const I north=includedRatio(adjacentSlot(slot,e,i,j,2));
        const I south=includedRatio(adjacentSlot(slot,e,i,j,3));
        unsigned collapse=0;
        if(take<n && g){
            const I sx=i&1,sz=2+(j&1);
            if(omittedNeighbour(slot,sx)) collapse|=1u<<sx;
            if(omittedNeighbour(slot,sz)) collapse|=1u<<sz;
        }
        const bool direct=tile!=0 && !collapse;
        const float* heights=direct?h:t.grid;
        I pitch=direct?row:5;
        if(!counting&&!direct){
            for(I z=0;z<5;++z)std::copy_n(h+z*row,5,t.grid+5*z);
            // Only the two odd vertices on each removed outer edge change.
            for(I v=1;v<4;v+=2){
                if(collapse&1)t.grid[5*v]=.5f*(h[(v-1)*row]+h[(v+1)*row]);
                if(collapse&2)t.grid[5*v+4]=.5f*(h[(v-1)*row+4]+h[(v+1)*row+4]);
                if(collapse&4)t.grid[v]=.5f*(h[v-1]+h[v+1]);
                if(collapse&8)t.grid[20+v]=.5f*(h[4*row+v-1]+h[4*row+v+1]);
            }
        }

