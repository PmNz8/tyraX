// Diagnostic-only linker wrappers. No game data is allocated by this table.
#pragma once
namespace accounting {
using U=unsigned;
struct Block {U address,site,bytes;};
constexpr U count=8192;
static Block live[count],peak[count];
static U depth,atPeak,atStep,overlap,miss,step;
static U slot(U a){return (a*2654435761u)>>19;}
static void drop(void* ptr){
    if(!ptr)return;
    U a=U(ptr),i=slot(a);
    while(live[i].address&&live[i].address!=a)i=(i+1)&(count-1);
    if(!live[i].address){++miss;return;}
    live[i]={};
    // Reinsert the suffix so searches still stop at the first empty slot.
    for(U j=(i+1)&(count-1);live[j].address;j=(j+1)&(count-1)){
        Block b=live[j];live[j]={};U k=slot(b.address);
        while(live[k].address)k=(k+1)&(count-1);
        live[k]=b;
    }
}
static void* add(void* ptr,U site){
    if(!ptr)return ptr;
    U a=U(ptr),i=slot(a);
    for(U n=0;n<count-1;n++){
        if(live[i].address==a){++overlap;break;}
        if(!live[i].address)break;
        i=(i+1)&(count-1);
    }
    if(live[i].address&&live[i].address!=a){++overlap;return ptr;}
    live[i]={a,site,U(malloc_usable_size(ptr))};
    return ptr;
}
static void snapshot(U bytes,U k){
    step=k;
    if(bytes<=atPeak)return;
    atPeak=bytes;atStep=k;std::memcpy(peak,live,sizeof(peak));
}
static void report(){
    FILE* f=fopen("host:H7.alloc","wb");
    const U meta[]={atPeak,atStep,overlap,miss};
    fwrite(meta,1,sizeof(meta),f);fwrite(peak,1,sizeof(peak),f);fwrite(live,1,sizeof(live),f);fclose(f);
}
}
extern "C" {
#define H7_WRAP(sym,decl,args) \
    void* __real_##sym decl; \
    __attribute__((noinline)) void* __wrap_##sym decl{ \
        ++accounting::depth;void* value=__real_##sym args; \
        return --accounting::depth?value:accounting::add(value,unsigned(__builtin_return_address(0))); }
H7_WRAP(malloc,(size_t n),(n))
H7_WRAP(calloc,(size_t n,size_t width),(n,width))
H7_WRAP(memalign,(size_t a,size_t n),(a,n))
H7_WRAP(_Znwj,(size_t n),(n))
H7_WRAP(_Znaj,(size_t n),(n))
#define H7_DROP(sym,decl,args) \
    void __real_##sym decl; \
    void __wrap_##sym decl{if(!accounting::depth++)accounting::drop(p);__real_##sym args;--accounting::depth;}
H7_DROP(free,(void* p),(p))
H7_DROP(_ZdlPv,(void* p),(p))
H7_DROP(_ZdaPv,(void* p),(p))
H7_DROP(_ZdlPvj,(void* p,size_t n),(p,n))
void* __real_realloc(void*,size_t);
void* __wrap_realloc(void* p,size_t n){
    ++accounting::depth;auto* q=__real_realloc(p,n);
    if(!--accounting::depth&&(q||!n)){
        accounting::drop(p);accounting::add(q,unsigned(__builtin_return_address(0)));
    }
    return q;
}
}
