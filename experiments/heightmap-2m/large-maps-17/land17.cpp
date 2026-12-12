// An original deterministic alpine material graph on the H2 world lattice.
// All coordinates used by the authoring rules are metres, independent of the camera.
#include "field17.hpp"
using namespace field17;

struct RGB {B r,g,b;};
struct Paint {float r,g,b;};
Paint blend(Paint a,Paint b,float q){return {mix(a.r,b.r,q),mix(a.g,b.g,q),mix(a.b,b.b,q)};}
Paint tone(Paint a,float m){return {a.r*m,a.g*m,a.b*m};}
struct Land {B r,g,b,kind;};
static_assert(sizeof(Land)==4&&sizeof(RGB)==3);

U seed;
inline U hash2(int x,int z,U k){
    U a=U(x)*0x9e3779b1u+U(z)*0x8da6b343u+k*0xa24baed5u+seed;
    a=(a^(a>>16))*0x7feb352du;a=(a^(a>>15))*0x846ca68bu;
    return a^(a>>16);
}
inline float randomAt(int x,int z,U k){return int(hash2(x,z,k)>>8)*(1.f/8388608)-1.f;}
inline float noise(float x,float z,float inv,U k){
    // Rotate the octaves away from the tile axes.
    float a=(.8f*x+.6f*z)*inv,b=(.8f*z-.6f*x)*inv;
    int i=int(std::floor(a)),j=int(std::floor(b));
    float u=a-i,v=b-j;
    u=u*u*(3-2*u);v=v*v*(3-2*v);
    return mix(mix(randomAt(i,j,k),randomAt(i+1,j,k),u),
               mix(randomAt(i,j+1,k),randomAt(i+1,j+1,k),u),v);
}

struct Wear {B path,foundation;};
static std::vector<Wear> nearVillage;
// Use real placement extents. Only the terrain receives the soil tint.
// No model is edited and these thin skirts have no collision or render geometry.
void village(const std::string& path){
    auto f=std::fopen(path.c_str(),"rt");check(f!=nullptr,"Missing placement data");
    float x0,z0,x1,z1,reach;int kind;
    nearVillage.resize(pixels);
    while(std::fscanf(f,"%d%f%f%f%f%f",&kind,&x0,&z0,&x1,&z1,&reach)==6){
        int padding=12;
        for(int j=std::max(0,int((std::min(z0,z1)-padding)*.5f));j<=std::min(N-1,int((std::max(z0,z1)+padding)*.5f));j++)
        for(int i=std::max(0,int((std::min(x0,x1)-padding)*.5f));i<=std::min(N-1,int((std::max(x0,x1)+padding)*.5f));i++){
            float x=i*2,z=j*2;
            auto& out=nearVillage[j*N+i];
            float dx=0,dz=0;
            if(kind){
                float u=x1-x0,v=z1-z0;
                float t=sat(((x-x0)*u+(z-z0)*v)/(u*u+v*v+.001f));
                dx=x-x0-t*u;dz=z-z0-t*v;
            }else{
                dx=x-std::clamp(x,x0,x1);dz=z-std::clamp(z,z0,z1);
            }
            float d=std::sqrt(dx*dx+dz*dz);
            float grunge=1.6f*noise(x,z,1.f/11,704)+.75f*noise(x,z,1.f/4,705);
            float q=1-ramp(reach*.25f,reach+2.f,d+grunge);
            out.path=std::max(out.path,byte(255*q));
            if(!kind)out.foundation=std::max(out.foundation,byte(255*(1-ramp(0,2.4f,d))));
        }
    }
    std::fclose(f);
}

