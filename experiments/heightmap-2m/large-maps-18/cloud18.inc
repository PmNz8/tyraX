// Static projected input local to one plant or clump. Keep the CPU view
// transform and the generated atlas in lockstep. There is no screen history.
struct Form {
    float left,top,right,bottom;
    U uv0,uv1,rgb;
    float cutoff;
};
struct Transition {
    float lowerSq,upperSq;
};
inline float lowerWeight(float a,float b){
#if H18_MODE>=18
    // Fades are finite and prevalidated. The EE scalar minimum avoids
    // branching twice for every candidate in a transition belt.
    float result;
    asm("min.s %0,%1,%2":"=f"(result):"f"(a),"f"(b));
    return result;
#else
    return std::min(a,b);
#endif
}
inline float edge(int i,int j,int tag,float radius){
    U r=s::hash(i,j,tag);
    return radius*(.78f+.001727f*(r>>24));
}
inline float coverage(float d2,float r2){
    return std::clamp(.53f+(r2-d2)*(2.68f/r2),0.f,1.f);
}
inline float reach(float x,float z,int tag,int side){
    I a=I(x)/side,b=I(z)/side;
    return edge(a,b,tag,tag==4?H18_EDGE_R:tag==5?H18_MED_R:H18_HIGH_R);
}
