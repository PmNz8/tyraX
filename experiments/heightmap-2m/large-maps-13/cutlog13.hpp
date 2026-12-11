// Diagnostic cut encoding. Per-frame scalars and queue identities are unchanged.
#if H7_LOG==1 || H7_LOG==2
void writeEdgeCuts(const Planner& p){
    static Mark previous[2][Max];
    static int lengths[2]={-1,-1};
    const Mark* tables[]={p.active,p.plan};
    const int counts[]={p.n,p.count};
    U flags=0;
    for(I i=0;i<2;++i)
        if(lengths[i]!=counts[i]||std::memcmp(tables[i],previous[i],counts[i]*sizeof(Mark)))
            flags|=1u<<i;
    write(logFile,&flags,sizeof(flags));
    for(I i=0;i<2;++i)if(flags&(1u<<i)){
        U out[Max];
        for(I j=0;j<counts[i];++j){
            const auto m=tables[i][j];
            assert(ix(m.k)<2048 && iz(m.k)<2048 && m.q>=0 && m.q<=16);
            out[j]=U(level(m.k))<<27|U(ix(m.k))<<16|U(iz(m.k))<<5|U(m.q);
        }
        write(logFile,out,counts[i]*sizeof(U));
        std::memcpy(previous[i],tables[i],counts[i]*sizeof(Mark));
        lengths[i]=counts[i];
    }
}
#endif

