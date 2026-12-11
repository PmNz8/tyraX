"""Smooth the high, steep-view footprint allocation where its support overlaps the boundary zone."""
from build13 import change
def apply(data,mode="overlap"):
    picker=data.decode()
    old="if(h>=72&&tilt>=5&&std::min({x-f.u,z-f.v,f.u+f.n-1-x,f.v+f.n-1-z})<=1024){"
    picker=change(picker,old,"if(h>=72&&tilt>=5){")
    if mode=="global":return picker.encode()
    if mode!="overlap":raise ValueError(mode)
    old="""            offsetX=I(std::round(reach*std::cos(yaw*rad)));
            offsetZ=I(std::round(reach*std::sin(yaw*rad)));
            cap=f.units;"""
    new="""            I margin=std::min({x-f.u,z-f.v,f.u+f.n-1-x,f.v+f.n-1-z});
            // The high view spans both sides of the old one-root cutoff.
            // Keep the edge allocation over the far ground-ray footprint,
            // then fade it to the interior allocation over one more footprint.
            double spread=h/std::tan(std::max(10.,pitch-30.)*rad);
            double weight=std::clamp(2.-std::max(0,margin-1024)/spread,0.,1.);
            offsetX=I(std::round((weight*reach)*std::cos(yaw*rad)));
            offsetZ=I(std::round((weight*reach)*std::sin(yaw*rad)));
            cap+=I(std::round(weight*(f.units-cap)));"""
    return change(picker,old,new).encode()

