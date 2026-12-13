"""Small changes to the existing terrain bridge for combined high turns.

Leave the original C17c programs alone. Work on the copied source dictionary
before the stock compiler builds the new arm. Every edit expects a unique site.
"""
from build17 import change

def packet(n,step,pitch,spacing,tag):
    """Emit 3 or 4 independent RGBA interpolations with one phase load.

    The EE compiler does not schedule VU0 intrinsics. Generate fixed offsets
    so the diagonal, vertical and horizontal cases share one operation order.
    Use vf1..vf12 and vf15. The projection cache has no registers in this range.
    """
    lanes=range(n)
    ins=['lqc2 $vf15,0(%3)']
    for k in lanes:
        ins.extend([f'lqc2 $vf{k+1},{k*pitch*16}(%1)',f'lqc2 $vf{k+5},{k*pitch*16}(%2)'])
    for k in lanes:ins.append(f'vadd.xyzw $vf{k+1},$vf{k+1},$vf{k+5}')
    for k in lanes:ins.append(f'lqc2 $vf{k+9},0(%{4+k})')
    for k in lanes:ins.append(f'vmulx.xyzw $vf{k+1},$vf{k+1},$vf15')
    for k in lanes:ins.append(f'vmuly.xyzw $vf{k+9},$vf{k+9},$vf15')
    for k in lanes:ins.append(f'vadd.xyzw $vf{k+1},$vf{k+1},$vf{k+9}')
    for k in lanes:ins.append(f'sqc2 $vf{k+1},{k*step*16}(%0)')
    asm=''.join('            "'+s+'\\n\\t"\n' for s in ins)
    params=['to','a','b','factor']+[f'&atlas17.palette[index[{k*spacing}]]'for k in lanes]
    uses=','.join(f'"r"({s})'for s in params)
    return f'''    __attribute__((always_inline)) static inline void {tag}(Tint17* to,const Tint17* a,const Tint17* b,
                                   const B* index,const Tint17* factor){{
        asm volatile(
{asm}            : : {uses} : "memory");
    }}
'''

def colour(raw):
    methods=r'''
    static inline void inherit18(Tint17* to,const Tint17* from){
        asm volatile(
            "lq $8,0(%1)\n\tlq $9,16(%1)\n\tlq $10,32(%1)\n\tlq $11,48(%1)\n\tlq $12,64(%1)\n\t"
            "sq $8,0(%0)\n\tsq $9,32(%0)\n\tsq $10,64(%0)\n\tsq $11,96(%0)\n\tsq $12,128(%0)\n\t"
            : : "r"(to),"r"(from) : "$8","$9","$10","$11","$12","memory");
    }
'''
    for args in ((4,2,1,2,'line18'),(3,2,1,2,'post18'),(4,18,5,130,'root18'),(4,18,9,130,'edge18')):
        methods+=packet(*args)
    raw=change(raw,raw[raw.index('    static inline void mix17'):raw.index('    void update17(')],methods)
    return raw[:raw.index('            // Each even row')]+'''            const auto* factor=w+p[0];
            // Five inherited colours per even row, 12 horizontal and
            // 12 vertical midpoints, 16 diagonal midpoints, then 16 seams.
            for(I z=0;z<4;++z){
                auto* dst=out+18*z;auto* v=old+z*row;
                auto* sample=raw+130*z;
                inherit18(dst,v);
                if(z)line18(dst+1,v,v+1,sample+1,factor);
                post18(dst+11,v+1,v+1+row,sample+67,factor);
                line18(dst+10,v+1,v+row,sample+66,factor);
            }
            inherit18(out+72,old+4*row);
        }
        for(I side=1;side<=4;++side){
            if(!whole&&!hot&&g.ph[side]==p[side])continue;
            changed|=side==1?5:side==2?10:side==3?3:12;
            const auto* factor=w+p[side];
            const I x=side<3?(side==1?0:8):1,z=side<3?1:(side==3?0:8);
            auto* to=out+9*z+x;
            const auto* a=old+(z>>1)*row+(x>>1);
            const auto* sample=raw+65*z+x;
            if(side>=3)line18(to,a,a+1,sample,factor);
            else if(row==9)edge18(to,a,a+9,sample,factor);
            else root18(to,a,a+5,sample,factor);
        }
    }
'''

def gate(raw):
    # A previous near-limit, high downward view can predict a second pack.
    # This changes only which exact cost path runs first, never its threshold.
    raw=change(raw,'        static bool overflowLast=false;', '''        static bool overflowLast=false;
        auto predict=[&](){return s.cam.pitch>.70&&s.n>=176&&m.sent>=6912;};''')
    raw=change(raw,'overflowLast=s.cam.cap==7168&&s.extras[7]!=0;',
                   'overflowLast=s.cam.cap==7168&&(s.extras[7]!=0||predict());')
    return change(raw,'        if(!m.overflow)return;',
                  '        if(!m.overflow){overflowLast=s.cam.cap==7168&&predict();return;}')

