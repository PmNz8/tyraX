const I ri=e==8?(i%9)*9+j%9:81+slot*4+(i&1)*2+(j&1);
        auto& last=previousLeaf[ri];
        const U shape=visibleCells | (collapse<<16) | U((w-1)<<20 | (east-1)<<21 | (north-1)<<22 | (south-1)<<23);
        const U key=code(e,i,j);
        const bool cacheable=!counting&&!emergency&&take<n;
        const I beginTriangle=m.sent;
        if(cacheable){
            if(!cam.reset && last.frame==frame-1 && last.key==key && last.shape==shape &&
               (!g || !(g->touched&(1u<<((j&1)*2+(i&1))))) && last.offset>=m.sent &&
               previousBank==stream && permitRead && m.sent+last.count<=cam.cap){
                // The destination grows monotonically from zero. All source bytes
                // starting at or above the current cursor still belong to the last frame.
                if(last.offset!=m.sent)
                    std::memmove(stream+3*m.sent,stream+3*last.offset,48*last.count);
                if constexpr(Stats){perLevel[e]+=last.count;m.extra+=last.count-2*__builtin_popcount(visibleCells);}
                m.sent+=last.count; last.offset=beginTriangle; last.frame=frame;
                return;
            }
            last={key,shape,frame,beginTriangle,0};
        }

