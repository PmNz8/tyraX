// Observer only. Reproject visible first hits onto yesterday's actual surface at the same XZ.
#include "../large-maps-1/oracle.cpp"
#include <unordered_map>
static unsigned id(int x,int z,int e){return unsigned((e<<24)|((x>>(e+2))<<12)|(z>>(e+2)));}
EXPORT void displacement(const float* prev,int count,const float* now,int size,const double* pose,
                         int n,const double* distance,double* out){
    std::unordered_map<unsigned,const float*> index;
    index.reserve(2*count);
    for(int k=0;k<count;k++){
        const auto* t=prev+k*N;
        index.emplace(id(int(t[0]),int(t[1]),int(std::log2(t[2]))),t);
    }
    auto sample=[&](double x,double z,double y){
        int a=std::clamp(int(x),0,32767),b=std::clamp(int(z),0,32767);
        for(int e=1;e<=8;e++){
            auto it=index.find(id(a,b,e));
            if(it==index.end())continue;
            const auto* p=it->second;
            int s=int(p[2]),i=std::clamp(int((x-p[0])/s),0,3),j=std::clamp(int((z-p[1])/s),0,3);
            auto* h=p+4+i+j*5;
            Cell c{int(p[0])+i*s,int(p[1])+j*s,s,h[0],h[1],h[5],h[6],15};
            return std::abs(y-c.height(x,z));
        }
        return -1.; // no previous sample across a teleport or incoming root
    };
    double x=pose[0],z=pose[1],y=pose[2],sy=std::sin(pose[3]),cy=std::cos(pose[3]);
    double cp=std::cos(pose[4]),sp=std::sin(pose[4]);
    std::fill_n(out,n*n+size,-1.);
    for(int j=0;j<n;j++)for(int i=0;i<n;i++){
        int k=j*n+i;
        double t=distance[k*6];if(t<0)continue;
        double u=((2*i+1.)/n-1)/std::sqrt(3.),v=(1-(2*j+1.)/n)/std::sqrt(3.);
        double dx=cy*(cp+v*sp)-sy*u,dz=sy*(cp+v*sp)+cy*u,dy=-sp+v*cp;
        t/=std::sqrt(dx*dx+dz*dz);
        out[k]=sample(x+t*dx,z+t*dz,y+t*dy);
    }
    for(int i=0;i<size;i++){
        const auto* t=now+i*N;
        double X=t[0]+2*t[2],Z=t[1]+2*t[2],Y=t[16]; // centre vertex
        double F=(X-x)*cy+(Z-z)*sy,R=(Z-z)*cy-(X-x)*sy;
        double D=cp*F-sp*(Y-y),A=sp*F+cp*(Y-y);
        if(std::max(std::abs(R),std::abs(A))*std::sqrt(3.)>D||F*F+R*R>pose[5]*pose[5])
            out[n*n+i]=sample(X,Z,Y);
    }
}
