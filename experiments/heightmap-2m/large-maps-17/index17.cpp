// Fit a world palette, encode all optical pages and verify every decoded sample.
#include "field17.hpp"
using namespace field17;

struct RGB {B r,g,b;};
struct Cell {U n;std::uint64_t total[3];};
struct Centre {double c[3];};
struct Sample {double w,c[3];int bin;};
static_assert(sizeof(RGB)==3);

int bin(RGB a){return (a.r>>2)*4096+(a.g>>2)*64+(a.b>>2);}
constexpr int colours=256,bins=1<<18;
constexpr double weight[]={1.,1.24,.86};
double cost(const Sample& p,const Centre& m){
    double s=0;
    for(int k=0;k<3;k++){double v=p.c[k]-m.c[k];s+=weight[k]*v*v;}
    return s;
}
int nearest(const Sample& p,const Centre* table){
    int best=0;double score=cost(p,table[0]);
    for(int j=1;j<colours;j++){
        double d=cost(p,table[j]);if(d<score){score=d;best=j;}
    }
    return best;
}
void partition(Sample* a,Sample* b,Centre* table,int parts){
    double mass=0,q[3]={},s[3]={};
    for(auto p=a;p<b;p++){
        mass+=p->w;
        for(int k=0;k<3;k++){
            q[k]+=p->w*p->c[k];s[k]+=p->w*p->c[k]*p->c[k];
        }
    }
    for(int k=0;k<3;k++)table->c[k]=q[k]/mass;
    if(parts==1)return;
    int axis=0;
    auto variance=[&](int k){return weight[k]*(s[k]-q[k]*q[k]/mass);};
    for(int k=1;k<3;k++)if(variance(k)>variance(axis))axis=k;
    std::sort(a,b,[axis](const Sample& p,const Sample& q){
        return p.c[axis]==q.c[axis]?p.bin<q.bin:p.c[axis]<q.c[axis];
    });
    Sample* cut=a;
    for(double t=0;t<mass*.5&&cut<b;)t+=(cut++)->w;
    cut=std::clamp(cut,a+parts/2,b-parts/2);
    partition(a,cut,table,parts/2);
    partition(cut,b,table+parts/2,parts/2);
}
void palette(const std::vector<RGB>& src,std::vector<B>& index,std::vector<U>& table,int workers){
    std::vector<Cell> histogram(bins);
    for(auto p:src){
        Cell& r=histogram[bin(p)];r.n++;
        r.total[0]+=p.r;r.total[1]+=p.g;r.total[2]+=p.b;
    }
    std::vector<Sample> samples;
    for(int j=0;j<bins;j++){
        auto a=histogram[j];
        if(a.n){
            double n=a.n;
            samples.push_back({std::sqrt(n),{a.total[0]/n,a.total[1]/n,a.total[2]/n},j});
        }
    }
    std::printf("Occupied bins %u\n",U(samples.size()));
    check(samples.size()>=colours,"Need more distinct colours");
    Centre centers[colours];
    partition(samples.data(),samples.data()+samples.size(),centers,colours);
    for(int pass=0;pass<16;pass++){
        double mass[colours]={};Centre sum[colours]={};
        for(auto& p:samples){
            int i=nearest(p,centers);mass[i]+=p.w;
            for(int j=0;j<3;j++)sum[i].c[j]+=p.w*p.c[j];
        }
        for(int i=0;i<colours;i++)if(mass[i])for(int j=0;j<3;j++)centers[i].c[j]=sum[i].c[j]/mass[i];
    }
    for(int i=0;i<colours;i++){
        auto c=centers[i].c;
        for(int j=0;j<3;j++)c[j]=byte(c[j]);
        table[i]=U(c[0])|(U(c[1])<<8)|(U(c[2])<<16)|(128u<<24);
    }
    std::vector<B> lut(bins);
    for(auto& p:samples)lut[p.bin]=B(nearest(p,centers));
    parallel(N,workers,[&](int z){
        int row=N*z;
        for(int j=0;j<N;j++)index[row+j]=lut[bin(src[row+j])];
    });
}
struct Page {
    U header[4];
    U packed[4225];
    B tail[1512];
    U checksum;
};
static_assert(sizeof(Page)==9*2048);
void pack(const std::vector<B>& index,const std::vector<U>& albedo,const char* path,const std::string& out){
    std::FILE* f=std::fopen(path,"rb");check(f!=nullptr,"Missing input");
    std::FILE* g=std::fopen((out+"/pages64.bin").c_str(),"wb");check(g!=nullptr,"Output pages");
    std::vector<Page> batch(256);
    int pages=0,maxRuns=0;
    for(int level=0;level<=6;level++){
        int n=256>>level,step=1<<level;
        for(int row=0;row<n;row++){
            for(int col=0;col<n;col++){
                Page& p=batch[col];p={};
                U src[4240];
                check(std::fread(src,sizeof(src),1,f)==1,"Input short");
                check(src[2]==U(level<<24|row<<12|col)&&src[3]==1,"ID");
                std::memcpy(p.header,src,12);
                // An absolute 16 m material grid is shared by the first
                // three geometric levels. Coarser records need no classes.
                int side=level<3?8<<level:0;
                int bytes=side*side/4;
                auto* runs=p.tail+bytes;
                for(int v=0;v<side;v++)for(int u=0;u<side;u++){
                    int cell=(v*side+u);
                    int k=((row*side+v)*8+4)*N+(col*side+u)*8+4;
                    p.tail[cell/4]|=B((albedo[k]>>24)<<(2*(cell&3)));
                }
                int words=0;U digest=2166136261u,heights=2166136261u;
                for(int z=0;z<65;z++)for(int x=0;x<65;x++){
                    int j=z*65+x,k=(row*64+z)*step*N+(col*64+x)*step;
                    U v=src[j+4];B upper=B(v>>24);
                    if(!words||runs[2*words-1]!=upper||runs[2*words-2]==255){
                        check(words*2+bytes<1512,"Height run overflow");
                        runs[2*words+1]=upper;words++;
                    }
                    runs[2*words-2]++;
                    p.packed[j]=(v&0xffffff)|(U(index[k])<<24);
                    digest=(digest^p.packed[j])*16777619u;
                    heights=(heights^v)*16777619u;
                }
                p.header[3]=0x17020000|words;
                maxRuns=std::max(maxRuns,words);pages++;
                // Cross-check the independent page-local unpack order in full.
                int j=0;
                for(int k=0;k<words;k++){
                    U high=U(runs[k*2+1])<<24;
                    for(int t=0;t<runs[k*2];++t,++j){
                        check(j<4225&&((p.packed[j]&0xffffff)|high)==src[4+j],"Height changed");
                        int idx=(row*64+j/65)*step*N+(col*64+j%65)*step;
                        check(index[idx]==(p.packed[j]>>24),"Tint changed");
                    }
                }
                check(j==4225,"Decoded count");
                for(int i=0;i<bytes;i++)digest=(digest^p.tail[i])*16777619u;
                p.checksum=(digest*16777619u)^heights;
            }
            check(int(std::fwrite(batch.data(),sizeof(Page),n,g))==n,"Write");
        }
    }
    check(pages==87376&&std::fgetc(f)==EOF,"Size");
    std::fclose(f);check(std::fclose(g)==0,"Close");
    std::printf("Pages %d maxRuns %d samples %u bytes %u\n",pages,maxRuns,pages*4225,U(pages*sizeof(Page)));
}
int main(int argc,char** argv){
    check(argc==6,"index17 PAGES WORK MODE TARGET THREADS");
    const std::string base=std::string(argv[2])+"/",mode=argv[3],out=argv[4];
    int workers=std::atoi(argv[5]);check(workers>=1&&workers<=32,"Workers");
    elapsed("Begin");
    std::vector<B> index(pixels);std::vector<U> table(256);
    {
        std::vector<RGB> src(pixels);load(base+mode+".rgb",src);
        palette(src,index,table,workers);
    }
    save(out+"/palette.bin",table);
    save(out+"/index.bin",index);
    // Native grid samples are referenced directly at all levels, including
    // the 129 by 129 page-independent horizon in the ELF.
    std::vector<B> root;
    for(int j=0;j<=128;j++)for(int i=0;i<=128;i++)root.push_back(index[128*(j*N+i)]);
    save(out+"/base.bin",root);
    elapsed("Indices");
    std::vector<U> albedo(pixels);load(base+"albedo.bin",albedo);
    pack(index,albedo,argv[1],out);
    elapsed("Verified");
}
