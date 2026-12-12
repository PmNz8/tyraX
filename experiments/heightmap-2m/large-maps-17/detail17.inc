// A 16 m cell always samples the same material and orientation. Each 8 m
// patch uses one quarter, a 16 m patch uses it whole, a 32 m patch covers
// four cells. All LODs agree exactly at their shared lattice vertices.
static Tint17* coords17;
static Tint17 uvSet17[16][81+25+9];
struct Segment17 {I start,end;};
static Segment17 blocks17[Max];
static I segments17=0;

static void setup17(Tyra::Vec4* dst){
    static_assert(sizeof(Tyra::Vec4)==sizeof(Tint17));
    coords17=reinterpret_cast<Tint17*>(dst);
    for(I i=0;i<16;++i){
        I out=0;
        for(I n=8;n>=2;n/=2)for(I z=0;z<=n;++z)for(I x=0;x<=n;++x){
            I a=i&1?z:x,b=i&1?x:z;
            if(i&2)a=n-a;
            if((i&1)^((i>>1)&1))b=n-b;
            uvSet17[i][out++]={((i&4?128:0)+.5f+a*(127.f/n))/256.f,
                               ((i&8?128:0)+.5f+b*(127.f/n))/256.f,1,1};
        }
    }
}
struct Detail17 {
    const Tint17* t[4];
    I pitch;
    static const Tint17* tile(const B* kinds,I i,I j,I side){
        I cell=(i&(side-1))+side*(j&(side-1));
        I type=(kinds[cell>>2]>>(2*(cell&3)))&3;
        U h=U(i)*0xd6e8fe2du+U(j)*0xba55ad5bu;
        return uvSet17[type*4+((h^(h>>11))&3)];
    }
    void set(const B* kinds,I e,I i,I j){
        if(e==1){
            t[0]=tile(kinds,i>>1,j>>1,8)+4*((i&1)+9*(j&1));pitch=9;
        }else if(e==2){
            t[0]=tile(kinds,i,j,16)+81;pitch=5;
        }else{
            for(I b=0;b<2;++b)for(I a=0;a<2;++a)t[2*b+a]=tile(kinds,i*2+a,j*2+b,32)+106;
            pitch=3;
        }
    }
    const Tint17* at(I x,I z)const{
        if(pitch==3)return t[(z&2)+(x>>1)]+(z&1)*3+(x&1);
        return t[0]+z*pitch+x;
    }
};
static void note17(I start,I end){
    if(end<=start)return;
    if(segments17&&blocks17[segments17-1].end==start){blocks17[segments17-1].end=end;return;}
    // For threshold E, subtrees rooted at E+1 appear contiguously.
    // The total number of these roots cannot exceed the active node cap.
    assert(segments17<Max);
    blocks17[segments17++]={start,end};
}
