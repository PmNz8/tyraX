// Conservative offline upper bound over camera cells, including hysteresis.
// Compile with a normal C++17 host compiler, without fast-math.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

using V=std::array<double,3>;
struct Model {
    V at,h,limit;
    std::array<int,3> cost;
};
struct Cell {
    double x[5],r[5]; // XYZ, yaw, pitch
};
struct Bounder {
    std::vector<Model> library;
    int target=0,upper=0,observed=0;
    unsigned long long visited=0,leaves=0;
    Cell expensive{};
    static double sq(double x){return x*x;}
    static auto sides(const Cell& c){
        const double a=c.x[3],b=c.x[4],ca=std::cos(a),sa=std::sin(a);
        const double cs=std::cos(b),sn=std::sin(b),t=std::sqrt(1./3.);
        return std::array<V,4>{V{t*cs*ca+sa,-t*sn,t*cs*sa-ca},
                               V{t*cs*ca-sa,-t*sn,t*cs*sa+ca},
                               V{(t*cs-sn)*ca,-t*sn-cs,(t*cs-sn)*sa},
                               V{(t*cs+sn)*ca,-t*sn+cs,(t*cs+sn)*sa}};
    }
    static int cost(const Model& m,const Cell& c,const std::array<V,4>& planes,bool bound){
        V d,e;
        double l=0,m2=0;
        for(int i=0;i<3;i++){
            d[i]=m.at[i]-c.x[i];
            e[i]=m.h[i]+(bound?c.r[i]+.02:0.);
            l+=sq(std::max(0.,std::abs(d[i])-e[i]));
            m2+=sq(std::abs(d[i])+e[i]);
        }
        if(l>m.limit[2])return 0;
        // A rotation through angle a moves a vector by at most a * length.
        // Each side plane normal has length sqrt(4/3), less than 1.155.
        double slack=bound?.20+(1.155*(c.r[3]+c.r[4])+.0001)*std::sqrt(m2):.125;
        for(const auto& n:planes){
            double support=slack;
            for(int i=0;i<3;i++)support+=n[i]*d[i]+std::abs(n[i])*e[i];
            if(support<0)return 0;
        }
        return m.cost[l<=m.limit[0]?0:l<=m.limit[1]?1:2];
    }
    bool visit(Cell c,const std::vector<int>& ids,unsigned level){
        ++visited;
        auto planes=sides(c);
        std::vector<int> active;active.reserve(ids.size());
        int possible=0;
        for(int i:ids){
            int q=cost(library[i],c,planes,true);
            if(q){possible+=q;active.push_back(i);}
        }
        if(possible<=target){
            ++leaves;upper=std::max(upper,possible);return true;
        }
        if(c.r[0]<=32&&c.r[3]<1.6){
            int center=0;
            for(int i:active)center+=cost(library[i],c,planes,false);
            if(center>observed){observed=center;expensive=c;}
            if(center>target)return false;
        }
        if(level>96||visited>=20000000){expensive=c;return false;}
        int axis=0;double width=0;
        for(int i=0;i<5;i++){
            double w=c.r[i]*(i>=3?85.:1.);
            if(w>width){axis=i;width=w;}
        }
        c.r[axis]*=.5;c.x[axis]-=c.r[axis];
        if(!visit(c,active,level+1))return false;
        c.x[axis]+=2*c.r[axis];
        return visit(c,active,level+1);
    }
    void run(){
        const double pi=std::acos(-1.);
        const Cell start={{16384.,0.,16384.,0.,0.},{32768.,4096.,32768.,pi,pi}};
        std::vector<int> ids;
        for(size_t j=0;j<library.size();j++)ids.push_back(j);
        bool done=visit(start,ids,0);
        printf("{\"limit\":%d,\"closed\":%s,\"cells\":%llu,\"leaves\":%llu,\"upper\":%d,\"sample\":%d,\"pose\":[",
               target,done?"true":"false",visited,leaves,done?upper:-1,observed);
        for(int i=0;i<5;i++)printf("%s%.8f",i?",":"",expensive.x[i]*(i<3?1.:180./pi));
        puts("]}");
    }
};

int main(){
    int n;
    Bounder b;
    if(scanf("%d%d",&n,&b.target)!=2)return 1;
    b.library.resize(n);
    for(auto& m:b.library){
        for(V* v:{&m.at,&m.h,&m.limit})for(double& d:*v)if(scanf("%lf",&d)!=1)return 2;
        for(int& i:m.cost)if(scanf("%d",&i)!=1)return 3;
    }
    b.run();
}