Land landscape(int k,float x,float z,float h,float slope){
    float region=noise(x,z,1.f/960,2),rolling=noise(x,z,1.f/265,3);
    float warp=noise(x,z,1.f/47,4), low=noise(x+14*warp,z-8*rolling,1.f/96,10);
    float mid=noise(x+5*low,z+9*warp,1.f/22,9), fine=noise(x,z,1.f/6,11);
    float scatter=randomAt(int(x),int(z),18);
    float dry=.43f*region+.32f*rolling+.32f*low+.24f*warp+.17f*mid+.075f*fine;
    float alpine=ramp(310,655,h+65*region+48*low+22*mid);
    float gravel=slope+.115f*warp+.095f*low+.082f*mid+.04f*fine+.024f*scatter+.155f*alpine;
    float cliff=ramp(.43f,.74f,gravel);
    float scree=ramp(.29f,.53f,gravel)*(.42f+.18f*dry+.25f*alpine);
    float brown=ramp(.17f,.42f,dry+.16f*mid+.11f*fine+.06f*scatter+.08f*alpine);
    float worn=nearVillage[k].path*(1.f/255);
    float soot=nearVillage[k].foundation*(1.f/255);
    float baseSoil=std::max(brown,worn);
    float snow=ramp(670,764,h-108*gravel+55*region+38*low+16*mid+10*fine);
    float warmth=ramp(-.38f,.37f,dry+.12f*mid);
    Paint meadow=blend({59,105,66},{149,154,82},warmth);
    meadow=blend(meadow,{124,139,92},alpine*.74f);
    meadow=tone(meadow,1.f+.087f*mid+.063f*fine+.026f*scatter);
    float vein=noise(x+20*low,h*.85f+.12f*z+5*warp,1.f/11,14);
    float stone=noise(x+2*mid+.25f*z,h*1.35f-.62f*z+4*warp,1.f/4.7f,44);
    float strata=1-ramp(.025f,.24f,std::abs(vein+.15f*stone));
    Paint granite=blend({100,103,103},{173,159,132},sat(.5f+.3f*region+.3f*rolling+.2f*mid));
    granite=tone(granite,.97f+.15f*vein+.09f*stone+.062f*fine+.10f*mid+.04f*scatter-.13f*strata);
    Paint loam=blend({128,94,61},{175,140,96},sat(.42f+.35f*warp+.34f*worn+.24f*mid));
    loam=tone(loam,1.f+.08f*fine+.04f*scatter);
    Paint color=blend(meadow,loam,baseSoil);
    color=blend(color,{143,132,110},scree);
    color=blend(color,granite,cliff*(1-.5f*worn));
    color=blend(color,{200,210,210},snow);
    color=tone(color,(1.f-.23f*soot)*(1.f+.044f*low));
    B kind=snow>.5f?3:cliff>.52f?2:baseSoil>.5f||scree>.48f?1:0;
    return {byte(color.r),byte(color.g),byte(color.b),kind};
}

int main(int argc,char** argv){
    check(argc==8,"land17 MASTER OUT SITES SEED SKY_LOSS THREADS MODE");
    const std::string out=std::string(argv[2])+"/";
    seed=U(std::atoi(argv[4]));
    float strength=float(std::atof(argv[5]));
    int workers=std::atoi(argv[6]);
    std::string mode=argv[7];
    check(workers>0&&workers<=32,"Workers");
    elapsed("Begin");
    std::vector<Field> light(pixels);load(out+"field.bin",light);
    std::vector<Land> colors(pixels);
    if(mode=="author"){
        std::vector<float> h(pixels);load(argv[1],h);village(argv[3]);
        elapsed("Loaded");
        parallel(N,workers,[&](int z){
            for(int x=0;x<N;++x){
                int k=z*N+x;
                colors[k]=landscape(k,2*x,2*z,h[k],light[k].slope*(1.f/126));
            }
        });
        elapsed("Albedo");
        save(out+"albedo.bin",colors);
        mode="full";
    }else load(out+"albedo.bin",colors);
    bool raw=mode=="albedo",cast=mode!="local",ao=mode=="full";
    check(raw||!cast||ao||mode=="sun","Unknown ablation");
    std::vector<RGB> target(pixels);
    parallel(N,workers,[&](int z){
        for(int x=0;x<N;++x){
            int k=z*N+x;
            const auto v=light[k];const auto c=colors[k];
            // Warm direct radiance, cooler sky. AO attenuates only the sky term.
            float sky=ao?std::max(.43f,1-strength*(255-v.sky)*(1.f/255)):1.f;
            float sun=v.incidence*(1.f/255)*(cast?v.visibility*(1.f/255):1.f);
            target[k]=raw?RGB{c.r,c.g,c.b}:RGB{
                byte(c.r*std::sqrt(.34f*sky+1.79f*sun)),
                byte(c.g*std::sqrt(.43f*sky+1.55f*sun)),
                byte(c.b*std::sqrt(.61f*sky+1.12f*sun))};
        }
    });
    elapsed("Lit");
    save(out+mode+".rgb",target);elapsed("Saved");
}
