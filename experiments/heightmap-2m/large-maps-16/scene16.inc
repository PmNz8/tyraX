U reused=0,rebuilt=0,signature=0;
    const Library* data=nullptr;
    Stream<1704> actor;
    Stream<capacity16> village;
    alignas(64) Record temp[287];
    Point old[287],local[287];
    double time=0,blend=0;
    I previous=-1;
    U active=0,permanent=0;
    struct Slot {Half16 offset;B lod,history;U frame;};
    U epoch=0;
#if H16_PAIR
    U switched=0;
#endif
    struct Choice {float d2;Half16 id,lod,offset=0,size=0;};
    Slot cache[n16_sites]{};
    Choice selected[n16_sites];
    U picks=0;
#if H16_LOG
    Frame16 counts{};
    void record16(U k){
        if(k!=buildingRows||k>=std::size(buildingLog))abort();
        // Changes are encoded after the presentation, outside the measured path.
        B current[n16_sites]{};
        for(U j=0;j<picks;j++){
            auto a=selected[j];
            if(a.lod<3)current[a.id]=a.lod+1;
        }
        for(U j=0;j<n16_sites;j++)if(recorded[j]!=current[j]){
            if(changeRows>=std::size(changeLog))abort();
            if(recorded[j]&&current[j]){
                auto prior=recorded[j]-1,now=current[j]-1;
                if(now!=prior)++counts.cross[prior<now?prior:prior+1];
            }
            changeLog[changeRows++]=(k<<16)|(j<<2)|current[j];
            recorded[j]=current[j];++counts.changes;
        }
        buildingLog[buildingRows++]=counts;
    }
#endif
    void init(const B* start,U bytes,U parts){
        active=parts;data=reinterpret_cast<const Library*>(start);
        assert(bytes==sizeof(Library)&&data->magic==0x364c5648&&data->version==1&&
               data->count==n16_sites&&data->groups==n16_groups);
        permanent=4*tx::view.core.gs.vram.permanentEnd;
        if(active&1){
            actor.init(data->rider,"Rider");
            for(I i=0;i<1704;i++){
                auto c=data->triangles[i];assert(c.index<287);
                actor.uv[i].set(c.u,c.v,1,1);
            }
            actor.used=1704;
        }
        if(active&2){
#if H16_PAINT
            idAtlas();village.init(idImage,"IDs",idColour);
#else
            village.init(data->village,"Village",data->clut);
#endif
        }
    }
