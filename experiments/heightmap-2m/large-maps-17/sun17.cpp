// Master-grid occlusion along +Z and cosine-weighted diffuse sky visibility.
// The solar pass follows each heightfield column all the way to the map edge.
#include "field17.hpp"
using namespace field17;

struct Ray {int x,z;float reciprocal;};

int main(int argc,char** argv){
    check(argc==6,"sun17 MASTER OUT ELEVATION HALF_WIDTH THREADS");
    const double elevation=std::atof(argv[3]),width=std::atof(argv[4]);
    const int workers=std::atoi(argv[5]);const std::string out=std::string(argv[2])+"/";
    check(workers>0&&workers<=32&&elevation>width&&elevation+width<90.&&width>0.,"Sun parameters");
    const float lower=std::tan((elevation-width)*radians),upper=std::tan((elevation+width)*radians);
    const float sunY=std::sin(elevation*radians),sunZ=std::cos(elevation*radians);
    elapsed("Begin");
    std::vector<float> h(pixels);load(argv[1],h);
    std::vector<Field> light(pixels);
    std::vector<H> blocker(pixels);
    std::vector<float> sky(half*half);
    elapsed("Loaded");
    // Process a small strip of independent columns together to keep reads row-local.
    // In the upper hull of the suffix, a sample below the line from the new
    // vertex to its next neighbour can never win at any later (smaller) z.
    constexpr int batch=64;
    parallel((N+batch-1)/batch,workers,[&](int group){
        std::array<std::vector<int>,batch> hull;
        int first=batch*group,last=std::min(first+batch,N);
        for(int x=first;x<last;++x)hull[x-first].reserve(512);
        for(int z=N-1;z>=0;--z)for(int x=first;x<last;++x){
            int k=z*N+x;double y=h[k];
            auto& chain=hull[x-first];
            while(chain.size()>1){
                int a=chain.back(),b=chain[chain.size()-2];
                if((h[a*N+x]-y)*(b-z)>(h[b*N+x]-y)*(a-z))break;
                chain.pop_back();
            }
            int next=chain.empty()?z:chain.back();
            double tangent=next>z?(h[next*N+x]-y)/(2.*(next-z)):-1.;
            blocker[k]=H(next-z);
            light[k].visibility=byte(255*(1-ramp(lower,upper,float(tangent))));
            chain.push_back(z);
        }
    });
    elapsed("Solar hull");
    // Sixteen azimuths. Sample near contacts more densely than distant ridges.
    // sin^2(horizon angle) is the missing fraction of an upward cosine lobe.
    constexpr int steps[]={1,2,3,5,8,12,18,27,40,60,90,135,202,303,455};
    constexpr int K=int(std::size(steps));
    Ray directions[16][K];
    for(int a=0;a<16;a++)for(int i=0;i<K;i++){
        int dx=int(std::round(steps[i]*std::cos(a*22.5*radians)));
        int dz=int(std::round(steps[i]*std::sin(a*22.5*radians)));
        directions[a][i]={dx,dz,0.5f/std::sqrt(float(dx*dx+dz*dz))};
    }
    parallel((half+7)/8,workers,[&](int group){
        constexpr int count=128;
        alignas(64) float accum[count],maxRise[count];
        for(int j=8*group;j<std::min(half,8*group+8);++j){
            int z=2*j;
            for(int start=0;start<half;start+=count){
                int n=std::min(count,half-start),x=start*2;
                std::fill_n(accum,n,0.f);
                auto mid=h.data()+z*N+x;
                for(auto& dir:directions){
                    std::fill_n(maxRise,n,0.f);
                    for(auto r:dir){
                        if(z+r.z<0||z+r.z>=N)continue;
                        int off=x+r.x;
                        if(off<0||off+2*n-2>=N){
                            for(int l=0;l<n;l++)if(off+2*l>=0&&off+2*l<N)
                                maxRise[l]=std::max(maxRise[l],(h[(z+r.z)*N+off+2*l]-mid[2*l])*r.reciprocal);
                        }else{
                            auto p=h.data()+(z+r.z)*N+off;
                            for(int l=0;l<n;l++)maxRise[l]=std::max(maxRise[l],(p[2*l]-mid[2*l])*r.reciprocal);
                        }
                    }
                    for(int l=0;l<n;l++){float q=maxRise[l]*maxRise[l];accum[l]+=q/(1+q);}
                }
                for(int l=0;l<n;l++)sky[j*half+start+l]=1-accum[l]/16.f;
            }
        }
    });
    elapsed("Sky horizons");
    parallel(N,workers,[&](int z){
        for(int x=0;x<N;x++){
            int i=z*N+x,j=(z/2)*half+x/2;
            float dx=(h[offset(x+1,z)]-h[offset(x-1,z)])*((x==0||x==N-1)?.5f:.25f);
            float dz=(h[offset(x,z+1)]-h[offset(x,z-1)])*((z==0||z==N-1)?.5f:.25f);
            float s2=dx*dx+dz*dz;
            light[i].incidence=byte(255.f*(sunY-dz*sunZ)/std::sqrt(1.f+s2));
            light[i].slope=byte(126*std::sqrt(s2));
            int a=x&1,b=(z&1)*half;
            light[i].sky=byte(255.f*.25f*(sky[j]+sky[j+a]+sky[j+b]+sky[j+b+a]));
        }
    });
    elapsed("Diffuse");
    save(out+"field.bin",light);save(out+"blocker.u16",blocker);
    elapsed("Written");
}
