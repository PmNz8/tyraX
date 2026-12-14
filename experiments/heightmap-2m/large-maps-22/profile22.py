"""Short paired CPU probes. No counters or dumps in timed acceptance or retail builds."""


def instrument(src, patch):
    main = src / 'h5.cpp'
    surface = src / 'surface.hpp'
    text = surface.read_text(encoding="utf-8")
    text = patch(text, "struct Grid {", """struct Costs22 {
    U fresh,m1,built,animated,edges,bake;
};
static Costs22 clocks22;
struct Grid {""")
    # Place the timer outside the scope that closes before Cirrus' full
    # updates. Start after lighting and skip unchanged grids in both arms.
    text = patch(text, "I row;bool inherited,edge,fresh;const float* old;",
                 "I row;bool inherited,edge,fresh;const float* old;\n        U begin22=0;\n"
                 "        struct End {U& start;bool& fresh;~End(){if(start){U t=tx::stamp();"
                 "(fresh?clocks22.fresh:clocks22.m1)+=t-start;}}} end22{begin22,fresh};")
    text = patch(text, "if constexpr(Stats)++m.changed;", """if constexpr(Stats)++m.changed;
        if(fresh)++clocks22.built;
        else{++clocks22.animated;clocks22.edges+=q==16&&g.ph[0]==16;}
        begin22=tx::stamp();""")
    surface.write_text(text, encoding="utf-8", newline="\n")
    text = main.read_text(encoding="utf-8")
    text = patch(text, "s.bake(pool.raw);", """clocks22={};
        U pre22=stamp();
        s.bake(pool.raw);
        clocks22.bake=stamp()-pre22;""")
    text = patch(text, "U(s.m.vertices),", "clocks22.bake,")
    text = patch(text, "U(s.m.cellTests),U(s.extras[12]),U(s.m.newGrid),U(s.m.changed),U(s.m.edges),",
                 "clocks22.fresh,clocks22.m1,clocks22.built,clocks22.animated,clocks22.edges,")
    text = patch(text, "if(witness)write(validation,b.buf,16*n);", """if(witness){
            write(validation,b.buf,16*n);
            struct Grid22{U key;B phase[5],selected;std::uint16_t out;float y[81];};
            static Grid22 snap[Max];
            for(I t=0;t<s.n;t++){
                auto& g=s.grids[s.positions[t]];
                auto& v=snap[t];
                v.key=g.id;std::copy_n(g.ph,5,v.phase);
                v.selected=s.take>=s.n||s.rank[t]<s.take;
                v.out=0;
                for(I j=0;j<81;j++){
                    v.y[j]=g.h[j];
                    v.out+=!(g.lo[j]<=g.h[j]&&g.h[j]<=g.hi[j]);
                }
            }
            write(validation,snap,sizeof(Grid22)*s.n);
        }""")
    main.write_text(text, encoding="utf-8", newline="\n")
