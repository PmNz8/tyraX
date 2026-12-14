        const I slot=positions[k],ancestor=support15[slot][0];
        const I offset=4*((j&1)*9+(i&1));
        assert(cam.duration==16 && f==2 && (ancestor>=0 || e==8));
        if(fresh && cam.all==2){
            H6_SPAN(Envelope);
            const float *lo=old,*hi=old;
            if(ancestor>=0){
                lo=grids[ancestor].lo.data()+offset;
                hi=grids[ancestor].hi.data()+offset;
            }
            float coarse[25];
            for(I z=0;z<5;z++)for(I x=0;x<5;x++)
                coarse[z*5+x]=h22::metres(raw[z*130+2*x]);
            // Same conservative, phase-independent FP32 envelope as Cirrus.
            for(I z=0;z<9;z++)for(I x=0;x<9;x++){
                const I m=z*9+x;
                const float val=h22::metres(raw[z*65+x]);
                float a=boundMid(lo,row,x,z),b=boundMid(hi,row,x,z);
                if((x|z)&1){
                    float res=addRN(val,-boundMid(coarse,5,x,z));
                    if(res<0)a=addRN(a,res);
                    if(res>0)b=addRN(b,res);
                }
                g.lo[m]=addRN(std::min(val,a),-.0005f);
                g.hi[m]=addRN(std::max(val,b), .0005f);
            }
            setRanges(slot,g);
        }
        h22::Patch job{fixed22[slot],g.h.data(),raw,
            ancestor<0?nullptr:fixed22[ancestor]+offset,old,row,p,fresh,g.touched};
        job.run(g.ph,inherited);
        std::copy_n(p,5,g.ph);
        if constexpr(Stats)if(cam.all==2)for(I t=0;t<81;t++)
            assert(g.h[t]>=g.lo[t]&&g.h[t]<=g.hi[t]);
        }
    }
