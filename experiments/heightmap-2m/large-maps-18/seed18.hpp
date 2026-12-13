// Author and runtime agree on the site key. All input is world-space integer.
#pragma once
namespace seed18 {
using Word=unsigned;
constexpr Word seed=0x9d8b27a1u;
enum Shape : unsigned {
    Empty, Spruce, Pine, Wind, Oak, Birch, Fir, Snag, Hazel, Ruby, Pink,
    Fern, Stump, Log, Granite, Moss, Shale, Basalt, Crag, Spire, Cliff,
    Ledge, Leaf, Grass, Flower, Sedge, Count
};
enum Habitat : unsigned { Meadow, Glade, Wood, Highland, Ochre, Talus, Snow, Town };
inline Word mix(Word h){
    h=(h^(h>>16))*0x7feb352du;
    h=(h^(h>>15))*0x846ca68bu;
    return h^(h>>16);
}
inline Word hash(int x,int z,Word k=0){
    return mix(Word(x)*0x9e3779b1u+Word(z)*0x8da6b343u+k*0xa24baed5u+seed);
}
// The 8 m candidates are irregular quarter-lattice samples inside the cell.
// The 4 m herb layer uses another seed and half this physical extent.
inline float offset(Word bits){return 1.09375f+float(bits&31u)*.1875f;}
inline bool tall(unsigned id){return id>=Spruce&&id<=Snag;}
inline bool outcrop(unsigned id){return id>=Spire&&id<=Ledge;}
inline float size(unsigned bits){return .72f+(bits&7u)*.082f;}
inline unsigned side(unsigned l){return l==2?8u:2u<<l;}
inline bool extended(unsigned l){return l==2||l>=4;}
inline unsigned sectors(unsigned l){return extended(l)?17:9;}
constexpr unsigned Pages=87376;
constexpr unsigned start(unsigned l){
    constexpr unsigned pos[]={0,65536,81920,86016,87040,87296,87360,87376};
    return pos[l];
}
constexpr unsigned sectorStart(unsigned l){
    return 9*start(l)+8*((l>=3?4096u:0u)+(l>=5?start(l)-87040u:0u));
}
constexpr unsigned FileBytes=sectorStart(7)*2048u;
}
