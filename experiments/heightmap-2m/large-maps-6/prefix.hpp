// An active dyadic leaf exists from the inclusion of its parent up to
// removal by its own split. A split neighbour adds one face per visible
// edge cell only on the intersection with that interval.
I* delta=s.prefixCosts;
I splitAt(I e,I i,I j){
    H6_SPAN(Adjacency);
    I t=s.at(e,i,j);
    return t<0?s.n+1:1+s.rank[s.remap[t]];
}
void add(I first,I end,I howMany){
    if(first>=end)return;
    delta[first]+=howMany;delta[end]-=howMany;
}
void range(I e,I i,I j,I first,I owner=-1){
    if constexpr(Stats)++s.extras[18];
    I size=1<<e,X=i*size*4,Z=j*size*4;
    if(s.cam.all!=1&&s.horizontal(float(X)-s.clip.x+size*2,float(Z)-s.clip.z+size*2,size*2)<0)return;
    I t=s.at(e,i,j),end=t<0?s.n+1:1+s.rank[s.remap[t]];
    assert(first<end);
    I row=129,slot=-1;
    const float* lo;const float* hi;
    if(e==8)lo=hi=s.base+4*(j*129+i);
    else{
        slot=H6_BATCH?owner:s.at(e+1,i/2,j/2);row=9;
        auto& g=s.grids[slot];I k=4*((j&1)*9+(i&1));
        lo=g.lo.data()+k;hi=g.hi.data()+k;
    }
    U mask=s.visibility(e,i,j,slot,X,Z,size,lo,hi,row);
    if(mask){
        add(first,end,2*__builtin_popcount(mask));
        if(e>=2){
            auto edge=[&](I x,I z,U side){
                if(mask&side)add(std::max(first,splitAt(e,x,z)),end,__builtin_popcount(mask&side));
            };
            edge(i-1,j,0x1111);edge(i+1,j,0x8888);
            edge(i,j-1,0x000f);edge(i,j+1,0xf000);
        }
    }
    if(t>=0)for(I a=0;a<2;a++)for(I b=0;b<2;b++)range(e-1,2*i+a,2*j+b,end,t);
}
void indexCosts(){
    H6_SPAN(IndexBuild);
    std::fill_n(delta,s.n+2,0);
    const auto& c=s.cam;
    for(I i=std::max(c.u/1024,(I(c.x)-c.r)/1024);i<std::min((c.u+c.n)/1024,(I(c.x)+c.r)/1024+1);i++)
        for(I j=std::max(c.v/1024,(I(c.z)-c.r)/1024);j<std::min((c.v+c.n)/1024,(I(c.z)+c.r)/1024+1);j++)range(8,i,j,0);
    for(I k=1;k<=s.n;k++)delta[k]+=delta[k-1];
    assert(delta[0]<=c.cap);
}
