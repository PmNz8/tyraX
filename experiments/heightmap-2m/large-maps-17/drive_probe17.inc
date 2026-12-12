// Diagnostic PLAY build only. Do not write to the log during the
// measured approach, including the read followed by a PAD sample at 980.
        if(!route){
            constexpr U from=400,endAt=2000;
            static U approach[endAt-from][26];
            if(k>=from&&k<endAt){
                const U values[]={k,step,interval,finished-first,flip-finished,
                    control-first,choose-control,io-choose,Drive::issuedTicks,
                    Drive::polledTicks,event.installed-event.observed,published-io,
                    baked-published,packed-baked,contact-packed,ready-contact,
                    sceneEnd-ready,aligned-drained,finished-aligned,
                    event.start,event.done,event.busy,U(media.n),U(s.m.sent),
                    Drive::firstLba,Drive::readSectors};
                static_assert(sizeof(values)==sizeof(approach[0]));
                __builtin_memcpy(approach[k-from],values,sizeof(values));
            }
            if(k==2020) {
                for(const auto& a17:approach){
                    printf("D17 %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u %u\n",
                     a17[0],a17[1],a17[2],a17[3],a17[4],a17[5],a17[6],a17[7],a17[8],a17[9],
                     a17[10],a17[11],a17[12],a17[13],a17[14],a17[15],a17[16],a17[17],a17[18],a17[19],
                     a17[20],a17[21],a17[22],a17[23],a17[24],a17[25]);
                }
                printf("D17 done %u\n",endAt-from);
            }
        }
