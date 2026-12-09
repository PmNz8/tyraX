// Offline reference only. Compare every source node to the corresponding two-plane surface.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <stdexcept>
#include <vector>
int main(int argc,char**argv){
  constexpr int n=16385;
  if(argc!=2)return 2;
  FILE* f=std::fopen(argv[1],"rb");
  std::vector<float> h(size_t(n)*n);
  if(!f || fread(h.data(),4,h.size(),f)!=h.size() || fgetc(f)!=EOF)return 3;
  fclose(f);
  auto start=std::chrono::steady_clock::now();
  puts("[");
  for(int l=0;l<=7;l++){
    int s=1<<l, mx=0,mz=0;
    double sum=0,worst=0;
    std::vector<unsigned> bins(100001);
    for(int z=0;z<n;z++){
      int j=std::min(n-1-s,z-z%s);
      const float* p=h.data()+j*n;
      const float* q=p+n*s;
      double v=double(z-j)/s;
      for(int x=0;x<n;x++){
        int i=std::min(n-1-s,x-x%s);
        double u=double(x-i)/s;
        double y=(u+v<=1)? (1-u-v)*p[i]+u*p[i+s]+v*q[i] :
            (u+v-1)*q[i+s]+(1-u)*q[i]+(1-v)*p[i+s];
        double e=std::abs(y-h[z*n+x]);
        if(e>worst){worst=e;mx=x;mz=z;}
        sum+=e;
        ++bins.at(size_t(e*100));
      }
    }
    auto pct=[&](double p){
      size_t count=0;
      for(size_t i=0;i<bins.size();i++)if((count+=bins[i])>=p*h.size())return (i+1)*.01;
      throw std::logic_error("histogram");
    };
    printf("%s{\"level\":%d,\"stride_m\":%d,\"n\":%zu,\"mean\":%.9g,\"p95_upper\":%.2f,\"p99_upper\":%.2f,\"max\":%.9g,\"x\":%d,\"z\":%d,\"cumulative_seconds\":%.5f}\n",
      l?",":"",l,2*s,h.size(),sum/h.size(),l?pct(.95):0.,l?pct(.99):0.,worst,2*mx-16384,2*mz-16384,
      std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count());
    fflush(stdout);
  }
  puts("]");
}
