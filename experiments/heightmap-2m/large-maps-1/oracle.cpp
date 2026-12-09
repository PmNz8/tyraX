// Host-only first-hit observer. No scheduler or selection code is linked here.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdint>
#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C"
#endif
namespace {
constexpr int N=54;
struct Cell {
    int x,z,s;
    double a,b,c,d;
    int mask;
    double height(double X,double Z) const {
        double u=(X-x)/s,v=(Z-z)/s;
        return u+v<=1 ? a+(b-a)*u+(c-a)*v : d+(c-d)*(1-u)+(b-d)*(1-v);
    }
    bool ready(double X,double Z) const {
        const double u=(X-x)/s,v=(Z-z)/s;
        return u+v<=1 ? (mask&7)==7 : (mask&14)==14;
    }
};
struct Field {
    const float* src;
    int dim;
    int x0=0,z0=0,w=0,h=0;
    std::vector<int> table;
    Field(const float* data,int n):src(data),dim(n){}
    // Host-only dense index in 8 m units, built for the emitted cover only.
    int index(int count) {
        int xmax=0,zmax=0;x0=z0=32768;
        for(int i=0;i<count;i++){
            const float* p=src+i*N;
            int x=int(p[0]),z=int(p[1]),size=4*int(p[2]);
            x0=std::min(x0,x);z0=std::min(z0,z);
            xmax=std::max(xmax,x+size);zmax=std::max(zmax,z+size);
        }
        w=(xmax-x0)/8;h=(zmax-z0)/8;
        if(w<=0||h<=0||w>4096||h>4096)return 1;
        table.assign(w*h,-1);
        for(int i=0;i<count;i++){
            const float* p=src+i*N;
            int x=(int(p[0])-x0)/8,z=(int(p[1])-z0)/8,size=int(p[2])/2;
            if(int(p[0])%8||int(p[1])%8||size<1||x+size>w||z+size>h)return 2;
            for(int j=z;j<z+size;j++)for(int k=x;k<x+size;k++){
                if(table[j*w+k]!=-1)return 3;
                table[j*w+k]=i*N;
            }
        }
        return std::find(table.begin(),table.end(),-1)!=table.end()?4:0;
    }
    Cell cell(double x,double z) const {
        int s=2,X=0,Z=0,n=dim;
        const float* p=src;
        if(!dim){
            int i=std::clamp(int((x-x0)/8),0,w-1);
            int j=std::clamp(int((z-z0)/8),0,h-1);
            p+=table[j*w+i];
            X=int(p[0]);Z=int(p[1]);s=int(p[2]);n=5;p+=4;
        }
        int i=std::clamp(int((x-X)/s),0,n-2),j=std::clamp(int((z-Z)/s),0,n-2);
        p+=j*n+i;
        int mask=dim?15:int(p[25])+2*int(p[26])+4*int(p[30])+8*int(p[31]);
        return {X+i*s,Z+j*s,s,p[0],p[1],p[n],p[n+1],mask};
    }
    int validate(int count,double* stats) const {
        for(int i=0;i<count;i++){
            const float* p=src+i*N;
            const int s=int(p[2]);
            for(int side=0;side<4;side++)for(int k=0;k<=8;k++){
                // Both endpoints and the possible extra midpoint of every common edge.
                double t=k*.5*s;
                double x=p[0]+(side<2?side*4*s:t),z=p[1]+(side>=2?(side-2)*4*s:t);
                double dx=side<2?(side?1:-1)*1e-6:0,dz=side>=2?(side==3?1:-1)*1e-6:0;
                if(x+dx<x0||x+dx>=x0+8*w||z+dz<z0||z+dz>=z0+8*h)continue;
                int a=(side<2?5:1),b=4+(side==1?4:side==3?20:0)+a*(k/2);
                double own=(k&1)?.5*(double(p[b])+p[b+a]):p[b];
                auto other=cell(x+dx,z+dz);
                stats[0]=std::max(stats[0],std::abs(own-other.height(x,z)));
                stats[1]+=1;
                if(k>0&&k<8&&((other.s>2*s)||(s>2*other.s)))return 5;
            }
        }
        return 0;
    }
    double ray(double x,double z,double y,double dx,double dz,double dy,double t,double end)const{
        for(int i=0;t<end&&i<5000;i++){
            const auto c=cell(x+dx*(t+1e-7),z+dz*(t+1e-7));
            const double a=std::abs(dx)<1e-13?1e20:(c.x+(dx>0?c.s:0)-x)/dx;
            const double b=std::abs(dz)<1e-13?1e20:(c.z+(dz>0?c.s:0)-z)/dz;
            const double r=std::min(end,std::min(a,b));
            if(r<=t){t+=1e-7;continue;}
            const double diagonal=std::abs(dx+dz)<1e-13?1e20:(c.x+c.z+c.s-x-z)/(dx+dz);
            const auto gap=[&](double u){return y+dy*u-c.height(x+dx*u,z+dz*u);};
            double l=t,gl=gap(t);
            for(double u:{diagonal,r}){
                if(u<=l||u>r)continue;
                const double gr=gap(u);
                if(gl==0||gl*gr<=0)return gl==0?l:l+(u-l)*(gl/(gl-gr));
                gl=gr;l=u;
            }
            t=r;
        }
        return t>=end?-1:-2;
    }
};
}
EXPORT int trace(const float* data,int dim,int count,const double* pose,int n,
                 const double* ref,double* out,double* stats){
    Field f(data,dim);
    if(!dim){
        if(int rc=f.index(count))return rc;
        if(int rc=f.validate(count,stats))return rc;
    }
    double x=pose[0],z=pose[1],y=pose[2],yaw=pose[3],pitch=pose[4];
    double sy=std::sin(yaw),cy=std::cos(yaw),cp=std::cos(pitch),sp=std::sin(pitch);
    if(!dim){
        if(x<f.x0||z<f.z0||x>f.x0+f.w*8||z>f.z0+f.h*8)return 6;
        stats[2]=f.cell(x,z).height(x,z)-y;
    }
    for(int j=0;j<n;j++)for(int i=0;i<n;i++){
        double u=((2*i+1.)/n-1)/std::sqrt(3.),v=(1-(2*j+1.)/n)/std::sqrt(3.);
        double dx=cy*(cp+v*sp)-sy*u,dz=sy*(cp+v*sp)+cy*u,dy=-sp+v*cp;
        double norm=std::sqrt(dx*dx+dz*dz);
        dx/=norm;dz/=norm;dy/=norm;
        const auto limit=[&](double a,double b,double delta){
            return std::abs(delta)<1e-13?1e20:((delta>0?a+pose[8]:a)-b)/delta;
        };
        double r=std::min(pose[5],std::min(limit(pose[6],x,dx),limit(pose[7],z,dz)));
        double length=std::sqrt(1+dy*dy);
        double t=f.ray(x,z,y,dx,dz,dy,.1/length,r);
        if(t==-2)return 7;
        int offset=6*(j*n+i);
        auto dst=out+offset;
        dst[0]=t;dst[1]=t*length;dst[2]=0;dst[3]=0;dst[4]=0;dst[5]=0;
        if(ref&&ref[offset]>=0){
            double T=ref[offset],X=x+dx*T,Z=z+dz*T;
            if(!dim&&(X<f.x0-1e-6||Z<f.z0-1e-6||X>f.x0+f.w*8+1e-6||Z>f.z0+f.h*8+1e-6))return 8;
            auto c=f.cell(X,Z);
            dst[2]=c.height(X,Z)-(y+dy*T);
            dst[3]=c.ready(X,Z)?c.s:-c.s;
            dst[4]=X;dst[5]=Z;
        }
    }
    return 0;
}
