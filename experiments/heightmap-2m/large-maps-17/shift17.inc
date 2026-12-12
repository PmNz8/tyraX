// An untouched source at a greater offset cannot yet have been overwritten
// in this increasing pass. Eight qwords in flight, last partial copied forward.
static inline void advance17(void* data,I from,I to,I n){
    auto* a=static_cast<B*>(data)+16*from;
    auto* b=static_cast<B*>(data)+16*to;
    for(;n>=8;n-=8,a+=128,b+=128){
        asm volatile(
            "lq $8,0(%0)\n\tlq $9,16(%0)\n\tlq $10,32(%0)\n\tlq $11,48(%0)\n\t"
            "lq $12,64(%0)\n\tlq $13,80(%0)\n\tlq $14,96(%0)\n\tlq $15,112(%0)\n\t"
            "sq $8,0(%1)\n\tsq $9,16(%1)\n\tsq $10,32(%1)\n\tsq $11,48(%1)\n\t"
            "sq $12,64(%1)\n\tsq $13,80(%1)\n\tsq $14,96(%1)\n\tsq $15,112(%1)\n\t"
            : : "r"(a),"r"(b) : "$8","$9","$10","$11","$12","$13","$14","$15","memory");
    }
    for(;n;--n,a+=16,b+=16)
        asm volatile("lq $8,0(%0)\n\tsq $8,0(%1)\n\t": : "r"(a),"r"(b) : "$8","memory");
}
