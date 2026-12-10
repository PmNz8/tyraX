// Host-only independent reference. Never runs inside the native runtime.
struct Verifier {
Surface& s;
const Camera& cam=s.cam;
const double dx=std::cos(cam.yaw),dz=std::sin(cam.yaw),sn=std::sin(cam.pitch),cs=std::cos(cam.pitch);
// Clip the actual triangles in camera space. For out-of-range cells use
// the minimum distance to their XZ rectangle, including its boundary.
struct ViewPoint {double u,v,w;};
struct Audit {std::int64_t cells,culled,clipped,survivors,vertices,unmatched,baseRound,baseNano;};
Audit audit{};
ViewPoint project(double x,double y,double z)const{
    double a=x-cam.x,b=z-cam.z,c=y-cam.eye;
    double f=a*dx+b*dz;
    return {b*dx-a*dz,f*sn+c*cs,f*cs-c*sn};
}
static double signedDistance(ViewPoint v,I p){
    double t=v.w*0.5773502691896258;
    return p==0?t-v.u:p==1?t+v.u:p==2?t-v.v:p==3?t+v.v:v.w-.1;
}
static U excluded(ViewPoint v){
    U a=0;
    for(I i=0;i<5;i++)a|=U(signedDistance(v,i)<0)<<i;
    return a;
}
static bool survives(ViewPoint a,ViewPoint b,ViewPoint c){
    ViewPoint ring[2][12]={{a,b,c}};I n=3;
    for(I p=0;p<5&&n;p++){
        auto* from=ring[p&1];auto* to=ring[1-(p&1)];I count=0;
        auto prev=from[n-1];double before=signedDistance(prev,p);
        for(I i=0;i<n;i++){
            auto pos=from[i];double next=signedDistance(pos,p);
            if((next<0)!=(before<0)){
                double f=before/(before-next);
                to[count++]={prev.u+f*(pos.u-prev.u),prev.v+f*(pos.v-prev.v),prev.w+f*(pos.w-prev.w)};
            }
            if(next>=0)to[count++]=pos;
            before=next;prev=pos;
        }
        assert(count<=10);n=count;
    }
    return n>=3;
}
void inspect(const Tile& t,U bits,I row,const float* lo,const float* hi,I w,I east,I north,I south){
    ViewPoint pos[25];U codes[25];
    for(I k=0;k<25;k++){
        pos[k]=project(t.x+k%5*t.s,t.grid[k],t.z+k/5*t.s);codes[k]=excluded(pos[k]);
    }
    audit.vertices+=25;
    for(I z=0;z<4;z++)for(I x=0;x<4;x++){
        I a=I(t.x+t.s*x),b=I(t.z+t.s*z),size=I(t.s),o=z*row+x;
        bool shown=(bits>>(z*4+x))&1;
        bool was=s.visible(a,b,size)&&s.intersects(a,b,size,lo+o,hi+o,row);
        audit.cells++;audit.unmatched+=shown!=was;
        assert(shown==was);
        if(shown)continue;
        ++audit.culled;
        I k=5*z+x;
        bool seam=(!z&&north)||(!x&&w)||(z==3&&south)||(x==3&&east);
        if(!seam&&(codes[k]&codes[k+1]&codes[k+5]&codes[k+6]))continue;
        double X=cam.x-std::clamp(cam.x,double(a),double(a+size));
        double Z=cam.z-std::clamp(cam.z,double(b),double(b+size));
        if(X*X+Z*Z>cam.r*cam.r)continue;
        // Also clip the actual rounded seam vertices on ambiguous cells.
        auto edge=[&](I u,I v,float f){
            float y=t.grid[u]+(t.grid[v]-t.grid[u])*f;
            return project(t.x+(u%5+(v%5-u%5)*f)*size,y,t.z+(u/5+(v/5-u/5)*f)*size);
        };
        auto test=[&](I u,I v,I k2,bool splitX,bool splitZ){
            bool mix=splitZ||splitX;
            auto c=mix?edge(u,k2,splitZ?.5f:1.f):pos[k2];
            auto b1=mix?edge(u,v,splitX?.5f:1.f):pos[v];
            audit.clipped+=1+splitX+splitZ;
            audit.survivors+=survives(pos[u],b1,c);
            if(splitX)audit.survivors+=survives(b1,edge(u,v,1),c);
            if(splitZ)audit.survivors+=survives(c,pos[v],edge(u,k2,1));
        };
        test(k,k+1,k+5,!z&&north,!x&&w);
        test(k+6,k+5,k+1,z==3&&south,x==3&&east);
        assert(!audit.survivors);
    }
}
void run(){
    I sent=0;
    for(I i=0;i<s.m.tiles;i++){
        auto& t=s.output[i];I size=I(t.s),e=__builtin_ctz(size);
        I a=I(t.x)/(4*size),b=I(t.z)/(4*size),slot=e==8?-1:s.at(e+1,a/2,b/2);
        const float* lo;const float* hi;I row;
        if(e==8){row=129;lo=hi=s.base+4*(b*129+a);}
        else{
            assert(slot>=0);row=9;I start=4*((b&1)*9+(a&1));
            lo=s.grids[slot].lo.data()+start;hi=s.grids[slot].hi.data()+start;
        }
        U bits=s.visibility(e,a,b,slot,I(t.x),I(t.z),size,lo,hi,row);
        I w=s.nodeAt(e,a-1,b)>=0,east=s.nodeAt(e,a+1,b)>=0;
        I north=s.nodeAt(e,a,b-1)>=0,south=s.nodeAt(e,a,b+1)>=0;
        inspect(t,bits,row,lo,hi,w,east,north,south);
        if(!bits)continue;
        I count=2*__builtin_popcount(bits)+w*__builtin_popcount(bits&0x1111)+east*__builtin_popcount(bits&0x8888)
                +north*__builtin_popcount(bits&15)+south*__builtin_popcount(bits&0xf000);
        assert(sent+count<=s.m.sent);
        for(I k=3*sent;k<3*(sent+count);k++){
            auto& p=s.stream[k];
            assert(p.r==1&&p.g==1&&p.b==1&&p.a==1&&p.w==1);
            float x=(p.x+16384-t.x)/size,z=(p.z+16384-t.z)/size;
            assert(x>=0&&x<=4&&z>=0&&z<=4);
            I l=I(x)+I(z)*row,r=I(std::ceil(x))+I(std::ceil(z))*row;
            // Linear support at this exact XZ address. The immutable base
            // has no morph pad. Its rounded seams must fit C1's *existing*
            // per-plane intercept guard, in each of the four directions.
            double low=.5*(double(lo[l])+lo[r]),high=.5*(double(hi[l])+hi[r]);
            double d=std::max(low-p.y,p.y-high);
            if(d>0){
                assert(e==8);
                double f=-sn*.5773502691896258;
                for(double coeff:{f,f-cs,f+cs})assert(std::abs(coeff)*d<=.0001);
                audit.baseRound++;
                audit.baseNano=std::max(audit.baseNano,std::int64_t(std::ceil(d*1e9)));
            }
            if(l!=r)assert(std::abs(height(t,p.x+16384,p.z+16384)-p.y)<=.001);
        }
        sent+=count;
    }
    assert(sent==s.m.sent);
}
};
