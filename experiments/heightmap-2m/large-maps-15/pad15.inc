if(!route&&k%20==0){
            const auto& held=pad.getPressed();
            const auto left=pad.getLeftJoyPad(),right=pad.getRightJoyPad();
            const U buttons=(!!held.DpadUp)|((!!held.DpadDown)<<1)|((!!held.DpadLeft)<<2)|
                ((!!held.DpadRight)<<3)|((!!held.L1)<<4)|((!!held.R1)<<5)|((!!held.L2)<<6)|
                ((!!held.Triangle)<<7)|((!!held.Square)<<8);
            printf("H15 pad k=%u ok=%u bits=%u axes=%u,%u,%u,%u fly=%u fast=%u panel=%u reason=%u asked=%.4f moved=%.4f pos=%.3f,%.3f h=%.3f yaw=%.2f pages=%d busy=%u\n",
                k,pad.isConnected(),buttons,left.h,left.v,right.h,right.v,a.fly,a.fast,arrival.pending,
                foot.reason,foot.asked,foot.moved,a.x,a.z,a.h,a.yaw,media.n,media.pending);
        }
