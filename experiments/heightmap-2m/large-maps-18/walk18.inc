    template<bool individual> void walk(const Cover18& cover,U key,I slot,I l,I ox,I oz,float lower,float upper){
        float u=clip.x-ox,v=clip.z-oz;
        const I side=s::side(l),block=4*side;
        if(u<-upper||v<-upper||u>side*64+upper||v>side*64+upper)return;
        float inv=1.f/block;
        I bx=std::max(0,I((u-upper)*inv)),ex=std::min(15,I((u+upper)*inv));
        I bz=std::max(0,I((v-upper)*inv)),ez=std::min(15,I((v+upper)*inv));
        float rmin=square(std::max(0.f,lower-.71f*block));
        float rmax=square(upper+.71f*block);
        float loSq=lower*lower,hiSq=upper*upper;
        for(I j=bz;j<=ez;j++)for(I i=bx;i<=ex;i++){
            I at=l==6?(j/2)*16+(i/2)*2:j*32+2*i;
            I lo=cover.extra[at],hi=cover.extra[at+1];
            if(lo>hi)continue;
            float x=i*block+block*.5f-u,z=j*block+block*.5f-v;
            float d=x*x+z*z;
            if(d<rmin||d>rmax||!visible(x,(lo+hi)*2+6.f-clip.y,z,
                    block*.83f+(hi-lo)*2.4f+side*.8f+16.f))continue;
            auto& tile=catalogue.find<individual>(cover,key,slot,i,j,side,l);
            ++r.blocks;r.examined+=16;
            for(I k=0;k<tile.count;k++){
                const auto& q=tile.p[k];
                float dx=q.x-clip.x,dz=q.z-clip.z;
                float dst=dx*dx+dz*dz;
                if(dst>hiSq||(!individual&&dst<=loSq))continue;
                U p=q.word,h=q.hash;
                float dy=q.y-clip.y;
                float worldX=q.x-16384.f,worldZ=q.z-16384.f;
                if constexpr(individual){
                    U id=(p>>16)&31u;
                    bool tree=s::tall(id),rock=s::outcrop(id);
                    float d3=dst+dy*dy;
                    if(!(tree||rock)&&d3>square((id>=s::Granite&&id<=s::Crag?75.f:52.f)+.12f*((h>>16)&255u)))continue;
                    float metric=d3*q.width;
                    bool ok;
                    if(metric<square((tree||rock)?25.f:19.f)){
                        if(!visible(dx,dy+((tree||rock)?5.f:1.f),dz,(tree||rock?16.f:5.f)*q.size))continue;
                        I lod=metric<square(9.f)?0:metric<square(15.f)?1:2;
                        float c=sn[((h>>11)+4)&15],sine=sn[(h>>11)&15];
                        if(id>=s::Granite&&id<=s::Ledge)
                            ok=object(stone,id,lod,worldX,q.y,worldZ,q.size,c,sine,q.light);
                        else ok=object(leaves,id,lod,worldX,q.y,worldZ,q.size,c,sine,q.light);
                        if(!ok){++r.overflow;ok=card(id,worldX,q.y,worldZ,q.size,q.size,q.light,h,false);}
                    }else{
                        if(!visible(dx,dy+((tree||rock)?5.f:1.f),dz,(tree||rock?16.f:5.f)*q.size))continue;
                        ok=card(id,worldX,q.y,worldZ,q.size,q.size,q.light,h,false);
                    }
                    if(!ok){++r.overflow;continue;}
                    ++r.plants[tree?0:rock?1:2];
                    if(tree){r.farTree=std::max(r.farTree,dst);++r.tree;}
                    if(rock){r.farRock=std::max(r.farRock,dst);++r.rock;}
                }else{
                    if(!visible(dx,dy+6.f,dz,side*.88f+15.f))continue;
                    U kind=(p>>21)&7,count=((p>>24)&63)*(l==6?4:1);
                    U variant=count<2?0:count<5?1:count<10?2:3;
                    if(!card(26+kind*4+variant,worldX,q.y,worldZ,q.width,q.size,q.light,h,false)){
                        ++r.overflow;continue;
                    }
                    ++r.stands[l-4];r.clusters[l-4]+=count;
                    if(kind<4){r.tree+=count;r.farTree=std::max(r.farTree,dst);}
                    else{r.rock+=count;r.farRock=std::max(r.farRock,dst);}
                }
                r.signature^=p+h;
            }
        }
    }
