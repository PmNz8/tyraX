// The only reusable bytes are the complete, untouched span at its original
        // destination. A lower, disjoint write cursor cannot have overwritten it.
        const I slot15=e==8?(i%9)*9+j%9:81+slot*4+(i&1)*2+(j&1);
        auto& span15=spans15[slot15];
        const I start15=m.sent;
        const U key15=code(e,i,j);
        const U shape15=visibleCells|(collapse<<16)|U((w-1)<<20|(east-1)<<21|(north-1)<<22|(south-1)<<23);
        if(!counting){
            const bool dirty=g&&(g->touched&(1u<<((j&1)*2+(i&1))));
            if(valid15&&!dirty&&span15.pass==pass15-1&&span15.key==key15&&span15.shape==shape15
               &&span15.count&&span15.offset==start15&&start15+span15.count<=cam.cap){
                span15.pass=pass15;m.sent+=span15.count;
                if constexpr(Stats){
                    const I extra=span15.count-2*__builtin_popcount(visibleCells);
                    m.extra+=extra;perLevel[e]+=span15.count;
                    m.stored+=32+4*(w+east+north+south-4);
                }
                return;
            }
            span15={key15,shape15,pass15,std::uint16_t(start15),0};
        }
