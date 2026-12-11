// Expand each shared ordinary grid corner once when the tile fits. Seam
        // cells use the existing midpoint routine with the same operation order.
        if(!counting && visibleCells && m.sent+48<=cam.cap){
            alignas(16) float vertex[25][4];
            for(I z=0;z<5;++z){
                float pz=float(Z-16384+z*s);
                for(I x=0;x<5;++x){
                    auto& v=vertex[z*5+x];
                    v[0]=float(X-16384+x*s); v[1]=heights[z*pitch+x]; v[2]=pz; v[3]=1.f;
                }
            }
            U remaining=visibleCells;
            I before=m.sent;
            while(remaining){
                I bit=__builtin_ctz(remaining); remaining&=remaining-1;
                I z=bit>>2,x=bit&3;
                I top=z==0?north:1,left=x==0?w:1,right=x==3?east:1,bottom=z==3?south:1;
                auto* v=vertex[z*5+x];
                if((top|left|right|bottom)==1){
                    auto* dest=stream+3*m.sent;
                    asm volatile("lq $8,0(%0)\n\t" "lq $9,16(%0)\n\t" "lq $10,80(%0)\n\t" "lq $11,96(%0)\n\t"
                      "sq $8,0(%1)\n\t" "sq $9,16(%1)\n\t" "sq $10,32(%1)\n\t" "sq $11,48(%1)\n\t" "sq $10,64(%1)\n\t" "sq $9,80(%1)"
                      : : "r"(v),"r"(dest) : "$8","$9","$10","$11","memory");
                    m.sent+=2;
                }else{
                    const auto pt=[&](I u,I v){return Point{float(X+(x+u)*s),heights[(z+v)*pitch+x+u],float(Z+(z+v)*s)};};
                    face(pt(0,0),pt(1,0),pt(0,1),top,left);face(pt(1,1),pt(0,1),pt(1,0),bottom,right);
                }
            }
            if constexpr(Stats){perLevel[e]+=m.sent-before;m.extra+=m.sent-before-2*__builtin_popcount(visibleCells);}
            return;
        }

