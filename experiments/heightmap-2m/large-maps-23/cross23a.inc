    // Keep the rare case out of the hot page and pin loops on the EE.
    // 0.4 s at 40 m/s spans at most one 128 m boundary per axis.
    __attribute__((noinline)) void corner(U here,U end,double x,double z,double vx,double vz,double dt){
        // Prioritize the exact step used by Contact::apply.
        const U next=foot(x+dt*vx,z+dt*vz);
        if(next!=here)request(next);
        // Compare boundary times without division. On a tie the point
        // belongs to the cell with the greater index on each axis.
        const I east=std::max(ix(here),ix(end)),south=std::max(iz(here),iz(end));
        const double tx=std::abs((128*east-x)*vz),tz=std::abs((128*south-z)*vx);
        if(tx<tz)request(code(0,ix(end),iz(here)));
        else if(tz<tx)request(code(0,ix(here),iz(end)));
        else request(code(0,east,south));
    }
    void plan(Planner& p,U frame,double x,double z,double vx,double vz,double dt){
        const U here=foot(x,z);
        count=0;demand.clear();request(here);
        if(vx||vz){
            const U end=foot(x+.4*vx,z+.4*vz);
            if(ix(here)!=ix(end)&&iz(here)!=iz(end))corner(here,end,x,z,vx,vz,dt);
            if(end!=here)request(end);
        }
