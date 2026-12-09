prop.immutableStreams=false;
    // Change the same object's geometry and color, then reuse it for three updates.
    static unsigned version=0;
    if((h2trace::frame&3u)==0){
      Tyra::Vif1Queue::drain();
      const unsigned phase=(h2trace::frame/4)%6;
      for(int k=0;k<6;++k){
        vertices[k].y=(k==1 || k==4 ? 74.f : 71.f)+0.4f*phase-1.f;
        colors[k].set(220.f-30.f*phase,30.f+35.f*phase,120.f,128.f);
      }
      ++version;
    }
    prop.contentVersion=&version;
    prop.bboxVersion=version;
    paint.contentVersion=&version;
