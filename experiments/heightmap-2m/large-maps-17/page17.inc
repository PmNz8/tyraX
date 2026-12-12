        if(Drive::le(src+8)!=code(level(pending),iz(pending),ix(pending)))return false;
        U desc=Drive::le(src+12);
        I runs=I(desc&0xffff);
        const I l17=level(pending),classes=l17<3?16<<(2*l17):0;
        if((desc>>16)!=0x1702u||runs<=0||2*runs+classes>1512)return false;
        float bounds[2];std::memcpy(bounds,src,8);
        if(!(0<=bounds[0]&&bounds[0]<=bounds[1]&&bounds[1]<=841.5f))return false;
        U hash=2166136261u,words=2166136261u;
        // The staging area is not resident. A corrupt run, wrong page,
        // failed read or abandoned request must not touch the previous slot.
        const B* span=src+16916+classes;
        I j=0;
        for(I r=0;r<runs;r++){
            I end=j+span[2*r];U upper=U(span[2*r+1])<<24;
            if(end<=j||end>4225)return false;
            for(;j<end;j++){
                B* p=src+16+j*4;
                U packed=Drive::le(p),bits=(packed&0xffffff)|upper;
                float f;std::memcpy(&f,&bits,4);
                if(!(bounds[0]<=f&&f<=bounds[1]))return false;
                words=(words^packed)*16777619u;
                hash=(hash^bits)*16777619u;
                staging17[j]=B(packed>>24);
                std::memcpy(p,&bits,4);
            }
        }
        for(I i=0;i<classes;i++)words=(words^src[16916+i])*16777619u;
        if(j!=4225||((words*16777619u)^hash)!=Drive::le(src+18428))return false;
