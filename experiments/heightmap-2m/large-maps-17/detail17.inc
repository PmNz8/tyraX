// Local 8/16 m patch coordinates. A lower LOD has no need for a texture
// stream. The colour and geometry buffers always keep their original order.
static Tint17* coords17;
static Tint17 uvSet17[4*8][25];
struct Segment17 {I start,end;};
static Segment17 blocks17[Max];
static I segments17=0;
static void setup17(Tyra::Vec4* dst){
    static_assert(sizeof(Tyra::Vec4)==sizeof(Tint17));
    coords17=reinterpret_cast<Tint17*>(dst);
    for(I i=0;i<32;++i)for(I z=0;z<5;++z)for(I x=0;x<5;++x){
        I a=(i&1)?z:x,b=(i&1)?x:z;
        if(i&2)a=4-a;
        if(i&4)b=4-b;
        uvSet17[i][5*z+x]={((i&8?128:0)+.5f+a*31.75f)/256.f,((i&16?128:0)+.5f+b*31.75f)/256.f,1,1};
    }
}
static const Tint17* detail17(const B* kinds,I i,I j){
    I cell=(i&15)+16*(j&15);
    I type=(kinds[cell>>2]>>(2*(cell&3)))&3;
    U h=U(i)*0xd6e8fe2du+U(j)*0xba55ad5bu;
    return uvSet17[type*8+((h^(h>>11))&7)];
}
static void note17(I start,I end){
    if(end<=start)return;
    if(segments17&&blocks17[segments17-1].end==start){blocks17[segments17-1].end=end;return;}
    // For threshold E, subtrees rooted at E+1 appear contiguously.
    // The total number of these roots cannot exceed the active node cap.
    assert(segments17<Max);
    blocks17[segments17++]={start,end};
}
