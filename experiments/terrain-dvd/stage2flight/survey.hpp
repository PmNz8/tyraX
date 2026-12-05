#pragma once
#include <algorithm>
#include <cmath>

namespace terrain_survey {
// Sidecar speed codes 120/140 select the new deterministic survey.
// The player controller and the scheduler never call this function.
template<class Pose, class Height>
void sample(Pose& p, unsigned f, unsigned code, Height height) {
    const float speed = static_cast<float>(code - 100);
    const float t = f / 60.0f;
    const auto duration = [t](float begin, float end) {return std::clamp(t-begin,0.0f,end-begin);};
    constexpr float pi = 3.14159265359f;
    const float arc = duration(6,10) * pi / 4;
    const float radius = speed * 4 / pi;
    const float x = -180 + speed * duration(2,6) + radius*std::sin(arc)
                    - speed*duration(10,14) + speed*duration(14,18)
                    - speed*duration(27,30);
    const float z = 120 + radius * (1-std::cos(arc));
    const float yaw = t>=27 ? pi : t>=14 ? 0 : arc;
    const float agl = 32 + 100*duration(6,12)/6 - 108*duration(14,18)/4;
    const float y = height(x,z) + agl;
    p.eyeX=p.focusX=x; p.eyeZ=p.focusZ=z; p.eyeY=y;
    p.atX=x+8.82947593f*std::cos(yaw); p.atZ=z+8.82947593f*std::sin(yaw); p.atY=y-4.69471563f;
}
}

