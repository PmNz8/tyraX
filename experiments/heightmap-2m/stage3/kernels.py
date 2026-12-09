"""Emit fixed 9-sample VU0 row kernels while preserving H2's arithmetic order."""
from compact import replace,between,write

def asm(lines,args,outputs=''):
    code=['.set push','.set noreorder',*lines,'.set pop']
    return '  asm volatile(\n'+''.join('      "'+s+'\\n\\t"\n' for s in code)+f'      : {outputs} : {args} : "memory");\n'

def row(odd):
    # Register 4 carries the same running weight, delta and 0.5 as the control.
    # Load each parent once. Odd/odd points straddle the original diagonal.
    ops=['lqc2 $vf4, 0(%[ramp])']
    for z in range(1+odd):
        for x in range(5):ops.append(f'lqc2 $vf{5+5*z+x}, {16*(9*z+x)}(%[parent])')
    for x in range(9):ops.append(f'lqc2 $vf{15+x}, {x*16}(%[fine])')
    for x in range(9):
        a=5+x//2+(odd and x%2)
        b=5+x//2+(5 if odd else x%2)
        ops.append(f'vadd.xyzw $vf{1+x%3}, $vf{a}, $vf{b}')
        if x%3!=2:continue
        for n in range(3):ops.append(f'vmulz.xyzw $vf{n+1}, $vf{n+1}, $vf4')
        for n in range(3):ops.append(f'vsub.xyzw $vf{13+x+n}, $vf{13+x+n}, $vf{n+1}')
        for n in range(3):
            reg=13+x+n
            ops.extend([f'vmulx.xyzw $vf{reg}, $vf{reg}, $vf4','vaddy.x $vf4, $vf4, $vf4'])
        for n in range(3):ops.append(f'vadd.xyzw $vf{13+x+n}, $vf{13+x+n}, $vf{n+1}')
        for n in range(3):ops.append(f'sqc2 $vf{13+x+n}, {16*(x-2+n)}(%[out])')
    return asm(ops,'[parent]"r"(p), [fine]"r"(fine), [out]"r"(dst), [ramp]"r"(&ramp)')

def full_strip():
    # Five complete rows plus padding in the first 99-record package.
    # Three rows in the second, retaining every degenerate and tail record.
    ids=[]
    for z in range(8):
        if z==5:
            assert len(ids)==98
            ids.append(ids[-1])
        elif z:ids.extend([ids[-1],9*z])
        for x in range(9):ids.extend([z*9+x,(z+1)*9+x])
    ids.extend([ids[-1]]*(-len(ids)%3))
    assert len(ids)==159 and min(ids)==0 and max(ids)==80
    return ids

def pack():
    ids=full_strip()
    ops=[f'lqc2 $vf{k}, 0(%[alpha])' for k in (4,5,6)]
    for i in range(0,len(ids),3):
        for j in range(3):ops.append(f'lqc2 $vf{1+j}, {16*ids[i+j]}(%[base])')
        for j in range(3):ops.append(f'lwc1 %[h{j}], {16*ids[i+j]+12}(%[base])')
        for j in range(3):ops.append(f'vmove.xyz $vf{4+j}, $vf{1+j}')
        for j in range(3):ops.append(f'sqc2 $vf{4+j}, {16*(i+j)}(%[col])')
        for j in range(3):ops.append(f'swc1 %[h{j}], {16*(i+j)+4}(%[xyz])')
    return asm(ops,'[alpha]"r"(&alpha), [base]"r"(base), [col]"r"(colors), [xyz]"r"(xyz)',
               '[h0]"=&f"(h0),[h1]"=&f"(h1),[h2]"=&f"(h2)')

def generate(dst,opts):
    file=dst/'height_flight_vu.cpp'
    s=file.read_text()
    if 'blend' in opts:
        s=between(s,'namespace {\nstruct Pair','void morphGrid','static_assert(sizeof(SurfaceVertex)==16);\n')
        s=replace(s,'    morphRowVu(base,Pairs.data()+offset,detail.data()+offset,out.data()+offset,ramp);',
            '''    const auto* p=base+9*(z/2);
    const auto* fine=detail.data()+offset;
    auto* dst=out.data()+offset;
    if(z&1){
'''+row(1)+'    }else{\n'+row(0)+'    }')
    if 'pack' in opts:
        # Keep the table-driven gather for partial patches and for changed layouts.
        h=dst/'height_flight_vu.hpp'
        for f in (h,file):
            body=s if f==file else f.read_text()
            body=replace(body,'int count, Tyra::Vec4* xyz','int count, bool whole, Tyra::Vec4* xyz')
            if f==file:s=body
            else:write(f,body)
        s=replace(s,'  int groups=count/3;', '  if(whole){\n'+pack()+'    return;\n  }\n  int groups=count/3;')
        f=dst/'height_flight.cpp'
        code=replace(f.read_text(),'strip.byteOffsets.data(),strip.count,','strip.byteOffsets.data(),strip.count,mask==0 && strip.count==159,')
        write(f,code)
    write(file,s)
