    template<bool individual> void walk(const Cover18& cover,U key,I slot,I l,I ox,I oz,float lower,float upper){
#if H18_MODE>=7
        lower*=.704f;upper=l==6?upper:std::min(upper*1.35f,float(H18_FAR_R));
#endif
        float u=clip.x-ox,v=clip.z-oz;
        const I side=s::side(l),block=4*side;
        if(u<-upper||v<-upper||u>side*64+upper||v>side*64+upper)return;
        float inv=1.f/block;
        I bx=std::max(0,I((u-upper)*inv)),ex=std::min(15,I((u+upper)*inv));
        I bz=std::max(0,I((v-upper)*inv)),ez=std::min(15,I((v+upper)*inv));
        float rmin=square(std::max(0.f,lower-.71f*block));
        float rmax=square(upper+.71f*block);
        float loSq=lower*lower,hiSq=upper*upper;
#if H18_MODE>=10
        float box[4];
        for(I a=0;a<4;a++){
            auto p=clip.p[a];
            box[a]=(std::abs(p.x)+std::abs(p.z))*float(block)*.5f+
                   (a<2?(individual?16.f:side*.8f+6.f):(individual?26.f:42.f));
        }
#endif
        for(I j=bz;j<=ez;j++)for(I i=bx;i<=ex;i++){
            I at=l==6?(j/2)*16+(i/2)*2:j*32+2*i;
            I lo=cover.extra[at],hi=cover.extra[at+1];
            if(lo>hi)continue;
            float x=i*block+block*.5f-u,z=j*block+block*.5f-v;
            float d=x*x+z*z;
#if H18_MODE>=10
            if(d<rmin||d>rmax)continue;
            float half=(hi-lo)*2.f+2.f;
            float cy=(lo+hi)*2.f+9.f-clip.y;
            bool skip=false;
            for(I a=0;a<4;a++){
                auto p=clip.p[a];
                if(p.x*x+p.y*cy+p.z*z < -(box[a]+std::abs(p.y)*half)){skip=true;break;}
            }
            if(skip)continue;
#else
            if(d<rmin||d>rmax||!visible(x,(lo+hi)*2+6.f-clip.y,z,
                    block*.83f+(hi-lo)*2.4f+side*.8f+16.f))continue;
#endif
            auto& tile=catalogue.find<individual>(cover,key,slot,i,j,side,l);
            ++r.blocks;r.examined+=16;
            for(I k=0;k<tile.count;k++){
                const auto& q=tile.p[k];
                float dx=q.x-clip.x,dz=q.z-clip.z;
                float dst=dx*dx+dz*dz;
                if(dst>hiSq||(!individual&&dst<=loSq))continue;
#if H18_MODE>=7
                float weight=1.f;
#if H18_MODE>=8
                float b=dst*q.change.upperSq;
#if H18_MODE>=10
                if(l==6){
#if H18_MODE>=14 && H18_VEIL
                    weight=lowerWeight(weight,1.35f*(1.f-b));
#else
                    weight=lowerWeight(weight,4.2f*(1.f-b));
#endif
                    if(((q.word>>21)&7)>=4)weight=lowerWeight(weight,2.4f*(1.f-dst/square(H18_ROCK_R)));
                }else
#endif
#if H18_MODE>=18
                if(l!=6)weight=lowerWeight(1.f,3.21f-2.68f*b);
#else
                if(l!=6 && b>.82f)weight=lowerWeight(weight,3.21f-2.68f*b);
#endif
                if(!individual)weight=lowerWeight(weight,2.68f*(dst*q.change.lowerSq)-2.21f);
#else
                if(l!=6&&dst>q.change.upperSq*.8f)
                    weight=coverage(dst,q.change.upperSq);
                if(!individual&&dst<q.change.lowerSq*1.2f)
                    weight*=1.f-coverage(dst,q.change.lowerSq);
#endif
                if(weight<(.5f+H18_ALPHA)*(1.f/128))continue;
#endif
                U p=q.word,h=q.hash;
                float dy=q.y-clip.y;
                float worldX=q.x-16384.f,worldZ=q.z-16384.f;
                if constexpr(individual){
                    U id=(p>>16)&31u;
                    bool tree=s::tall(id),rock=s::outcrop(id);
                    float d3=dst+dy*dy;
#if H18_MODE>=7
                    if(d3>q.icon.cutoff)continue;
#else
                    if(!(tree||rock)&&d3>square((id>=s::Granite&&id<=s::Crag?75.f:52.f)+.12f*((h>>16)&255u)))continue;
#endif
#if H18_MODE>=17
                    float metric=d3*q.change.lowerSq;
#else
                    float metric=d3*q.width;
#endif
                    bool ok;
#if H5_VALIDATE
                    U flags=8;
#endif
                    if(metric<square((tree||rock)?H18_TREE:H18_UNDER)){
#if H18_MODE>=12
                        if(!solid(id,dx,dy,dz,q.size))continue;
#else
                        if(!visible(dx,dy+((tree||rock)?5.f:1.f),dz,(tree||rock?16.f:5.f)*q.size))continue;
#endif
                        I lod=metric<square(H18_HIGH)?0:metric<square(H18_MID)?1:2;
#if H18_MODE>=17
                        float tone=(52.f+4.9f*((p>>21)&15u))*(.908f+.00072f*(h>>24));
#else
                        float tone=q.light;
#endif
                        float c=sn[((h>>11)+4)&15],sine=sn[(h>>11)&15];
                        if(id>=s::Granite&&id<=s::Ledge)
                            ok=object(stone,id,lod,worldX,q.y,worldZ,q.size,c,sine,tone);
                        else ok=object(leaves,id,lod,worldX,q.y,worldZ,q.size,c,sine,tone);
#if H5_VALIDATE
                        if(ok)flags=U(lod);
#endif
                        if(!ok){++r.overflow;ok=card(id,worldX,q.y,worldZ,q.size,q.size,tone,h,false);}
                    }else{
#if H18_MODE>=7
#if H18_MODE>=9
                        ok=tree&&id!=s::Snag&&dy<-5.f&&square(dy)>.36f*dst&&
                           sprites.roof(q,id,dx,dy,dz,dst,weight,r);
#if H18_MODE>=16
                        if(weight*128>H18_ALPHA){
                            U filter=tree&&id<=7&&d3>square(q.size*(57.f+.061f*((h>>8)&255)))?id:0;
                            ok=sprites.project(q,dx,dy,dz,weight,r,filter)||ok;
                        }
#else
                        if(weight*128>H18_ALPHA)ok=sprites.project(q,dx,dy,dz,weight,r)||ok;
#endif
                        if(!ok)continue;
#else
                        if(!sprites.project(q,dx,dy,dz,weight,r))continue;
                        ok=true;
#endif
#else
                        if(!visible(dx,dy+((tree||rock)?5.f:1.f),dz,(tree||rock?16.f:5.f)*q.size))continue;
                        ok=card(id,worldX,q.y,worldZ,q.size,q.size,q.light,h,false);
#endif
                    }
                    if(!ok){++r.overflow;continue;}
#if H5_VALIDATE
                    anchors.add(q.x,q.y,q.z,q.size,p,flags);
#endif
                    ++r.plants[tree?0:rock?1:2];
                    if(tree){r.farTree=std::max(r.farTree,dst);++r.tree;}
                    if(rock){r.farRock=std::max(r.farRock,dst);++r.rock;}
                }else{
                    U kind=(p>>21)&7,count=((p>>24)&63)*(l==6?4:1);
#if H18_RANGES==1
                    if(withheld(kind<4?0:1,dst))continue;
#endif
#if H18_MODE>=7
                    if(!sprites.project(q,dx,dy,dz,weight,r))continue;
#else
                    if(!visible(dx,dy+6.f,dz,side*.88f+15.f))continue;
                    U variant=count<2?0:count<5?1:count<10?2:3;
                    if(!card(26+kind*4+variant,worldX,q.y,worldZ,q.width,q.size,q.light,h,false)){
                        ++r.overflow;continue;
                    }
#endif
#if H5_VALIDATE
                    anchors.add(q.x,q.y,q.z,q.size,p,32|l);
#endif
                    ++r.stands[l-4];r.clusters[l-4]+=count;
                    if(kind<4){r.tree+=count;r.farTree=std::max(r.farTree,dst);}
                    else{r.rock+=count;r.farRock=std::max(r.farRock,dst);}
                }
                r.signature^=p+h;
            }
        }
    }
