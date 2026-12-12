// Included in study, after the common dragon Corner declaration.
#include "world16.hpp"
using Half16=std::uint16_t;
struct Box16 {float x,y,z,hx,hy,hz;};
struct Group16 {Box16 box;Half16 start,count;float reach2;};
struct Site16 {
    Box16 box;
    float x,z,base,foot,c,s,scale,near2,mid2;
    U tag; // low byte is the family, upper bits are the outer radius in metres
};
struct Mesh16 {Half16 point,points,corner,corners;B local[64];};
struct Library {
    U magic,version,count,groups,pad[12];
    B rider[256*256*4],village[256*256],clut[256*4];
    Point pose[90][287];
    Corner triangles[1704];
    U reserved[2];
    float st[n16_coords][4];
    Mesh16 mesh[n16_meshes];
#if H16_DICT
    U xyz[n16_points];
    float axis[n16_axis];
#else
    Point xyz[n16_points];
#endif
    Half16 refs[n16_aligned];
    Group16 group[n16_groups];
    Site16 site[n16_sites];
};
static_assert(offsetof(Library,st)==659184 && sizeof(Library)==n16_bytes);
static_assert(sizeof(Site16)==64 && sizeof(Group16)==32 && sizeof(Mesh16)==72);
static_assert(n16_sites<16384 && n16_meshes<=768);
constexpr I capacity16=H16_CAP*3;
static_assert(capacity16<65536);
#if H16_TRIAL
static U trial16=0;
#else
constexpr U trial16=0;
#endif

#if H7_LOG==1 || H7_LOG==2
#define H16_LOG 1
struct Frame16 {
    U choose,submit;
    Half16 seen[3],draw[3],tri[3],cross[4],changes,groups,tests,reduced,dropped,moved,vertices;
};
static_assert(sizeof(Frame16)==48);
static Frame16 buildingLog[22000];
static U buildingRows,changeLog[65536],changeRows;
static B recorded[n16_sites];
void save16(){
    auto f=fopen("host:H16.bin","wb");
    const U meta[]={0x53423136,buildingRows,changeRows,sizeof(Frame16),n16_groups,n16_sites,H16_CAP,trial16};
    if(!f||fwrite(meta,1,sizeof(meta),f)!=sizeof(meta)||
       fwrite(buildingLog,sizeof(Frame16),buildingRows,f)!=buildingRows||
       fwrite(changeLog,4,changeRows,f)!=changeRows||fclose(f))abort();
}
#else
#define H16_LOG 0
#endif
#if H16_PAINT
// Private diagnostic atlas. A solid block for each site keeps the bilinear
// footprint inside one colour while retaining the real draw and depth order.
static_assert(n16_sites<256);
alignas(64) static B idImage[65536],idColour[1024];
static void idAtlas(){
    for(U i=0;i<65536;i++)idImage[i]=((i>>8)&240)|((i>>4)&15);
    for(U i=0;i<256;i++){
        U j=(i&~24)|((i&8)<<1)|((i&16)>>1);
        auto p=idColour+4*j;
        p[0]=8+16*(i&15);p[1]=4+8*(i>>4);p[2]=255;p[3]=128;
    }
}
#endif
