// Independent ray/triangle observer for the actual expanded records, no quadtree or height sampler.
#include <cmath>
#include <algorithm>
#include <vector>
#include <limits>
struct V {
    double x,y,z;
    V operator+(V a) const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a) const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(double a) const{return {x*a,y*a,z*a};}
    double dot(V a)const{return x*a.x+y*a.y+z*a.z;}
    V cross(V a)const{return {y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
};
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
API int inspect(const float* stream,int triangles,const double* pose,int n,double* out) {
    double yaw=pose[3],pitch=pose[4],r=pose[5];
    V eye{pose[0]-16384,pose[2],pose[1]-16384};
    V forward{std::cos(yaw),0,std::sin(yaw)},right{-std::sin(yaw),0,std::cos(yaw)};
    V look=forward*std::cos(pitch)+V{0,-std::sin(pitch),0},up=right.cross(look);
    const double scale=n*.5*std::sqrt(3.);
    std::vector<V> rays(n*n);
    for(int y=0;y<n;y++)for(int x=0;x<n;x++){
        V dir=look+right*((x+.5-n*.5)/scale)+up*((n*.5-y-.5)/scale);
        rays[y*n+x]=dir*(1./std::sqrt(dir.dot(dir)));
    }
    std::fill(out,out+n*n,-1.);
    for(int i=0;i<triangles;i++){
        auto point=[&](int k){
            const auto v=stream+24*i+8*k;
            return V{v[0],v[1],v[2]}-eye;
        };
        V a=point(0),b=point(1),c=point(2),u=b-a,v=c-a;
        if(u.cross(v).y>=0.)return 1;
        double l=n,h=-1,t=n,d=-1;
        int behind=0;
        for(V p:{a,b,c}){
            double z=p.dot(look);
            if(z<=1e-9){behind++;continue;}
            double x=n*.5+scale*right.dot(p)/z,y=n*.5-scale*up.dot(p)/z;
            l=std::min(l,x);h=std::max(h,x);t=std::min(t,y);d=std::max(d,y);
        }
        if(behind==3)continue;
        if(behind){l=t=0;h=d=n;}
        V rel=a*(-1.),q=rel.cross(u);
        for(int y=std::max(0,int(t));y<=int(std::min(d,double(n-1)));y++){
            for(int x=std::max(0,int(l));x<=int(std::min(h,double(n-1)));x++){
                int k=y*n+x;V ray=rays[k],p=ray.cross(v);
                double det=u.dot(p);
                if(std::abs(det)<1e-11)continue;
                double bu=rel.dot(p)/det,bv=ray.dot(q)/det;
                if(bu < -1e-9||bv < -1e-9||bu+bv>1.000000001)continue;
                double length=v.dot(q)/det;
                if(length<.1||length*length*(ray.x*ray.x+ray.z*ray.z)>r*r+1e-7)continue;
                if(out[k]<0||out[k]>length)out[k]=length;
            }
        }
    }
    return 0;
}
