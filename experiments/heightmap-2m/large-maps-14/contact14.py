"""Bound the animated low-flight envelope on the emitted cut and frame terrain-raised chase views."""
from build13 import change

def apply(files):
    scene=files["scene.hpp"].decode()
    scene=change(scene,"if(a.h<5.){","if(a.h<=8.){")
    scene=change(scene,"const float lift=float((a.h-2.)/3.);","const float lift=std::clamp(float((a.h-2.)/3.),0.f,1.f);")
    scene=change(scene,"y0=support+lift*(float(q.contact)+5.f-support);",
        """// Use the full posed envelope throughout landing and low flight. At
            // walking height the lowest supporting vertex touches the emitted surface.
            float desired=a.h<5.?support+lift*(float(q.contact)+5.f-support):y0;
            y0=std::max(desired,support+.001f);""")
    files["scene.hpp"]=scene.encode()
    game=files["game.cpp"].decode()
    # Pilot input remains available independently; project and log the rendered view.
    game=change(game,"            shot.cameraRaise=cam.eye-desired;","""            shot.cameraRaise=cam.eye-desired;
            if(shot.cameraRaise>.001f){
                // If terrain raises the eye during orbit, keep looking at the subject.
                // Keep the eye and the projection's FOV; only the view direction changes.
                double horizontal=(a.x-cx)*std::cos(cam.yaw)+(a.z-cz)*std::sin(cam.yaw);
                cam.pitch=std::clamp(std::atan2(cam.eye-(desired-9.6*std::sin(cam.pitch)),
                                                std::max(.01,horizontal)), -10.*rad,65.*rad);
            }""")
    game=change(game,"        s.cam.eye=cam.eye;s.clip.y=float(cam.eye);","""        if(cam.pitch!=s.cam.pitch){
            s.cam.pitch=cam.pitch;s.sn=std::sin(cam.pitch);s.cs=std::cos(cam.pitch);
            double f=1/std::sqrt(3.),near=s.cs-f*std::abs(s.sn);
            if(near<=0){s.a0=s.b0=s.a1=s.b1=0;}
            else{s.a0=f*s.dx-near*s.dz;s.b0=f*s.dz+near*s.dx;
                 s.a1=f*s.dx+near*s.dz;s.b1=f*s.dz-near*s.dx;}
            s.clip.set(s);
        }
        s.cam.eye=cam.eye;s.clip.y=float(cam.eye);""")
    game=change(game,"cam.eye,a.h,a.yaw,a.pitch,a.vx","cam.eye,a.h,a.yaw,cam.pitch/rad,a.vx")
    files["game.cpp"]=game.encode()

