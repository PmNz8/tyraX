static inline float distance2(const Surface::Clip& c,const Box16& b){
        float x=std::max(0.f,std::abs(b.x-c.x)-b.hx);
        float y=std::max(0.f,std::abs(b.y-c.y)-b.hy);
        float z=std::max(0.f,std::abs(b.z-c.z)-b.hz);
        return x*x+y*y+z*z;
    }
    static inline bool insideView(const Surface::Clip& c,const Box16& b){
        float x=b.x-c.x,y=b.y-c.y,z=b.z-c.z;
        for(auto& p:c.p){
            float d=x*p.x+y*p.y+z*p.z;
            float ext=b.hx*std::abs(p.x)+b.hy*std::abs(p.y)+b.hz*std::abs(p.z);
            if(d+ext<-.125f)return false;
        }
        return true;
    }
    const Mesh16& mesh(U id,U lod)const{
        return data->mesh[(data->site[id].tag&255)*3+lod];
    }
    static U level16(const Site16& a,float d,B history){
        if(trial16>=1&&trial16<=3)return trial16-1;
        float reach=a.tag>>8;
        if(trial16==8)reach=170;
        if(trial16==9)reach=2100;
        if(trial16==7)history=0;
        if(d>reach*reach*(history?1.1025f:1.f))return 3;
        float adjusted=d*(trial16==4?2.f:trial16==5?.5625f:1.f);
        if(adjusted<=a.near2*(history==1?1.21f:1.f))return 0;
        if(adjusted<=a.mid2*(history&&history<=2?1.21f:1.f))return 1;
        return 2;
    }
    void constrain(U need){
        // Emergency path only. Reduce the most distant detail first, then
        // discard the farthest remaining silhouettes if even they cannot fit.
        while(need>capacity16){
            U index=none;
            for(U pass=0;pass<2&&index==none;pass++)for(U j=0;j<picks;j++){
                auto& a=selected[j];
                if(a.lod>=2+pass)continue;
                if(index==none||a.d2>selected[index].d2)index=j;
            }
            assert(index!=none);
            auto& target=selected[index];
            need-=mesh(target.id,target.lod).corners;
            if(++target.lod<3)need+=mesh(target.id,target.lod).corners;
#if H16_LOG
            if(target.lod==3)++counts.dropped;else ++counts.reduced;
#endif
        }
    }
    void expand(Shot& q,Surface& s,const Choice& item,bool hit){
        const Site16& a=data->site[item.id];
        const auto& m=mesh(item.id,item.lod);
        const auto* src=data->xyz+m.point;
        const float ox=a.x-16384.f,oz=a.z-16384.f;
        for(U j=0;j<m.points;j++){
#if H16_DICT
            // Y uses only the first 1024 entries of the shared FP32 table.
            U index=src[j];
            Point p{data->axis[index>>21],data->axis[(index>>11)&1023],data->axis[index&2047]};
#else
            auto p=src[j];
#endif
            float x=ox+p.x*a.c-p.z*a.s,z=oz+p.z*a.c+p.x*a.s;
            float y=p.y==0?a.foot:a.base+p.y*a.scale;
            temp[j].set(x,y,z,1);
            if constexpr(Stats)if(p.y==0)q.baseError=std::max(q.baseError,
                y-float(ahead(s,double(x)+16384,double(z)+16384)));
        }
        const Half16* order=data->refs+m.corner;
        auto* pos=village.pos+village.used;
        auto* uv=village.uv+village.used;
        for(U j=0;j<m.corners;j++){
            U key=order[j];
            const auto& p=temp[key>>6];
#if H16_PAINT
            float u=(16*(item.id&15)+8)/256.f,v=(16*(item.id>>4)+8)/256.f;
#else
            const float* t=data->st[m.local[key&63]];
            float u=t[0],v=t[1];
#endif
            if constexpr(Stats)if(hit){
                assert(pos[j].x==p.x&&pos[j].y==p.y&&pos[j].z==p.z&&pos[j].w==1&&
                       uv[j].x==u&&uv[j].y==v&&uv[j].z==1&&uv[j].w==1);
                continue;
            }
#if H16_FLOW && !H16_PAINT
            // Both the transformed points and the UV table are 16-byte aligned.
            asm volatile(
                "lq $8,0(%0)\n\tlq $9,0(%1)\n\t"
                "sq $8,0(%2)\n\tsq $9,0(%3)\n\t"
                : : "r"(&p),"r"(t),"r"(pos+j),"r"(uv+j) : "$8","$9","memory");
#else
            pos[j]=p;uv[j].set(u,v,1,1);
#endif
        }
    }
