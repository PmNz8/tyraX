// Geometric oracle. Read the actual reconstructed triangle stream and intersect
// vertical lines through the bases, using no tile addressing or terrain queries.
#include <algorithm>
#include <cmath>
extern "C" __declspec(dllexport)
void support16(const float* stream,int triangles,const float* xyz,const int* offsets,
               const int* ids,int count,double* answers){
    for(int id=0;id<count;id++){
        int i=ids[id],lo=offsets[i],hi=offsets[i+1];
        float x0=1.e6f,z0=x0,x1=-x0,z1=-x0;
        for(int p=lo;p<hi;p++){
            x0=std::min(x0,xyz[3*p]);x1=std::max(x1,xyz[3*p]);
            z0=std::min(z0,xyz[3*p+2]);z1=std::max(z1,xyz[3*p+2]);
            answers[p]=-1.e6;
        }
        for(int j=0;j<triangles;j++){
            const float* t=stream+j*24;
            if((t[0]<x0&&t[8]<x0&&t[16]<x0)||(t[0]>x1&&t[8]>x1&&t[16]>x1)||
               (t[2]<z0&&t[10]<z0&&t[18]<z0)||(t[2]>z1&&t[10]>z1&&t[18]>z1))continue;
            double ux=t[8]-t[0],uz=t[10]-t[2],vx=t[16]-t[0],vz=t[18]-t[2];
            double d=ux*vz-uz*vx;
            if(d==0)continue;
            for(int p=lo;p<hi;p++){
                if(answers[p]>-1.e5)continue;
                double x=double(xyz[3*p])-t[0],z=double(xyz[3*p+2])-t[2];
                double u=(x*vz-z*vx)/d,v=(z*ux-x*uz)/d;
                if(u<0.||v<0.||u+v>1.)continue;
                answers[p]=t[1]+u*(t[9]-t[1])+v*(t[17]-t[1]);
            }
        }
    }
}
