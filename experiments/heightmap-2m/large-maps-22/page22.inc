        const I l17=level(pending),classes=l17<3?16<<(2*l17):0;
        if(Drive::le(src+8)!=code(l17,iz(pending),ix(pending)) ||
           Drive::le(src+12)!=(h22::Version|U(classes)|(l17==2?h22::Survey:0u)))return false;
        float bounds[2];std::memcpy(bounds,src,8);
        if(!(0<=bounds[0]&&bounds[0]<=bounds[1]&&bounds[1]<=841.52f))return false;
        // The Cirrus range fits the positive half of each lane. A borrow
        // from the low lane is itself an error. Check both subtractions.
        const U lo=U(bounds[0]*(65535.f/2000.f)+.5f);
        const U hi=U(bounds[1]*(65535.f/2000.f)+.5f);
        U hash=2166136261u,bad=0;
        for(I i=0;i<h22::Heights;i+=4)hash=h22::fold(hash,Drive::le(src+i));
#pragma GCC unroll 4
        for(I i=0;i<h22::Count-1;i+=2){
            U pair=Drive::le(src+h22::Heights+2*i);
            hash=h22::fold(hash,pair);
            bad|=(pair-lo*65537u)|(hi*65537u-pair);
        }
        const I last=h22::Heights+2*(h22::Count-1);
        U final=Drive::le(src+last)&65535u;
        if((bad&0x80008000u)||final<lo||final>hi)return false;
        const I end22=h22::Kinds+classes+(l17==2?h22::SlopeBytes:0);
#pragma GCC unroll 4
        for(I i=last;i<end22;i+=4)hash=h22::fold(hash,Drive::le(src+i));
        // Validate the header, codes, palette, classes and the original
        // independent cover digest before selecting or overwriting a victim.
        if(hash!=Drive::le(src+h22::Sum)||!Cover18::valid(src,l17,end22))return false;
