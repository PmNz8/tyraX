"""Generate an R5900 row: five X words and two Z/W pairs, direct aligned XYZW writes."""
def expansion():
    ins=[]
    def column(col,top,bottom):
        ins.extend([f"lw $12,{4*col}(%[x])",f"lw {top},{4*col}(%[upper])",f"lw {bottom},{4*col}(%[lower])",
                    f"pextlw {top},{top},$12",f"pextlw {bottom},{bottom},$12",
                    f"pcpyld {top},%[zw0],{top}",f"pcpyld {bottom},%[zw1],{bottom}"])
    left=("$8","$9");right=("$10","$11")
    column(0,*left)
    for i in range(4):
        column(i+1,*right)
        for j,reg in enumerate((left[0],right[0],left[1],right[1],left[1],right[0])):
            ins.append(f"sq {reg},{96*i+16*j}(%[dst])")
        left,right=right,left
    return """
                const float* upper=heights+z*pitch;
                const float* lower=upper+pitch;
                const float z0=float(Z+z*s-16384),z1=float(Z+(z+1)*s-16384);
                U bits0,bits1;__builtin_memcpy(&bits0,&z0,4);__builtin_memcpy(&bits1,&z1,4);
                const std::uint64_t one=std::uint64_t(0x3f800000u)<<32;
                const auto zw0=one|bits0,zw1=one|bits1;
                auto* dst=stream+m.sent*3;
                asm volatile(\n"""+ "".join('                    "'+op+'\\n\\t"\n' for op in ins)+"""                    : : [x]"r"(x15),[upper]"r"(upper),[lower]"r"(lower),[zw0]"r"(zw0),[zw1]"r"(zw1),[dst]"r"(dst)
                    : "$8","$9","$10","$11","$12","memory");
"""
def apply(s):
    anchor="        for(I z=0;z<4;z++)for(I x=0;x<4;x++){\n#if H5_DIRECT && (H8_OPT & 1)"
    assert s.count(anchor)==1
    s=s.replace(anchor,"""#if H5_DIRECT && (H8_OPT & 1)
        alignas(16) float x15[5];
        for(I u=0;u<5;++u)x15[u]=float(X+u*s-16384);
#endif
"""+anchor)
    a=s.index("                alignas(16) Record pair[10];")
    b=s.index("                m.sent+=8;",a)
    s=s[:a]+expansion()+s[b:]
    a=s.index("        Point first=mix(a,c,1,nz);");b=s.index("\n    }",a)
    return s[:a]+"""        // Published grids are dyadic. Keep the original edge interpolation and winding.
        const Point first=mix(a,c,1,nz);
        if(nx==2){
            const auto middle=mix(a,b,1,2);
            triangle(a,middle,first);triangle(middle,mix(a,b,1,1),first);
        }else triangle(a,mix(a,b,1,1),first);
        if(nz==2)triangle(first,b,mix(a,c,1,1));"""+s[b:]
