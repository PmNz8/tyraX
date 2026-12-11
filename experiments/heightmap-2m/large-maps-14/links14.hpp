// Indexed by stable grid slot. Rebuild only when the published membership changes.
std::int16_t children[Max][4];
void linkChildren(){
    for(auto& child:children) std::fill_n(child,4,std::int16_t(-1));
    for(I k=0;k<n;++k){
        const auto& t=nodes[k];
        if(t.e==8) continue;
        I parent=at(t.e+1,t.i/2,t.j/2);
        assert(parent>=0);
        children[parent][(t.i&1)*2+(t.j&1)]=positions[k];
    }
}
I childSlot(I owner,I e,I i,I j){
    return owner<0?at(e,i,j):children[owner][(i&1)*2+(j&1)];
}
I adjacentSlot(I owner,I e,I i,I j,I side){
    constexpr int di[]={-1,1,0,0},dj[]={0,0,-1,1};
    if(owner<0) return at(e,i+di[side],j+dj[side]);
    const bool crosses=side<2?(i&1)==side:(j&1)==side-2;
    if(crosses){
        I other=neighbours[owner][side];
        if(other<0||other==owner) return -1;
        owner=other;
    }
    return children[owner][((i+di[side])&1)*2+((j+dj[side])&1)];
}
I includedRatio(I slot) const {
    return slot>=0 && !emergency && rank[remap[slot]]<take?2:1;
}
bool omittedNeighbour(I owner,I side) const {
    I other=neighbours[owner][side];
    return other>=0 && rank[remap[other]]>=take;
}

