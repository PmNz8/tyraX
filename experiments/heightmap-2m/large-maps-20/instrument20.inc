    // Match the existing energy gauge. Speed uses the ground track, so the
    // displayed value is directly comparable to the optical streaming limit.
    void flightMeter(){
        using namespace flight20;
        const auto& r=ride;
        tile(287,17,144,24);
        U modeTint=r.mode==Dive||r.mode==Brake?amber:r.mode==Glide?light:mint;
        int speed=I(r.speed+.5f);
        number(313,23,speed,ivory);
        word(315,23,"M",light);
        for(I i=0;i<5;i++)box(331-i,23+i*2,2,2,light);
        glyph(335,23,'S',light);
        box(350,21,1,13,rim);
        if(std::abs(r.rise)>.75f){
            int d=r.rise>0?1:-1;
            U tint=d>0?mint:amber;
            for(I j=0;j<3;j++)box(365-2*j,28+d*(2*j-5),2+4*j,2,tint);
            box(365,24,2,9,tint);
        }else box(361,27,10,2,light);
        number(406,23,I(r.height+.5f),ivory);word(408,23,"M",light);
        box(294,36,128,2,rim);
        box(294,36,I(3.2f*r.speed+.5f),2,modeTint);
        for(I i=1;i<4;i++)box(294+32*i,35,1,3,ink);
        const char* labels[]={"MARSZ","START","ZAWIS","SKRZYD~A","SZYBOWANIE",
                              "NURKOWANIE","WZNOSZENIE","HAMOWANIE","L@DOWANIE"};
        bool tutorial=r.clock<8&&r.mode==Hover&&r.speed<.5f;
        tile(305,44,126,21);
        if(tutorial){
            box(311,48,21,13,0x245487);word(314,49,"R2",ivory);
            word(340,49,"SKRZYD~A",mint);
        }else{
            int angle=r.mode==Walk?0:r.flap<.15f?1:I(3.f*r.flap*(1.f-2.f*r.pulse));
            for(I i=0;i<4;i++)for(I side:{-1,1})
                box(321+side*(2+i*2),54-(i+1)*angle/2,3,2,modeTint);
            box(321,52,3,6,ivory);
            word(338,49,labels[r.mode],modeTint);
        }
    }
