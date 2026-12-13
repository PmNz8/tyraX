// Static soft ground contact and dapple. Use the existing palette and
// leave every unaffected sample, horizon anchor and material class intact.
std::vector<B> cover;
B shading[256][32];
void shade(const std::string& palette){
    std::vector<U> colours(256);load(palette,colours);
    for(int i=0;i<256;i++)for(int k=0;k<32;k++){
        if(k<2){shading[i][k]=B(i);continue;}
        float a=float(k)/31.f;
        auto at=[&](int j,int c){return float((colours[j]>>(8*c))&255u);};
        float r=at(i,0)*(1-.392f*a);
        float g=at(i,1)*(1-.345f*a);
        float b=at(i,2)*(1-.235f*a);
        float best=1e9f;
        for(int j=0;j<256;j++){
            float dr=at(j,0)-r,dg=at(j,1)-g,db=at(j,2)-b;
            float cost=dr*dr+1.6f*dg*dg+db*db+.5f*((dr-dg)*(dr-dg)+(dg-db)*(dg-db));
            if(cost<best){best=cost;shading[i][k]=B(j);}
        }
    }
    cover.resize(pixels);
    // Each job owns disjoint rows. Tree shadows fall north, opposite the
    // parent's 20 degree southern sun. All coordinates here are metres.
    parallel(129,8,[&](int job){
        int from=job*128,to=std::min(N,from+128);
        int start=std::max(0,from/4-2),end=std::min(grid,to/4+10);
        constexpr float altitude[]={0,16.9f,12.8f,12.4f,11.6f,11.1f,9.3f,10.3f,
            2.1f,1.3f,1.65f,.98f,1.6f,1.05f,2.24f,1.86f,.37f,3.54f,1.08f,12.8f,9.8f,3.f,.81f};
        for(int j=start;j<end;j++)for(int i=0;i<grid;i++){
            U p=sites[j*grid+i];U id=(p>>16)&31u;if(!id)continue;
            U h=s::hash(i,j);float x=i*8+s::offset(h),z=j*8+s::offset(h>>5);
            float scale=s::size(p>>25),height0=(p&65535u)*(1.f/64);
            float top=altitude[id]*scale;
            bool tree=s::tall(id),rock=s::outcrop(id);
            float crown=scale*(id==s::Oak?5.8f:id==s::Birch?4.7f:id==s::Snag?1.9f:
                tree?3.7f:id==s::Cliff||id==s::Ledge?4.2f:id==s::Spire?2.45f:1.75f);
            float contact=scale*(tree?3.85f:rock?4.15f:2.5f);
            float half=std::max(contact,crown);
            int i0=std::max(0,int((x-half)*.5f)),i1=std::min(N-1,int((x+half)*.5f));
            int j0=std::max(from,int((z-top*3.25f-contact)*.5f)),j1=std::min(to-1,int((z+contact)*.5f));
            float c2=1/(crown*crown),a2=1/(contact*contact);
            for(int b=j0;b<=j1;b++)for(int a=i0;a<=i1;a++){
                int k=b*N+a;
                float dx=a*2-x,dz=z-b*2;
                float near=sat(1.f-(dx*dx+dz*dz)*a2);
                float y=height[k]+dz*.36397023f-height0;
                float u=(y-.67f*top)/(top*(tree?.43f:.62f));
                float shadow=dz>0?sat(1.05f-u*u-dx*dx*c2):0;
                float f=light[k].visibility*(1.f/255.f);
                float density=tree||rock?1.f:.64f;
                float amount=std::max((.67f+.25f*f)*near,shadow*.96f*f)*density;
                cover[k]=std::max(cover[k],byte(255*amount));
            }
        }
    });
}
void retint(B* page,int l,int i,int j,int classes){
    U a=2166136261,b=a;
    const int step=1<<l;
    for(int k=0;k<4225;k++){
        int x=(i*64+k%65)*step,z=(j*64+k/65)*step;
        U old;std::memcpy(&old,page+16+4*k,4);a=(a^old)*16777619u;
        U strength=cover[z*N+x]>>3;
        // A shared vertex gets precisely the same result at every level.
        // Reduce low frequency dark flecks on coarsely sampled relief.
        if(!((x|z)&3))strength=((x|z)&15)?strength*3/4:((x|z)&127)?strength/3:0;
        U word=(old&0xffffffu)|(U(shading[old>>24][strength])<<24);
        std::memcpy(page+16+4*k,&word,4);b=(b^word)*16777619u;
    }
    for(int k=0;k<classes;k++){
        a=(a^page[16916+k])*16777619u;b=(b^page[16916+k])*16777619u;
    }
    U was;std::memcpy(&was,page+18428,4);
    U now=was^(a*16777619u)^(b*16777619u);
    std::memcpy(page+18428,&now,4);
}