def culling(raw):
    raw=change(raw,'cam.cap==7168&&take<n&&expected>0','cam.cap==7168&&expected>0')
    before='    bool intersects(I x,I z,I s,const float* lo,const float* hi,I row)const{'
    return change(raw,before,before+'''
        const bool result=filter18(x,z,s,lo,hi,row);
#if H5_VALIDATE
        if(result!=exact18(x,z,s,lo,hi,row))::fail(61,U(x));
#endif
        return result;
    }
    bool filter18(I x,I z,I s,const float* lo,const float* hi,I row)const{
        // A second test only for the already ambiguous 31 mm strip.
        // Rebase in binary64 before casting, never subtract two rounded world
        // coordinates on X/Z. Preserve the full test inside the tighter band.
        const float right=float(x-cam.x),front=float(z-cam.z),eye=float(cam.eye);
        const float span=std::abs(right)+std::abs(front)+2.f*s+std::abs(eye)+1.f;
        for(auto& p:clip.p){
            float upper=-1e30f,widest=0;
            const auto* h=(p.y<0?lo:hi);
            for(I j=0;j<=1;++j)for(I i=0;i<=1;++i){
                const float ground=h[j*row+i],up=ground-eye;
                float point=(right+i*s)*p.x+(front+j*s)*p.z+up*p.y+.0001f;
                widest=std::max(widest,std::abs(ground));
                upper=std::max(upper,point);
            }
            // Coefficients are bounded by 2/sqrt(3). Allow 16 binary32
            // truncation units against the sum of absolute input magnitudes.
            const float guard=0x1p-19f*(span+widest);
            if(upper < -guard)return false;
            if(upper <= guard)return exact18(x,z,s,lo,hi,row);
        }
        return true;
    }
    bool exact18(I x,I z,I s,const float* lo,const float* hi,I row)const{''')

def quantize(raw):
    # PLZCW produces two word counts. A 32-bit asm output lets GCC
    # assume that register is already sign-extended. That is false for
    # the upper count, which can survive into a 64-bit comparison.
    raw=change(raw,'U n;asm("plzcw %0,%1":"=r"(n):"r"(x>>1));return I(n);',
               'std::uint64_t n;asm("plzcw %0,%1":"=r"(n):"r"(x>>1));return I(U(n));')
    before='    I k=I((u>>23)&255)-126;'
    raw=change(raw,before,'''    if((u-0x3f000000u)<(0x49000000u-0x3f000000u)){
        return std::int64_t((u&0x7fffff)|0x800000) << ((u>>23)-126);
    }
'''+before)
    return change(raw,'static float fromQ(std::int64_t a){return rounded(a,-29);}', '''static float fromQ(std::int64_t a){
    if(a>=0x100000000ll){
        // Here the high word is positive. shift = top - 23 and the
        // exponent term is top + 127 - 29 - 1 = shift + 120.
        const I shift=40-leading(U(a>>32));
        const auto n=std::uint64_t(a), tie=(n>>shift)&1u;
        U bits=(U(120+shift)<<23)+U((n+((1ull<<(shift-1))-1)+tie)>>shift);
        float y;std::memcpy(&y,&bits,4);
#if H5_VALIDATE
        if(y!=rounded(a,-29))::fail(62,U(a>>32));
#endif
        return y;
    }
    return rounded(a,-29);
}''')

def install(raw):
    raw=change(raw,'std::memcpy(dst.h,src+16,sizeof(dst.h));','copy18<sizeof(dst.h)>(dst.h,src+16);')
    raw=change(raw,'std::memcpy(pages17[i].index,staging17,4225);','copy18<4225>(pages17[i].index,staging17);')
    return change(raw,'auto src=dvd.staging+skip;', '''if(skip)return false;
        auto src=dvd.staging;''')

def expand(raw):
    raw=change(raw,'            for(;j<end;j++){','''#pragma GCC unroll 4
            for(;j<end;j++){''')
    raw=change(raw,'        I j=0;','''        // For finite non-negative IEEE binary32, unsigned order is numeric
        // order. Normalize signed zero only for the range check. The original
        // bit pattern still participates in both checksums and installation.
        const auto magnitude=[](U x){return x==0x80000000u?0u:x;};
        U lower=magnitude(Drive::le(src)),limit=magnitude(Drive::le(src+4))-lower;
        if(lower>magnitude(Drive::le(src+4))||magnitude(Drive::le(src+4))>0x44526000u)return false;
        U bad=0;
        I j=0;''')
    raw=change(raw,'''                float f;std::memcpy(&f,&bits,4);
                if(!(bounds[0]<=f&&f<=bounds[1]))return false;''','''                bad|=U(magnitude(bits)-lower>limit);
#if H5_VALIDATE
                float f;std::memcpy(&f,&bits,4);
                if((magnitude(bits)-lower<=limit)!=(bounds[0]<=f&&f<=bounds[1]))::fail(63,U(j));
#endif''')
    return change(raw,'if(j!=4225||','if(bad||j!=4225||')

def validate20(source):
    source=change(source,'#include "adapter.hpp"','''#if H5_VALIDATE
namespace { void fail(unsigned,unsigned); }
#endif
#include "adapter.hpp"''')
    key='    if(policy!=2&&policy!=10)fail(52,0);'
    return change(source,key,key+r'''
#if H5_VALIDATE
    // Include the NW regression, plus both sides of ties for each shift.
    // The test input must reach the native EE code, even at -O3.
    auto sample18=[](std::int64_t a,U expected){
        volatile std::int64_t value=a;
        const float h=Surface::fromQ(value);
        U bits;std::memcpy(&bits,&h,4);
        if(bits!=expected)fail(64,bits);
    };
    sample18(0x61acec6000ll,0x444359d9u);
    for(I high=32;high<=38;high++)for(I bit=0;bit<=1;bit++)for(I offset=-1;offset<=1;offset++){
        const std::int64_t step=1ll<<(high-23);
        const auto value=(1ll<<high)+bit*step+step/2+offset;
        sample18(value,(U(high+98)<<23)+bit+U(offset>0||(offset==0&&bit)));
    }
    printf("H18 checked Q29 cases=43\n");
#endif''')

def install20(units):
    units['game.cpp']=validate20(units['game.cpp'].decode()).encode()
    for path,operation in [('budget.hpp',gate),('surface.hpp',culling),('numbers.hpp',quantize),
                           ('morph17.inc',colour),('page17.inc',expand),('residency.hpp',install)]:
        units[path]=operation(units[path].decode()).encode()
