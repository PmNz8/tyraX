// Offline conversion of the final Cirrus stream. Requires a 64-bit little-endian host.
// The optional 2 m reference is private working data, never part of the new disc.
#include "layout22.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>

using U = unsigned;
using B = unsigned char;
using namespace h22;
constexpr int Side = 16385;
constexpr U OldBytes = 1683128320, Lead = 2492 * 2048;
static_assert(sizeof(U)==4 && sizeof(float)==4);

static void require(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}
template<class T> T get(const B* p) { T v; std::memcpy(&v,p,sizeof v); return v; }
template<class T> void put(B* p,T v) { std::memcpy(p,&v,sizeof v); }
static U hashRange(const B* begin, const B* end, U h=2166136261u) {
    for (;begin<end;begin+=4) h=fold(h,get<U>(begin));
    return h;
}
static Code encode(float v) {
    return Code(double(v)*(65535./2000.)+.5);
}
// The ground-fauna cutoff is discontinuous. Preserve this one decision
// from the original field, even when two adjacent heights round apart.
static void slopeMask(B* mask,const float* field) {
    for(int z=0;z<64;z++)for(int x=0;x<64;x++){
        auto p=field+z*65+x;
        float dx=p[1]-p[0],dz=p[65]-p[0],ex=p[66]-p[65],ez=p[66]-p[1];
        if(std::max(dx*dx+dz*dz,ex*ex+ez*ez)>4.6f*4.6f)
            mask[z*8+x/8]|=B(1u<<(x&7));
    }
}
static void writeAll(FILE* out,const void* bytes,size_t n) {
    require(out && fwrite(bytes,1,n,out)==n,"write failure");
}

int main(int argc,char** argv) try {
    require(argc==4 || argc==5,"pack22 Cirrus.iso input.bin PAGES.BIN [reference.f32]");
    FILE* f=fopen(argv[1],"rb");
    std::vector<B> source(OldBytes);
    require(f && fseek(f,Lead,SEEK_SET)==0 && fread(source.data(),1,OldBytes,f)==OldBytes,"Cirrus stream");
    fclose(f);
    // Inspect all authored ranges before choosing the global scale.
    float low=1e9f,high=-1e9f;
    const B* p=source.data();
    for (int l=0;l<=6;l++) {
        const int n=256>>l;
        for (int i=0;i<n*n;i++) {
            float a=get<float>(p),b=get<float>(p+4);
            require(std::isfinite(a) && std::isfinite(b) && a<=b,"range");
            low=std::min(low,a); high=std::max(high,b);
            p+=18432+((l==2 || l>=4)?16384:0);
        }
    }
    require(p==source.data()+OldBytes,"level offsets");
    printf("Source bounds %.9g .. %.9g m\n",low,high);
    require(low>=0 && high<=2000,"cannot encode in [0,2000]");
    std::vector<float> map(size_t(Side)*Side);
    FILE* dst=fopen(argv[3],"wbx");
    require(dst,"PAGES.BIN must be a new file");
    p=source.data();
    double peak=0,accuracy=0,square=0;
    U samples=0,compared=0,base=0,ext=0;
    float minimum=1e9f,maximum=-1e9f;
    float survey[Count];
    for (int l=0;l<=6;l++) {
        const int n=256>>l,classes=l<3?16<<(2*l):0;
        const int len=(l==2 || l>=4)?16384:0;
        for (int z=0;z<n;z++) for (int x=0;x<n;x++,p+=18432+len) {
            U key=get<U>(p+8),desc=get<U>(p+12);
            const int runs=int(desc&65535),end=16916+classes+2*runs;
            const int cover=(l==1 || l==3)?0:(l==6?128:512);
            require(key==U((l<<24)|(z<<12)|x) && (desc>>16)==0x1702 && runs && end<=18424-cover,"Cirrus index or runs");
            if (cover) {
                U h=hashRange(p+18424-cover,p+18424);
                require(hashRange(p+18432,p+18432+len,h)==get<U>(p+18424),"Cirrus cover");
            }
            std::array<B,Bytes> page{};
            auto out=page.data();
            float lo=get<float>(p),hi=get<float>(p+4);
            U hash=2166136261u,words=hash;
            int k=0;
            auto span=p+16916+classes;
            for (int r=0;r<runs;r++) {
                int stop=k+span[2*r];
                require(stop>k && stop<=Count,"bad span");
                U upper=U(span[2*r+1])<<24;
                for (;k<stop;k++) {
                    U packed=get<U>(p+16+4*k),bits=(packed&0xffffff)|upper;
                    words=fold(words,packed); hash=fold(hash,bits);
                    float v;
                    std::memcpy(&v,&bits,4);
                    require(v>=lo && v<=hi,"height outside source range");
                    auto ix=k%65,iz=k/65;
                    float& native=map[((64*z+iz)<<l)*Side+((64*x+ix)<<l)];
                    if (l || (!ix && x) || (!iz && z)) {
                        require(native==v,"inconsistent dyadic height");
                        compared++;
                    } else native=v;
                    if(l==2)survey[k]=v;
                    Code q=encode(v);
                    put(out+Heights+2*k,q);
                    out[Colors+k]=B(packed>>24);
                    double e=double(q)*2000./65535.-v;
                    peak=std::max(peak,std::abs(e));
                    accuracy=std::max(accuracy,std::abs(double(metres(q))-v));
                    minimum=std::min(minimum,v); maximum=std::max(maximum,v);
                    square+=e*e;
                }
            }
            for (int i=0;i<classes;i++) words=fold(words,p[16916+i]);
            require(k==Count && ((words*16777619u)^hash)==get<U>(p+18428),"Cirrus payload");
            samples+=k;
            // Keep the conservative authored bounds, including the extreme
            // quantized results with room for an EE round-towards-zero multiply.
            put(out,std::max(0.f,lo-.016f)); put(out+4,hi+.016f);
            put(out+8,key); put(out+12,Version|U(classes)|(l==2?Survey:0u));
            if(l==2)slopeMask(out+Slopes,survey);
            std::memcpy(out+Kinds,p+16916,classes);
            if (cover) std::memcpy(out+Cover-cover,p+18424-cover,cover+4);
            put(out+Sum,hashRange(out,out+Kinds+classes+(l==2?SlopeBytes:0)));
            writeAll(dst,out,Bytes);
            if (len) { writeAll(dst,p+18432,len); ext++; } else base++;
        }
    }
    require(ftell(dst)==1325236224 && fclose(dst)==0,"new length or flush");
    float root[129*129];
    f=fopen(argv[2],"rb");
    require(f && fread(root,sizeof root,1,f)==1,"root input");
    fclose(f);
    for (int z=0;z<=128;z++) for (int x=0;x<=128;x++)
        require(root[z*129+x]==map[(z*128)*Side+x*128],"root mismatch");
    if (argc==5) {
        f=fopen(argv[4],"wbx");
        writeAll(f,map.data(),map.size()*sizeof(float));
        require(fclose(f)==0,"reference flush");
    }
    printf("Samples %u including %u shared, range %.9g .. %.9g, root %d identical\n",samples,compared,minimum,maximum,129*129);
    printf("Ideal max %.8f mm RMS %.8f mm; host FP32 max %.8f mm\n",peak*1e3,sqrt(square/samples)*1e3,accuracy*1e3);
    printf("Pages 7 sectors %u, 15 sectors %u, %u B\n",base,ext,(base*7+ext*15)*2048);
    return 0;
} catch(const std::exception& e) {
    fprintf(stderr,"pack22: %s\n",e.what()); return 1;
}
