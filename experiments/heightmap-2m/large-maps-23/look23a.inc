        // Stretch the response in time, including the proportional region
        // near the target. On release hold the angle actually reached.
        constexpr float slow=3.f;
        const bool held=u.look!=0 || u.tilt!=0;
        if(held)lookHold=2.f;
        if(!held && lookHold>0){
            lookHold=std::max(0.f,lookHold-dt);
            pan=tiltRate=0;
        }else{
            auto follow=[dt](float& angle,float& velocity,float target,float limit){
                float delta=target-angle;
                float rate=std::clamp(delta*7.5f,-limit,limit)/slow;
                velocity=lag(velocity,rate,dt,.04f*slow);
                float step=velocity*dt;
                if(delta==0 || (delta*step>=0 && std::abs(step)>=std::abs(delta)) ||
                   (std::abs(delta)<.03f && std::abs(velocity)<.4f/slow)){
                    angle=target;velocity=0;
                }else if(delta*step>0)angle+=step;
            };
            follow(orbit,pan,135.f*u.look,174.f);
            follow(tilt,tiltRate,u.tilt*(u.tilt<0?36.f:49.f),105.f);
        }
