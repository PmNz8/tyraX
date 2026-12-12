    // With p<=parent and p<=both support phases, the coarser patch of a
    // settled child is native. Its odd exterior points are the only live seams.
    static inline void mix17(Tint17* to,const Tint17* a,const Tint17* b,
                             const B* index,const Tint17* lut,I w){
        const auto* c=&atlas17.palette[*index];
        asm volatile(
            "lqc2 $vf3,0(%1)\n\tlqc2 $vf4,0(%2)\n\t"
            "lqc2 $vf5,0(%3)\n\tlqc2 $vf6,0(%4)\n\t"
            "vadd.xyzw $vf3,$vf3,$vf4\n\t"
            "vmulx.xyzw $vf3,$vf3,$vf6\n\t"
            "vmuly.xyzw $vf5,$vf5,$vf6\n\t"
            "vadd.xyzw $vf3,$vf3,$vf5\n\tsqc2 $vf3,0(%0)\n\t"
            : : "r"(to),"r"(a),"r"(b),"r"(c),"r"(lut+w) : "memory");
    }
    void update17(I k,const B* p,bool fresh,bool edge){
        auto& t=nodes[k];
        I slot=positions[k];
        auto& g=grids[slot];
        I parent=t.e==8?-1:support15[slot][0];
        I bit=1<<((t.j&1)*2+(t.i&1));
        bool inherited=parent>=0&&(changed17[parent]&bit);
        auto& changed=changed17[slot];
        changed=0;
        bool whole=fresh||g.ph[0]!=p[0]||(inherited&&p[0]<16);
        if(!whole&&!edge)return;
        Tint17* out=shade17[slot];
        const B* raw=native17[k];
        Tint17 root[25];
        const Tint17* old;
        I row;
        if(t.e==8){root17(root,t.i,t.j);old=root;row=5;}
        else{old=shade17[parent]+4*((t.j&1)*9+(t.i&1));row=9;}
        static constexpr Tint17 w[17]={
#define H17_W(i) {(.5f-(i)*.03125f),(i)*.0625f,0,0}
            H17_W(0),H17_W(1),H17_W(2),H17_W(3),H17_W(4),H17_W(5),H17_W(6),H17_W(7),
            H17_W(8),H17_W(9),H17_W(10),H17_W(11),H17_W(12),H17_W(13),H17_W(14),H17_W(15),H17_W(16)
#undef H17_W
        };
        if(whole){
            changed=15;
            // Each even row contains five parent vertices. Handle only
            // interior odd vertices here and finish the seams below.
            for(I z=0;z<5;++z){
                auto* dst=out+18*z;auto* v=old+z*row;
                for(I i=0;i<5;++i)dst[2*i]=v[i];
                if(z==4)break;
                for(I i=0;i<4;++i){
                    auto* sample=raw+130*z+2*i;
                    if(z)mix17(dst+2*i+1,v+i,v+i+1,sample+1,w,p[0]);
                    if(i)mix17(dst+2*i+9,v+i,v+i+row,sample+65,w,p[0]);
                    mix17(dst+2*i+10,v+i+1,v+i+row,sample+66,w,p[0]);
                }
            }
        }
        for(I side=1;side<=4;++side){
            if(!whole&&g.ph[side]==p[side])continue;
            changed|=side==1?5:side==2?10:side==3?3:12;
            const I stride=side<3?row:1;
            for(I v=1;v<8;v+=2){
                I x=side<3?(side==1?0:8):v,z=side<3?v:(side==3?0:8);
                const auto* a=old+(z>>1)*row+(x>>1);
                mix17(out+9*z+x,a,a+stride,raw+65*z+x,w,p[side]);
            }
        }
    }
