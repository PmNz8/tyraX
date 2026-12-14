// Variant D. The fixed grid is the parent for the next residual. FP32 remains
// the surface used by the edge tessellator, contacts, visibility and rendering.
#pragma once
#include "layout22.hpp"

namespace h22 {
constexpr int One = 2048;
static_assert(2LL * 8 * 65535 * One <= 2147483647);
inline int residual(int a, int b, int v, int u, int t, int phase) {
    // At depth one this costs five fractional bits. Each subsequent
    // dyadic midpoint consumes at most one more, up to 11 at depth seven.
    return ((a+b)>>1) + (2*v-u-t)*phase*64;
}
inline float output(int h) { return float(h)*(Unit/One); }
inline float middle(float a, float b) { return (a+b)*.5f; }

struct Patch {
    int* fixed;
    float* visible;
    const Code* raw;
    const int* parent;       // null for the immutable root
    const float* old;
    int row;
    const unsigned char* phase;
    bool fresh;
    unsigned& touched;

    int weight(int x,int z) const {
        return phase[x==0?1:x==8?2:z==0?3:z==8?4:0];
    }
    void put(int x,int z,int h,float y) {
        const int j=z*9+x;
        // A sub-ulp change can still change a later integer residual.
        if (fresh || fixed[j]!=h || visible[j]!=y) {
            unsigned mask=x<4?1u:x>4?2u:3u;
            touched|=z<4?mask:z>4?mask<<2:mask*5;
        }
        fixed[j]=h;
        visible[j]=y;
    }
    // Even/even points are always literal copies. Odd/odd follows
    // the same anti-diagonal as the terrain triangles.
    template<int X,int Z> void parity(const int* src,int stride) {
        for (int b=0;b<5-Z;b++) for (int a=0;a<5-X;a++) {
            const int x=2*a+X,z=2*b+Z,k=b*stride+a,i=b*row+a;
            if constexpr (!X && !Z) {
                put(x,z,src[k],old[i]);
            } else {
                const int w=weight(x,z),l=src[k+X],r=src[k+Z*stride];
                int h; float y;
                if (!w) {
                    h=(l+r)>>1;
                    y=middle(old[i+X],old[i+Z*row]);
                } else {
                    h=residual(l,r,raw[z*65+x],raw[2*b*65+2*(a+X)],raw[2*(b+Z)*65+2*a],w);
                    y=output(h);
                }
                put(x,z,h,y);
            }
        }
    }
    void partial() {
        int base[25];
        if (!parent) for (int b=0;b<5;b++) for (int a=0;a<5;a++)
            base[b*5+a]=raw[b*130+2*a]*One;
        const int* src=parent?parent:base;
        const int stride=parent?9:5;
        parity<0,0>(src,stride);
        parity<1,0>(src,stride);
        parity<0,1>(src,stride);
        parity<1,1>(src,stride);
    }
    void settledPoint(int x,int z,int w) {
        const int j=z*65+x;
        int h=int(raw[j])*One;
        float y=metres(raw[j]);
        if (((x|z)&1) && w<16) {
            int k=z/2*9+x/2,i=z/2*row+x/2;
            int dx=x&1,dz=z&1;
            int u=raw[(z-dz)*65+x+dx],v=raw[(z+dz)*65+x-dx];
            h=residual(parent?parent[k+dx]:u*One,parent?parent[k+9*dz]:v*One,raw[j],u,v,w);
            y=w?output(h):middle(old[i+dx],old[i+row*dz]);
        }
        put(x,z,h,y);
    }
    void run(const unsigned char* previous,bool inherited) {
        if (phase[0]<16) return partial();
        // Just the odd edge points can still move in a settled grid.
        if (!fresh && previous[0]==16) {
            for (int side=1;side<=4;side++) {
                if (previous[side]==phase[side] && (!inherited || phase[side]==16)) continue;
                for (int t=1;t<8;t+=2)
                    settledPoint(side<3?(side==1?0:8):t,side<3?t:(side==3?0:8),phase[side]);
            }
        } else {
            for (int z=0;z<9;z++) for (int x=0;x<9;x++) settledPoint(x,z,weight(x,z));
        }
    }
};
}
