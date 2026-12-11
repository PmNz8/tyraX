"""Equivalent indexed traversal and exact reuse of immutable, same-address triangle spans."""
from build13 import change
from lab15 import D

def apply(files,mode):
    assert mode in ("links","span","combined","early","fast")
    s=files["surface.hpp"].decode()
    b=files["budget.hpp"].decode()
    if mode in ("links","combined","early","fast"):
        # Resolve the closed parent / two edge-owner dependencies once per membership.
        anchor="void linkChildren(){"
        s=change(s,anchor,"std::int16_t support15[Max][3];\n"+anchor)
        s=change(s,"        if(t.e==8) continue;","""        auto* dep=support15[positions[k]];
        dep[0]=dep[1]=dep[2]=-1;
        if(t.e==8) continue;""")
        s=change(s,"        assert(parent>=0);","""        assert(parent>=0);
        dep[0]=parent;
        dep[1]=at(t.e+1,t.i/2+((t.i&1)?1:-1),t.j/2);
        dep[2]=at(t.e+1,t.i/2,t.j/2+((t.j&1)?1:-1));""")
        b=change(b,"    void visit(U id){\n        I slot=s.at(level(id),ix(id),iz(id));","""    void visit(U id){visitSlot(s.at(level(id),ix(id),iz(id)));}
    void visitSlot(I slot){""")
        b=change(b,"        U parents[3];I length=p.deps(id,parents);\n        for(I i=0;i<length;i++)visit(parents[i]);","""        for(auto parent:s.support15[slot])if(parent>=0)visitSlot(parent);""")
        b=change(b,"            const Node& a=s.nodes[k];visit(code(a.e,a.i,a.j));","            visitSlot(s.positions[k]);")
        v=files["visibility.hpp"].decode()
        v=change(v,"hi,I row,I key){\n    H6_SPAN(Classify);","hi,I row,I key,I zone){\n    H6_SPAN(Classify);")
        v=change(v,"    I zone=horizontal(x,z,h);","    if(zone==-2)zone=horizontal(x,z,h);")
        v=change(v,"U visibility(I e,I i,I j,I slot,I X,I Z,I size,const float* lo,const float* hi,I row){",
                   "U visibility(I e,I i,I j,I slot,I X,I Z,I size,const float* lo,const float* hi,I row,I zone=-2){")
        v=change(v,"row,slot<0?-1:slot*4+(i&1)*2+(j&1));","row,slot<0?-1:slot*4+(i&1)*2+(j&1),zone);")
        pref=files["prefix.hpp"].decode()
        pref=change(pref,"    if(s.cam.all!=1&&s.horizontal(float(X)-s.clip.x+size*2,float(Z)-s.clip.z+size*2,size*2)<0)return;",
                    "    I zone=s.cam.all==1?1:s.horizontal(float(X)-s.clip.x+size*2,float(Z)-s.clip.z+size*2,size*2);\n    if(zone<0)return;")
        pref=change(pref,"X,Z,size,lo,hi,row);","X,Z,size,lo,hi,row,zone);")
        files["visibility.hpp"]=v.encode();files["prefix.hpp"]=pref.encode()
    if mode in ("span","combined","early","fast"):
        s=change(s,"    I remap[Max],frame=0,n=0;","""    struct Span15 {U key,shape,pass;std::uint16_t offset,count;};
    Span15 spans15[81+4*Max]{};
    U pass15=0;
    bool valid15=false;
    Record* bank15=nullptr;
    I remap[Max],frame=0,n=0;""")
        s=change(s,"        emergency=false;take=Max;","        valid15=!c.reset&&bank15==bank;bank15=bank;\n        emergency=false;take=Max;")
        s=change(s,"    void pack(){\n        H6_SPAN(Emit);","    void pack(){\n        ++pass15;\n        H6_SPAN(Emit);")
        # A partial submission may have overwritten old spans. The following pass must write its own output.
        s=change(s,"        if constexpr(!Stats)return;\n        m.packets=", "        valid15=false;\n        if constexpr(!Stats)return;\n        m.packets=")
        s=change(s,"        if constexpr(Stats)m.stored+=32", (D/"span15.inc").read_text()+"\n        if constexpr(Stats)m.stored+=32")
        s=change(s,"        if(full)last.count=m.sent-last.offset;\n#endif","        if(full)last.count=m.sent-last.offset;\n#endif\n        if(!counting&&!m.overflow)span15.count=std::uint16_t(m.sent-start15);")
    if mode=="early":
        b=change(b,"        if(!m.overflow)return;","        if(!m.overflow){overflowLast=s.cam.cap==7168&&m.sent>=7040;return;}")
        b=change(b,"overflowLast=s.cam.cap==7168&&s.extras[7]!=0;","overflowLast=s.cam.cap==7168&&(s.extras[7]!=0||s.m.sent>=7040);")
    if mode=="fast":
        import row15
        s=row15.apply(s)
    files["surface.hpp"]=s.encode();files["budget.hpp"]=b.encode()