#if H16_FLOW>=2
    void transfer(const Choice& a){
        auto& prev=cache[a.id];
        U src=prev.offset,dst=a.offset,n=a.size;
        const bool right=dst>src;
        for(U j=0;j<n;j+=3){
            U k=right?n-j-3:j;
            asm volatile(
                "lq $8,0(%0)\n\tlq $9,16(%0)\n\tlq $10,32(%0)\n\t"
                "lq $11,0(%1)\n\tlq $12,16(%1)\n\tlq $13,32(%1)\n\t"
                "sq $8,0(%2)\n\tsq $9,16(%2)\n\tsq $10,32(%2)\n\t"
                "sq $11,0(%3)\n\tsq $12,16(%3)\n\tsq $13,32(%3)\n\t"
                : : "r"(village.pos+src+k),"r"(village.uv+src+k),
                    "r"(village.pos+dst+k),"r"(village.uv+dst+k)
                : "$8","$9","$10","$11","$12","$13","memory");
        }
        prev.offset=dst;
#if H16_LOG
        ++counts.moved;counts.vertices+=n;
#endif
    }
    void compact(){
        // Old and new spans are disjoint and sorted by site ID in each frame.
        // A left move can cover only earlier sources, a right move only later
        // ones. Finish both passes before inserting or changing any mesh.
        U offset=0;
        for(U j=0;j<picks;j++){
            auto& a=selected[j];
            if(a.lod==3)continue;
            auto& prev=cache[a.id];
            U size=mesh(a.id,a.lod).corners;
            if(prev.frame==epoch-1&&prev.lod==a.lod+1&&prev.offset!=offset){
                a.offset=offset;a.size=size;
                if(prev.offset>offset)transfer(a);
            }
            offset+=size;
        }
        for(U j=picks;j>0;j--){
            auto& a=selected[j-1];
            if(a.size&&cache[a.id].offset<a.offset)transfer(a);
        }
    }
#endif
    void buildings(Shot& q,Surface& s){
        village.used=0;reused=rebuilt=picks=0;
#if H16_PAIR
        switched=0;
#endif
        if(++epoch==0){for(auto& r:cache)r.frame=0;epoch=2;}
#if H16_LOG
        counts={};U t=tx::stamp();
#endif
        const auto& c=s.clip;
        U need=0;
        for(U g=0;g<n16_groups;g++){
            const auto& group=data->group[g];
            if(trial16>=1&&trial16<=3&&g!=9)continue;
            if(distance2(c,group.box)>(trial16==9?4900000.f:group.reach2*1.103f)||
               !insideView(c,group.box))continue;
#if H16_LOG
            ++counts.groups;counts.tests+=group.count;
#endif
            for(U j=group.start;j<group.start+group.count;j++){
                const auto& a=data->site[j];
                auto& prev=cache[j];
                float d=distance2(c,a.box);
                U lod=level16(a,d,prev.history);
#if H16_PAIR
                U prior=prev.history?prev.history-1:3;
#endif
                prev.history=lod<3?lod+1:0;
#if H16_PAIR
                // The reference keeps exactly the preceding level for this
                // frame. Selection history itself advances identically.
                if(prior!=lod&&insideView(c,a.box)){
                    ++switched;
                    if(H16_LAG)lod=prior;
                }
#endif
                if(lod>=3)continue;
                ++q.nearby;
                if(!insideView(c,a.box))continue;
                ++q.visible;
                selected[picks++]={d,Half16(j),Half16(lod)};
                need+=mesh(j,lod).corners;
#if H16_LOG
                ++counts.seen[lod];
#endif
            }
        }
        if(need>capacity16)constrain(need);
#if H16_LOG
        counts.choose=tx::stamp()-t;
#endif
#if H16_FLOW>=2
        if(trial16!=6)compact();
#endif
        float lo=1e12f,hi=0;
        for(U j=0;j<picks;j++){
            auto item=selected[j];
            if(item.lod==3)continue;
            U id=item.id,lod=item.lod;
            auto& prev=cache[id];
            bool hit=trial16!=6&&prev.frame==epoch-1&&prev.lod==lod+1&&prev.offset==village.used;
            prev.offset=village.used;prev.frame=epoch;prev.lod=lod+1;
            if(hit)++reused;else ++rebuilt;
            if(Stats||!hit)expand(q,s,item,hit);
            U n=mesh(id,lod).corners;
            village.used+=n;
            ++q.submitted;
            q.kindMask|=1u<<(data->site[id].tag&255);
            lo=std::min(lo,item.d2);hi=std::max(hi,item.d2);
#if H16_LOG
            ++counts.draw[lod];counts.tri[lod]+=n/3;
#endif
        }
        q.decor=village.used/3;
        if(q.submitted){++q.materials;q.nearest=std::sqrt(lo);q.farthest=std::sqrt(hi);}
    }
