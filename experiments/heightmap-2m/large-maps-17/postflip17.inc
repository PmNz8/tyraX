// PLAY diagnostics only. A synchronous console write during an optical
// transfer can delay the next update. Keep sampling on the original tick.
#include <cstdio>
namespace post17 {
    static char lines[32][256];
    static unsigned used, lost;
    template<class... Args> static void add(const char* fmt, Args... args) {
        if(used==32) { ++lost; return; }
        const int n=std::snprintf(lines[used],sizeof(lines[0]),fmt,args...);
        if(n<0||unsigned(n)>=sizeof(lines[0])) { ++lost; return; }
        ++used;
    }
    static void send(unsigned pending) {
        if(pending!=~0u)return;
        for(unsigned j=0;j<used;j++)std::printf("%s",lines[j]);
        if(lost)std::printf("H17 lost-post=%u\n",lost);
        used=lost=0;
    }
}
