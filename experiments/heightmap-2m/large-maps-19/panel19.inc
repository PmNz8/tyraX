// An opaque, two-tone flight instrument. No font texture, palette, render
// target or dynamic allocation. Coordinates are in the 448 pixel game view.
struct Panel {
    static constexpr U ink=0x10212a,rim=0x385361,ivory=0xfff3d9,mint=0x63efd0,
                       amber=0xffbd54,red=0xff7050,light=0xadd7d9;
    static constexpr U Limit=330;
    alignas(64) qword_t packet[Limit*2+16];
    U n;
    void box(I x,I y,I w,I h,U color){
        if(w<=0||h<=0||n>=Limit)return;
        U a=(1824+x)*16,b=(1824+y)*16;
        auto p=packet+4+2*n++;
        p[0].dw[0]=0x3f80000080000000ull|(color>>16)|(color&0xff00)|((color&255)<<16);
        p[0].dw[1]=GS_SET_XYZ(a,b,0);
        p[1].dw[0]=GS_SET_XYZ(a+16*w,b+16*h,0);
        p[1].dw[1]=0;
    }
    void submit(){
        auto* p=packet;
        p[0].dw[0]=GIF_SET_TAG(2,0,0,0,GIF_FLG_PACKED,1);
        p[0].dw[1]=GIF_REG_AD;
        p[1].dw[0]=GS_SET_TEST(0,0,0,0,0,0,1,1);
        p[1].dw[1]=GS_REG_TEST_1;
        p[2].dw[0]=GS_SET_PRIM(6,0,0,0,0,0,0,0,0);
        p[2].dw[1]=GS_REG_PRIM;
        p[3].dw[0]=GIF_SET_TAG(n,0,0,0,GIF_FLG_REGLIST,4);
        p[3].dw[1]=0xf551u;
        auto* q=draw_enable_tests(p+4+2*n,0,&tx::view.core.gs.zBuffer);
        PACK_GIFTAG(q,GIF_SET_TAG(0,1,0,0,GIF_FLG_PACKED,1),GIF_REG_AD);++q;
        assert(q<=packet+std::size(packet));
        Tyra::path3Fence();
        dma_channel_wait(DMA_CHANNEL_GIF,0);
        dma_channel_send_normal(DMA_CHANNEL_GIF,p,q-p,0,0);
        dma_channel_wait(DMA_CHANNEL_GIF,0);
    }
    // Five rows of three bits each. One run per lit span.
    void glyph(I x,I y,char ch,U color,I s=2){
        static constexpr U nums[]={075557,026227,071747,071717,055711,074717,074757,071111,075757,075717};
        static constexpr U letters[]={
            025755,065656,074447,065556,074647,074644,074557,055755,072227,011152,
            055655,044447,057755,065555,075557,075744,075573,075665,074717,072222,
            055557,055552,055775,055255,055222,071247};
        U shape=ch>='0'&&ch<='9'?nums[ch-'0']:ch>='A'&&ch<='Z'?letters[ch-'A']:
                ch=='+'?002720:ch=='%'?051245:0;
        for(I r=0;r<5;r++){
            I bits=(shape>>(12-3*r))&7;
            if(!bits)continue;
            if(bits==5){box(x,y+r*s,s,s,color);box(x+2*s,y+r*s,s,s,color);}
            else box(x+(bits&4?0:bits&2?1:2)*s,y+r*s,(bits==7?3:bits==3||bits==6?2:1)*s,s,color);
        }
    }
    void word(I x,I y,const char* s,U color){
        while(*s){
            char c=*s++;
            if(c=='W'||c=='M'){
                box(x,y,2,10,color);box(x+8,y,2,10,color);
                box(x+2,y+(c=='W'?6:2),2,2,color);box(x+6,y+(c=='W'?6:2),2,2,color);
                box(x+4,y+4,2,2,color);x+=12;
            }else{
                glyph(x,y,c=='@'?'A':c=='#'?'Z':c,color);
                if(c=='@'){box(x+4,y+10,1,2,color);box(x+4,y+12,3,1,color);}
                if(c=='#')box(x+2,y-3,2,2,color);
                x+=8;
            }
        }
    }
    void number(I right,I y,I v,U color){
        do{right-=8;glyph(right,y,char('0'+v%10),color);v/=10;}while(v);
    }
    void tile(I x,I y,I w,I h){
        box(x+3,y,w-6,h,ink);box(x,y+3,w,h-6,ink);
        box(x+3,y+h-2,w-6,1,rim);
    }
    void key(I x,I y){
        box(x-2,y+2,18,10,0x245487);box(x,y,14,14,0x245487);box(x+2,y-2,10,18,0x245487);
        for(I j=0;j<5;j++){
            box(x+2+2*j,y+2+2*j,2,2,ivory);
            if(j!=2)box(x+10-2*j,y+2+2*j,2,2,ivory);
        }
    }
    I sparkX=0,sparkY=0;
    void impact(const Focus& f){
        sparkX=f.u;sparkY=f.v;
    }
    void glint(I x,I y,I size,U tone){
        box(x-size,y-1,size*2+1,3,ink);
        box(x-1,y-size,3,size*2+1,ink);
        box(x-size,y,size*2+1,1,tone);
        box(x,y-size,1,size*2+1,tone);
    }
    void paint(float energy,bool weak,bool resting,const Focus& target,U now,I score,I gain,I trophy,I feedback,bool miss){
        n=0;
        I pc=std::clamp(I(energy+.5f),energy>0?1:0,100);
        U accent=weak?red:energy<24?amber:mint;
        tile(17,17,144,24);
        // Lightning and four segments with a delayed gain highlight.
        I x=22,y=21;
        box(x+6,y,6,3,accent);box(x+4,y+3,6,3,accent);box(x+2,y+6,12,3,accent);
        box(x+6,y+9,6,3,accent);box(x+4,y+12,5,3,accent);
        box(41,25,81,8,rim);
        I fill=std::clamp(I(energy*.81f+.5f),0,81);
        box(41,25,fill,8,accent);box(41,25,fill,2,ivory);
        if(feedback>600&&gain>0)box(41+fill-std::min(fill,(gain*81)/100),25,std::min(fill,(gain*81)/100),8,ivory);
        for(I i=1;i<4;i++)box(41+20*i,25,1,8,ink);
        number(153,24,pc,ivory);
        if(resting){
            tile(17,44,130,21);word(24,49,"ODPOCZYNEK",mint);
            glyph(123,49,'+',mint);
        }else if(weak){
            tile(17,44,144,21);
            word(24,49,"L@DUJ LUB POLUJ",red);
        }else if(energy<18.f){
            tile(17,44,136,21);word(24,49,"NISKA ENERGIA",amber);
        }
        static const char* names[]={"ZAJ@C","DZIK","MEWA","KRUK"};
        if(feedback>0&&trophy>=0){
            tile(163,367,122,27);
            word(173,375,names[trophy],ivory);
            if(gain){
                glyph(230,375,'+',mint);number(255,375,gain,mint);
            }else word(230,375,"MAX",mint);
            glint(271,380,5,amber);
            float t=(1390-feedback)*.00128f;
            for(I j=0;j<4;j++){
                float a=t-j*.073f;
                if(a<0.f||a>=1.f)continue;
                I x=I(sparkX+(114-sparkX)*a);
                I y=I(sparkY+(28-sparkY)*a-76.f*a*(1-a));
                glint(x,y,6-j,j&1?ivory:amber);
            }
        }
        if(target.kind>=0){
            if(target.ready||target.onScreen){
                I px=std::clamp(target.u,16,432);
                I py=std::clamp(target.v-(target.kind>=Gull?19:14),16,430);
                if(px<170&&py<68)px=173;
                if(py>385&&((px<170&&!target.ready)||(target.ready&&px>150&&px<299)))py=382;
                U tint=target.ready?mint:amber;
                // The hint follows the rim when a valid airborne catch passes
                // out of the pitched view. No arrow for distant unseen prey.
                I flip=target.v<15?-1:1;
                for(I i=0;i<4;i++){
                    I w=7-2*i;
                    for(I side:{-1,1})box(px+side*w-2,py+flip*2*i-2,5,5,ink);
                }
                for(I i=0;i<4;i++)for(I side:{-1,1})
                    box(px+side*(7-2*i)-1,py+flip*2*i-1,3,3,tint);
            }
            if(target.ready){
                tile(158,397,132,27);
                key(167,403);word(190,405,"POLUJ",mint);
                word(240,405,names[target.kind],ivory);
            }else{
                if(miss&&!feedback){
                    tile(178,397,92,25);word(189,404,"ZA DALEKO",amber);
                }
                tile(17,398,151,25);
                word(24,405,names[target.kind],ivory);
                number(94,405,I(target.range+.5f),amber);word(94,405,"M",amber);
                if(target.dy>5.5f||target.dy<-6.f){
                    bool up=target.dy>0;
                    word(117,405,up?"WY#EJ":"NI#EJ",light);
                }
            }
        }else if(miss){
            tile(179,397,90,25);word(189,404,"BRAK CELU",amber);
        }
        if(!score&&now<8*Tick&&energy>=22&&!target.ready){
            tile(17,44,144,24);key(23,49);word(46,51,"POLUJ Z BLISKA",ivory);
        }
        submit();
    }
};
